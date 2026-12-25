"""PhiPro – lokal begrenzter HA-Zugang, ein Konfigurationseintrag je Tablet."""
import asyncio
import hashlib
import math
import re
import secrets
import time

from aiohttp import web, WSMsgType
from .browser import BrowserView, same_origin
from homeassistant.components.http import HomeAssistantView
from homeassistant.core import callback
from homeassistant.helpers import area_registry, device_registry, entity_registry

DOMAIN = "phipro_panel"
PREFIX = "/api/phipro_panel/v1"

VISIBLE_DOMAINS = (
    "light", "switch", "input_boolean", "climate", "cover", "valve", "fan",
    "humidifier", "water_heater", "media_player", "vacuum", "lawn_mower",
    "scene", "button", "input_button", "number", "input_number",
    "select", "input_select", "sensor", "binary_sensor", "weather",
)
CONTROL_DOMAINS = (
    "light", "switch", "input_boolean", "climate", "cover", "valve", "fan",
    "humidifier", "water_heater", "media_player", "vacuum", "lawn_mower",
    "scene", "button", "input_button", "number", "input_number",
    "select", "input_select",
)
ALLOWED_HVAC_MODES = frozenset(("off", "heat", "cool", "heat_cool", "auto", "dry", "fan_only"))
BLOCKED_DOMAINS = frozenset((
    "lock", "alarm_control_panel", "camera", "person", "device_tracker",
    "zone", "calendar", "script", "automation", "update", "shell_command",
    "homeassistant", "hassio", "persistent_notification", "notify",
    "tts", "conversation", "siren", "remote",
))
_DANGEROUS_BUTTON_KEYWORDS = (
    "reboot", "restart", "neustart", "factory_reset", "werksreset",
    "firmware", "bootloader", "erase", "format", "shutdown", "herunterfahren",
    "poweroff", "power_off",
)
_ADMIN_PLATFORMS = frozenset((
    "proxmoxve", "portainer", "docker", "synology_dsm", "truenas", "qnap",
    "unifi", "fritz", "fritzbox_netmonitor", "opnsense", "pfsense",
    "adguard", "pi_hole", "hassio", "supervisor", "systemmonitor",
    "glances", "nut", "ups", "esxi", "libvirt", "wake_on_lan",
))
_ADMIN_ACTION_TOKENS_RE = re.compile(
    r"(?<![a-z0-9])("
    r"reboot|restart|neustart|shutdown|herunterfahren|poweroff|power_off|"
    r"factory_reset|werksreset|reset|erase|format|firmware|bootloader|"
    r"update|upgrade|flash|backup|restore|snapshot|rollback|purge|clear_cache|"
    r"maintenance|wartung|calibrate|kalibrier|identify|self_test|selbsttest|"
    r"siren|alarm_trigger|proxmox|qemu|lxc|hypervisor|virtual_machine|vm|"
    r"docker|container|wake_on_lan|wol|ssh|telnet|poe|usb_port|"
    r"child_lock|kindersicherung|keypad_lock|led_indication|status_led|indicator_led|"
    r"overcurrent|overtemp"
    r")(?![a-z0-9])",
    re.IGNORECASE,
)
_EVERYDAY_SAFE_DOMAINS = frozenset(("light", "cover", "climate", "media_player", "vacuum", "lawn_mower"))

_SAFE_STR_ATTRS = (
    "friendly_name", "unit_of_measurement", "device_class", "state_class",
    "temperature_unit", "hvac_action", "wind_speed_unit",
    "preset_mode", "fan_mode", "media_title", "media_artist", "app_name",
    "source", "activity", "mode",
)
_SAFE_NUM_ATTRS = (
    "current_temperature", "temperature", "min_temp", "max_temp",
    "target_temp_step", "brightness", "current_position", "supported_features",
    "humidity", "wind_speed", "color_temp_kelvin", "min_color_temp_kelvin",
    "max_color_temp_kelvin", "current_valve_position", "percentage",
    "min_humidity", "max_humidity", "target_humidity", "volume_level",
    "min", "max", "step", "battery_level",
)
_SAFE_BOOL_ATTRS = ("is_volume_muted",)
_SAFE_LIST_ATTRS = ("hvac_modes", "supported_color_modes", "options", "preset_modes", "source_list")

