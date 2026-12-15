import asyncio

import pytest

from custom_components.chores.deletion import delete
from custom_components.chores.reconciliation import from_key, resolve


def exercise(key, redirects, *, fail_at=None):
    events = []

    async def publish(topic, payload):
        events.append(("publish", topic, payload))
        if fail_at == "publish":
            raise OSError("publish failed")

    async def save(updated):
        events.append(("save", dict(updated)))
        if fail_at == "save":
            raise OSError("save failed")

    async def run():
        return await delete(from_key(key), redirects, publish, save)

    return run, events


def test_delete_exact_chore_is_idempotent():
    redirects = {}
    run, events = exercise("hyperspace/entered", redirects)
    for _ in range(2):
        assert asyncio.run(run()) == {
            "success": True,
            "chore": "hyperspace/entered",
            "message": "Hyperspace last entered. Deleted.",
        }
    assert events == [
        ("publish", "homeassistant/sensor/chore_hyperspace_entered/config", ""),
        ("publish", "household/chores/hyperspace/entered", ""),
    ] * 2


def test_delete_multiword_chore_and_transitive_aliases_only():
    redirects = {
        "dishwasher/turned": "dishwasher/started",
        "dishwasher/started": "dishwasher/turned_on",
        "stairs/hoovered": "stairs/vacuumed",
    }
    run, events = exercise("dishwasher/turned on", redirects)
    assert asyncio.run(run())["chore"] == "dishwasher/turned_on"
    assert events == [
        ("publish", "homeassistant/sensor/chore_dishwasher__turned_on/config", ""),
        ("publish", "household/chores/dishwasher/turned_on", ""),
        ("publish", "homeassistant/sensor/chore_dishwasher_turned/config", ""),
        ("publish", "household/chores/dishwasher/turned", ""),
        ("publish", "homeassistant/sensor/chore_dishwasher_started/config", ""),
        ("publish", "household/chores/dishwasher/started", ""),
        ("save", {"stairs/hoovered": "stairs/vacuumed"}),
    ]
    assert redirects == {"stairs/hoovered": "stairs/vacuumed"}
    assert resolve(from_key("dishwasher/turned"), redirects) == from_key("dishwasher/turned")


def test_alias_cannot_delete_its_destination():
    redirects = {"stairs/hoovered": "stairs/vacuumed"}
    run, events = exercise("stairs/hoovered", redirects)
    with pytest.raises(ValueError, match="stairs/vacuumed"):
        asyncio.run(run())
    assert not events
    assert redirects == {"stairs/hoovered": "stairs/vacuumed"}


@pytest.mark.parametrize("fail_at", ["publish", "save"])
def test_interrupted_deletion_can_be_retried(fail_at):
    redirects = {"stairs/hoovered": "stairs/vacuumed"}
    run, events = exercise("stairs/vacuumed", redirects, fail_at=fail_at)
    with pytest.raises(OSError):
        asyncio.run(run())
    assert redirects == {"stairs/hoovered": "stairs/vacuumed"}
    run, events = exercise("stairs/vacuumed", redirects)
    assert asyncio.run(run())["success"]
    assert not redirects
    assert events[-1] == ("save", {})


def test_invalid_identifier_never_publishes():
    run, events = exercise("stairs/#", {})
    with pytest.raises(ValueError):
        asyncio.run(run())
    assert not events
