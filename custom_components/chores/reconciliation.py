"""Merge two existing chores, retaining only the latest completion."""

from datetime import datetime, timezone
import re

from .mqtt_payload import messages
from .parser import Chore


def chore_key(chore: Chore) -> str:
    """Use the same object/action identity as the MQTT state topic."""
    return f"{chore.object.replace(' ', '_')}/{chore.action}"


def from_key(key: str) -> Chore:
    """Accept an explicit object/action pair, without NLP or synonym lookup."""
    parts = key.strip().lower().split("/")
    if len(parts) != 2:
        raise ValueError("Use an object/action pair such as stairs/hoovered.")
    obj = " ".join(parts[0].replace("_", " ").split())
    action = parts[1].strip()
    if not re.fullmatch(r"[a-z0-9]+(?: [a-z0-9]+)*", obj) or not re.fullmatch(
        r"[a-z]+", action
    ):
        raise ValueError("Invalid chore object/action identifier.")
    return Chore(obj, action)


def resolve(chore: Chore, redirects: dict[str, str]) -> Chore:
    """Follow persisted pair-specific redirects, including successive merges."""
    key = chore_key(chore)
    seen = set()
    while key in redirects:
        if key in seen:
            raise ValueError("Chore redirect cycle.")
        seen.add(key)
        key = redirects[key]
    return from_key(key)


def latest_timestamp(*values: str) -> str:
    """Compare actual instants, not their ISO string representations."""
    timestamps = [datetime.fromisoformat(value) for value in values]
    if any(value.utcoffset() is None for value in timestamps):
        raise ValueError("Chore timestamps must include a timezone.")
    return max(timestamps).astimezone(timezone.utc).isoformat()


async def reconcile(old, new, redirects, read, publish, save, *, dry_run=False):
    """Merge existing retained timestamps and persist routing before cleanup.

    read(chore_list) returns retained timestamps indexed by chore_key.
    publish(topic, payload) attempts a retained QoS 1 publication.
    save(mapping) persists a complete copy of the redirect map.
    The caller serializes logging and merging and owns the MQTT connection.
    """
    old_key = chore_key(old)
    target = resolve(new, redirects)
    target_key = chore_key(target)
    if old_key == target_key:
        raise ValueError("Source and destination must be different chores.")

    already_redirected = old_key in redirects
    if already_redirected and resolve(old, redirects) != target:
        raise ValueError("Source already redirects elsewhere; merge its current destination instead.")

    # A retry after saving the redirect can finish interrupted cleanup:
    # the destination's retained timestamp was verified before saving.
    values = await read([target] if already_redirected else [old, target])
    timestamp = latest_timestamp(*values.values())
    if not dry_run:
        if not already_redirected:
            if latest_timestamp(values[target_key]) != timestamp:
                for topic, payload in messages(target, timestamp):
                    await publish(topic, payload)

                # HA's MQTT publish can return normally after a PUBACK
                # timeout. Verify the broker's retained value before making
                # a redirect durable or allowing the source to be deleted.
                confirmed = await read([target])
                retained = latest_timestamp(confirmed[target_key])
                if latest_timestamp(retained, timestamp) != retained:
                    raise ValueError(
                        "Destination timestamp not confirmed. Source preserved; retry the merge."
                    )
                timestamp = retained

            updated = {**redirects, old_key: target_key}
            await save(updated)
            redirects.update(updated)

        # Empty retained messages remove the old discovery and state topics.
        # Do not retain a second copy or a redirect on the broker.
        for topic, _ in messages(old, timestamp):
            await publish(topic, "")

    return {
        "success": True,
        "dry_run": dry_run,
        "old": old_key,
        "new": target_key,
        "timestamp": timestamp,
        "message": (
            f"Would merge {old.label} into {target.label}."
            if dry_run
            else f"Merged {old.label} into {target.label}."
        ),
    }
