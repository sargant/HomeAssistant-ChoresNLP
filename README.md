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

## Phrase format and vocabulary

Exactly two positional formats are supported:

- Object followed by a single action word: `shower cleaned`.
- Action word followed by "the" and the object: `cleaned the shower`.

There is no list of approved chores, nouns or verbs. A new phrase such as `garage door hinges lubricated` immediately creates its own MQTT sensor. The action is stored exactly as spoken (normalised to lowercase); no conjugation or lemmatisation is performed. Both word orders produce the same sensor. Multi-word objects and digits in objects are supported; use ASCII letters and digits separated by spaces, with a single alphabetic action word. Case, extra whitespace and a single trailing full stop are ignored.

A small set of reserved grammar words rejects common negation, conversational prefixes, conjunctions and historical qualifiers. This is a positional parser, not a grammatical analyser: it cannot determine whether an arbitrary word really is a past participle or whether every unusual phrase describes a completed chore. The caller is responsible for dictating the specified format. For example, `shower clean` is structurally valid even though the intended action should be `cleaned`.

Synonyms are deliberately not assumed. `stairs hoovered` and `stairs vacuumed` create separate sensors until explicitly reconciled. Optional alias dictionaries in `vocabulary.py` start empty and can be populated later from actual use. Changing aliases does not automatically migrate or merge existing retained MQTT topics.

Stable canonical identifiers form MQTT topics; renaming or removing a pair does not delete old retained messages. To remove a chore, clear its retained discovery and state messages explicitly. MQTT discovery uses the default prefix in this prototype.

## Development

The parser is independent of HA. Install pytest, then run `python -m pytest -q`. CI tests parser behaviour and discovery payloads on Python 3.14; it does not yet exercise a live broker or Home Assistant runtime.
