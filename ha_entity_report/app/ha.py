"""Verbindung zu Home Assistant über den WebSocket (Supervisor-Zugang der App)."""
import asyncio
import json
import os
import re
import time

import aiohttp

URL = os.environ.get("HA_WS", "ws://supervisor/core/websocket")
TOKEN = os.environ.get("SUPERVISOR_TOKEN", "")


class HaFehler(Exception):
    pass


EIGENE = re.compile(r"(homeassistant/sensor/)?auswertungen(_[a-z0-9_]+)?/")


def schutz(b):
    """Entfernen darf die App nur, was sie selbst angelegt hat. Entitäten, Geräte und Verläufe aus Home Assistant bleiben immer."""
    t, d = str(b.get("type", "")), b.get("service_data") or {}
    fremd = re.search(r"remove|delete|purge", t) and t != "lovelace/dashboards/delete"
    fremd = fremd or t == "recorder/clear_statistics" and not all(str(x).startswith("auswertungen:") for x in b.get("statistic_ids", []))
    fremd = fremd or t == "call_service" and b.get("domain") == "mqtt" and not EIGENE.match(str(d.get("topic", "")))
    fremd = fremd or t == "call_service" and re.search(r"remove|delete|purge|clear", str(b.get("service", "")))
    if fremd:
        raise HaFehler("Das hat die App nicht angelegt, deshalb bleibt es unverändert.")


LESEND = re.compile(r"get_\w+|energy/get_prefs|(config|recorder|lovelace)/.*list\w*|recorder/statistics_during_period|history/history_during_period")
# Verzeichnisse ändern sich selten, viele Seiten fragen sie aber mehrmals hintereinander ab
VERZEICHNIS = re.compile(r"get_config|energy/get_prefs|config/\w+_registry/list|recorder/list_statistic_ids")
MERKEN = 20
_merk, _ruhe = {}, 0


class Getrennt(Exception):
    pass


class Leitung:
    """Eine dauerhafte Verbindung für alle Anfragen. Mehrere dürfen gleichzeitig laufen, die Nummer ordnet die Antwort zu."""

    def __init__(self):
        self.sperre, self.ws, self.s, self.leser, self.nr, self.offen = asyncio.Lock(), None, None, None, 0, {}

    async def verbinde(self):
        async with self.sperre:
            if self.ws and not self.ws.closed and not self.leser.done():
                return
            await self.schliesse()
            self.s = aiohttp.ClientSession()
            try:
                ws = await self.s.ws_connect(URL, max_msg_size=0, heartbeat=30)
                await ws.receive_json()
                await ws.send_json({"type": "auth", "access_token": TOKEN})
                if (await ws.receive_json()).get("type") != "auth_ok":
                    raise HaFehler("Home Assistant hat die Anmeldung der App abgelehnt.")
            except BaseException:
                await self.s.close()
                self.s = None
                raise
            self.ws, self.nr, self.offen = ws, 0, {}
            self.leser = asyncio.create_task(self.lies(ws, self.offen))

    async def lies(self, ws, offen):
        try:
            async for m in ws:
                if m.type != aiohttp.WSMsgType.TEXT:
                    continue
                m = json.loads(m.data)
                f = offen.get(m.get("id")) if m.get("type") == "result" else None
                if f and not f.done():
                    if m.get("success"):
                        f.set_result(m["result"])
                    else:
                        f.set_exception(HaFehler((m.get("error") or {}).get("message", "Home Assistant meldet einen Fehler.")))
        finally:
            for f in offen.values():
                if not f.done():
                    f.set_exception(Getrennt())

    async def schicke(self, befehle):
        await self.verbinde()
        ws, offen, meine = self.ws, self.offen, {}
        try:
            for b in befehle:
                self.nr += 1
                meine[self.nr] = offen[self.nr] = asyncio.get_running_loop().create_future()
                await ws.send_json({**b, "id": self.nr})
            return await asyncio.gather(*meine.values())
        except ConnectionError as e:  # beim Senden schon getrennt
            raise Getrennt from e
        finally:
            for i, f in meine.items():
                offen.pop(i, None)
                if f.done() and not f.cancelled():
                    f.exception()  # gilt als abgeholt
                else:
                    f.cancel()

    async def schliesse(self):
        if self.leser:
            self.leser.cancel()
        if self.ws:
            await self.ws.close()
        if self.s:
            await self.s.close()
        self.ws = self.s = self.leser = None


_leitung = (None, None)


def _hole_leitung():
    global _leitung
    loop = asyncio.get_running_loop()
    if _leitung[0] is not loop:
        _leitung = (loop, Leitung())
    return _leitung[1]


async def schliesse():
    await _hole_leitung().schliesse()


def vergiss():
    """Gemerkte Verzeichnisse verwerfen, zum Beispiel wenn der Nutzer neu laden lässt"""
    _merk.clear()


async def frage(*befehle, zeit=120):
    """Schickt mehrere Befehle auf einmal und liefert die Ergebnisse in derselben Reihenfolge."""
    global _ruhe
    for b in befehle:
        schutz(b)
    if not befehle:
        return []
    nur_lesen = all(LESEND.fullmatch(b["type"]) for b in befehle)
    try:
        async with asyncio.timeout(zeit):
            try:
                return await _hole_leitung().schicke(befehle)
            except Getrennt:
                if not nur_lesen:  # Ob Home Assistant es noch ausgeführt hat, ist offen. Nichts doppelt schicken
                    raise
                return await _hole_leitung().schicke(befehle)
    except (aiohttp.ClientError, Getrennt, TimeoutError, TypeError, ValueError, OSError) as e:
        raise HaFehler("Home Assistant antwortet gerade nicht. Versuch es gleich noch einmal.") from e
    finally:
        if not nur_lesen:  # Home Assistant braucht nach einer Änderung einen Moment, bis die Verzeichnisse stimmen
            vergiss()
            _ruhe = time.monotonic() + 5


async def lies(*befehle, zeit=120):
    """Wie frage, Verzeichnisse kommen aber für kurze Zeit aus dem Gedächtnis. Das Ergebnis nicht verändern."""
    k = [json.dumps(b, sort_keys=True) if VERZEICHNIS.fullmatch(b["type"]) else None for b in befehle]
    start = time.monotonic()
    aus = {n: _merk[x][1] for n, x in enumerate(k) if x in _merk and _merk[x][0] > start}
    fehlt = [n for n in range(len(befehle)) if n not in aus]
    for n, r in zip(fehlt, await frage(*[befehle[n] for n in fehlt], zeit=zeit)):
        aus[n] = r
        if k[n] and start >= _ruhe:
            _merk[k[n]] = (time.monotonic() + MERKEN, r)
    return [aus[n] for n in range(len(befehle))]
