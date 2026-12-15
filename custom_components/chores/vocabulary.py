"""Optional semantic aliases, populated only from real household usage.

Both keys and values use the normalised spoken form. Verb aliases map
completed forms to completed forms. Changing an existing canonical identifier
does not migrate its old retained MQTT messages.
"""

OBJECT_ALIASES: dict[str, str] = {}
VERB_ALIASES: dict[str, str] = {}
