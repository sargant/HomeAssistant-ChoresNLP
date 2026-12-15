import pytest

from custom_components.chores.parser import Chore, ParseError, normalise_verb, parse_chore


@pytest.mark.parametrize(
    ("text", "noun", "verb"),
    [
        ("shower cleaned", "shower", "cleaned"),
        ("wormed the dog", "dog", "wormed"),
        ("turn the dishwasher on", "dishwasher", "turned on"),
        ("turned on the dishwasher", "dishwasher", "turned on"),
        ("turned the dishwasher off", "dishwasher", "turned off"),
        ("I took the bins out", "bins", "taken out"),
        ("I took out the bins", "bins", "taken out"),
        ("I tidied the toys", "toys", "tidied"),
        ("I cleaned the shower thoroughly", "shower", "cleaned"),
        ("I quickly cleaned the shower", "shower", "cleaned"),
        ("I wiped down the table", "table", "wiped down"),
        ("Cleaned the shower.", "shower", "cleaned"),
        ("I've just cleaned the shower", "shower", "cleaned"),
        ("I scrubbed the shower cubicle", "shower cubicle", "scrubbed"),
        ("I hoovered the stairs", "stairs", "hoovered"),
        ("I vacuumed the staircase", "staircase", "vacuumed"),
        ("I changed the bed sheets", "bed sheets", "changed"),
        ("I made the bed", "bed", "made"),
        ("I cleaned the downstairs loo", "downstairs loo", "cleaned"),
        ("I swept the kitchen floor", "kitchen floor", "swept"),
        ("I lubricated the garage door hinges", "garage door hinges", "lubricated"),
    ],
)
def test_open_vocabulary(text, noun, verb):
    actual = parse_chore(text)
    if actual != Chore(noun, verb):
        from custom_components.chores.parser import _model

        doc = _model()(text.strip().lower())
        pytest.fail(f'{actual!r} != {Chore(noun, verb)!r}; tokens: '
                    f'{[(t.text, t.pos_, t.tag_, t.dep_, t.head.text) for t in doc]}')


@pytest.mark.parametrize("text", [
    "", "shower", "cleaned",
    "cleaned the shower and the bath",
    "cleaned and disinfected the shower",
])
def test_requires_one_object_and_one_action(text):
    with pytest.raises(ParseError):
        parse_chore(text)


@pytest.mark.parametrize(("lemma", "expected"), [
    ("clean", "cleaned"), ("sweep", "swept"),
    ("make", "made"), ("take", "taken"), ("replace", "replaced"),
])
def test_past_participle(lemma, expected):
    assert normalise_verb(lemma) == expected


@pytest.mark.parametrize("text", [
    "I clean the shower", "I cleaned the shower", "I am cleaning the shower",
])
def test_verb_forms_converge(text):
    assert parse_chore(text) == Chore("shower", "cleaned")


def test_no_assumed_synonyms():
    assert parse_chore("I hoovered the stairs") != parse_chore("I vacuumed the stairs")
    assert parse_chore("I hoovered the stairs") != parse_chore("I hoovered the staircase")


def test_model_particle_limitation():
    # The pinned model tags "away" as advmod here, not prt.
    # Do not invent lexical exceptions; reconcile the resulting chore if needed.
    assert parse_chore("I put the toys away") == Chore("toys", "put")
