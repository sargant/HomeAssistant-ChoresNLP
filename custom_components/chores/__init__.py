"""Local natural language chore logging."""

from __future__ import annotations

import asyncio
import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.typing import ConfigType

DOMAIN = "chores"
_LOGGER = logging.getLogger(__name__)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Load the parser off the event loop and register the action."""
    import voluptuous as vol
    from homeassistant.components import mqtt
    from homeassistant.core import ServiceCall, SupportsResponse
    from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
    from homeassistant.helpers import config_validation as cv
    from homeassistant.util import dt as dt_util

    from .mqtt_payload import messages
    from .parser import ChoreParser, ParseError

    try:
        parser = await hass.async_add_executor_job(ChoreParser)
    except Exception:
        _LOGGER.exception("Unable to load the local chore language model")
        return False

    # Serialize parsing and publication so concurrent reports cannot overwrite
    # newer timestamps with older ones.
    lock = asyncio.Lock()

    def failure(call: ServiceCall, message: str) -> dict:
        if not call.return_response:
            raise ServiceValidationError(message)
        return {"success": False, "message": message}

    async def log_chore(call: ServiceCall) -> dict:
        async with lock:
            try:
                chore = await hass.async_add_executor_job(
                    parser.parse, call.data["text"]
                )
            except ParseError as err:
                return failure(call, str(err))

            if not mqtt.is_connected(hass):
                return failure(call, "MQTT is unavailable. Chore not recorded.")

            timestamp = dt_util.utcnow().isoformat()
            try:
                for topic, payload in messages(chore, timestamp):
                    await mqtt.async_publish(hass, topic, payload, qos=1, retain=True)
            except (HomeAssistantError, TimeoutError):
                _LOGGER.exception("Could not publish chore to MQTT")
                return failure(call, "Could not confirm chore was recorded.")

            return {
                "success": True,
                "object": chore.object,
                "action": chore.action,
                "timestamp": timestamp,
                "message": f"{chore.label}. Recorded.",
            }

    hass.services.async_register(
        DOMAIN,
        "log",
        log_chore,
        schema=vol.Schema({vol.Required("text"): cv.string}),
        supports_response=SupportsResponse.OPTIONAL,
    )
    return True
