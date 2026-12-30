"""Messstellen im Haus: welcher Zähler hinter welchem sitzt. Damit nichts doppelt gezählt wird."""
import json
import os
import re
import secrets
import time
from calendar import monthrange
from datetime import date, datetime, timedelta
from pathlib import Path

import ha
from daten import AKKU, OFEN
from zaehler import Falsch

MEDIEN = {"strom": ("Strom", "kWh"), "wasser": ("Wasser", "m³"), "gas": ("Gas", "m³")}
PREFS = {"strom": "device_consumption", "wasser": "device_consumption_water"}
WURZEL = "netz"
# Zugeordnete Messgeräte, die selbst Verbraucher sind: beim Strom nur als Angebot, sie sitzen oft schon als eigenes Gerät im Energie-Dashboard
MOEGLICH = {"pkw": "Ladestrom", "wp_strom": "Wärmepumpe", **{o: f"Elektroheizung {i}" for i, o in enumerate(OFEN, 1)}}
EIGENE = {"strom": {}, "wasser": {"garten": "Gartenwasser"}, "gas": {}}
VERTEILER = re.compile(r"stromkreis|unterverteil|\buv\b|verteil|sicherung|zuleitung|\bphase|\bfi\b|circuit|breaker|abgang|hauptleitung", re.I)
LICHT, DOSE = re.compile(r"licht|lampe|leuchte|spots|light|lamp", re.I), re.compile(r"steckdose|outlet|socket", re.I)
FUELL = {"energie", "energy", "verbrauch", "strom", "stromkreis", "zähler", "total", "gesamt", "power", "consumption", "der", "die", "das", "und", "sly", "shelly", "plug", "steckdose", "wasser", "gas", "unterverteilung", "sicherung", "circuit"}


def konf(sp, m):
    c = sp.e.setdefault("topologie", {}).setdefault(m, {})
    for k, v in (("eltern", {}), ("extra", []), ("weg", []), ("knoten", []), ("namen", {})):
        c.setdefault(k, v)
    return c


def struktur(sp, prefs, m="strom"):
    """{Kennung: (Name, Eltern oder "")} aus Energie-Dashboard, zugeordneten Messgeräten und eigenen Angaben"""
    c, q = konf(sp, m), sp.quellen()
    fn = lambda i: (sp.S.get(i, {}).get("attributes") or {}).get("friendly_name") or i
    haupt = {q.get(k) for k in ("strom", "einspeisung", "pv", "pv2", "pv3", "wasser", "gas", *(f"{a}_{x}" for a in AKKU for x in ("ein", "aus")))} - {None, ""}
    l = {}
    for x in (prefs or {}).get(PREFS.get(m, ""), []) or []:
        l[x["stat_consumption"]] = (x.get("name") or fn(x["stat_consumption"]), x.get("included_in_stat") or "")
    for k, n in EIGENE[m].items():
        if q.get(k):
            l.setdefault(q[k], (n, ""))
    for i in c["extra"]:
        l.setdefault(i, (fn(i), ""))
    for v in c["knoten"]:
        l[v["id"]] = (v["name"], "")
    l = {i: v for i, v in l.items() if i not in c["weg"] and i not in haupt}
    aus = {i: (c["namen"].get(i) or n, c["eltern"][i] if i in c["eltern"] else e) for i, (n, e) in l.items()}
    for i in list(aus):  # Unbekanntes und Kreise hängen am Hauptzähler
        n, e = aus[i]
        weg, x = {i}, e if e in aus else ""
        while x:
            if x in weg:
                e = ""
                break
            weg.add(x)
            x = aus[x][1] if aus[x][1] in aus else ""
        aus[i] = (n, e if e in aus else "")
    return aus


def kinder(s):
    k = {}
    for i, (_, e) in s.items():
        k.setdefault(e, []).append(i)
    return k


def rest(s, w):
    """{Kennung: Verbrauch, der nicht schon bei einem nachgelagerten Zähler steht}"""
    k = kinder(s)
    def ges(i):
        return sum(ges(x) for x in k.get(i, [])) if i[:2] == "v:" else w.get(i) or 0
    return {i: ges(i) - sum(ges(x) for x in k.get(i, [])) for i in s}, {i: ges(i) for i in s}


