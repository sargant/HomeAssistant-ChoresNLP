import json

from custom_components.chores.mqtt_payload import messages
from custom_components.chores.parser import Chore


def test_discovery_and_timestamp():
    chore = Chore("downstairs toilet", "clean", "cleaned")
    timestamp = "2026-12-15T18:00:00+00:00"
    discovery, state = messages(chore, timestamp)
    assert discovery[0] == "homeassistant/sensor/chore_downstairs_toilet_clean/config"
    config = json.loads(discovery[1])
    assert config["device_class"] == "timestamp"
    assert config["device"]["identifiers"] == ["household_chores"]
    assert config["name"] == "Downstairs toilet last cleaned"
    assert config["unique_id"] == "chore_downstairs_toilet_clean"
    assert state == ("household/chores/downstairs_toilet/clean", timestamp)
    assert config["state_topic"] == state[0]