_PAIR_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
_LEGACY_PAIR_RE = re.compile(r"pp1_[A-Za-z0-9_-]{24}")
PAIR_TTL_SECONDS = 600


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def generate_pairing_code():
    groups = ["".join(secrets.choice(_PAIR_ALPHABET) for _ in range(4)) for _ in range(3)]
    return "pp1_" + "-".join(groups)


def normalize_pairing_code(raw):
    if not isinstance(raw, str):
        return None
    cleaned = raw.strip().strip("`")
    if _LEGACY_PAIR_RE.fullmatch(cleaned):
        return cleaned
    upper = cleaned.upper().replace(" ", "").replace("-", "")
    if upper.startswith("PP1_"):
        upper = upper[4:]
    elif upper.startswith("PP1"):
        upper = upper[3:]
    if len(upper) == 12 and all(ch in _PAIR_ALPHABET for ch in upper):
        return f"pp1_{upper[:4]}-{upper[4:8]}-{upper[8:12]}"
    return None


def resolve_policy(source):
    if isinstance(source, dict) and source.get("_resolved"):
        return source
    if isinstance(source, dict):
        merged = dict(source)
    else:
        data = getattr(source, "data", None) or {}
        opts = getattr(source, "options", None) or {}
        merged = {**data, **opts}

    if "access_mode" not in merged and isinstance(merged.get("visible"), dict):
        return {
            "_resolved": True,
            "mode": "legacy",
            "visible": dict(merged["visible"]),
            "control": set(merged.get("control") or ()),
        }

    access_mode = merged.get("access_mode", "all_regular")
    if access_mode not in ("all_regular", "custom"):
        access_mode = "custom"
    allowed_domains = set(merged.get("allowed_domains") or VISIBLE_DOMAINS) & set(VISIBLE_DOMAINS)
    control_domains = set(merged.get("control_domains") or CONTROL_DOMAINS) & set(CONTROL_DOMAINS)
    control_mode = merged.get("control_mode", "all_visible")
    if control_mode not in ("all_visible", "selected", "selected_domains", "read_only"):
        control_mode = "read_only"

    return {
        "_resolved": True,
        "mode": access_mode,
        "allowed_areas": set(merged.get("allowed_areas") or ()),
        "excluded_areas": set(merged.get("excluded_areas") or ()),
        "allowed_devices": set(merged.get("allowed_devices") or ()),
        "excluded_devices": set(merged.get("excluded_devices") or ()),
        "allowed_domains": allowed_domains,
        "allowed_device_classes": set(merged.get("allowed_device_classes") or ()),
        "excluded_device_classes": set(merged.get("excluded_device_classes") or ()),
        "allowed_entities": set(merged.get("allowed_entities") or ()),
        "excluded_entities": set(merged.get("excluded_entities") or ()),
        "legacy_visible": dict(merged.get("visible") or {}),
        "control_mode": control_mode,
        "control_domains": control_domains,
        "control_entities": set(merged.get("control_entities") or ()),
        "excluded_control_entities": set(merged.get("excluded_control_entities") or ()),
    }


def is_admin_or_dangerous_action(eid, *, entry=None, device=None, state=None):
    """Blockt administrative, VM-, Netzwerk- und Systemaktionen auch innerhalb erlaubter Domains."""
    if not isinstance(eid, str) or "." not in eid:
        return True
    domain = eid.partition(".")[0]
    if domain in BLOCKED_DOMAINS:
        return True
    if domain in ("sensor", "binary_sensor", "weather"):
        return False

    platform = (getattr(entry, "platform", None) or "").lower()
    if platform in _ADMIN_PLATFORMS and domain in ("switch", "input_boolean", "button", "input_button", "scene", "number", "input_number", "select", "input_select"):
        return True

    ent_cat = getattr(entry, "entity_category", None)
    if ent_cat in ("config", "diagnostic") and domain in ("switch", "button", "input_button", "number", "input_number", "select", "input_select"):
        return True

    if domain in _EVERYDAY_SAFE_DOMAINS:
        return False

    parts = [
        eid,
        getattr(entry, "original_name", None) or "",
        getattr(entry, "translation_key", None) or "",
        (state.attributes.get("friendly_name", "") if state else "") or "",
        (getattr(device, "name_by_user", None) or getattr(device, "name", None) or "") if device else "",
    ]
    combined = " ".join(str(p) for p in parts if p).replace(".", " ").replace("-", " ")
    return bool(_ADMIN_ACTION_TOKENS_RE.search(combined))


