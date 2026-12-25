"""Zeitlich begrenzter A26-Browserzugang für das isolierte TLS-Labor."""
from datetime import datetime, timezone
from pathlib import Path
import secrets
import time

from aiohttp import web
from homeassistant.components.http import HomeAssistantView

HEADERS = {"Cache-Control": "no-store", "Referrer-Policy": "no-referrer",
           "X-Content-Type-Options": "nosniff",
           "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"}
ASSETS = {"panel": "text/html", "calm.js": "text/javascript", "panel.js": "text/javascript", "panel.css": "text/css"}


def same_origin(request):
    return (request.secure and not request.query_string
            and request.headers.getall("Origin", []) == ["https://" + request.host]
            and request.headers.get("Sec-Fetch-Site") == "same-origin"
            and request.content_type == "application/json")


def fresh(row):
    try:
        age = (datetime.now(timezone.utc) - datetime.fromisoformat(row["last_reported"])).total_seconds()
        return 0 <= age < 900
    except (ValueError, KeyError, TypeError):
        return False


class BrowserView(HomeAssistantView):
    url = "/api/phipro_panel/browser/{action}"
    name = "api:phipro_panel:browser"
    requires_auth = False

    def __init__(self, panel):
        self.panel = panel
        self.tickets = {}

    async def get(self, request, action):
        if not request.secure or request.query_string or action not in ASSETS:
            raise web.HTTPForbidden()
        path = Path(__file__).with_name("panel.html" if action == "panel" else action)
        body = await self.panel.hass.async_add_executor_job(path.read_bytes)
        return web.Response(body=body, content_type=ASSETS[action], charset="utf-8", headers=HEADERS)

    async def post(self, request, action):
        from . import catalog, digest, is_entity_controllable, resolve_policy, state_row
        if not same_origin(request) or action not in ("pair", "read", "switch", "leave"):
            raise web.HTTPForbidden()
        if not request.content_length or request.content_length > 1024:
            raise web.HTTPBadRequest()
        try:
            body = await request.json()
        except ValueError:
            raise web.HTTPBadRequest() from None
        if not isinstance(body, dict):
            raise web.HTTPBadRequest()
        entry, _ = self.panel.authenticate(request, action == "pair", browser=True)
        data = entry.data
        eid = entry.entry_id
        update = self.panel.hass.config_entries.async_update_entry
        if action == "pair" and not body:
            token = "pt1_" + secrets.token_urlsafe(32)
            new_data = {k: v for k, v in data.items() if k not in ("pair",)}
            new_data.update({"browser": True, "token": digest(token), "until": time.time() + 900})
            update(entry, data=new_data)
            return web.json_response({"token": token}, headers=HEADERS)
        if action == "leave" and not body:
            self.tickets.pop(eid, None)
            update(entry, data={**data, "token": "", "until": 0})
            return web.json_response({}, headers=HEADERS)
        if action == "read" and not body:
            rows, allowed = [], {}
            pol = resolve_policy(entry)
            visible = catalog(self.panel.hass, entry)
            names = {area["area_id"]: area["name"] for area in visible["config/area_registry/list"]}
            areas = {item["entity_id"]: item["area_id"] for item in visible["config/entity_registry/list"]}
            for row in visible["get_states"]:
                key = row["entity_id"]
                area = areas.get(key)
                if area in names:
                    row["area"] = {"id": area, "name": names[area]}
                row["fresh"] = fresh(row)
                can_ctrl = (
                    key in pol["control"] if pol["mode"] == "legacy"
                    else is_entity_controllable(self.panel.hass, pol, key)
                )
                if (row["fresh"] and key.startswith("light.") and can_ctrl
                        and row["state"] in ("on", "off")):
                    allowed[key] = (row["state"], row["last_reported"])
                rows.append(row)
            ticket = secrets.token_urlsafe(24)
            self.tickets[eid] = (ticket, time.monotonic() + 5, allowed)
            return web.json_response({"ticket": ticket, "rows": rows}, headers=HEADERS)
        if action == "switch" and set(body) == {"ticket", "entity"}:
            last = self.tickets.pop(eid, None)
            key = body["entity"]
            if (last and last[0] == body["ticket"] and time.monotonic() < last[1]
                    and isinstance(key, str) and key in last[2]):
                row = state_row(self.panel.hass, entry, key)
                if row and fresh(row) and (row["state"], row["last_reported"]) == last[2][key]:
                    ok = await self.panel.switch(entry, {
                        "id": 1, "type": "call_service", "domain": "light",
                        "service": "turn_on" if row["state"] == "off" else "turn_off",
                        "target": {"entity_id": key}})
                    if ok:
                        return web.json_response({}, headers=HEADERS)
        raise web.HTTPForbidden()
