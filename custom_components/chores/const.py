"""Constants and shared setup checks for Chores NLP."""

DOMAIN = "chores"


def mqtt_configured(hass) -> bool:
    """Check for an enabled MQTT configuration entry."""
    return any(
        entry.disabled_by is None
        for entry in hass.config_entries.async_entries("mqtt")
    )
