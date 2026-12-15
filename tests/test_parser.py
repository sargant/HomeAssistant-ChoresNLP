import pytest

from custom_components.chores.parser import ParseError, parse_chore
from custom_components.chores.vocabulary import ALLOWED_CHORES, PARTICIPLES


@pytest.mark.parametrize(
    ("text", "noun", "verb", "participle"),
    [
        ("shower cleaned", "shower", "clean", "cleaned"),
        ("Cleaned the shower.", "shower", "clean", "cleaned"),
        ("  SHOWER   CLEANED  ", "shower", "clean", "cleaned"),
        ("scrubbed the shower cubicle", "shower", "clean", "cleaned"),
        ("stairs hoovered", "stairs", "vacuum", "vacuumed"),
        ("vacuumed the staircase", "stairs", "vacuum", "vacuumed"),
        ("bed sheets changed", "bedding", "change", "changed"),
        ("changed the bed", "bedding", "change", "changed"),
        ("bed made", "bed", "make", "made"),
        ("cleaned the downstairs loo", "downstairs toilet", "clean", "cleaned"),
        ("kettle descaled", "kettle", "descale", "descaled"),
        ("swept the kitchen floor", "kitchen floor", "sweep", "swept"),
    ],
)
def test_completed_chore(text, noun, verb, participle):
    chore = parse_chore(text)
    assert (chore.object, chore.action, chore.participle) == (noun, verb, participle)


@pytest.mark.parametrize(("noun", "verb"), sorted(ALLOWED_CHORES))
def test_both_canonical_forms(noun, verb):
    participle = PARTICIPLES[verb]
    assert parse_chore(f"{noun} {participle}") == parse_chore(
        f"{participle} the {noun}"
    )


@pytest.mark.parametrize(
    "text",
    [
        "", "Something", "Clean the shower", "I clean the shower",
        "I just cleaned the shower", "I've cleaned the shower",
        "I haven't cleaned the shower", "I didn't clean the shower",
        "I'll clean the shower", "I should clean the shower",
        "shower not cleaned", "shower cleaned yesterday",
        "cleaned the shower and the stairs",
        "cleaned the shower and vacuumed the stairs",
        "washed the bedding", "cleaned the car", "cleaned the shower?",
        "cleaned shower", "the shower cleaned", "shower clean",
        "shower cleaned..", "shower cleaned. bed made.",
        "cleaned the shower " + "x" * 300,
    ],
)
def test_unsupported_input(text):
    with pytest.raises(ParseError):
        parse_chore(text)
