"""Extract a chore from either of two positional phrase formats."""

from dataclasses import dataclass
import re

from .vocabulary import OBJECT_ALIASES, VERB_ALIASES


class ParseError(ValueError):
    """The utterance does not match a supported format."""


@dataclass(frozen=True)
class Chore:
    object: str
    action: str

    @property
    def label(self) -> str:
        return f"{self.object.capitalize()} last {self.action}"


# The action is one alphabetic word; the object can contain several
# alphanumeric words. Restrict characters so MQTT topics and entity IDs
# are safe and space-to-underscore conversion is unambiguous.
_OBJECT = r"[a-z0-9]+(?: [a-z0-9]+)*"
_ACTION = r"[a-z]+"
_VERB_FIRST = re.compile(rf"(?P<action>{_ACTION}) the (?P<object>{_OBJECT})")
_OBJECT_FIRST = re.compile(rf"(?P<object>{_OBJECT}) (?P<action>{_ACTION})")

# These are grammar guards, not a list of permitted objects or verbs.
# They catch common conversational, negative and historical variants.
_RESERVED = frozenset({
    "i", "we", "you", "he", "she", "they", "it", "the",
    "not", "never", "and", "or", "just", "already",
    "yesterday", "today", "tomorrow",
})


def normalise_verb(word: str) -> str:
    """Convert a supplied action to its past participle (VBN).

    LemmInflect can infer forms for unknown words. Preserve the input if
    it cannot produce a safe single-word result. No chore allowlist.
    """
    # Import lazily: HA invokes this parser in its executor, including
    # the first import and any lazy loading of the inflection tables.
    from lemminflect import getInflection, getLemma

    lemmas = getLemma(word, upos="VERB")
    if not lemmas:
        return word
    forms = getInflection(lemmas[0], tag="VBN")
    if forms and re.fullmatch(_ACTION, forms[0]):
        return forms[0]
    return word


def parse_chore(text: str) -> Chore:
    """Trust the supplied word positions, not a grammatical dictionary."""
    error = "Use 'shower cleaned' or 'cleaned the shower'. Nothing recorded."
    if len(text) > 300:
        raise ParseError(error)

    phrase = " ".join(text.lower().split()).removesuffix(".").rstrip()
    # Prioritise the explicit 'the' delimiter over the positional form.
    match = _VERB_FIRST.fullmatch(phrase) or _OBJECT_FIRST.fullmatch(phrase)
    if match is None:
        raise ParseError(error)

    obj, action = match["object"], match["action"]
    if _RESERVED.intersection(obj.split() + [action]):
        raise ParseError(error)

    action = normalise_verb(action)
    return Chore(
        OBJECT_ALIASES.get(obj, obj),
        VERB_ALIASES.get(action, action),
    )
