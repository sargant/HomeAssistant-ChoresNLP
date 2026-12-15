# Home Assistant Chores NLP

A small, local Home Assistant custom integration for recording completed household chores from short, structured phrases. No NLP model, LLM, extra runtime Python dependencies, separate database, or MQTT client.

## Install

Prototype targeting HA Core 2026.3+ (Python 3.14). Copy `custom_components/chores` into `/config/custom_components/`, or add this repository as an Integration custom repository in HACS once a release is available. Ensure MQTT is configured, discovery is enabled with the default `homeassistant` prefix, and the broker has persistent retained messages.

Add to `configuration.yaml`:

```yaml
chores:
```

Restart Home Assistant. The parser uses only the Python standard library; no model or additional packages are installed. End-to-end HAOS installation remains unverified.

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
  "action": "vacuum",
  "timestamp": "2026-12-15T18:00:00+00:00",
  "message": "Stairs last vacuumed. Recorded."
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

## Vocabulary

Edit `vocabulary.py` to reconcile synonyms and approve chore combinations. New sensors appear on first successful use of an approved pair, not when the pair is added to the vocabulary. This is intentional: unknown objects or verbs are rejected rather than creating near-duplicate sensors. The initial vocabulary is only a seed for real household utterances.

Exactly two sentence shapes are supported:

- Object followed by completed verb: `shower cleaned`.
- Completed verb followed by "the" and object: `cleaned the shower`.

Capitalisation, whitespace and a single trailing full stop are ignored. Multi-word objects and explicitly listed aliases work in both shapes (e.g. `bed sheets changed` and `hoovered the stairs`). Full sentences such as "I've just cleaned the shower", negation, questions, requests, multiple chores and historical dates are rejected. Matching covers the entire phrase, not a substring. Canonical action IDs and their display participles are curated explicitly, including irregular forms such as "swept" and "made".

Stable canonical identifiers form MQTT topics; renaming or removing a pair does not delete old retained messages. To remove a chore, clear its retained discovery and state messages explicitly. MQTT discovery uses the default prefix in this prototype.

## Development

The parser is independent of HA. Install pytest, then run `python -m pytest -q`. CI tests parser behaviour and discovery payloads on Python 3.14; it does not yet exercise a live broker or Home Assistant runtime.
