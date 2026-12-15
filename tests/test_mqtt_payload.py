import json

from custom_components.chores.mqtt_payload import messages
from custom_components.chores.parser import Chore


def test_discovery_and_timestamp():
    chore = Chore("downstairs toilet", "cleaned")
    timestamp = "2026-12-15T18:00:00+00:00"
    discovery, state = messages(chore, timestamp)
    assert discovery[0] == "homeassistant/sensor/chore_downstairs_toilet_cleaned/config"
    config = json.loads(discovery[1])
    assert config["device_class"] == "timestamp"
    assert config["device"]["identifiers"] == ["household_chores"]
    assert config["name"] == "Downstairs toilet last cleaned"
    assert config["unique_id"] == "chore_downstairs_toilet_cleaned"
    assert state == ("household/chores/downstairs_toilet/cleaned", timestamp)
    assert config["state_topic"] == state[0]

def test_new_chore_discovery_is_stable_across_phrase_order():
    from custom_components.chores.parser import parse_chore

    timestamp = "2026-12-15T18:00:00+00:00"
    first = messages(parse_chore("I lubricated the garage hinges"), timestamp)
    second = messages(parse_chore("lubricated the garage hinges"), timestamp)
    assert first == second
    assert first[1][0] == "household/chores/garage_hinges/lubricated"

def test_verb_forms_share_mqtt_identity():
    from custom_components.chores.parser import parse_chore

    timestamp = "2026-12-15T18:00:00+00:00"
    assert messages(parse_chore("I am cleaning the shower"), timestamp) == messages(
        parse_chore("cleaned the shower"), timestamp
    )
