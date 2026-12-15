from types import SimpleNamespace

from custom_components.chores.const import mqtt_configured


def test_mqtt_must_have_an_enabled_config_entry():
    def hass_with(*entries):
        def async_entries(domain):
            assert domain == "mqtt"
            return entries

        return SimpleNamespace(
            config_entries=SimpleNamespace(async_entries=async_entries)
        )

    assert not mqtt_configured(hass_with())
    assert not mqtt_configured(hass_with(SimpleNamespace(disabled_by="user")))
    assert mqtt_configured(hass_with(SimpleNamespace(disabled_by=None)))