def binding(hass, eid, *, entry=None, state=None):
    if not isinstance(eid, str) or "." not in eid:
        return None
    domain = eid.partition(".")[0]
    if entry is None:
        entry = entity_registry.async_get(hass).async_get(eid)
    if state is None:
        state = hass.states.get(eid)
    if (not entry or not state or entry.disabled_by or entry.hidden_by or entry.entity_category
            or entry.platform == "group" or "entity_id" in state.attributes
            or domain in BLOCKED_DOMAINS
            or domain not in VISIBLE_DOMAINS
            or eid in ("light.all", "light.none")):
        return None
    if domain in ("button", "input_button"):
        low = f"{eid} {state.attributes.get('friendly_name', '')}".lower()
        if any(kw in low for kw in _DANGEROUS_BUTTON_KEYWORDS) or is_admin_or_dangerous_action(eid, entry=entry, state=state):
            return None
    return entry.id


def _resolve_area_id(hass, entry, device=None):
    if entry is None:
        return None
    area_id = getattr(entry, "area_id", None)
    if area_id:
        return area_id
    device_id = getattr(entry, "device_id", None)
    if device is None and device_id:
        device = device_registry.async_get(hass).async_get(device_id)
    return getattr(device, "area_id", None) if device else None


def is_entity_visible(hass, source, eid, *, entry=None, state=None, device=None):
    policy = resolve_policy(source)
    if policy["mode"] == "legacy":
        expected = policy["visible"].get(eid)
        if not expected:
            return None
        actual = binding(hass, eid, entry=entry, state=state)
        return actual if actual == expected else None

    if entry is None:
        entry = entity_registry.async_get(hass).async_get(eid)
    if state is None:
        state = hass.states.get(eid)
    key = binding(hass, eid, entry=entry, state=state)
    if not key:
        return None
    if eid in policy["excluded_entities"]:
        return None

    domain = eid.partition(".")[0]
    if domain not in policy["allowed_domains"]:
        return None

    dev_class = state.attributes.get("device_class")
    if policy["excluded_device_classes"] and dev_class in policy["excluded_device_classes"]:
        return None
    if policy["allowed_device_classes"] and dev_class not in policy["allowed_device_classes"]:
        return None

    device_id = getattr(entry, "device_id", None)
    if device is None and device_id:
        device = device_registry.async_get(hass).async_get(device_id)
    area_id = _resolve_area_id(hass, entry, device=device)

    if policy["excluded_areas"] and area_id in policy["excluded_areas"]:
        return None
    if policy["excluded_devices"] and device_id in policy["excluded_devices"]:
        return None

    if policy["mode"] == "custom":
        legacy_key = policy["legacy_visible"].get(eid)
        if legacy_key is not None and legacy_key != key:
            return None
        has_scope = bool(policy["allowed_entities"] or policy["allowed_areas"] or policy["allowed_devices"])
        if not has_scope:
            return None
        if policy["allowed_entities"] and eid not in policy["allowed_entities"]:
            if not (policy["allowed_areas"] and area_id in policy["allowed_areas"]) and not (
                policy["allowed_devices"] and device_id in policy["allowed_devices"]
            ):
                return None
        elif not policy["allowed_entities"]:
            area_match = bool(policy["allowed_areas"] and area_id in policy["allowed_areas"])
            dev_match = bool(policy["allowed_devices"] and device_id in policy["allowed_devices"])
            if not (area_match or dev_match):
                return None
    else:
        if policy["allowed_areas"] and area_id not in policy["allowed_areas"]:
            return None
        if policy["allowed_devices"] and device_id not in policy["allowed_devices"]:
            return None

    return key