# Home Assistant rechnet lange Zeiträume jedes Mal aus Stundenwerten zusammen. Abgeschlossene Monate merkt sich die App deshalb.
MERK = Path(os.environ.get("DATA_DIR", "/data")) / "monatswerte.json"
HALTBAR, KURZ, KLEIN = 30 * 86400, 300, {}
_monate = None


def _merk():
    global _monate
    if _monate is None:
        try:
            _monate = json.loads(MERK.read_text("utf-8"))
        except (OSError, ValueError):
            _monate = {}
    return _monate


async def _hole(sp, ids, abschnitte, stufe):
    iso = lambda d: datetime(d.year, d.month, d.day, tzinfo=sp.tz).isoformat()
    r = await ha.frage(*({"type": "recorder/statistics_during_period", "start_time": iso(a), "end_time": iso(b + timedelta(1)), "statistic_ids": i, "period": stufe, "types": ["change"], "units": {"energy": "kWh", "volume": "m³"}} for (a, b), i in zip(abschnitte, ids)))
    return [{k: {x["start"]: max(0, x.get("change") or 0) for x in t.get(k, [])} for k in i} for t, i in zip(r, ids)]


async def werte(sp, ids, von, bis):
    """{Kennung: {Zeitabschnitt: Menge}}"""
    heute = sp.heute()
    bis = min(bis, heute)
    if not ids or von > bis:
        return {i: {} for i in ids}
    jetzt, M, aus = time.time(), _merk(), {i: {} for i in ids}
    for k in [k for k, v in KLEIN.items() if v[0] < jetzt]:
        del KLEIN[k]
    teile, d = [], von
    if (bis - von).days < 93:
        teile = [(von, bis)]
    while not teile or teile[-1][1] < bis:
        e = min(bis, date(d.year, d.month, monthrange(d.year, d.month)[1]))
        teile.append((d, e))
        d = e + timedelta(1)
    lang, holen = (bis - von).days >= 93, []
    for a, e in teile:
        fest = lang and a.day == 1 and (e + timedelta(1)).day == 1 and (heute - e).days > 2
        kn, fehlt = f"{a}_{e}", []
        for i in ids:
            v = M.get(kn, {}).get(i) if fest else KLEIN.get((kn, i))
            if v and v[0] > jetzt:
                aus[i].update(v[1])
            else:
                fehlt.append(i)
        if fehlt:
            holen.append(((a, e), fehlt, fest, kn))
    neu = False
    for n in range(0, len(holen), 3):  # höchstens drei Monate auf einmal, damit Home Assistant flüssig bleibt
        h = holen[n:n + 3]
        for (_, l, fest, kn), r in zip(h, await _hole(sp, [x[1] for x in h], [x[0] for x in h], "month" if lang else "day")):
            for i in l:
                aus[i].update(r[i])
                if fest and not i.startswith("auswertungen:"):  # eigene Ablesungen können sich nachträglich ändern
                    M.setdefault(kn, {})[i] = [jetzt + HALTBAR, r[i]]
                    neu = True
                else:
                    KLEIN[(kn, i)] = (jetzt + (KURZ if not i.startswith("auswertungen:") else 5), r[i])
    if neu:
        for k in [k for k, v in M.items() if all(x[0] < jetzt for x in v.values())]:
            del M[k]
        ablage = MERK.with_suffix(".neu")
        ablage.write_text(json.dumps(M), "utf-8")
        ablage.replace(MERK)
    return aus


async def vorladen(sp):
    """Nach dem Start im Hintergrund: die Monate dieses Jahres, damit die Seiten gleich da sind"""
    await sp.lade()
    h = sp.heute()
    try:
        prefs = (await ha.frage({"type": "energy/get_prefs"}))[0]
    except ha.HaFehler:
        prefs = {}
    for m in MEDIEN:
        await werte(sp, [i for i in struktur(sp, prefs, m) if i[:2] != "v:"], date(h.year, 1, 1), h)


_reg = (0, None)


