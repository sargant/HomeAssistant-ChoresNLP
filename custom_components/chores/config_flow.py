"""Zero-configuration setup using Home Assistant's MQTT integration."""

from homeassistant import config_entries
from homeassistant.config_entries import ConfigFlowResult

from .const import DOMAIN, mqtt_configured


class ChoresConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Create a single config entry without collecting any settings."""

    VERSION = 1

    async def async_step_user(self, user_input=None) -> ConfigFlowResult:
        """Reuse the existing MQTT configuration or explain what's missing."""
        if self._async_current_entries():
            return self.async_abort(reason="already_configured")
        if not mqtt_configured(self.hass):
            return self.async_abort(reason="mqtt_not_configured")
        return self.async_create_entry(title="Chores NLP", data={})