def is_entity_controllable(hass, source, eid, *, entry=None, state=None, device=None):
    policy = resolve_policy(source)
    domain = eid.partition(".")[0] if isinstance(eid, str) else ""
    if domain in BLOCKED_DOMAINS or domain not in CONTROL_DOMAINS:
        return False
    if entry is None:
        entry = entity_registry.async_get(hass).async_get(eid)
    if state is None:
        state = hass.states.get(eid)
    device_id = getattr(entry, "device_id", None) if entry else None
    if device is None and device_id:
        device = device_registry.async_get(hass).async_get(device_id)
    if not is_entity_visible(hass, policy, eid, entry=entry, state=state, device=device):
        return False
    if is_admin_or_dangerous_action(eid, entry=entry, device=device, state=state):
        return False
    if policy["mode"] == "legacy":
        return eid in policy["control"]
    cmode = policy["control_mode"]
    if cmode == "read_only":
        return False
    if eid in policy["excluded_control_entities"]:
        return False
    if cmode == "selected":
        return eid in policy["control_entities"]
    if cmode == "selected_domains":
        return domain in policy["control_domains"]
    return domain in policy["control_domains"]


def state_row(hass, source, eid, *, entry=None, state=None, device=None, policy=None):
    pol = policy or resolve_policy(source)
    if entry is None:
        entry = entity_registry.async_get(hass).async_get(eid)
    if state is None:
        state = hass.states.get(eid)
    if not is_entity_visible(hass, pol, eid, entry=entry, state=state, device=device):
        return None
    src = state.attributes
    attrs = {key: src[key] for key in _SAFE_STR_ATTRS if isinstance(src.get(key), str)}
    for key in _SAFE_NUM_ATTRS:
        val = src.get(key)
        if isinstance(val, (int, float)) and not isinstance(val, bool) and math.isfinite(val):
            attrs[key] = val
    for key in _SAFE_BOOL_ATTRS:
        val = src.get(key)
        if isinstance(val, bool):
            attrs[key] = val
    for list_key in _SAFE_LIST_ATTRS:
        val = src.get(list_key)
        if isinstance(val, (list, tuple)) and all(isinstance(x, str) for x in val):
            attrs[list_key] = list(val)
    attrs["phipro_control"] = is_entity_controllable(hass, pol, eid, entry=entry, state=state, device=device)
    return {
        "entity_id": eid,
        "state": state.state,
        "attributes": attrs,
        "last_reported": state.last_reported.isoformat(),
    }


def catalog(hass, source):
    pol = resolve_policy(source)
    ent_reg = entity_registry.async_get(hass)
    dev_reg = device_registry.async_get(hass)
    area_reg = area_registry.async_get(hass)
    areas, devices, entries, states = {}, {}, [], []

    if pol["mode"] == "legacy":
        candidate_ids = list(pol["visible"].keys())
    else:
        if hasattr(hass.states, "async_entity_ids"):
            candidate_ids = hass.states.async_entity_ids()
        elif hasattr(hass.states, "async_all"):
            candidate_ids = [s.entity_id for s in hass.states.async_all()]
        else:
            candidate_ids = list(pol["allowed_entities"])

    for eid in candidate_ids:
        entry = ent_reg.async_get(eid)
        state = hass.states.get(eid)
        device_id = getattr(entry, "device_id", None) if entry else None
        device = dev_reg.async_get(device_id) if device_id else None
        key = is_entity_visible(hass, pol, eid, entry=entry, state=state, device=device)
        if not key:
            continue
        row = state_row(hass, pol, eid, entry=entry, state=state, device=device, policy=pol)
        if row is None:
            continue
        states.append(row)
        area_id = _resolve_area_id(hass, entry, device=device)
        area = area_reg.async_get_area(area_id) if area_id else None
        if area:
            areas[area.id] = {"area_id": area.id, "name": area.name}
        if device:
            devices[device.id] = {
                "id": device.id,
                "name": device.name_by_user or device.name,
                "name_by_user": getattr(device, "name_by_user", None),
                "manufacturer": getattr(device, "manufacturer", None),
                "model": getattr(device, "model", None),
                "area_id": getattr(device, "area_id", None),
            }
        entries.append({
            "id": key,
            "entity_id": eid,
            "device_id": device_id,
            "area_id": area_id,
            "platform": getattr(entry, "platform", None),
            "original_name": getattr(entry, "original_name", None),
            "translation_key": getattr(entry, "translation_key", None),
        })

    if pol["mode"] != "legacy" and hasattr(area_reg, "async_list_areas"):
        for area in area_reg.async_list_areas():
            if pol["excluded_areas"] and area.id in pol["excluded_areas"]:
                continue
            if pol["allowed_areas"] and area.id not in pol["allowed_areas"]:
                continue
            areas.setdefault(area.id, {"area_id": area.id, "name": area.name})

    return {
        "config/area_registry/list": list(areas.values()),
        "config/device_registry/list": list(devices.values()),
        "config/entity_registry/list": entries,
        "get_states": states,
    }


