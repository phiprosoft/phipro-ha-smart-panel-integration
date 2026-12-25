"""PhiPro – lokal begrenzter HA-Zugang, ein Konfigurationseintrag je Tablet."""
import asyncio
import hashlib
import secrets
import time

from aiohttp import web, WSMsgType
from .browser import BrowserView, same_origin
from homeassistant.components.http import HomeAssistantView
from homeassistant.core import callback
from homeassistant.helpers import area_registry, device_registry, entity_registry

DOMAIN = "phipro_panel"
PREFIX = "/api/phipro_panel/v1"


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def binding(hass, eid):
    entry = entity_registry.async_get(hass).async_get(eid)
    state = hass.states.get(eid)
    if (not entry or not state or entry.disabled_by or entry.hidden_by or entry.entity_category
            or entry.platform == "group" or "entity_id" in state.attributes
            or eid.partition(".")[0] not in ("light", "sensor", "binary_sensor")
            or eid in ("light.all", "light.none")):
        return None
    return entry.id


def state_row(hass, data, eid):
    if not data["visible"].get(eid) or binding(hass, eid) != data["visible"][eid]:
        return None
    state = hass.states.get(eid)
    attrs = {key: state.attributes[key] for key in
             ("friendly_name", "unit_of_measurement", "device_class", "state_class")
             if isinstance(state.attributes.get(key), str)}
    attrs["phipro_control"] = eid in data["control"]
    return {"entity_id": eid, "state": state.state, "attributes": attrs,
            "last_reported": state.last_reported.isoformat()}


def catalog(hass, data):
    areas, devices, entries, states = {}, {}, [], []
    for eid, key in data["visible"].items():
        row = state_row(hass, data, eid)
        if row is None:
            continue
        states.append(row)
        entry = entity_registry.async_get(hass).async_get(eid)
        device = device_registry.async_get(hass).async_get(entry.device_id) if entry.device_id else None
        area_id = entry.area_id or (device.area_id if device else None)
        area = area_registry.async_get(hass).async_get_area(area_id) if area_id else None
        if area:
            areas[area.id] = {"area_id": area.id, "name": area.name}
        if device:
            devices[device.id] = {"id": device.id, "name": device.name_by_user or device.name}
        entries.append({"id": key, "entity_id": eid, "device_id": entry.device_id, "area_id": area_id})
    return {"config/area_registry/list": list(areas.values()),
            "config/device_registry/list": list(devices.values()),
            "config/entity_registry/list": entries, "get_states": states}


class PanelView(HomeAssistantView):
    url = PREFIX + "/{action}"
    name = "api:phipro_panel:v1"
    # Separate Geräteidentität. Kein HA-Benutzer und keine HA-Sitzung.
    requires_auth = False

    def __init__(self, hass):
        self.hass = hass
        self.entries = {}
        self.switching = set()

    def authenticate(self, request, pairing=False, *, browser=False):
        if not request.secure or request.query_string or (not same_origin(request) if browser else "Origin" in request.headers):
            raise web.HTTPForbidden()
        values = request.headers.getall("X-PhiPro", [])
        if len(values) != 1 or not values[0].startswith("pp1_" if pairing else "pt1_"):
            raise web.HTTPUnauthorized()
        hashed = digest(values[0])
        for entry, sockets in self.entries.values():
            if entry.data.get('browser', False) is not browser:
                continue
            if secrets.compare_digest(entry.data.get("pair" if pairing else "token", ""), hashed):
                if not (pairing or browser) or time.time() < entry.data.get("until", 0):
                    return entry, sockets
        raise web.HTTPUnauthorized()

    async def post(self, request, action):
        if action != "pair" or request.can_read_body:
            raise web.HTTPForbidden()
        entry, _ = self.authenticate(request, True)
        token = "pt1_" + secrets.token_urlsafe(32)
        # Keine Unterbrechung zwischen Prüfung und Verbrauch des Codes.
        self.hass.config_entries.async_update_entry(entry, data={
            "visible": entry.data["visible"], "control": entry.data["control"], "token": digest(token)})
        return web.Response(text=token, headers={"Cache-Control": "no-store"})

    async def get(self, request, action):
        entry, sockets = self.authenticate(request)
        if action == "status":
            return web.json_response({"version": 1})
        if action != "websocket":
            raise web.HTTPForbidden()
        ws = web.WebSocketResponse(heartbeat=25, max_msg_size=4096, compress=False)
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

        def active():
            current = self.entries.get(entry.entry_id)
            return current is not None and ws in current[1] and entry.data is data

        async def change(eid):
            if active() and not ws.closed:
                row = state_row(hass, data, eid)
                if row is None:
                    await ws.close()
                    return
                await ws.send_json({"id": 1, "type": "event", "event": {"data": {
                    "entity_id": eid, "new_state": row}}})

        @callback
        def changed(event):
            eid = event.data.get("entity_id")
            if eid in data["visible"]:
                hass.async_create_task(change(eid))

        @callback
        def registry_changed(event):
            if any(event.data.get(k) in data["visible"] for k in ("entity_id", "old_entity_id")):
                hass.async_create_task(ws.close())

        @callback
        def visible_sensor(event_data):
            eid = event_data.get("entity_id")
            return eid in data["visible"] and eid.startswith(("sensor.", "binary_sensor."))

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
                        subscribed.add(number)
                        ok = True
                elif kind in ("config/area_registry/list", "config/device_registry/list",
                              "config/entity_registry/list", "get_states"):
                    result = catalog(hass, data)[kind]
                    ok = True
                elif kind == "call_service" and subscribed == {1, 2}:
                    ok = await self.switch(data, body)
                if active():
                    await ws.send_json({"type": "result", "id": number, "success": ok, "result": result})
        finally:
            for unsubscribe in remove:
                unsubscribe()

    async def switch(self, data, body):
        target = body.get("target")
        if (set(body) != {"id", "type", "domain", "service", "target"} or
                body["domain"] != "light" or body["service"] not in ("turn_on", "turn_off")
                or not isinstance(target, dict) or set(target) != {"entity_id"}):
            return False
        eid = target["entity_id"]
        if not isinstance(eid, str) or not eid.startswith("light.") or eid not in data["control"]:
            return False
        row = state_row(self.hass, data, eid)
        if not row or row["state"] != ("off" if body["service"] == "turn_on" else "on"):
            return False
        if eid in self.switching:
            return False
        self.switching.add(eid)
        try:
            await self.hass.services.async_call("light", body["service"], {"entity_id": eid}, blocking=True)
            return True
        finally:
            self.switching.discard(eid)


async def async_setup(hass, config):
    view = PanelView(hass)
    hass.http.register_view(view)
    view.browser = BrowserView(view)
    hass.http.register_view(view.browser)
    hass.data[DOMAIN] = view
    return True


async def async_setup_entry(hass, entry):
    hass.data[DOMAIN].entries[entry.entry_id] = (entry, set())
    return True


async def async_unload_entry(hass, entry):
    hass.data[DOMAIN].browser.tickets.pop(entry.entry_id, None)
    _, sockets = hass.data[DOMAIN].entries.pop(entry.entry_id)
    await asyncio.gather(*(ws.close() for ws in list(sockets)))
    return True
