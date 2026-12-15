"""Parse one affirmative, recently completed chore; fail closed."""

from dataclasses import dataclass

from .vocabulary import (
    ALLOWED_CHORES,
    OBJECT_ACTION_ALIASES,
    OBJECT_ALIASES,
    VERB_ALIASES,
)


class ParseError(ValueError):
    """The utterance cannot safely be recorded."""


@dataclass(frozen=True)
class Chore:
    object: str
    action: str
    participle: str

    @property
    def label(self) -> str:
        return f"{self.object.capitalize()} last {self.participle}"


class ChoreParser:
    """Load the model once and use it for dependency parsing and lemmatisation."""

    def __init__(self):
        import spacy
        from lemminflect import getInflection

        self._nlp = spacy.load("en_core_web_sm", disable=["ner"])
        self._inflect = getInflection

    def parse(self, text: str) -> Chore:
        text = text.strip().replace("’", "'")
        if not text or len(text) > 300:
            raise ParseError("Please describe one chore you've just completed.")

        doc = self._nlp(text)
        sentences = list(doc.sents)
        if len(sentences) != 1:
            raise ParseError("Please describe one completed chore at a time.")

        root = sentences[0].root
        # Accept simple past or perfect forms, not requests, plans or questions.
        if root.pos_ != "VERB" or root.tag_ not in {"VBD", "VBN"}:
            raise ParseError("Please describe a chore you've completed.")

        objects = [t for t in root.children if t.dep_ in {"dobj", "obj"}]
        if len(objects) != 1:
            raise ParseError("Could not identify a single chore object.")

        obj = objects[0]
        # Keep the complete noun phrase, including location/compound modifiers.
        # Reject more complex structures rather than dropping meaningful words.
        object_tokens = list(obj.subtree)
        if any(
            t != obj and t.dep_ not in {"det", "compound", "amod", "poss"}
            for t in object_tokens
        ):
            raise ParseError("Could not identify a single chore object.")

        for token in doc:
            if token == root or token in object_tokens or token.is_space:
                continue
            if token.dep_ == "nsubj" and token.lower_ in {"i", "we"}:
                continue
            if token.dep_ == "aux" and token.lemma_ == "have":
                continue
            if token.dep_ == "advmod" and token.lower_ in {"just", "already"}:
                continue
            if token.is_punct and token.text in {".", "!"}:
                continue
            # Negation, future/conditional forms, conjunctions and historical
            # dates are deliberately unsupported in this first release.
            raise ParseError("Please describe one chore you've just completed.")

        phrase = " ".join(
            t.lower_ for t in object_tokens
            if not (t.dep_ == "det" and t.lower_ in {"the", "a", "an"})
        )
        noun = OBJECT_ALIASES.get(phrase)
        verb = VERB_ALIASES.get(root.lemma_.lower())
        if noun is None or verb is None:
            raise ParseError("Chore not recognised. Nothing recorded.")

        noun, verb = OBJECT_ACTION_ALIASES.get((noun, verb), (noun, verb))
        if (noun, verb) not in ALLOWED_CHORES:
            raise ParseError("Chore not recognised. Nothing recorded.")

        participles = self._inflect(verb, tag="VBN")
        if not participles:
            raise ParseError("Could not name the completed chore.")
        return Chore(noun, verb, participles[0])
