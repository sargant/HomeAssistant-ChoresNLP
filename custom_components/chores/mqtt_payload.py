"""Build stable retained MQTT discovery and state messages."""

import json

from .parser import Chore


def messages(chore: Chore, timestamp: str) -> list[tuple[str, str]]:
    """Return discovery first, then the UTC timestamp state."""
    object_id = chore.object.replace(" ", "_")
    unique_id = f"chore_{object_id}_{chore.action}"
    state_topic = f"household/chores/{object_id}/{chore.action}"
    discovery = {
        "name": chore.label,
        "unique_id": unique_id,
        "default_entity_id": f"sensor.{unique_id}",
        "state_topic": state_topic,
        "device_class": "timestamp",
        "qos": 1,
        "device": {
            "identifiers": ["household_chores"],
            "name": "Household Chores",
        },
    }
    return [
        (f"homeassistant/sensor/{unique_id}/config", json.dumps(discovery)),
        (state_topic, timestamp),
    ]
