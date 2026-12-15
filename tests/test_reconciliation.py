import asyncio

import pytest

from custom_components.chores.parser import Chore
from custom_components.chores.reconciliation import (
    chore_key,
    from_key,
    latest_timestamp,
    reconcile,
    resolve,
)

OLD = Chore("stairs", "hoovered")
NEW = Chore("stairs", "vacuumed")
OLD_KEY = chore_key(OLD)
NEW_KEY = chore_key(NEW)
EARLY = "2026-12-12T08:00:00+00:00"
LATE = "2026-12-15T08:00:00+00:00"


def test_compare_instants_not_iso_strings():
    assert latest_timestamp(
        "2026-12-15T10:00:00+03:00", LATE
    ) == LATE
    with pytest.raises(ValueError):
        latest_timestamp("2026-12-15T08:00:00")


def test_identifier_and_redirect_chain():
    assert from_key("Garage_Door_Hinges/lubricated") == Chore(
        "garage door hinges", "lubricated"
    )
    assert resolve(OLD, {OLD_KEY: NEW_KEY, NEW_KEY: "stairs/cleaned"}) == Chore(
        "stairs", "cleaned"
    )
    with pytest.raises(ValueError):
        resolve(OLD, {OLD_KEY: NEW_KEY, NEW_KEY: OLD_KEY})
    with pytest.raises(ValueError):
        from_key("stairs/#")


def exercise(old_stamp, new_stamp, *, dry_run=False, fail_at=None, redirects=None):
    redirects = {} if redirects is None else redirects
    events = []
    stamps = {OLD_KEY: old_stamp, NEW_KEY: new_stamp}

    async def read(chores):
        if fail_at == "readback" and len(chores) == 1:
            raise ValueError("Retained destination unavailable")
        result = {chore_key(c): stamps[chore_key(c)] for c in chores}
        if any(v is None for v in result.values()):
            raise ValueError("Missing retained timestamp")
        return result

    async def publish(topic, payload):
        events.append(("publish", topic, payload))
        if fail_at == "publish" and payload:
            raise OSError("publish failed")
        if fail_at == "cleanup" and not payload:
            raise OSError("cleanup failed")
        if topic == "household/chores/stairs/vacuumed" and fail_at != "silent_publish":
            stamps[NEW_KEY] = payload

    async def save(updated):
        events.append(("save", dict(updated)))
        if fail_at == "save":
            raise OSError("save failed")

    async def run():
        return await reconcile(
            OLD, NEW, redirects, read, publish, save, dry_run=dry_run
        )

    return run, redirects, events


def test_old_newer_copied_before_redirect_and_cleanup():
    run, redirects, events = exercise(LATE, EARLY)
    result = asyncio.run(run())
    assert result["timestamp"] == LATE
    assert redirects == {OLD_KEY: NEW_KEY}
    assert events[1] == ("publish", "household/chores/stairs/vacuumed", LATE)
    assert events[2] == ("save", redirects)
    assert events[3:] == [
        ("publish", "homeassistant/sensor/chore_stairs_hoovered/config", ""),
        ("publish", "household/chores/stairs/hoovered", ""),
    ]
    assert resolve(OLD, redirects) == NEW


@pytest.mark.parametrize("old_stamp", [EARLY, LATE])
def test_newer_or_equal_destination_not_overwritten(old_stamp):
    run, redirects, events = exercise(old_stamp, LATE)
    assert asyncio.run(run())["timestamp"] == LATE
    assert events[0] == ("save", {OLD_KEY: NEW_KEY})
    assert all(not event[2] for event in events[1:])


def test_dry_run_and_missing_timestamp_do_not_write():
    run, redirects, events = exercise(LATE, EARLY, dry_run=True)
    assert asyncio.run(run())["timestamp"] == LATE
    assert not redirects and not events
    run, redirects, events = exercise(LATE, None)
    with pytest.raises(ValueError):
        asyncio.run(run())
    assert not redirects and not events


@pytest.mark.parametrize("fail_at", ["publish", "save"])
def test_failure_before_redirect_never_clears_old_topics(fail_at):
    run, redirects, events = exercise(LATE, EARLY, fail_at=fail_at)
    with pytest.raises(OSError):
        asyncio.run(run())
    assert not redirects
    assert not any(e[0] == "publish" and e[2] == "" for e in events)


def test_cleanup_can_be_retried_after_redirect_is_saved():
    run, redirects, events = exercise(LATE, EARLY, fail_at="cleanup")
    with pytest.raises(OSError):
        asyncio.run(run())
    assert redirects == {OLD_KEY: NEW_KEY}
    run, redirects, events = exercise(None, LATE, redirects=redirects)
    assert asyncio.run(run())["timestamp"] == LATE
    assert events == [
        ("publish", "homeassistant/sensor/chore_stairs_hoovered/config", ""),
        ("publish", "household/chores/stairs/hoovered", ""),
    ]


def test_reverse_merge_cannot_create_cycle():
    async def unused(*args):
        pytest.fail("No reads or writes expected")

    with pytest.raises(ValueError):
        asyncio.run(reconcile(
            NEW, OLD, {OLD_KEY: NEW_KEY}, unused, unused, unused
        ))


@pytest.mark.parametrize("fail_at", ["silent_publish", "readback"])
def test_unconfirmed_destination_never_saves_redirect_or_clears_source(fail_at):
    run, redirects, events = exercise(LATE, EARLY, fail_at=fail_at)
    with pytest.raises(ValueError):
        asyncio.run(run())
    assert not redirects
    assert not any(e[0] == "save" for e in events)
    assert not any(e[0] == "publish" and e[2] == "" for e in events)


def test_phrasal_action_keys_and_redirects():
    old = Chore("dishwasher", "turned")
    new = Chore("dishwasher", "turned on")
    assert chore_key(new) == "dishwasher/turned_on"
    assert from_key("dishwasher/turned on") == new
    assert from_key(chore_key(new)) == new
    assert resolve(old, {chore_key(old): chore_key(new)}) == new
    assert resolve(new, {}) == new
