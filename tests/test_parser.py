import pytest

from custom_components.chores import vocabulary
from custom_components.chores.parser import Chore, ParseError, normalise_verb, parse_chore


@pytest.mark.parametrize(
    ("text", "noun", "verb"),
    [
        ("shower cleaned", "shower", "cleaned"),
        ("Cleaned the shower.", "shower", "cleaned"),
        ("  SHOWER   CLEANED  ", "shower", "cleaned"),
        ("scrubbed the shower cubicle", "shower cubicle", "scrubbed"),
        ("stairs hoovered", "stairs", "hoovered"),
        ("vacuumed the staircase", "staircase", "vacuumed"),
        ("bed sheets changed", "bed sheets", "changed"),
        ("changed the bed", "bed", "changed"),
        ("bed made", "bed", "made"),
        ("cleaned the downstairs loo", "downstairs loo", "cleaned"),
        ("kettle descaled", "kettle", "descaled"),
        ("swept the kitchen floor", "kitchen floor", "swept"),
        ("lubricated the garage door hinges", "garage door hinges", "lubricated"),
        ("bedroom 2 painted", "bedroom 2", "painted"),
        ("polished the brass door handle", "brass door handle", "polished"),
    ],
)
def test_open_vocabulary(text, noun, verb):
    assert parse_chore(text) == Chore(noun, verb)


@pytest.mark.parametrize(
    ("noun", "verb"),
    [("shower", "cleaned"), ("garage door hinges", "lubricated"),
     ("bedroom 2", "painted"), ("kitchen floor", "swept")],
)
def test_both_forms_are_identical(noun, verb):
    assert parse_chore(f"{noun} {verb}") == parse_chore(f"{verb} the {noun}")


def test_no_assumed_synonyms():
    assert parse_chore("stairs hoovered") != parse_chore("stairs vacuumed")
    assert parse_chore("stairs hoovered") != parse_chore("staircase hoovered")


def test_optional_future_aliases(monkeypatch):
    monkeypatch.setitem(vocabulary.OBJECT_ALIASES, "staircase", "stairs")
    monkeypatch.setitem(vocabulary.VERB_ALIASES, "hoovered", "vacuumed")
    assert parse_chore("hoovered the staircase") == Chore("stairs", "vacuumed")
    assert parse_chore("staircase hoovering") == Chore("stairs", "vacuumed")


@pytest.mark.parametrize(
    "text",
    [
        "", "Something", "I clean the shower",
        "I just cleaned the shower", "I've cleaned the shower",
        "I haven't cleaned the shower", "I didn't clean the shower",
        "I'll clean the shower", "I should clean the shower",
        "shower not cleaned", "shower cleaned yesterday",
        "cleaned the shower and the stairs",
        "cleaned the shower and vacuumed the stairs",
        "cleaned the shower?", "the shower cleaned",
        "shower cleaned..", "shower cleaned. bed made.",
        "shower/door cleaned", "shower+ cleaned", "shower# cleaned",
        "shower_door cleaned", "shower - cleaned", "shower 123",
        "cleaned the shower " + "x" * 300,
    ],
)
def test_unsupported_input(text):
    with pytest.raises(ParseError):
        parse_chore(text)


@pytest.mark.parametrize(
    ("noun", "forms", "expected"),
    [
        ("shower", ["clean", "cleans", "cleaning", "cleaned"], "cleaned"),
        ("kitchen floor", ["sweep", "sweeping", "swept"], "swept"),
        ("bed", ["make", "making", "made"], "made"),
        ("filter", ["replace", "replacing", "replaced"], "replaced"),
        ("bins out", ["take", "taking", "took", "taken"], "taken"),
    ],
)
def test_verb_forms_converge(noun, forms, expected):
    for form in forms:
        assert parse_chore(f"{noun} {form}") == Chore(noun, expected)
        assert parse_chore(f"{form} the {noun}") == Chore(noun, expected)


def test_unknown_word_is_not_rejected():
    # OOV inflection is heuristic, so don't require a specific invented form.
    assert parse_chore("widget frobnicated").object == "widget"
    assert parse_chore("widget frobnicated").action.isalpha()


def test_fallback_when_inflection_unavailable(monkeypatch):
    import lemminflect

    monkeypatch.setattr(lemminflect, "getLemma", lambda *a, **kw: ())
    assert normalise_verb("frobnicated") == "frobnicated"
    monkeypatch.setattr(lemminflect, "getLemma", lambda *a, **kw: ("frobnicate",))
    monkeypatch.setattr(lemminflect, "getInflection", lambda *a, **kw: ())
    assert normalise_verb("frobnicated") == "frobnicated"
