import pytest

from custom_components.chores.parser import ChoreParser, ParseError


@pytest.fixture(scope="module")
def parser():
    return ChoreParser()


@pytest.mark.parametrize(
    ("text", "noun", "verb", "participle"),
    [
        ("I just cleaned the shower", "shower", "clean", "cleaned"),
        ("I've just cleaned the shower cubicle", "shower", "clean", "cleaned"),
        ("Cleaned the shower", "shower", "clean", "cleaned"),
        ("I’ve hoovered the stairs", "stairs", "vacuum", "vacuumed"),
        ("I vacuumed the staircase.", "stairs", "vacuum", "vacuumed"),
        ("I changed the bed sheets", "bedding", "change", "changed"),
        ("I've changed the bed", "bedding", "change", "changed"),
        ("I made the bed", "bed", "make", "made"),
        ("I cleaned the downstairs loo", "downstairs toilet", "clean", "cleaned"),
        ("I descaled the kettle", "kettle", "descale", "descaled"),
        ("I swept the kitchen floor", "kitchen floor", "sweep", "swept"),
    ],
)
def test_completed_chore(parser, text, noun, verb, participle):
    chore = parser.parse(text)
    assert (chore.object, chore.action, chore.participle) == (noun, verb, participle)


@pytest.mark.parametrize(
    "text",
    [
        "", "Something", "Clean the shower", "I clean the shower",
        "I haven't cleaned the shower", "I didn't clean the shower",
        "I'll clean the shower", "I should clean the shower",
        "Did I clean the shower?", "I cleaned the shower yesterday",
        "I cleaned the shower and the stairs",
        "I cleaned the shower and vacuumed the stairs",
        "I washed the bedding", "I cleaned the car",
        "I cleaned the shower?","I cleaned the shower. I made the bed.",
        "I didn't just clean the shower", "I might have cleaned the shower",
    ],
)
def test_unsupported_input(parser, text):
    with pytest.raises(ParseError):
        parser.parse(text)
