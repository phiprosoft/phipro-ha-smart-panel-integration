"""Ein Eintrag pro Tablet. Globale Freigabe mit optionalen Einschränkungen und Einmalcode."""
import time
import voluptuous as vol
from homeassistant import config_entries as _ce
from homeassistant.config_entries import ConfigFlow
from homeassistant.helpers import selector
from . import (
    CONTROL_DOMAINS,
    DOMAIN,
    PAIR_TTL_SECONDS,
    VISIBLE_DOMAINS,
    digest,
    generate_pairing_code,
)

OptionsFlowBase = getattr(_ce, "OptionsFlow", object)


def _domain_options(domains):
    return [{"value": d, "label": d} for d in domains]


class PanelFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 2

    @staticmethod
    def async_get_options_flow(config_entry):
        return PanelOptionsFlow(config_entry)

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            name = user_input.get("name", "").strip()
            access_mode = user_input.get("access_mode", "all_regular")
            control_mode = user_input.get("control_mode", "all_visible")
            configure_restrictions = bool(user_input.get("configure_restrictions", False))
            if name and access_mode in ("all_regular", "custom") and control_mode in (
                "all_visible", "selected_domains", "read_only"
            ):
                self._name = name
                self._permissions = {
                    "browser": bool(user_input.get("browser", False)),
                    "access_mode": access_mode,
                    "control_mode": control_mode,
                    "allowed_areas": [],
                    "excluded_areas": [],
                    "allowed_devices": [],
                    "excluded_devices": [],
                    "allowed_domains": list(VISIBLE_DOMAINS),
                    "control_domains": list(CONTROL_DOMAINS),
                    "excluded_device_classes": [],
                    "allowed_entities": [],
                    "excluded_entities": [],
                    "excluded_control_entities": [],
                }
                self._code = generate_pairing_code()
                if configure_restrictions or access_mode == "custom" or control_mode == "selected_domains":
                    return await self.async_step_restrictions()
                return await self.async_step_confirm()
            errors["base"] = "invalid"

        return self.async_show_form(
            step_id="user",
            errors=errors,
            data_schema=vol.Schema({
                vol.Required("name", default="PhiPro Smart Panel"): str,
                vol.Required("access_mode", default="all_regular"): selector.SelectSelector({
                    "options": ["all_regular", "custom"],
                    "mode": "dropdown",
                    "translation_key": "access_mode",
                }),
                vol.Required("control_mode", default="all_visible"): selector.SelectSelector({
                    "options": ["all_visible", "selected_domains", "read_only"],
                    "mode": "dropdown",
                    "translation_key": "control_mode",
                }),
                vol.Optional("configure_restrictions", default=False): bool,
                vol.Optional("browser", default=False): bool,
            }),
        )

    async def async_step_restrictions(self, user_input=None):
        errors = {}
        if user_input is not None:
            allowed_domains = [d for d in user_input.get("allowed_domains", VISIBLE_DOMAINS) if d in VISIBLE_DOMAINS]
            control_domains = [d for d in user_input.get("control_domains", CONTROL_DOMAINS) if d in CONTROL_DOMAINS]
            if not allowed_domains:
                errors["base"] = "invalid"
            else:
                self._permissions.update({
                    "allowed_areas": list(user_input.get("allowed_areas", [])),
                    "excluded_areas": list(user_input.get("excluded_areas", [])),
                    "allowed_devices": list(user_input.get("allowed_devices", [])),
                    "excluded_devices": list(user_input.get("excluded_devices", [])),
                    "allowed_domains": allowed_domains,
                    "control_domains": control_domains,
                    "excluded_device_classes": [
                        c.strip().lower() for c in user_input.get("excluded_device_classes", "").split(",") if c.strip()
                    ],
                    "allowed_entities": list(user_input.get("allowed_entities", [])),
                    "excluded_entities": list(user_input.get("excluded_entities", [])),
                    "excluded_control_entities": list(user_input.get("excluded_control_entities", [])),
                })
                return await self.async_step_confirm()

        return self.async_show_form(
            step_id="restrictions",
            errors=errors,
            data_schema=vol.Schema({
                vol.Optional("allowed_areas", default=[]): selector.AreaSelector({"multiple": True}),
                vol.Optional("excluded_areas", default=[]): selector.AreaSelector({"multiple": True}),
                vol.Optional("allowed_devices", default=[]): selector.DeviceSelector({"multiple": True}),
                vol.Optional("excluded_devices", default=[]): selector.DeviceSelector({"multiple": True}),
                vol.Optional("allowed_domains", default=list(VISIBLE_DOMAINS)): selector.SelectSelector({
                    "options": _domain_options(VISIBLE_DOMAINS),
                    "multiple": True,
                }),
                vol.Optional("control_domains", default=list(CONTROL_DOMAINS)): selector.SelectSelector({
                    "options": _domain_options(CONTROL_DOMAINS),
                    "multiple": True,
                }),
                vol.Optional("excluded_device_classes", default=""): str,
                vol.Optional("allowed_entities", default=[]): selector.EntitySelector(
                    {"multiple": True, "domain": list(VISIBLE_DOMAINS)}
                ),
                vol.Optional("excluded_entities", default=[]): selector.EntitySelector(
                    {"multiple": True, "domain": list(VISIBLE_DOMAINS)}
                ),
                vol.Optional("excluded_control_entities", default=[]): selector.EntitySelector(
                    {"multiple": True, "domain": list(CONTROL_DOMAINS)}
                ),
            }),
        )

    async def async_step_confirm(self, user_input=None):
        if user_input is None:
            return self.async_show_form(
                step_id="confirm",
                data_schema=vol.Schema({}),
                description_placeholders={"code": self._code},
            )
        return self.async_create_entry(
            title=self._name,
            data={
                **self._permissions,
                "pair": digest(self._code),
                "until": time.time() + PAIR_TTL_SECONDS,
            },
        )


