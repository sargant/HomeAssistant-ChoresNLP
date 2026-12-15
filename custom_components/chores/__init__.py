"""Local natural language chore logging."""

from __future__ import annotations

import asyncio
import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.config_entries import ConfigEntry

from .const import DOMAIN, mqtt_configured
_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Register actions for the single, empty configuration entry."""
    import voluptuous as vol
    from homeassistant.components import mqtt
    from homeassistant.core import ServiceCall, SupportsResponse, callback
    from homeassistant.exceptions import (
        ConfigEntryNotReady, HomeAssistantError, ServiceValidationError,
    )
    from homeassistant.helpers import config_validation as cv
    from homeassistant.helpers.storage import Store
    from homeassistant.util import dt as dt_util

    from .deletion import delete
    from .mqtt_payload import messages
    from .parser import ParseError, parse_chore
    from .reconciliation import chore_key, from_key, reconcile, resolve

    if not mqtt_configured(hass):
        raise ConfigEntryNotReady("Set up and enable Home Assistant's MQTT integration.")
    if not await mqtt.async_wait_for_mqtt_client(hass):
        raise ConfigEntryNotReady("Waiting for Home Assistant's MQTT client.")

    store = Store(hass, 1, "chores.redirects")
    redirects = (await store.async_load() or {}).get("redirects", {})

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
                    parse_chore, call.data["text"]
                )
                chore = resolve(chore, redirects)
            except (ParseError, ValueError) as err:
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

    async def publish_retained(topic: str, payload: str) -> None:
        await mqtt.async_publish(hass, topic, payload, qos=1, retain=True)

    async def read_retained(chores) -> dict[str, str]:
        # Wait for every requested retained timestamp, not an arbitrary
        # snapshot window. Missing or unavailable data aborts the merge.
        topics = {
            messages(chore, "")[1][0]: chore_key(chore)
            for chore in chores
        }
        values = {}
        complete = asyncio.Event()

        @callback
        def received(message):
            if message.retain and message.topic in topics and message.payload:
                values[topics[message.topic]] = message.payload
                if len(values) == len(topics):
                    complete.set()

        unsubscribe = await mqtt.async_subscribe(
            hass, "household/chores/+/+", received, qos=1
        )
        try:
            await asyncio.wait_for(complete.wait(), timeout=10)
        except TimeoutError as err:
            raise ValueError(
                "Could not read both retained timestamps. Nothing merged."
            ) from err
        finally:
            unsubscribe()
        return values

    async def save_redirects(updated):
        await store.async_save({"redirects": updated})

    async def reconcile_chore(call: ServiceCall) -> dict:
        async with lock:
            if not mqtt.is_connected(hass):
                return failure(call, "MQTT is unavailable. Nothing merged.")
            try:
                return await reconcile(
                    from_key(call.data["old"]),
                    from_key(call.data["new"]),
                    redirects,
                    read_retained,
                    publish_retained,
                    save_redirects,
                    dry_run=call.data["dry_run"],
                )
            except ValueError as err:
                return failure(call, str(err))
            except (HomeAssistantError, OSError, TimeoutError):
                _LOGGER.exception("Chore reconciliation interrupted")
                return failure(call, "Merge interrupted. Retry the same action to finish.")

    async def delete_chore(call: ServiceCall) -> dict:
        async with lock:
            if not mqtt.is_connected(hass):
                return failure(call, "MQTT is unavailable. Nothing deleted.")
            try:
                return await delete(
                    from_key(call.data["chore"]),
                    redirects,
                    publish_retained,
                    save_redirects,
                )
            except ValueError as err:
                return failure(call, str(err))
            except (HomeAssistantError, OSError, TimeoutError):
                _LOGGER.exception("Chore deletion interrupted")
                return failure(call, "Deletion interrupted. Retry the same action to finish.")

    hass.services.async_register(
        DOMAIN,
        "delete",
        delete_chore,
        schema=vol.Schema({vol.Required("chore"): cv.string}),
        supports_response=SupportsResponse.OPTIONAL,
    )

    hass.services.async_register(
        DOMAIN,
        "reconcile",
        reconcile_chore,
        schema=vol.Schema({
            vol.Required("old"): cv.string,
            vol.Required("new"): cv.string,
            vol.Optional("dry_run", default=False): cv.boolean,
        }),
        supports_response=SupportsResponse.OPTIONAL,
    )

    hass.services.async_register(
        DOMAIN,
        "log",
        log_chore,
        schema=vol.Schema({vol.Required("text"): cv.string}),
        supports_response=SupportsResponse.OPTIONAL,
    )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Remove our actions when the integration is unloaded.

    Retained chore data and redirects are preserved across reloads.
    """
    hass.services.async_remove(DOMAIN, "log")
    hass.services.async_remove(DOMAIN, "reconcile")
    hass.services.async_remove(DOMAIN, "delete")
    return True