async def register():
    """Energie-Dashboard, Geräte, Entitäten, Bereiche, Statistiken. Beim Ziehen kommt die Seite oft hintereinander, deshalb kurz gemerkt"""
    global _reg
    if _reg[0] > time.time():
        return _reg[1]
    q = [*({"type": f"config/{x}_registry/list"} for x in ("device", "entity", "area")), {"type": "recorder/list_statistic_ids"}]
    try:
        r = await ha.frage({"type": "energy/get_prefs"}, *q)
    except ha.HaFehler:  # Energie-Dashboard noch nicht eingerichtet
        r = [{}, *await ha.frage(*q)]
    _reg = (time.time() + 60, r)
    return r


def worte(t):
    return {w for w in re.split(r"[^a-zäöüß0-9]+", t.lower()) if len(w) > 2 or w in ("eg", "og", "kg", "ug", "dg")} - FUELL


def vorschlaege(s, W, ber):
    """Welcher Zähler könnte hinter welchem sitzen? Nach Namen und Bereich, geprüft an den Messwerten"""
    k, aus = kinder(s), []
    nach = lambda i: {i, *(y for x in k.get(i, []) for y in nach(x))}
    kandidaten = [i for i in s if i[:2] != "v:" and (VERTEILER.search(s[i][0]) or k.get(i))]
    for i, (n, e) in s.items():
        if e or i[:2] == "v:" or not W.get(i) or sum(W[i].values()) < 0.05:
            continue
        gut = []
        for p in kandidaten:
            if p in nach(i) or p == i or not W.get(p) or VERTEILER.search(n) and not VERTEILER.search(s[p][0]):
                continue
            if any(v > W[p].get(t, 0) * 1.03 + 0.05 for t, v in W[i].items()):
                continue  # kann nicht dahinter sitzen, hat zeitweise mehr verbraucht
            gleich, ort = worte(n) & worte(s[p][0]), bool(ber.get(i)) and ber.get(i) == ber.get(p)
            raum = gleich - {"eg", "og", "kg", "ug", "dg"}
            if VERTEILER.search(n) and not raum or LICHT.search(n) and DOSE.search(s[p][0]) or DOSE.search(n) and LICHT.search(s[p][0]):
                continue  # Kreise sitzen nebeneinander, Licht und Steckdosen meist an eigenen Sicherungen
            punkte = 3 * len(raum) + 2 * ort + len(gleich & {"eg", "og", "kg", "ug", "dg"})
            if punkte >= 3:
                gut.append((punkte, -sum(W[p].values()), p, "Name und Bereich passen" if ort and gleich else "der Name passt" if gleich else "gleicher Bereich"))
        if gut:
            b = max(gut)
            aus.append({"id": i, "an": b[2], "grund": b[3]})
    return aus


