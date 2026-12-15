# Home Assistant Chores NLP

A small, local Home Assistant custom integration for recording completed household chores from natural language. spaCy extracts one object and one action; LemmInflect handles verb morphology locally. No LLM, separate database, or MQTT client.

## Install

Prototype targeting HA Core 2026.3+ (Python 3.14). Copy `custom_components/chores` into `/config/custom_components/`, or add this repository as an Integration custom repository in Home Assistant Marketplace once a release is available. Ensure MQTT is configured, discovery is enabled with the default `homeassistant` prefix, and the broker has persistent retained messages.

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

The parser accepts text when spaCy identifies exactly one lexical verb and one noun phrase headed by a noun or proper noun. Pronouns and auxiliary verbs do not count. Articles are removed, compound objects are retained, and the verb lemma is converted to its past participle using LemmInflect.

Examples include "cleaned the shower", "shower cleaned", "I've just hoovered the stairs", and "I swept the kitchen floor". There is no predefined vocabulary or required word order. NLP tagging is probabilistic, particularly for short fragments; the tests exercise the expected forms against the actual model.

The shortcut is a trusted report of a completed chore. The parser does not attempt to police intent, negation, dates or tense; every accepted utterance records the current time. Object and action strings must be suitable for MQTT and entity identifiers.

Synonyms are deliberately not assumed. `stairs hoovered` and `stairs vacuumed` create separate sensors until explicitly reconciled. Optional alias dictionaries in `vocabulary.py` (applied after inflection for verbs) start empty and can be populated later from actual use. Changing the global code aliases does not automatically migrate existing retained MQTT topics. Use the reconciliation action to merge existing pairs.

## Reconcile duplicate chores

To merge two already-recorded chores, use their explicit object/action identifiers:

```yaml
action: chores.reconcile
data:
  old: stairs/hoovered
  new: stairs/vacuumed
  dry_run: true
```

Omit `dry_run` or set it to false to apply. Spaces or underscores in the object portion are accepted. Both retained timestamps must be readable on the first merge; otherwise it aborts without changing either chore. The later instant wins, even across timezone offsets. An already-newer or equal destination is left unchanged.

The integration then persists a pair-specific redirect in Home Assistant's local storage (`.storage/chores.redirects`) and clears the old retained discovery and state messages. Only the surviving timestamp remains in MQTT. Subsequent reports through `chores.log` resolve to the destination before publishing, including after restart and across successive merges. This does not globally equate verbs or nouns, or forward direct external MQTT publications. No manual edit or restart is needed to reconcile a pair.

A dry run does not publish or save anything. If interrupted after the redirect is saved, retry the same action to finish cleanup. Both logging and reconciliation share a lock; the integration assumes it owns the chore topics and no other clients write them concurrently. A first-time merge does not create a missing destination. Existing HA recorder history, entity IDs and automation references are not migrated.

MQTT discovery uses the default prefix in this prototype.

## Development

The parser is independent of HA. Install the manifest requirements and pytest, then run `python -m pytest -q`. CI tests parser behaviour, reconciliation and discovery payloads on Python 3.14; it does not yet exercise a live broker or Home Assistant runtime.