class PanelView(HomeAssistantView):
    url = PREFIX + "/{action}"
    name = "api:phipro_panel:v1"
    # Separate Geräteidentität. Kein HA-Benutzer und keine HA-Sitzung.
    requires_auth = False

    def __init__(self, hass):
        self.hass = hass
        self.entries = {}
        self.switching = set()
        self._pair_failures = []

    def _check_pair_rate_limit(self):
        now = time.monotonic()
        self._pair_failures = [t for t in self._pair_failures if now - t < 60.0]
        if len(self._pair_failures) >= 8:
            raise web.HTTPTooManyRequests()

    def authenticate(self, request, pairing=False, *, browser=False):
        if not request.secure or request.query_string or (not same_origin(request) if browser else "Origin" in request.headers):
            raise web.HTTPForbidden()
        values = request.headers.getall("X-PhiPro", [])
        if len(values) != 1:
            raise web.HTTPUnauthorized()
        raw_secret = values[0]
        if pairing:
            self._check_pair_rate_limit()
            normalized = normalize_pairing_code(raw_secret)
            if not normalized:
                self._pair_failures.append(time.monotonic())
                raise web.HTTPUnauthorized()
            hashed = digest(normalized)
        else:
            if not raw_secret.startswith("pt1_"):
                raise web.HTTPUnauthorized()
            hashed = digest(raw_secret)

        for entry, sockets in self.entries.values():
            if entry.data.get("browser", False) is not browser:
                continue
            if secrets.compare_digest(entry.data.get("pair" if pairing else "token", ""), hashed):
                if not (pairing or browser) or time.time() < entry.data.get("until", 0):
                    if pairing:
                        self._pair_failures.clear()
                    return entry, sockets
        if pairing:
            self._pair_failures.append(time.monotonic())
        raise web.HTTPUnauthorized()

    async def post(self, request, action):
        if action != "pair" or request.can_read_body:
            raise web.HTTPForbidden()
        entry, _ = self.authenticate(request, True)
        token = "pt1_" + secrets.token_urlsafe(32)
        new_data = {k: v for k, v in entry.data.items() if k not in ("pair", "until")}
        new_data["token"] = digest(token)
        # Keine Unterbrechung zwischen Prüfung und Verbrauch des Codes.
        self.hass.config_entries.async_update_entry(entry, data=new_data)
        return web.Response(text=token, headers={"Cache-Control": "no-store"})

    async def get(self, request, action):
        entry, sockets = self.authenticate(request)
        if action == "status":
            return web.json_response({"version": 2})
        if action != "websocket":
            raise web.HTTPForbidden()
        ws = web.WebSocketResponse(heartbeat=25, max_msg_size=65536, compress=False)
        await ws.prepare(request)
        sockets.add(ws)
        try:
            if entry.entry_id in self.entries:
                await self.serve(ws, entry)
        finally:
            sockets.discard(ws)
            await ws.close()
        return ws

    async def serve(self, ws, entry):
        hass = self.hass
        data = entry.data
        options = getattr(entry, "options", None)
        policy = resolve_policy(entry)

        def active():
            current = self.entries.get(entry.entry_id)
            return (
                current is not None
                and ws in current[1]
                and entry.data is data
                and getattr(entry, "options", None) is options
            )

        async def change(eid):
            if active() and not ws.closed:
                row = state_row(hass, entry, eid, policy=policy)
                if row is None:
                    await ws.close()
                    return
                await ws.send_json({"id": 1, "type": "event", "event": {"data": {
                    "entity_id": eid, "new_state": row}}})

        @callback
        def changed(event):
            eid = event.data.get("entity_id")
            if eid and is_entity_visible(hass, policy, eid):
                hass.async_create_task(change(eid))

        @callback
        def registry_changed(event):
            if policy["mode"] == "legacy":
                if any(event.data.get(k) in policy["visible"] for k in ("entity_id", "old_entity_id")):
                    hass.async_create_task(ws.close())
                return
            eid = event.data.get("entity_id") or event.data.get("old_entity_id")
            if eid:
                domain = eid.partition(".")[0]
                if domain in VISIBLE_DOMAINS and domain not in BLOCKED_DOMAINS:
                    hass.async_create_task(ws.close())
            elif event.event_type in ("device_registry_updated", "area_registry_updated"):
                hass.async_create_task(ws.close())

        @callback
        def visible_sensor(event_data):
            eid = event_data.get("entity_id")
            return bool(
                eid
                and eid.startswith(("sensor.", "binary_sensor."))
                and is_entity_visible(hass, policy, eid)
            )

        remove = []
        subscribed = set()
        last = 0
        try:
            await ws.send_json({"type": "auth_ok"})
            async for msg in ws:
                if msg.type != WSMsgType.TEXT or not active():
                    break
                try:
                    body = msg.json()
                except ValueError:
                    break
                if not isinstance(body, dict):
                    break
                number = body.get("id")
                if type(number) is not int or number <= last:
                    break
                last = number
                kind = body.get("type")
                ok, result = False, None
                if kind == "subscribe_events" and number in (1, 2):
                    event, listener = (("state_changed", changed) if number == 1
                                       else ("entity_registry_updated", registry_changed))
                    if body.get("event_type") == event:
                        remove.append(hass.bus.async_listen(event, listener))
                        if number == 1:
                            # HA reports unchanged readings separately from state changes.
                            remove.append(hass.bus.async_listen(
                                "state_reported", changed, event_filter=visible_sensor))
                        else:
                            if policy["mode"] != "legacy":
                                remove.append(hass.bus.async_listen("device_registry_updated", registry_changed))
                                remove.append(hass.bus.async_listen("area_registry_updated", registry_changed))
                        subscribed.add(number)
                        ok = True
                elif kind in ("config/area_registry/list", "config/device_registry/list",
                              "config/entity_registry/list", "get_states"):
                    result = catalog(hass, policy)[kind]
                    ok = True
                elif kind == "call_service" and subscribed == {1, 2}:
                    ok = await self.switch(entry, body)
                if active():
                    await ws.send_json({"type": "result", "id": number, "success": ok, "result": result})
        finally:
            for unsubscribe in remove:
                unsubscribe()

    async def switch(self, source, body):
        keys = set(body)
        if keys not in ({"id", "type", "domain", "service", "target"},
                        {"id", "type", "domain", "service", "target", "service_data"}):
            return False
        target = body.get("target")
        if not isinstance(target, dict) or set(target) != {"entity_id"}:
            return False
        eid = target["entity_id"]
        if not isinstance(eid, str) or "." not in eid:
            return False
        domain = body.get("domain")
        service = body.get("service")
        if not isinstance(domain, str) or not isinstance(service, str):
            return False
        if domain in BLOCKED_DOMAINS or domain not in CONTROL_DOMAINS or not eid.startswith(domain + "."):
            return False
        policy = resolve_policy(source)
        if policy["mode"] == "legacy":
            if eid not in policy["control"] or is_admin_or_dangerous_action(eid):
                return False
            row = state_row(self.hass, source, eid)
        else:
            if not is_entity_controllable(self.hass, policy, eid):
                return False
            row = state_row(self.hass, policy, eid, policy=policy)
        if not row or row["state"] == "unavailable":
            return False
        raw_data = body.get("service_data")
        if raw_data is not None and not isinstance(raw_data, dict):
            return False
        sdata = raw_data or {}
        call_data = {"entity_id": eid}
        attrs = row.get("attributes", {})

        def num_val(raw):
            if isinstance(raw, bool) or not isinstance(raw, (int, float)):
                return None
            val = float(raw)
            return val if math.isfinite(val) else None

        if domain == "light":
            if service == "turn_off" and not sdata:
                if row["state"] != "on":
                    return False
            elif service == "turn_on":
                if not sdata:
                    if row["state"] != "off":
                        return False
                elif set(sdata) <= {"brightness", "color_temp_kelvin"} and sdata:
                    if "brightness" in sdata:
                        brightness = sdata["brightness"]
                        if type(brightness) is not int or not (0 <= brightness <= 255):
                            return False
                        call_data["brightness"] = brightness
                    if "color_temp_kelvin" in sdata:
                        kelvin = sdata["color_temp_kelvin"]
                        if type(kelvin) is not int or not (1500 <= kelvin <= 10000):
                            return False
                        call_data["color_temp_kelvin"] = kelvin
                else:
                    return False
            else:
                return False
        elif domain in ("switch", "input_boolean"):
            if sdata or service not in ("turn_on", "turn_off"):
                return False
            if row["state"] != ("off" if service == "turn_on" else "on"):
                return False
        elif domain == "fan":
            if service == "turn_off":
                if sdata or row["state"] != "on":
                    return False
            elif service == "turn_on":
                if not sdata:
                    if row["state"] != "off":
                        return False
                elif set(sdata) == {"percentage"}:
                    pct = sdata["percentage"]
                    if type(pct) is not int or not (0 <= pct <= 100):
                        return False
                    call_data["percentage"] = pct
                else:
                    return False
            elif service == "set_percentage":
                if set(sdata) != {"percentage"}:
                    return False
                pct = sdata["percentage"]
                if type(pct) is not int or not (0 <= pct <= 100):
                    return False
                call_data["percentage"] = pct
            else:
                return False
        elif domain == "cover":
            if service in ("open_cover", "close_cover", "stop_cover"):
                if sdata:
                    return False
            elif service == "set_cover_position":
                if set(sdata) != {"position"}:
                    return False
                pos = sdata["position"]
                if type(pos) is not int or not (0 <= pos <= 100):
                    return False
                call_data["position"] = pos
            else:
                return False
        elif domain == "valve":
            if service in ("open_valve", "close_valve", "stop_valve"):
                if sdata:
                    return False
            elif service == "set_valve_position":
                if set(sdata) != {"position"}:
                    return False
                pos = sdata["position"]
                if type(pos) is not int or not (0 <= pos <= 100):
                    return False
                call_data["position"] = pos
            else:
                return False
        elif domain == "climate":
            if service in ("turn_on", "turn_off"):
                if sdata:
                    return False
            elif service == "set_temperature":
                if set(sdata) != {"temperature"}:
                    return False
                temp_f = num_val(sdata["temperature"])
                if temp_f is None:
                    return False
                min_t = max(5.0, float(attrs.get("min_temp", 5.0)))
                max_t = min(38.0, float(attrs.get("max_temp", 38.0)))
                if not (min_t <= temp_f <= max_t):
                    return False
                call_data["temperature"] = temp_f
            elif service == "set_hvac_mode":
                if set(sdata) != {"hvac_mode"}:
                    return False
                mode = sdata["hvac_mode"]
                entity_modes = attrs.get("hvac_modes") or []
                if not isinstance(mode, str) or mode not in ALLOWED_HVAC_MODES or (entity_modes and mode not in entity_modes):
                    return False
                call_data["hvac_mode"] = mode
            else:
                return False
        elif domain == "humidifier":
            if service in ("turn_on", "turn_off"):
                if sdata:
                    return False
            elif service == "set_humidity":
                if set(sdata) != {"humidity"}:
                    return False
                hum = sdata["humidity"]
                if type(hum) is not int:
                    return False
                min_h = max(0, int(attrs.get("min_humidity", 0)))
                max_h = min(100, int(attrs.get("max_humidity", 100)))
                if not (min_h <= hum <= max_h):
                    return False
                call_data["humidity"] = hum
            else:
                return False
        elif domain == "water_heater":
            if service in ("turn_on", "turn_off"):
                if sdata:
                    return False
            elif service == "set_temperature":
                if set(sdata) != {"temperature"}:
                    return False
                temp_f = num_val(sdata["temperature"])
                if temp_f is None:
                    return False
                min_t = max(10.0, float(attrs.get("min_temp", 10.0)))
                max_t = min(85.0, float(attrs.get("max_temp", 85.0)))
                if not (min_t <= temp_f <= max_t):
                    return False
                call_data["temperature"] = temp_f
            else:
                return False
        elif domain == "media_player":
            if service in ("turn_on", "turn_off", "media_play", "media_pause",
                           "media_play_pause", "media_stop", "media_next_track", "media_previous_track"):
                if sdata:
                    return False
            elif service == "volume_set":
                if set(sdata) != {"volume_level"}:
                    return False
                vol_f = num_val(sdata["volume_level"])
                if vol_f is None or not (0.0 <= vol_f <= 1.0):
                    return False
                call_data["volume_level"] = vol_f
            elif service == "volume_mute":
                if set(sdata) != {"is_volume_muted"} or type(sdata["is_volume_muted"]) is not bool:
                    return False
                call_data["is_volume_muted"] = sdata["is_volume_muted"]
            else:
                return False
        elif domain == "vacuum":
            if sdata or service not in ("start", "pause", "stop", "return_to_base"):
                return False
        elif domain == "lawn_mower":
            if sdata or service not in ("start_mowing", "pause", "dock"):
                return False
        elif domain == "scene":
            if sdata or service != "turn_on":
                return False
        elif domain in ("button", "input_button"):
            if sdata or service != "press":
                return False
        elif domain in ("number", "input_number"):
            if service != "set_value" or set(sdata) != {"value"}:
                return False
            val_f = num_val(sdata["value"])
            if val_f is None:
                return False
            min_v = float(attrs.get("min", -1e6))
            max_v = float(attrs.get("max", 1e6))
            if not (min_v <= val_f <= max_v):
                return False
            call_data["value"] = val_f
        elif domain in ("select", "input_select"):
            if service != "select_option" or set(sdata) != {"option"}:
                return False
            opt = sdata["option"]
            options_list = attrs.get("options") or []
            if not isinstance(opt, str) or opt not in options_list:
                return False
            call_data["option"] = opt
        else:
            return False

        if eid in self.switching:
            return False
        self.switching.add(eid)
        try:
            await self.hass.services.async_call(domain, service, call_data, blocking=True)
            return True
        finally:
            self.switching.discard(eid)


