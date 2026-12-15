"""Strict grammar for reporting exactly one completed chore."""

from dataclasses import dataclass

from .vocabulary import (
    ALLOWED_CHORES,
    OBJECT_ACTION_ALIASES,
    OBJECT_ALIASES,
    PARTICIPLES,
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


def _build_phrases() -> dict[str, Chore]:
    """Enumerate only the two permitted sentence shapes for approved pairs."""
    phrases = {}
    for noun_alias, noun in OBJECT_ALIASES.items():
        for verb_alias, verb in VERB_ALIASES.items():
            obj, action = OBJECT_ACTION_ALIASES.get((noun, verb), (noun, verb))
            if (obj, action) not in ALLOWED_CHORES:
                continue
            chore = Chore(obj, action, PARTICIPLES[action])
            for phrase in (f"{noun_alias} {verb_alias}", f"{verb_alias} the {noun_alias}"):
                if phrase in phrases and phrases[phrase] != chore:
                    raise ValueError(f"Ambiguous chore vocabulary: {phrase}")
                phrases[phrase] = chore
    return phrases


_PHRASES = _build_phrases()


def parse_chore(text: str) -> Chore:
    """Match an entire phrase, ignoring case, whitespace and one final period."""
    if len(text) > 300:
        raise ParseError("Chore not recognised. Nothing recorded.")
    phrase = " ".join(text.lower().split()).removesuffix(".").rstrip()
    try:
        return _PHRASES[phrase]
    except KeyError:
        raise ParseError(
            "Chore not recognised. Say 'shower cleaned' or 'cleaned the shower'."
        ) from None
