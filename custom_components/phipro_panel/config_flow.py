"""Ein Eintrag pro Tablet. Die Kopplung wird erst nach Bestätigung aktiv."""
import secrets
import time
import voluptuous as vol
from homeassistant.config_entries import ConfigFlow
from homeassistant.helpers import selector
from . import DOMAIN, binding, digest


class PanelFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            visible = set(user_input["visible"])
            control = set(user_input.get("control", []))
            bindings = {eid: binding(self.hass, eid) for eid in visible}
            if (user_input["name"].strip() and visible and all(bindings.values())
                    and control <= visible
                    and all(e.startswith("light.") for e in control)):
                self._name = user_input["name"].strip()
                self._permissions = {"browser": user_input.get("browser", False), "visible": bindings, "control": sorted(control)}
                self._code = "pp1_" + secrets.token_urlsafe(18)
                return await self.async_step_confirm()
            errors["base"] = "invalid"
        return self.async_show_form(step_id="user", errors=errors, data_schema=vol.Schema({
            vol.Required('name'): str,
            vol.Optional('browser', default=False): bool,
            vol.Required("visible"): selector.EntitySelector(
                {"multiple": True, "domain": ["light", "sensor", "binary_sensor"]}),
            vol.Optional("control"): selector.EntitySelector({"multiple": True, "domain": "light"}),
        }))

    async def async_step_confirm(self, user_input=None):
        if user_input is None:
            return self.async_show_form(step_id="confirm", data_schema=vol.Schema({}),
                                        description_placeholders={"code": self._code})
        return self.async_create_entry(title=self._name, data={
            **self._permissions, "pair": digest(self._code), "until": time.time() + 300,
        })