async def _async_reload_entry(hass, entry):
    await hass.config_entries.async_reload(entry.entry_id)


async def async_migrate_entry(hass, config_entry):
    if config_entry.version < 2:
        old = dict(config_entry.data)
        visible = dict(old.get("visible") or {})
        control = list(old.get("control") or [])
        new_data = {
            **old,
            "access_mode": "custom",
            "allowed_entities": sorted(visible.keys()),
            "control_mode": "selected",
            "control_entities": sorted(control),
        }
        hass.config_entries.async_update_entry(config_entry, data=new_data, version=2)
    return True


async def async_setup(hass, config):
    view = PanelView(hass)
    hass.http.register_view(view)
    view.browser = BrowserView(view)
    hass.http.register_view(view.browser)
    hass.data[DOMAIN] = view
    return True


async def async_setup_entry(hass, entry):
    hass.data[DOMAIN].entries[entry.entry_id] = (entry, set())
    entry.async_on_unload(entry.add_update_listener(_async_reload_entry))
    return True


async def async_unload_entry(hass, entry):
    hass.data[DOMAIN].browser.tickets.pop(entry.entry_id, None)
    _, sockets = hass.data[DOMAIN].entries.pop(entry.entry_id)
    await asyncio.gather(*(ws.close() for ws in list(sockets)))
    return True
