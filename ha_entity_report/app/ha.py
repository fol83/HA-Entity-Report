"""Verbindung zu Home Assistant über den WebSocket (Supervisor-Zugang der App)."""
import asyncio
import os

import aiohttp

URL = os.environ.get("HA_WS", "ws://supervisor/core/websocket")
TOKEN = os.environ.get("SUPERVISOR_TOKEN", "")


class HaFehler(Exception):
    pass


async def frage(*befehle, zeit=120):
    """Schickt mehrere Befehle über eine Verbindung und liefert die Ergebnisse in derselben Reihenfolge."""
    try:
        async with asyncio.timeout(zeit), aiohttp.ClientSession() as s, s.ws_connect(URL, max_msg_size=0, heartbeat=30) as ws:
            await ws.receive_json()
            await ws.send_json({"type": "auth", "access_token": TOKEN})
            if (await ws.receive_json()).get("type") != "auth_ok":
                raise HaFehler("Home Assistant hat die Anmeldung der App abgelehnt.")
            for i, b in enumerate(befehle, 1):
                await ws.send_json({"id": i, **b})
            aus = {}
            while len(aus) < len(befehle):
                m = await ws.receive_json()
                if m.get("type") == "result":
                    if not m.get("success"):
                        raise HaFehler((m.get("error") or {}).get("message", "Home Assistant meldet einen Fehler."))
                    aus[m["id"]] = m["result"]
            return [aus[i] for i in range(1, len(befehle) + 1)]
    except (aiohttp.ClientError, TimeoutError, TypeError, OSError) as e:
        raise HaFehler("Home Assistant antwortet gerade nicht. Versuch es gleich noch einmal.") from e