class PanelOptionsFlow(OptionsFlowBase):
    def __init__(self, config_entry):
        self._entry = config_entry
        self._pending_options = None
        self._new_code = None

    @property
    def _cfg_entry(self):
        return getattr(self, "config_entry", None) or self._entry

    async def async_step_init(self, user_input=None):
        entry = self._cfg_entry
        cur = {**entry.data, **entry.options}
        errors = {}
        if user_input is not None:
            allowed_domains = [d for d in user_input.get("allowed_domains", VISIBLE_DOMAINS) if d in VISIBLE_DOMAINS]
            control_domains = [d for d in user_input.get("control_domains", CONTROL_DOMAINS) if d in CONTROL_DOMAINS]
            if not allowed_domains:
                errors["base"] = "invalid"
            else:
                options = {
                    "access_mode": user_input.get("access_mode", cur.get("access_mode", "all_regular")),
                    "control_mode": user_input.get("control_mode", cur.get("control_mode", "all_visible")),
                    "allowed_areas": list(user_input.get("allowed_areas", [])),
                    "excluded_areas": list(user_input.get("excluded_areas", [])),
                    "allowed_devices": list(user_input.get("allowed_devices", [])),
                    "excluded_devices": list(user_input.get("excluded_devices", [])),
                    "allowed_domains": allowed_domains,
                    "control_domains": control_domains,
                    "excluded_device_classes": [
                        c.strip().lower() for c in user_input.get("excluded_device_classes", "").split(",") if c.strip()
                    ],
                    "excluded_entities": list(user_input.get("excluded_entities", [])),
                    "excluded_control_entities": list(user_input.get("excluded_control_entities", [])),
                }
                if user_input.get("regenerate_pairing_code"):
                    self._pending_options = options
                    self._new_code = generate_pairing_code()
                    return await self.async_step_new_code()
                return self.async_create_entry(title="", data=options)

        return self.async_show_form(
            step_id="init",
            errors=errors,
            data_schema=vol.Schema({
                vol.Required("access_mode", default=cur.get("access_mode", "all_regular")): selector.SelectSelector({
                    "options": ["all_regular", "custom"],
                    "mode": "dropdown",
                    "translation_key": "access_mode",
                }),
                vol.Required("control_mode", default=cur.get("control_mode", "all_visible")): selector.SelectSelector({
                    "options": ["all_visible", "selected_domains", "read_only"],
                    "mode": "dropdown",
                    "translation_key": "control_mode",
                }),
                vol.Optional("allowed_areas", default=list(cur.get("allowed_areas", []))): selector.AreaSelector({"multiple": True}),
                vol.Optional("excluded_areas", default=list(cur.get("excluded_areas", []))): selector.AreaSelector({"multiple": True}),
                vol.Optional("allowed_devices", default=list(cur.get("allowed_devices", []))): selector.DeviceSelector({"multiple": True}),
                vol.Optional("excluded_devices", default=list(cur.get("excluded_devices", []))): selector.DeviceSelector({"multiple": True}),
                vol.Optional("allowed_domains", default=list(cur.get("allowed_domains", VISIBLE_DOMAINS))): selector.SelectSelector({
                    "options": _domain_options(VISIBLE_DOMAINS),
                    "multiple": True,
                }),
                vol.Optional("control_domains", default=list(cur.get("control_domains", CONTROL_DOMAINS))): selector.SelectSelector({
                    "options": _domain_options(CONTROL_DOMAINS),
                    "multiple": True,
                }),
                vol.Optional(
                    "excluded_device_classes",
                    default=", ".join(cur.get("excluded_device_classes", [])),
                ): str,
                vol.Optional("excluded_entities", default=list(cur.get("excluded_entities", []))): selector.EntitySelector(
                    {"multiple": True, "domain": list(VISIBLE_DOMAINS)}
                ),
                vol.Optional("excluded_control_entities", default=list(cur.get("excluded_control_entities", []))): selector.EntitySelector(
                    {"multiple": True, "domain": list(CONTROL_DOMAINS)}
                ),
                vol.Optional("regenerate_pairing_code", default=False): bool,
            }),
        )

    async def async_step_new_code(self, user_input=None):
        if user_input is None:
            return self.async_show_form(
                step_id="new_code",
                data_schema=vol.Schema({}),
                description_placeholders={"code": self._new_code},
            )
        entry = self._cfg_entry
        new_data = {**entry.data, "pair": digest(self._new_code), "until": time.time() + PAIR_TTL_SECONDS}
        self.hass.config_entries.async_update_entry(entry, data=new_data)
        return self.async_create_entry(title="", data=self._pending_options or {})
