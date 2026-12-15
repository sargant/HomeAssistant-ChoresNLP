"""Extract one object and one action using local English NLP."""

from dataclasses import dataclass
from functools import lru_cache
import re


class ParseError(ValueError):
    """The utterance does not identify exactly one object and action."""


@dataclass(frozen=True)
class Chore:
    object: str
    action: str

    @property
    def label(self) -> str:
        return f"{self.object.capitalize()} last {self.action}"


@lru_cache(maxsize=1)
def _model():
    """Load once in HA's executor, without unnecessary entity recognition."""
    import spacy

    return spacy.load("en_core_web_sm", disable=["ner"])


def normalise_verb(word: str, *, original: str | None = None) -> str:
    """Convert a verb lemma to its past participle, retaining evidence of completion."""
    from lemminflect import getAllInflectionsOOV, getInflection

    forms = getInflection(word, tag="VBN")
    if forms and forms[0] != word:
        return forms[0]

    # Do not discard an already-inflected -ed form if the dictionary
    # cannot improve on the bare lemma (e.g. wormed -> worm).
    if original and original != word and original.endswith("ed"):
        return original

    # An unchanged dictionary participle is valid for verbs such as cut.
    if forms:
        return forms[0]

    # Try the library's rule-based inflector before retaining the input.
    forms = getAllInflectionsOOV(word, upos="VERB").get("VBN", ())
    return forms[0] if forms else original or word


def parse_chore(text: str) -> Chore:
    """Accept one lexical verb and one non-pronominal noun phrase."""
    doc = _model()(text.strip().lower())
    verbs = [token for token in doc if token.pos_ == "VERB"]
    objects = [chunk for chunk in doc.noun_chunks
               if chunk.root.pos_ in {"NOUN", "PROPN"}]

    if len(verbs) != 1 or len(objects) != 1:
        raise ParseError("Expected one object and one action. Nothing recorded.")

    # A base noun chunk can omit an adjacent noun in a longer compound.
    # Retain contiguous nominal tokens instead of silently truncating the object.
    chunk = objects[0]
    end = chunk.end
    while end < len(doc) and doc[end].pos_ in {"NOUN", "PROPN"}:
        end += 1
    obj = " ".join(token.text for token in doc[chunk.start:end] if token.pos_ != "DET")
    action = normalise_verb(verbs[0].lemma_, original=verbs[0].text)

    # MQTT topics and entity IDs need predictable, safe identifiers.
    # This is identifier validation, not an additional language grammar.
    if not re.fullmatch(r"[a-z0-9]+(?: [a-z0-9]+)*", obj) or not re.fullmatch(
        r"[a-z]+", action
    ):
        raise ParseError("Could not create a chore identifier. Nothing recorded.")

    return Chore(obj, action)
