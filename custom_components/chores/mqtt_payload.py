"""Build stable retained MQTT discovery and state messages."""

import json

from .parser import Chore


def chore_key(chore: Chore) -> str:
    """Stable object/action identity with one MQTT level per component."""
    return f"{chore.object.replace(' ', '_')}/{chore.action.replace(' ', '_')}"


def messages(chore: Chore, timestamp: str) -> list[tuple[str, str]]:
    """Return discovery first, then the UTC timestamp state."""
    object_id, action_id = chore_key(chore).split("/")
    # Keep existing single-word IDs unchanged. Separate multi-word actions
    # unambiguously from compound objects in the discovery identity.
    separator = "__" if "_" in action_id else "_"
    unique_id = f"chore_{object_id}{separator}{action_id}"
    state_topic = f"household/chores/{chore_key(chore)}"
    discovery = {
        "name": chore.label,
        "unique_id": unique_id,
        "default_entity_id": f"sensor.chore_{object_id}_{action_id}",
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