async def daten(sp, m, von, bis):
    if m not in MEDIEN:
        raise Falsch("Dieses Medium gibt es nicht.")
    await sp.lade()
    prefs, dev, ent, area, stat = await register()
    s = struktur(sp, prefs, m)
    d, a, en = {x["id"]: x for x in dev}, {x["area_id"]: x["name"] for x in area}, {x["entity_id"]: x for x in ent}
    ber = {i: a.get(en.get(i, {}).get("area_id") or d.get(en.get(i, {}).get("device_id"), {}).get("area_id"), "") for i in s}
    W = await werte(sp, [i for i in s if i[:2] != "v:"], von, bis)
    w = {i: sum(x.values()) for i, x in W.items()}
    re_, ges = rest(s, w)
    A = sp.auswertung(von, bis)["summe"]
    haupt = {"strom": A.get("last_kwh") or A.get("strom_kwh"), "wasser": A.get("wasser_m3"), "gas": A.get("gas_m3")}[m]
    k = kinder(s)
    oben = sum(ges[i] for i in k.get("", []))
    quellen = [{"name": n, "wert": round(A[f], 3), "farbe": f_} for n, f, f_ in {"strom": [("Netz", "strom_kwh", "strom"), ("Solarstrom, selbst genutzt", "eigen_kwh", "pv")], "wasser": [("Wasserwerk", "wasser_m3", "wasser")], "gas": [("Gasnetz", "gas_m3", "gas")]}[m] if A.get(f)]
    klasse = {"strom": "energy"}.get(m, "volume")
    knoten = [{"id": i, "name": n, "eltern": e, "bereich": ber[i], "wert": round(ges[i], 3), "rest": round(max(0, re_[i]), 3), "mehr": bool(k.get(i)) and i[:2] != "v:" and re_[i] < -0.03 * ges[i] - 0.05, "verteiler": i[:2] == "v:", "fehlt": i[:2] != "v:" and not W.get(i)} for i, (n, e) in s.items()]
    return {"medium": m, "name": MEDIEN[m][0], "einheit": MEDIEN[m][1], "haupt": round(haupt, 3) if haupt is not None else None, "quellen": quellen, "summe": round(oben, 3), "rest": round(max(0, (haupt or 0) - oben), 3), "mehr": haupt is not None and oben > haupt * 1.03 + 0.05, "knoten": sorted(knoten, key=lambda x: -x["wert"]),
            "vorschlaege": vorschlaege(s, W, ber), "doppelt": round(sum(ges[i] for i, (_, e) in s.items() if e and i[:2] != "v:"), 3), "moeglich": [{"id": sp.quellen()[k], "name": n} for k, n in MOEGLICH.items() if sp.quellen().get(k) and sp.quellen()[k] not in s] if m == "strom" else [], "eigen": bool(any(konf(sp, m).values())), "wahl": [x["statistic_id"] for x in stat if x.get("has_sum") and x.get("unit_class") == klasse and x["statistic_id"] not in s]}


def aendere(sp, b):
    """Eine oder mehrere Änderungen: [{op, id, an, name}]"""
    m = b.get("medium")
    if m not in MEDIEN:
        raise Falsch("Dieses Medium gibt es nicht.")
    c = konf(sp, m)
    da = lambda i: re.fullmatch(r"(v:[0-9a-f]{6}|[a-z0-9_]+[.:][a-z0-9_]+)", str(i or ""))
    for x in (b.get("schritte") or [])[:200]:
        i, op = str(x.get("id") or ""), x.get("op")
        if op == "zurueck":
            sp.e["topologie"][m] = {}
            c = konf(sp, m)
        elif op == "verteiler":
            n = str(x.get("name") or "").strip()[:60]
            if not n:
                raise Falsch("Bitte gib einen Namen ein, zum Beispiel „Unterverteilung OG“.")
            i = f"v:{secrets.token_hex(3)}"
            c["knoten"].append({"id": i, "name": n})
            c["eltern"][i] = x["an"] if da(x.get("an")) else ""
        elif not da(i):
            raise Falsch("Diesen Zähler gibt es nicht.")
        elif op == "haenge":
            if x.get("an") == i:
                raise Falsch("Ein Zähler kann nicht hinter sich selbst sitzen.")
            c["eltern"][i] = x["an"] if da(x.get("an")) else ""
        elif op == "dazu":
            c["weg"] = [y for y in c["weg"] if y != i]
            c["extra"] = [*[y for y in c["extra"] if y != i], i][:200]
            if da(x.get("an")):
                c["eltern"][i] = x["an"]
        elif op == "weg":
            for y, e in list(c["eltern"].items()):  # was dahinter hing, rückt eine Stufe hoch
                if e == i:
                    c["eltern"][y] = c["eltern"].get(i, "")
            c["eltern"].pop(i, None)
            c["knoten"] = [y for y in c["knoten"] if y["id"] != i]
            if i[:2] != "v:":
                c["extra"] = [y for y in c["extra"] if y != i]
                c["weg"] = [*[y for y in c["weg"] if y != i], i]
        elif op == "name":
            n = str(x.get("name") or "").strip()[:60]
            v = next((y for y in c["knoten"] if y["id"] == i), None)
            if v and n:
                v["name"] = n
            elif n:
                c["namen"][i] = n
            else:
                c["namen"].pop(i, None)


async def eltern(sp, m="strom"):
    try:
        prefs = (await ha.frage({"type": "energy/get_prefs"}))[0] or {}
    except ha.HaFehler:
        prefs = {}
    return {i: e for i, (_, e) in struktur(sp, prefs, m).items() if e}
