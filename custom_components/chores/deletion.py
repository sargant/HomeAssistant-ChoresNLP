"""Remove an unwanted chore and its reconciliation aliases."""

from .mqtt_payload import chore_key, messages
from .reconciliation import from_key, resolve


async def delete(chore, redirects, publish, save):
    """Clear retained topics and forget aliases to the exact destination.

    The caller owns the MQTT connection and serializes all chore actions.
    Do not follow a supplied alias: deleting a different sensor would be
    surprising. Keep redirects until all cleanup publishes have returned so
    that a retry can still find every alias after an interruption.
    """
    key = chore_key(chore)
    if key in redirects:
        target = chore_key(resolve(chore, redirects))
        raise ValueError(f"Chore redirects to {target}. Specify that identifier to delete it.")

    aliases = [
        source for source in redirects
        if chore_key(resolve(from_key(source), redirects)) == key
    ]

    # An interrupted reconciliation may have left an old retained topic.
    # Clearing alias topics is harmless even if they no longer exist.
    for item in [chore, *(from_key(source) for source in aliases)]:
        for topic, _ in messages(item, ""):
            await publish(topic, "")

    if aliases:
        updated = {source: target for source, target in redirects.items()
                   if source not in aliases}
        await save(updated)
        redirects.clear()
        redirects.update(updated)

    return {
        "success": True,
        "chore": key,
        "message": f"{chore.label}. Deleted.",
    }
