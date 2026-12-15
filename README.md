# Home Assistant Chores NLP

A small, local Home Assistant custom integration for recording completed household chores from natural language. spaCy extracts one object and one action; LemmInflect handles verb morphology locally. No LLM, separate database, or separate MQTT client.

**Requires Home Assistant's MQTT integration.** Chores NLP uses MQTT discovery to dynamically create and remove timestamp entities under a Household Chores device. Retained MQTT messages persist the last completion of each chore, so no tasks or sensors need to be configured in advance.

<!-- ha-marketplace:exclude-start -->
[![Open in Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=sargant&repository=HomeAssistant-ChoresNLP&category=integration)
<!-- ha-marketplace:exclude-end -->

## Install

Prototype targeting HA Core 2026.3+ (Python 3.14). Ensure MQTT is configured, discovery is enabled with the default `homeassistant` prefix, and the broker has persistent retained messages.

<!-- ha-marketplace:exclude-start -->
### Install from Marketplace

On Home Assistant 2026.11 or newer, use the button above to open this repository in your Marketplace. If prompted, add it as a custom repository (Integration). Once a release is available, install it from the repository page. Alternatively, open **Settings → Marketplace → Add from link** and enter `https://github.com/sargant/HomeAssistant-ChoresNLP`.

On earlier supported versions with HACS installed, [open the repository in HACS](https://my.home-assistant.io/redirect/hacs_repository/?owner=sargant&repository=HomeAssistant-ChoresNLP&category=integration).

For manual installation, copy `custom_components/chores` into `/config/custom_components/`.
<!-- ha-marketplace:exclude-end -->

### Set up Chores NLP

After installing the files and restarting Home Assistant, go to **Settings → Devices & services → Add integration → Chores NLP**. If MQTT is already configured and enabled, setup completes immediately without a form. Otherwise setup aborts with instructions to configure MQTT first. Chores NLP uses the existing MQTT connection, regardless of where the broker runs. No YAML, broker credentials, or other configuration is required.

Only one Chores NLP entry is supported. Reloading or removing the entry unregisters its actions but preserves retained MQTT chore data and stored redirects. If MQTT is temporarily unavailable at startup, Home Assistant retries setup.

HA installs spaCy, the small English model and LemmInflect from the manifest. The model is loaded once, lazily, in HA's executor. Parsing also runs off HA's event loop. End-to-end HAOS installation and dependency compatibility remain unverified.

## Test

In Developer Tools → Actions:

```yaml
action: chores.log
data:
  text: "hoovered the stairs"
```

Expected response:

```json
{
  "success": true,
  "object": "stairs",
  "action": "hoovered",
  "timestamp": "2026-12-15T18:00:00+00:00",
  "message": "Stairs last hoovered. Recorded."
}
```

The action publishes retained QoS 1 discovery and state messages using HA's MQTT connection. The first successful use creates a timestamp sensor under **Household Chores**. Subsequent uses update the same sensor. The broker retains the most recent timestamp, not a separate event history. Discovery is asynchronous; success confirms publication, not that the sensor has already appeared.

## Apple Shortcuts

Use Ask for Input or Dictate Text, create a dictionary with key `text`, and pass it to the HA Companion app's Perform action with action `chores.log`. The action supports optional response data. For an existing `script.log_chore` wrapper, replace the sequence with:

```yaml
sequence:
  - action: chores.log
    data:
      text: "{{ text }}"
    response_variable: result
  - stop: Chore logging complete
    response_variable: result
```

The wrapper must retain its existing text field. A caller that requests response data receives a success flag and message; invalid input without response data raises an action validation error.

## Language extraction and vocabulary

The parser accepts text when spaCy identifies exactly one lexical verb and one noun phrase headed by a noun or proper noun. Pronouns and auxiliary verbs do not count. Articles are removed, compound objects are retained, and the verb lemma is converted to its past participle using LemmInflect. Verb particles identified by spaCy (`prt`) are retained, so `turned on the dishwasher` and `turned the dishwasher on` both produce **Dishwasher last turned on**, while `turned off the dishwasher` is a separate chore.

Examples include "cleaned the shower", "shower cleaned", "I've just hoovered the stairs", and "I swept the kitchen floor". There is no predefined vocabulary or required word order. NLP tagging is probabilistic, particularly for short fragments; the tests exercise the expected forms against the actual model. A particle tagged as an ordinary adverb may be omitted (for example, `I put the toys away` may become `toys/put`). Prefer a simple verb such as `tidied the toys`, and merge duplicate chores if needed. There is no hardcoded particle vocabulary.

The shortcut is a trusted report of a completed chore. The parser does not attempt to police intent, negation, dates or tense; every accepted utterance records the current time. Object and action strings must be suitable for MQTT and entity identifiers.

Synonyms are deliberately not assumed. `stairs hoovered` and `stairs vacuumed` create separate sensors until explicitly merged. Use the merge action to merge existing pairs and persist their redirects at runtime. There are no hardcoded synonym maps.

## Merge duplicate chores

The action was previously named `chores.reconcile`. Update any existing scripts or automations to use `chores.merge`; stored redirects and sensor identities are unchanged.

To merge two already-recorded chores, use their explicit object/action identifiers:

```yaml
action: chores.merge
data:
  old: stairs/hoovered
  new: stairs/vacuumed
  dry_run: true
```

Omit `dry_run` or set it to false to apply. Spaces or underscores in either the object or action portion are accepted (for example, `dishwasher/turned_on`). Existing truncated actions can be merged explicitly after both chores have been recorded. Both retained timestamps must be readable on the first merge; otherwise it aborts without changing either chore. The later instant wins, even across timezone offsets. An already-newer or equal destination is left unchanged.

The integration then persists a pair-specific redirect in Home Assistant's local storage (`.storage/chores.redirects`) and clears the old retained discovery and state messages. Only the surviving timestamp remains in MQTT. Subsequent reports through `chores.log` resolve to the destination before publishing, including after restart and across successive merges. This does not globally equate verbs or nouns, or forward direct external MQTT publications. No manual edit or restart is needed to merge a pair.

A dry run does not publish or save anything. If interrupted after the redirect is saved, retry the same action to finish cleanup. Logging, merging and deletion share a lock; the integration assumes it owns the chore topics and no other clients write them concurrently. A first-time merge does not create a missing destination. Existing HA recorder history, entity IDs and automation references are not migrated.

## Delete a chore

To remove a mistaken or unwanted chore entirely, use its exact object/action identifier:

```yaml
action: chores.delete
data:
  chore: hyperspace/entered
```

The action clears its retained MQTT discovery and timestamp messages, using the same cleanup mechanism as merging. It also clears any old topics for aliases that resolve to the deleted chore and removes those redirects from storage. Unrelated chores and redirects are untouched. An alias is not a valid deletion target: use the surviving chore's identifier explicitly to avoid accidentally deleting a different sensor.

Deleting a missing chore is harmless. If an operation is interrupted, retry the same action. Deletion does not blacklist a phrase: reporting the chore again creates a new timestamp sensor. It does not purge HA recorder history or modify automation references. MQTT discovery removal is asynchronous and successful publication is not independent confirmation that the broker has cleared the retained values.

MQTT discovery uses the default prefix in this prototype.

## Development

The parser is independent of HA. Install the manifest requirements and pytest, then run `python -m pytest -q`. CI tests parser behaviour, merging, deletion and discovery payloads on Python 3.14; it does not yet exercise a live broker or Home Assistant runtime.
