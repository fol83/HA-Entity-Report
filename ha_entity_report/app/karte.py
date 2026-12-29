"""Berichte fürs Dashboard: Rechte der Benutzer, Freigaben und die Daten für die Karte."""
import json
import time

import ha
from daten import sichere_einstellungen

# Für Benutzer ohne Adminrechte: Anschriften und Fotos bleiben draußen
PRIVAT = ("briefkopf", "fotos")
OFFEN = {("GET", "/"), ("GET", "/api/sprache"), ("GET", "/api/karte"), ("GET", "/api/gesund")}
_benutzer = {"am": 0, "alle": {}}
_merk = {}


async def ist_admin(req):
    """Home Assistant schickt die Kennung des Benutzers mit. Ohne Kennung kommt der Aufruf vom System selbst."""
    i = req.headers.get("X-Remote-User-Id")
    if not i:
        return True
    alt = time.time() - _benutzer["am"]
    if alt > 300 or i not in _benutzer["alle"] and alt > 5:
        try:
            l = (await ha.frage({"type": "config/auth/list"}, zeit=10))[0]
            _benutzer.update(am=time.time(), alle={u["id"]: bool(u.get("is_active", True) and (u.get("is_owner") or "system-admin" in u.get("group_ids", []))) for u in l})
        except ha.HaFehler:
            if not _benutzer["alle"]:
                raise
    return _benutzer["alle"].get(i, False)


class Karten:
    def __init__(self, sp, en, vl):
        self.sp, self.en, self.vl = sp, en, vl

    def frei(self):
        da = {x["id"] for x in self.liste()}
        return [i for i in self.sp.e.get("karten_frei", []) if i in da]

    def liste(self):
        """Eigene Berichte und die Standardseiten, für die es Messgeräte gibt"""
        eigene = [{"id": e["id"], "name": e["name"], "std": False} for e in self.en.l if not e["id"].startswith("std-")]
        std = [{"id": f"std-{v['id'][13:]}", "name": v["name"], "std": True} for v in self.vl.liste() if v["id"].startswith("fertig-seite-") and not v["fehlt"] and any(self.sp.aktiv(t) for t in v["themen"])]
        return eigene + std

    def setze(self, ids):
        da = {x["id"] for x in self.liste()}
        self.sp.e["karten_frei"] = [i for i in dict.fromkeys(str(x) for x in ids or []) if i in da]
        sichere_einstellungen(self.sp.e)

    def feste(self):
        """Zeigt ein freigegebener Bericht Teile der Standardseiten? Nur dann darf die Karte deren Zahlen lesen."""
        return any(b["typ"] == "fest" for i in self.frei() for b in self.en.hole(i)["bausteine"])

    def darf(self, methode, pfad):
        """Was Benutzer ohne Adminrechte dürfen: lesen, und nur Freigegebenes"""
        if (methode, pfad) in OFFEN or methode == "GET" and pfad.startswith("/s/"):
            return True
        if methode == "GET" and pfad.startswith("/api/karte/"):
            return pfad[11:] in self.frei()
        return methode == "GET" and pfad in ("/api/auswertung", "/api/verbraucher") and self.feste()

    async def bericht(self, i, von, bis, admin, rechne, ergebnis):
        e = self.en.hole(i)
        l = [b for b in e["bausteine"] if admin or b["typ"] not in PRIVAT]
        k = (i, von, bis, admin, self.sp.heute(), json.dumps(l, sort_keys=True), json.dumps(self.sp.e, sort_keys=True, default=str))
        for x in [x for x, (t, _) in _merk.items() if time.time() - t > 300]:
            _merk.pop(x)
        if k not in _merk:
            werte = [(w["id"], w["kosten"]) for b in l for w in b["werte"]]
            D = {n: v for n, v in (await self.en.daten(list(dict.fromkeys(werte)), von, bis)).items() if n != "_A"}
            teile = await rechne(e, l, von, bis)
            _merk[k] = (time.time(), {"name": e["name"], "bausteine": l, "D": D, "teile": {**teile, "_k": ergebnis(e, von, bis, teile)}})
        return _merk[k][1]
