"""Auswertungen: Weboberfläche hinter Home Assistant Ingress."""
import asyncio
import json
import io
import base64
import hashlib
import logging
import os
import pathlib
import re
from datetime import date, datetime, timedelta

from aiohttp import web

import abrechnung
import analyse
import entitaeten
import geraete
import assistent
import baukasten
import entwurf as en
import entwurf_excel
import entwurf_pdf
import excel
import form
import grunddaten
import ha
import karte as karte_
import klima as klima_
import kosten as kosten_
import pdf
import plaene
import sicherung
import symbole
import vorschau as vorschau_
import texte
import topologie
import modern
import versprechen
import server_sonne
import sonne
import split
import split_ha
import sprache
import vorlagen
import vorschlag
import zaehler as zm
import bedarf
import einblick
import einrichten
import zuhause
from daten import AKKU, HEIZ, OFEN, PV, THEMEN, AB, ABSCHLAG, ENDE, MON, PREISE, TEXTE, Speicher, lade_einstellungen, sichere_einstellungen, zahl
from daten import datum as als_datum
from sprache import JETZT, T, zahl_lesen

log = logging.getLogger("auswertungen")
ORDNER = pathlib.Path(os.environ.get("BERICHTE", "/media/auswertungen"))
# Die Versionsnummer steht nur in config.yaml, im Image liegt eine Kopie neben server.py
VERSION = next((m[1] for f in (pathlib.Path(__file__).parent / "config.yaml", pathlib.Path(__file__).parent.parent / "config.yaml") if f.is_file() and (m := re.search(r'^version: "?([\w.-]+)', f.read_text("utf-8"), re.M))), "")
STATISCH = pathlib.Path(__file__).parent / "static"
# Die Adresse der Oberfläche hängt am Inhalt: Der Browser darf alles behalten und lädt nach einem Update trotzdem neu
DATEIEN = sorted(f for f in STATISCH.iterdir() if f.suffix in (".js", ".css"))
FEST = f"/s/{hashlib.sha256(b''.join(f.name.encode() + f.read_bytes() for f in DATEIEN)).hexdigest()[:12]}/"
ERLAUBT = os.environ.get("ERLAUBT", "172.30.32.2,127.0.0.1").split(",")
TYP = {"pdf": "application/pdf", "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}
BER = ["strom", "gas", "wasser", "pkw"]
sp = Speicher()
sp.zaehler = zm.Zaehler(sp)
sp.grund = gd = grunddaten.Grunddaten()
sp.kosten = ks = kosten_.Kosten()
sp.klima = kl = klima_.Klima(sp)
en_l = en.Entwuerfe(sp)
en_l.kosten, en_l.klima = ks, kl
vl = vorlagen.Vorlagen(en_l)
ka = karte_.Karten(sp, en_l, vl)
pl = plaene.Plaene(sp, sichere_einstellungen)
ez = einrichten.Einrichten(sp, en_l, gd, ks, vl, pl, lambda l: uebersetze(l))
BILD = asyncio.Lock()
R = web.RouteTableDef()


class Eingabe(Exception):
    pass


@web.middleware
async def rahmen(req, handler):
    if req.remote not in ERLAUBT and "*" not in ERLAUBT:
        return web.Response(status=403, text="Nur über Home Assistant erreichbar.")
    JETZT.set(app_sprache())
    form.auto(sp.e["optionen"]["privat"])
    try:
        req["admin"] = await karte_.ist_admin(req)
        if not req["admin"] and not ka.darf(req.method, req.path):
            return web.json_response({"error": "Dafür brauchst du Administratorrechte in Home Assistant. Freigegebene Berichte siehst du auf dem Dashboard."}, status=403)
        r = await handler(req)
    except web.HTTPException:
        raise
    except (Eingabe, zm.Falsch, modern.Falsch, sonne.Falsch, split.Falsch, sicherung.Falsch, ha.HaFehler) as e:
        return web.json_response({"error": str(e)}, status=502 if isinstance(e, ha.HaFehler) else 400)
    except Exception:
        log.exception("Fehler bei %s", req.path)
        return web.json_response({"error": "Das hat nicht geklappt. Einzelheiten stehen im Protokoll der App."}, status=500)
    if r.status not in (200, 206, 304) or "Cache-Control" not in r.headers:
        r.headers["Cache-Control"] = "private, max-age=31536000, immutable" if req.path.startswith(FEST) and r.status in (200, 206, 304) else "no-cache"
    r.headers["X-Content-Type-Options"] = "nosniff"
    return r


def app_sprache():
    """Sprache der Oberfläche: gewählt oder wie in Home Assistant"""
    s = sp.e.get("sprache") or sp.ha_sprache
    return s if s in sprache.SPRACHEN else "de" if s.startswith("de") or not s else "en"


def bericht_sprache(e=None):
    s = (e or {}).get("sprache") or sp.e.get("sprache_bericht")
    return s if s in sprache.SPRACHEN else app_sprache()


@R.get("/api/sprache")
async def sprache_lesen(req):
    if not sp.ha_sprache:
        try:
            sp.ha_sprache = (await ha.frage({"type": "get_config"}, zeit=10))[0].get("language") or "de"
        except ha.HaFehler:
            pass
    s = app_sprache()
    return web.json_response({"version": VERSION, "sprache": s, "sprachen": sprache.SPRACHEN, "woerter": sprache.woerter(s), "gewaehlt": sp.e.get("sprache", ""), "bericht": sp.e.get("sprache_bericht", "")})


@R.put("/api/sprache")
async def sprache_setzen(req):
    b = await req.json()
    for k, z in (("sprache", "sprache"), ("bericht", "sprache_bericht")):
        if k in b:
            sp.e[z] = b[k] if b[k] in sprache.SPRACHEN else ""
    sichere_einstellungen(sp.e)
    return web.json_response({"ok": True})


def spanne(q):
    v, b = als_datum(q.get("von")), als_datum(q.get("bis"))
    if not v or not b or v > b or (b - v).days > 3660:
        raise Eingabe("Der Zeitraum stimmt nicht. Das Ende muss nach dem Anfang liegen.")
    return v, b


def dateiname(e):
    return "".join(w.capitalize() for w in zm.slug(e["name"]).split("_"))[:50] + "-" + e["id"][:4]


def seiten():
    """Standardseiten, die der Nutzer selbst gestaltet hat"""
    return [e["id"][4:] for e in en_l.l if e["id"].startswith("std-")]


def einrichtung():
    """Was schon erledigt ist und ob der Assistent beim Öffnen von selbst erscheint"""
    q, P, t = sp.quellen(), sp.P, sp.e.get("themen")
    heiz = [k for k in HEIZ if t and k in t]
    ab = any((zahl(sp.S.get(i, {}).get("state"), 0) or 0) > 0 for i in ABSCHLAG.values())
    alle = {"strom": bool(sp.z.get("strom")) and P.jetzt["s_ap"] > 0, "heizung": bool(heiz) and all(any(x in q for x in HEIZ[k]) for k in heiz), "wasser": "wasser" in q and P.jetzt["w_ap"] > 0, "pkw": "pkw" in q, "pv": any(x in q for x in PV) and "einspeisung" in q and ("akku" not in (t or []) or any(f"{a}_aus" in q for a in AKKU)),
            "klima": bool(kl.raeume), "split": any(g["strom"] for g in split.geraete(sp)), "mieter": bool(gd.d["parteien"]), "kosten": bool(ks.l), "betrieb": any(x["art"] != "gebaeude" for x in ks.stellen), "zaehler": bool(sp.zaehler.l)}
    s = {k: v for k, v in alle.items() if ((k in t or k == "heizung" and heiz) if t is not None else k == "strom")}
    if t is None or {"strom", "gas", "wasser"} & set(t):
        s["abschlag"] = ab
    if t is None or {"pkw", "mieter"} & set(t):
        s["grunddaten"] = bool(gd.d["absender"]["name"] and gd.d["absender"]["ort"])
    s["bericht"] = any(not e["id"].startswith("std-") for e in en_l.l)
    return {"schritte": s, "neu": t is None and not alle["strom"] and not sp.e.get("eingerichtet") and not sp.zaehler.l, "karte": not sp.e.get("eingerichtet"), "zuhause": bool(sp.e.get("zuhause")), "zaehler": len(sp.zaehler.l), "hand": [{"id": z["id"], "name": z["name"]} for z in sp.zaehler.l], "buchungen": len(ks.l)}


@R.put("/api/themen")
async def themen_setzen(req):
    """Auswahl vom ersten Start. Abgewähltes wird nur ausgeblendet, gelöscht wird nichts."""
    l = (await req.json()).get("themen")
    if not isinstance(l, list) or not [x for x in THEMEN if x in l]:
        raise Eingabe("Wähl mindestens einen Punkt aus.")
    sp.e["themen"] = [x for x in THEMEN if x in l]
    sichere_einstellungen(sp.e)
    await sp.lade(True)
    return web.json_response({"ok": True})


def en_kurz():
    return [{"id": e["id"], "name": e["name"], "rubrik": e["rubrik"], "datei": dateiname(e), "symbol": symbole.symbol(e)} for e in en_l.l if not e["id"].startswith("std-")]


@R.get("/api/basis")
async def basis(req):
    await sp.lade("neu" in req.query)
    return web.json_response({"heute": sp.heute().isoformat(), "anfang": sp.anfang.isoformat(), "erst": {k: v.isoformat() for k, v in sp.erst.items()}, "stand": sp.stand, "kennzeichen": sp.text("kennzeichen"), "sprachen": sprache.SPRACHEN, "einrichtung": einrichtung(), "themen": sp.e.get("themen"), "weg": sp.weg(), "parteien": [{"id": p["id"], "name": p["name"]} for p in gd.d["parteien"]], "raeume": len(kl.raeume), "entwuerfe": en_kurz(), "seiten": seiten(), "ausgeblendet": sp.e.get("ausgeblendet", []), "symbole": symbole.ZEICHEN, "optionen": sp.e["optionen"], "aenderungen": len(ez.uebrig())})


AUSBLENDBAR = ("uebersicht", "strom", "pv", "heizung", "gas", "wasser", "pkw", "klima", "kosten")


@R.put("/api/ausgeblendet")
async def ausgeblendet(req):
    """Standardauswertung aus dem Menü nehmen oder zurückholen. Messwerte und Einstellungen bleiben"""
    b = await req.json()
    if b.get("seite") not in AUSBLENDBAR:
        raise Eingabe("Diese Seite gibt es nicht.")
    l = [x for x in sp.e.get("ausgeblendet", []) if x != b["seite"]] + ([b["seite"]] if b.get("weg") else [])
    sp.e["ausgeblendet"] = l
    sichere_einstellungen(sp.e)
    return web.json_response({"ausgeblendet": l})


# Feste Messgeräte, die neben den Zählern von Hand in der Zählerauswertung stehen
MESSER = {"strom": ("strom_kwh", "Netzbezug", "kWh", "strom", "bolt"), "einspeisung": ("einsp_kwh", "Einspeisung", "kWh", "pv", "sonne"), "pv": ("pv_kwh", "Solarstrom", "kWh", "pv", "sonne"), "gas": ("gas_m3", "Gas", "m³", "gas", "gas"), "wasser": ("wasser_m3", "Wasser", "m³", "wasser", "wasser"), "garten": ("garten_m3", "Gartenwasser", "m³", "wasser", "wasser"), "pkw": ("pkw_kwh", "Ladestrom", "kWh", "pkw", "auto")}


@R.get("/api/zaehlerwerte")
async def zaehlerwerte(req):
    """Alle Zähler mit Monatsverbrauch: von Hand abgelesene und die zugeordneten Messgeräte"""
    await sp.lade()
    zl = [sp.zaehler.zeige(z) for z in sp.zaehler.l]
    l = [{**{k: z[k] for k in ("id", "name", "einheit", "farbe", "zeichen", "stand", "zeit", "je_tag", "monate", "sinkt")}, "art": z["artname"], "hand": True} for z in zl]
    q, hand = sp.quellen(), {z["statistik"] for z in zl}
    jahre = [sp.auswertung(date(j, 1, 1), date(j, 12, 31), "monat") for j in range(sp.anfang.year, sp.heute().year + 1)]
    for k, (f, n, e, farbe, zeichen) in MESSER.items():
        if not q.get(k) or q[k] in hand:
            continue
        m = {x: round(w, 3) for a in jahre for x, w, t in zip(a["keys"], a["werte"].get(f) or [], a["tage"]) if t and w is not None and x >= (sp.erst[k].isoformat()[:7] if k in sp.erst else "")}
        if not any(m.values()):
            continue
        s = sp.S.get(q[k], {})
        letzte = sum(list(m.values())[-2:-1]) or None
        l.append({"id": k, "name": n, "einheit": e, "farbe": farbe, "zeichen": zeichen, "art": (s.get("attributes") or {}).get("friendly_name") or q[k], "hand": False, "sinkt": False, "stand": zahl(s.get("state"), None), "standeinheit": (s.get("attributes") or {}).get("unit_of_measurement") or e, "zeit": None, "je_tag": round(letzte / 30.4, 3) if letzte else None, "monate": m})
    return web.json_response({"zaehler": l, "heute": sp.heute().isoformat()})


@R.get("/api/auswertung")
async def auswertung(req):
    await sp.lade()
    return web.json_response(sp.auswertung(*spanne(req.query)))


@R.get("/api/topologie")
async def topologie_lesen(req):
    return web.json_response(await topologie.daten(sp, req.query.get("medium", "strom"), *spanne(req.query)))


@R.put("/api/topologie")
async def topologie_setzen(req):
    b = await req.json()
    topologie.aendere(sp, b)
    sichere_einstellungen(sp.e)
    return web.json_response(await topologie.daten(sp, b["medium"], *spanne(b)))


@R.get("/api/verbraucher")
async def verbraucher(req):
    await sp.lade()
    return web.json_response(await sp.verbraucher(*spanne(req.query)))


# ---------- Tarife ----------
@R.get("/api/tarife")
async def tarife(req):
    await sp.lade()
    P = sp.P
    zeige = lambda d: d.isoformat() if d else ""
    aus = {"preise": [{"feld": f, "gruppe": g, "name": n, "einheit": e, "wert": P.jetzt[f], "neu": P.neu.get(f) or (zahl(sp.S.get(i2, {}).get("state"), 0) if i2 else None) or None, "hatneu": bool(i2 and i2 in sp.S), "da": i in sp.S} for f, (i, i2, g, n, e) in PREISE.items() if f != "s_nt" or sp.e["optionen"]["htnt"]],
           "ab": {g: zeige(d) for g, d in P.ab.items()}, "ende": {g: zeige(als_datum(sp.S.get(i, {}).get("state"))) for g, i in ENDE.items()},
           "abschlag": {g: zahl(sp.S.get(i, {}).get("state"), 0) for g, i in ABSCHLAG.items()}, "texte": {k: sp.text(k) for k in TEXTE}, "frueher": sp.e["frueher"], "helfer": any(not sp.S[p[0]].get("app") for p in PREISE.values())}
    return web.json_response(aus)


@R.put("/api/tarife")
async def tarife_setzen(req):
    """Schreibt nur geänderte Werte in die vorhandenen Helfer, damit Dashboard und App denselben Stand haben."""
    b, rufe = await req.json(), []
    def zahl_in(i, v):
        s = sp.S.get(i)
        if not s:
            raise Eingabe(f"Der Helfer {i} fehlt in Home Assistant.")
        v, a = zahl_lesen(v or 0), s["attributes"]
        if v is None or not a.get("min", 0) <= v <= a.get("max", 1e9):
            raise Eingabe(f"{a.get('friendly_name', i)}: Erlaubt sind Werte von {a.get('min')} bis {a.get('max')}.")
        if abs(v - (zahl(s["state"], 0) or 0)) > 1e-9:
            rufe.append(("input_number", "set_value", i, {"value": v}))
    def datum_in(i, v):
        s = sp.S.get(i)
        neu = als_datum(v) if v else date(1970, 1, 1)
        if v and not neu:
            raise Eingabe("Ein Datum ist ungültig.")
        if s and (als_datum(s["state"]) or date(1970, 1, 1)) != neu:
            rufe.append(("input_datetime", "set_datetime", i, {"date": neu.isoformat()}))
    for f, v in (b.get("preise") or {}).items():
        zahl_in(PREISE[f][0], v)
    for f, v in (b.get("neu") or {}).items():
        zahl_in(PREISE[f][1], v)
    for g, v in (b.get("abschlag") or {}).items():
        zahl_in(ABSCHLAG[g], v)
    for g, v in (b.get("ab") or {}).items():
        datum_in(AB[g], v)
    for g, v in (b.get("ende") or {}).items():
        datum_in(ENDE[g], v)
    for k, v in (b.get("texte") or {}).items():
        s = sp.S.get(TEXTE[k])
        if s and str(v).strip() != sp.text(k):
            if len(str(v)) > int(s["attributes"].get("max", 255)):
                raise Eingabe("Ein Text ist zu lang.")
            rufe.append(("input_text", "set_value", TEXTE[k], {"value": str(v).strip()}))
    eigen = [r for r in rufe if sp.S[r[2]].get("app")]
    if eigen:
        for _, _, i, x in eigen:
            sp.e.setdefault("werte", {})[i] = next(iter(x.values()))
        sichere_einstellungen(sp.e)
        sp.ergaenze()
    rufe, anzahl = [r for r in rufe if r not in eigen], len(rufe)
    if eigen and not rufe:
        for _, _, i, x in eigen:
            sp.S[i]["state"] = str(next(iter(x.values())))
        sp.rechne()
    if rufe:
        await ha.frage(*[{"type": "call_service", "domain": d, "service": s, "service_data": x, "target": {"entity_id": i}} for d, s, i, x in rufe])
        await asyncio.sleep(0.5)
        sp.stand = 0
        await sp.lade()
    return web.json_response({"geaendert": anzahl})


@R.put("/api/frueher")
async def frueher(req):
    l = []
    for e in await req.json():
        g, d = e.get("gruppe"), als_datum(e.get("bis"))
        if g not in {x[2] for x in PREISE.values()} or not d:
            raise Eingabe("Bitte gib an, bis wann der frühere Preis galt.")
        w = {f: zahl_lesen(v) for f, v in e.get("werte", {}).items() if f in PREISE and PREISE[f][2] == g and str(v).strip()}
        if not w or any(v is None or v < 0 for v in w.values()):
            raise Eingabe("Bitte trage mindestens einen gültigen Preis ein.")
        l.append({"gruppe": g, "bis": d.isoformat(), "werte": w})
    sp.e["frueher"] = sorted(l, key=lambda x: (x["gruppe"], x["bis"]))
    sichere_einstellungen(sp.e)
    await sp.lade()
    sp.rechne()
    return web.json_response({"ok": True})


# ---------- Einstellungen ----------
@R.get("/api/einstellungen")
async def einstellungen(req):
    l = (await ha.lies({"type": "recorder/list_statistic_ids"}))[0]
    await sp.lade()
    art = lambda x: "temperatur" if x.get("unit_class") == "temperature" else {"energy": "energie", "volume": "volumen", "distance": "strecke"}.get(x.get("unit_class"), "menge" if x["statistic_id"][:13] == "auswertungen:" else None) if x.get("has_sum") else None
    l = [x for x in l if not sp.zaehler.fremd(x["statistic_id"])]
    ids = [{"id": x["statistic_id"], "art": art(x), "name": x.get("name") or (sp.S.get(x["statistic_id"], {}).get("attributes") or {}).get("friendly_name", "")} for x in l if art(x)]
    try:
        prefs = (await ha.lies({"type": "energy/get_prefs"}))[0] or {}
    except ha.HaFehler:  # Energie-Dashboard noch nicht eingerichtet
        prefs = {}
    vor = analyse.vorschlaege(prefs, {x["id"]: (x["name"], x["art"]) for x in ids}, sp.e["quellen"])
    return web.json_response({"vorschlag": vor, "anlage": sp.e["anlage"], "quellen": sp.e["quellen"], "auto": sp.e["auto"], "auswahl": sorted(ids, key=lambda x: (x["name"] or x["id"]).lower()), "ordner": str(ORDNER)})


@R.get("/api/passend")
async def passend(req):
    """Entitäten, die auf einen Platz passen könnten, die beste zuerst"""
    await sp.lade()
    platz, name = req.query.get("platz", "")[:60], req.query.get("name", "")[:120]
    k = vorlagen.AUS_QUELLE.get(platz, platz)
    vor, dash = None, set()
    if k in sp.e["quellen"]:
        l = (await ha.lies({"type": "recorder/list_statistic_ids"}))[0]
        art = {"energy": "energie", "volume": "volumen", "distance": "strecke", "temperature": "temperatur"}
        try:
            prefs = (await ha.lies({"type": "energy/get_prefs"}))[0] or {}
        except ha.HaFehler:
            prefs = {}
        dash = {v for x in prefs.get("energy_sources", []) for y in (x, *(x.get("flow_from") or []), *(x.get("flow_to") or [])) for v in y.values() if isinstance(v, str)}
        vor = analyse.vorschlaege(prefs, {x["statistic_id"]: (x.get("name") or (sp.S.get(x["statistic_id"], {}).get("attributes") or {}).get("friendly_name", ""), art.get(x.get("unit_class"))) for x in l}, {}).get(k)
    return web.json_response(await geraete.passend(en_l, vor, dash, k, name))


@R.put("/api/einstellungen")
async def einstellungen_setzen(req):
    b = await req.json()
    for k, v in (b.get("quellen") or {}).items():
        if k in sp.e["quellen"]:
            if v and not re.fullmatch(r"[a-z0-9_]+[.:][a-z0-9_]+", v):
                raise Eingabe(f"„{v}“ ist keine gültige Entität.")
            sp.e["quellen"][k] = v
            if k in ("oel", "fluessig"):  # Tankstand der App zählt Liter, Volumenzähler liefern m³
                m = (await ha.lies({"type": "recorder/list_statistic_ids"}))[0]
                sp.e[f"{k}_m3"] = any(x["statistic_id"] == v and x.get("unit_class") == "volume" for x in m)
    for k, v in (b.get("anlage") or {}).items():
        if k.endswith("_dc"):
            v = bool(v)
        elif k.endswith("start"):
            if v and not als_datum(v):
                raise Eingabe("Ein Datum ist ungültig.")
            v = v or ""
        else:
            leer = v in (None, "")
            if isinstance(v, str) and k not in ("kwp", "akku_kwh") and re.fullmatch(r"\s*\d{1,3}(\.\d{3})+\s*", v):
                v = v.replace(".", "")  # 11.000 sind hier elftausend
            v = None if leer else zahl_lesen(v)
            if not leer and (v is None or not 0 <= v < 1e7):
                raise Eingabe("Eine Zahl liegt außerhalb des Üblichen.")
        if k in sp.e["anlage"]:
            sp.e["anlage"][k] = v
    if "absender" in b:
        sp.e["absender"] = str(b["absender"])[:400]
    if "ki" in b:
        sp.e["ki"] = str(b["ki"])[:120]
    sichere_einstellungen(sp.e)
    if b.get("quellen") or b.get("anlage"):
        en_l.vergiss()
        await sp.lade(True)
    return web.json_response({"ok": True})


# ---------- Grunddaten, Texte, Assistent ----------
@R.get("/api/grunddaten")
async def grunddaten_lesen(req):
    return web.json_response({**gd.d, "rollen": grunddaten.ROLLEN, "schluessel": {k: v[0] for k, v in grunddaten.SCHLUESSEL.items()}})


@R.put("/api/grunddaten")
async def grunddaten_setzen(req):
    return web.json_response(gd.setze(await req.json()))


@R.get("/api/texte")
async def textliste(req):
    JETZT.set(bericht_sprache())
    l = texte.liste(gd.d["texte"])
    return web.json_response([x if x["eigen"] else {**x, "text": T(x["text"])} for x in l])


def uebersetze(l):
    """Mitgelieferte Texte in der Sprache der Berichte anlegen, damit sie dort auch bearbeitbar sind"""
    for x in l:
        for k in ("titel", "text", "ergebnis"):
            if x.get(k):
                x[k] = T(x[k])
        for z in x.get("zeilen") or []:
            for k in ("name", "schluessel", "hinweis") + (("text",) if x["typ"] == "angaben" else ()):
                if z.get(k):
                    z[k] = T(z[k])


@R.post("/api/assistent")
async def assistent_(req):
    """Bericht aus den Antworten bauen und anlegen"""
    b = await req.json()
    await sp.lade()
    en_l.vergiss()
    await en_l.lade_meta()
    JETZT.set(bericht_sprache())
    name, l, an = assistent.baue(str(b.get("art")), b, gd, ks, kl, en_l)
    name = str(b.get("name") or "").strip()[:60] or T(name)
    uebersetze(l)
    if not l:
        raise Eingabe("Wähl mindestens einen Teil für den Bericht aus.")
    if b.get("brief") and not an:
        an = assistent.brief(str(b.get("an") or ""), "{bericht} {zeitraum}", "{anrede}\n\nanbei erhalten Sie die Auswertung für den Zeitraum {von} bis {bis}.")
    if an:
        uebersetze(an["bausteine"])
        if an.get("name"):
            an["name"] = T(an["name"])
    n, k = name, 2
    while any(e["name"].lower() == name.lower() for e in en_l.l):
        name, k = f"{n[:55]} {k}", k + 1
    p = gd.d["parteien"]
    e = en_l.speichere({"name": name, "rubrik": b.get("rubrik") or "Eigene Berichte", "bausteine": l, "pdf": assistent.layout(l, an if b.get("brief") else None), "partei": b.get("partei") or (p[0]["id"] if b.get("art") == "mieter" and p else "")})
    return web.json_response({"entwurf": {"id": e["id"], "name": e["name"]}, "entwuerfe": en_kurz(), "seiten": seiten()})


# ---------- Mein Zuhause ----------
def profil():
    return ez.profil()


def zuhause_wahl(p):
    """Berichte, die zu den Angaben passen"""
    da, eigen = {e["name"].lower() for e in en_l.l}, {e["id"] for e in en_l.l}
    g, namen = bedarf.gebaut(sp.e)["berichte"], {v["id"]: v for v in vl.liste()}
    return [{"id": k, "name": v["name"], "grund": w, "fehlt": v["fehlt"], "vor": vor, "da": g.get(k) in eigen or v["name"].lower() in da} for k, w, vor in bedarf.berichte(p) if (v := namen.get(f"fertig-{k}"))]


async def vorschlaege():
    l = (await ha.lies({"type": "recorder/list_statistic_ids"}))[0]
    art = {"energy": "energie", "volume": "volumen", "distance": "strecke", "temperature": "temperatur"}
    try:
        prefs = (await ha.lies({"type": "energy/get_prefs"}))[0] or {}
    except ha.HaFehler:  # Energie-Dashboard noch nicht eingerichtet
        prefs = {}
    name = {x["statistic_id"]: (x.get("name") or (sp.S.get(x["statistic_id"], {}).get("attributes") or {}).get("friendly_name") or x["statistic_id"], art.get(x.get("unit_class"))) for x in l if not x["statistic_id"].startswith("auswertungen:")}
    vor = analyse.vorschlaege(prefs, name, sp.e["quellen"])
    return {k: {"id": i, "name": name[i][0]} for k, i in vor.items() if i in name}


def fuellsensoren():
    """Sensoren, die einen Füllstand messen könnten: im Tank, im Pelletlager"""
    fuell = [{"id": i, "name": (s.get("attributes") or {}).get("friendly_name") or i, "einheit": s["attributes"]["unit_of_measurement"]} for i, s in sp.S.items() if i.startswith("sensor.") and (s.get("attributes") or {}).get("unit_of_measurement") in ("%", "L", "l", "m³", "kg", "t") and (s["attributes"].get("device_class") not in ("battery", "humidity", "power_factor", "moisture", "gas")) and re.search(r"tank|f(ü|ue)ll|(ö|oe)l|pellet|level|vorrat|zisterne", f"{i} {s['attributes'].get('friendly_name', '')}", re.I)]
    fuell = [x for x in fuell if not re.search(r"ventil|valve|carrier|duty|signal|verbrauch|consumption|zisterne|cistern|wasser|water|ibc|bew(ä|ae|a)sser|battery|batterie|volume_level", f"{x['id']} {x['name']}", re.I)]
    return sorted(fuell, key=lambda x: (not re.search(r"heiz|(ö|oe)l|pellet|gas", f"{x['id']} {x['name']}", re.I), x["name"]))[:40]


@R.get("/api/fuellsensoren")
async def fuellstaende(req):
    await sp.lade()
    return web.json_response(fuellsensoren())


@R.get("/api/zuhause")
async def zuhause_lesen(req):
    await sp.lade()
    p, a, o = profil(), sp.e["anlage"], gd.d["objekt"]
    kat = [{"id": k, "name": v[0], "ic": v[1], "farbe": v[2], "umlage": bool(v[3])} for k, v in zuhause.KOSTEN.items()]
    if not p:  # Was die App schon weiß, ist beim ersten Mal vorausgefüllt
        t, q = sp.e.get("themen") or [], sp.quellen()
        erst = [{"id": "", "art": k, "name": v[0], "betrag": b["betrag"], "takt": b["takt"], "termin": ""} for k, v in zuhause.KOSTEN.items() for b in ks.l if b["kategorie"] == v[0] and not b["stelle"] and b["takt"] in zuhause.JAHR][:20]
        n = sum(1 for x in AKKU if q.get(f"{x}_aus"))
        vor = {"flaeche": o["flaeche"], "personen": o["personen"], "heiz": [x for x in HEIZ if x in t or any(y in q for y in HEIZ[x])], "pv": {"an": "pv" in q or "pv" in t, "kwp": a["kwp"], "start": a["start"], "kosten": a["kosten"], "zaehler": max(1, sum(1 for x in PV if x in q))}, "akku": {"an": "akku" in t or n > 0, "kosten": a["akku_kosten"], "geraete": [{"kwh": round(a["akku_kwh"] / max(1, n), 3) if a["akku_kwh"] else None, "aufbau": "module" if a[f"{x}_dc"] else "ac", "platz": int(x[4:])} for x in AKKU if q.get(f"{x}_aus") or (not n and x == "akku1")]}, "ofen": {"n": max(1, sum(1 for x in OFEN if x in q))},
               "rolle": "vermieter" if gd.d["parteien"] else "", "kosten": erst, "auto": {"an": "pkw" in q, "wer": "firma"}, "wasser": {"garten": "garten" in q}, "klima": {"an": bool(split.geraete(sp)), "geraete": split.geraete(sp)}, "strom": {}}
        return web.json_response({"profil": None, "katalog": kat, "vorgabe": zuhause.pruefe(vor) | {"rolle": vor["rolle"]}, "offen": len(ez.uebrig())})
    von, bis = spanne(req.query)
    return web.json_response({"profil": p, "katalog": kat, "bild": await zuhause.uebersicht(en_l, p, von, bis), "wahl": {"berichte": zuhause_wahl(p)}, "messen": await ez.liste(p), "dashboard": sp.e.get("zuhause_dashboard") or "", "offen": len(ez.uebrig())})


@R.put("/api/zuhause")
async def zuhause_speichern(req):
    """Angaben speichern. Was nicht mehr passt, wird nicht gelöscht, sondern zum Bestätigen vorgelegt."""
    await ez.speichere(await req.json())
    return web.json_response({"ok": True, "offen": len(ez.uebrig())})


@R.delete("/api/zuhause")
async def zuhause_leeren(req):
    await ez.loesche_angaben()
    return web.json_response({"ok": True, "offen": len(ez.uebrig())})


@R.post("/api/zuhause/plan")
async def zuhause_plan(req):
    """Was aus Angaben folgt, noch ohne etwas zu speichern: nötige Messwerte mit Vorschlägen, Berichte und Kennzahlen"""
    await sp.lade()
    p = zuhause.pruefe(await req.json(), profil())
    vor = await vorschlaege()
    ber = (await ha.lies({"type": "config/area_registry/list"}))[0]
    l = await ez.liste(p, vor)
    for x in l:
        x["bereich"] = ez.bereich(x, ber)
    return web.json_response({"messen": l, "berichte": zuhause_wahl(p), "kennzahlen": [zuhause.ENT[k][0] for k in zuhause.ENT if k in bedarf.kennzahlen(p)], "bereiche": sorted(({"id": x["area_id"], "name": x["name"]} for x in ber), key=lambda x: x["name"].lower()), "fuellsensoren": fuellsensoren()})


@R.post("/api/zuhause/anlegen")
async def zuhause_anlegen(req):
    r = await ez.anlegen(await req.json(), lambda: JETZT.set(bericht_sprache()))
    JETZT.set(app_sprache())
    return web.json_response({**r, "offen": len(ez.uebrig()), "entwuerfe": en_kurz(), "seiten": seiten()})


@R.get("/api/modern")
async def modern_lesen(req):
    await sp.lade()
    so = await server_sonne.hole(en_l)
    E, woher, hin, r = await modern.rechne(en_l, so)
    o = [{"name": n, "text": t, "link": u} for n, t, u in modern.QUELLEN]
    return web.json_response({"eingaben": {k: E.get(k) for k in modern.VORGABE} | {"art": E["heizart"]}, "eigen": sp.e.get("modern") or {}, "vorgabe": modern.VORGABE, "woher": woher, "hinweise": hin + modern.hinweise(E, r), "ergebnis": r, "quellen": o, "stand": modern.STAND, "szenarien": modern.SZENARIEN, "wahl": sp.e.get("modern_wahl") or "", "preise": {k: E[k] for k in ("s_ap", "brenn_preis", "e_ap")}, "zuhause": bool(sp.e.get("zuhause"))})


@R.put("/api/modern")
async def modern_setzen(req):
    b = await req.json()
    if "wahl" in b:
        sp.e["modern_wahl"] = str(b["wahl"])[:20]
    sp.e["modern"] = {} if b.get("zurueck") else modern.pruefe(b.get("eingaben") or {}, sp.e.get("modern"))
    sichere_einstellungen(sp.e)
    en_l.vergiss()
    return web.json_response({"ok": True})


@R.get("/api/versprechen")
async def versprechen_lesen(req):
    await sp.lade()
    versprechen.merke_taeglich(sp)
    return web.json_response({"liste": [{**r, "satz": versprechen.satz(r)} for r in versprechen.alle(sp)], "wetter": versprechen.lies("versprechen_wetter").get("stand") or ""})


@R.post("/api/versprechen")
async def versprechen_merken(req):
    b = await req.json()
    await sp.lade()
    v = await versprechen.merke(en_l, b, await server_sonne.hole(en_l))
    en_l.vergiss()
    return web.json_response({"id": v["id"]})


@R.post("/api/versprechen/wetter")
async def versprechen_wetter(req):
    await sp.lade()
    await versprechen.lade_wetter(sp)
    en_l.vergiss()
    return web.json_response({"ok": True})


@R.put("/api/versprechen/{id}")
async def versprechen_aendern(req):
    b, i = await req.json(), req.match_info["id"]
    await sp.lade()
    if b.get("wahl"):  # dieses Versprechen kommt in den Bericht
        sp.e["versprechen_wahl"] = i
        sichere_einstellungen(sp.e)
    versprechen.aendere(sp, i, b)
    en_l.vergiss()
    return web.json_response({"ok": True})


@R.delete("/api/versprechen/{id}")
async def versprechen_weg(req):
    versprechen.loesche(req.match_info["id"])
    en_l.vergiss()
    return web.json_response({"ok": True})


@R.get("/api/split")
async def split_lesen(req):
    von, bis = spanne(req.query)
    return web.json_response(await split.seite(en_l, von, bis))


@R.get("/api/split/sensoren")
async def split_sensoren(req):
    await sp.lade()
    return web.json_response({"sensoren": await split.sensoren(sp), "vorgabe": split.pruefe({}), "modelle": split.modelle(), "max": split.MAX})


@R.put("/api/split")
async def split_setzen(req):
    split.setze(sp, (await req.json()).get("geraete"))
    sichere_einstellungen(sp.e)
    en_l.vergiss()
    fehler = ""
    try:  # Das Entfernen eines Geräts hat die Oberfläche schon bestätigen lassen
        await split_ha.raeume(sp)
        await split_ha.melde(en_l, None, True)
    except (zm.Falsch, ha.HaFehler) as e:
        fehler = str(e)
    sichere_einstellungen(sp.e)
    return web.json_response({"ok": True, "themen": sp.e.get("themen"), "fehler": fehler})


@R.put("/api/split/{id}/entitaeten")
async def split_entitaeten(req):
    """COP, Gradtage und Kosten eines Geräts als Entitäten anlegen oder, nach Bestätigung, wieder entfernen"""
    await sp.lade()
    i = req.match_info["id"]
    try:
        await (split_ha.an(en_l, i) if (await req.json()).get("an") else split_ha.entferne(sp, i))
    finally:
        sichere_einstellungen(sp.e)
    return web.json_response({"entitaeten": len(split_ha.stand(sp.e).get(i, {}).get("k", []))})


@R.get("/api/sonne")
async def sonne_lesen(req):
    return web.json_response(await server_sonne.alles(en_l))


@R.put("/api/sonne")
async def sonne_setzen(req):
    sp.e["sonne"] = server_sonne.pruefe(await req.json(), sp.e.get("sonne"))
    sichere_einstellungen(sp.e)
    en_l.vergiss()
    return web.json_response({"ok": True})


@R.post("/api/sonne/uebernehmen")
async def sonne_uebernehmen(req):
    server_sonne.uebernimm(sp)
    en_l.vergiss()
    return web.json_response({"ok": True})


@R.get("/api/sonne/adresse")
async def sonne_adresse(req):
    return web.json_response(await sonne.adresse(req.query.get("q")))


@R.post("/api/sonne/wetter")
async def sonne_wetter(req):
    b = await req.json()
    if b.get("breite") is None:  # Standort aus Home Assistant
        k = (await ha.frage({"type": "get_config"}))[0]
        b = {"breite": k.get("latitude"), "laenge": k.get("longitude"), "name": ""}
    await sonne.lade_wetter(b["breite"], b["laenge"], b.get("name"))
    en_l.vergiss()
    return web.json_response({"ok": True})


@R.delete("/api/sonne/wetter")
async def sonne_wetter_weg(req):
    sonne.DATEI.unlink(missing_ok=True)
    en_l.vergiss()
    return web.json_response({"ok": True})


@R.get("/api/aenderungen")
async def aenderungen(req):
    await sp.lade()
    return web.json_response(ez.stand())


@R.post("/api/aenderungen")
async def aenderungen_setzen(req):
    b = await req.json()
    r = await ez.bestaetige([str(x) for x in b.get("weg") or []], [str(x) for x in b.get("bleibt") or []])
    return web.json_response({**r, **ez.stand(), "entwuerfe": en_kurz(), "seiten": seiten()})


@R.post("/api/aenderungen/zurueck")
async def aenderungen_zurueck(req):
    await ez.zurueck()
    return web.json_response({**ez.stand(), "entwuerfe": en_kurz(), "seiten": seiten()})


@R.post("/api/zuhause/ertrag")
async def zuhause_ertrag(req):
    p = zuhause.pruefe({"pv": {"flaechen": [await req.json()], "an": True}})
    l = zuhause.soll(p, (await zuhause.ort())[0])
    return web.json_response({"jahr": round(sum(l)) if l else 0, "monate": [round(x) for x in l or []]})


@R.put("/api/zuhause/entitaeten")
async def zuhause_entitaeten(req):
    p = profil()
    if not p:
        raise Eingabe("Beantworte zuerst die Fragen zu deinem Zuhause.")
    p["entitaeten"] = bool((await req.json()).get("an"))
    w = {}
    if p["entitaeten"]:
        try:
            w = await ez.melde(True)
        except (zm.Falsch, ha.HaFehler):
            p["entitaeten"] = False
            raise
    sichere_einstellungen(sp.e)
    return web.json_response({"entitaeten": len(w), "offen": len(ez.uebrig())})


@R.post("/api/zuhause/dashboard")
async def zuhause_dashboard(req):
    p = profil()
    if not p:
        raise Eingabe("Beantworte zuerst die Fragen zu deinem Zuhause.")
    if not p["entitaeten"]:
        p["entitaeten"] = True
        await ez.melde(True)
    JETZT.set(app_sprache())
    await ez.dashboard()
    return web.json_response({"pfad": sp.e["zuhause_dashboard"]})


@R.post("/api/zuhause/berichte")
async def zuhause_berichte(req):
    """Mehrere passende Vorlagen auf einmal als eigene Berichte anlegen"""
    if not profil():
        raise Eingabe("Beantworte zuerst die Fragen zu deinem Zuhause.")
    await sp.lade()
    n = await ez.berichte([str(x) for x in (await req.json()).get("ids") or []], lambda: JETZT.set(bericht_sprache()))
    sichere_einstellungen(sp.e)
    return web.json_response({"angelegt": n, "entwuerfe": en_kurz(), "seiten": seiten()})


@R.put("/api/eingerichtet")
async def eingerichtet(req):
    sp.e["eingerichtet"] = bool((await req.json()).get("ja", True))
    sichere_einstellungen(sp.e)
    return web.json_response({"einrichtung": einrichtung()})


# ---------- Kosten ----------
def kosten_liste():
    return {"stellen": ks.stellen, "buchungen": ks.l, "arten": kosten_.ARTEN, "kategorien": kosten_.KATEGORIEN, "takte": kosten_.TAKT}


@R.get("/api/kosten")
async def kosten_lesen(req):
    von, bis = spanne(req.query)
    await sp.lade()
    await en_l.lade_meta()
    W = ks.werte()
    ids = [i for i in W if i[:9] == "kosten:k_" or i == "kosten:alle" or any(i in (f"kosten:s_{s['id']}", f"kosten:e_{s['id']}") for s in ks.stellen)]
    z = sorted({s["laufzeit"] for s in ks.stellen if s["laufzeit"]} & set(en_l.meta))
    D = await en_l.daten([(i, False) for i in [*ids, *z]], von, bis)
    su = lambda i: (D["werte"].get(i) or {}).get("summe")
    je = [{"id": s["id"], "summe": su(f"kosten:s_{s['id']}") or 0, "strom": su(f"kosten:e_{s['id']}"), "stunden": su(s["laufzeit"]) if s["laufzeit"] else None} for s in ks.stellen]
    strom = [r for r in (D["werte"].get(f"kosten:e_{s['id']}") for s in ks.stellen) if r]
    kat = [{"name": W[i][0], "summe": su(i) or 0, "reihe": D["werte"][i]["reihe"]} for i in ids if i[:9] == "kosten:k_"]
    if strom:
        kat.append({"name": "Strom laut Zähler", "summe": sum(r["summe"] or 0 for r in strom), "reihe": [sum(x or 0 for x in t) for t in zip(*[r["reihe"] for r in strom])]})
    return web.json_response({**kosten_liste(), "je": je, "kat": sorted(kat, key=lambda x: -x["summe"]), "keys": D["keys"], "stufe": D["stufe"], "titel": D["titel"]})


def kosten_neu():
    en_l.vergiss()
    return web.json_response(kosten_liste())


@R.post("/api/kosten")
async def kosten_buchen(req):
    ks.buche(await req.json())
    return kosten_neu()


@R.delete("/api/kosten/{id}")
async def kosten_weg(req):
    ks.loesche(req.match_info["id"])
    return kosten_neu()


@R.post("/api/kostenstelle")
async def stelle_neu(req):
    s = ks.stelle_speichern(await req.json())
    en_l.vergiss()
    return web.json_response({"id": s["id"], **kosten_liste()})


@R.delete("/api/kostenstelle/{id}")
async def stelle_weg(req):
    ks.stelle_loeschen(req.match_info["id"])
    return kosten_neu()


# ---------- Lüften und Raumklima ----------
@R.get("/api/klima")
async def klima_lesen(req):
    return web.json_response(await kl.auswertung(*spanne(req.query), en_l))


@R.get("/api/klima/raeume")
async def klima_auswahl(req):
    return web.json_response(await kl.auswahl())


@R.put("/api/klima/raeume")
async def klima_setzen(req):
    kl.setze(await req.json())
    en_l.vergiss()
    try:
        await kl.zaehle()
    except ha.HaFehler as e:
        log.warning("Fensterverlauf noch nicht gelesen: %s", e)
    return web.json_response({"raeume": kl.raeume})


# ---------- Zähler ohne Sensor ----------
@R.get("/api/zaehler")
async def zaehler_liste(req):
    await sp.lade()
    etagen, ber = await ha.lies({"type": "config/floor_registry/list"}, {"type": "config/area_registry/list"})
    et = {f["floor_id"]: (f.get("level") if f.get("level") is not None else 99, f["name"]) for f in etagen}
    b = sorted(({"id": a["area_id"], "name": a["name"], "etage": et.get(a.get("floor_id"), (100, "Ohne Etage"))} for a in ber), key=lambda x: (x["etage"][0], x["etage"][1], x["name"]))
    return web.json_response({"zaehler": [sp.zaehler.zeige(z) for z in sp.zaehler.l], "arten": [{"id": k, "name": v[0], "einheit": v[1], "messart": {"energy": "energie", "volume": "volumen", "distance": "strecke"}.get(v[3], ""), "gruppe": v[5], "was": v[6], "farbe": v[7], "zeichen": v[8], "nachkomma": v[9], "sinkt": k in zm.SINKT} for k, v in zm.ARTEN.items()], "bereiche": [{**x, "etage": x["etage"][1]} for x in b], "ki": zm.ki_liste(sp.S), "ki_wahl": sp.e.get("ki") or "lokal"})


@R.post("/api/zaehler")
async def zaehler_speichern(req):
    return web.json_response({"id": (await sp.zaehler.speichere(await req.json()))["id"]})


@R.delete("/api/zaehler/{id}")
async def zaehler_weg(req):
    await sp.zaehler.loesche(req.match_info["id"])
    en_l.vergiss()
    return web.json_response({"ok": True})


@R.post("/api/zaehler/{id}/ablesung")
async def ablesung(req):
    try:
        await sp.zaehler.ablesen(req.match_info["id"], await req.json())
    except zm.Rueckfrage as f:
        return web.json_response({"ok": False, "fragen": f.fragen})
    en_l.vergiss()
    return web.json_response({"ok": True})


@R.delete("/api/zaehler/{id}/ablesung/{a}")
async def ablesung_weg(req):
    await sp.zaehler.loesche_ablesung(req.match_info["id"], req.match_info["a"])
    en_l.vergiss()
    return web.json_response({"ok": True})


@R.post("/api/zaehler/{id}/foto")
async def foto_neu(req):
    return web.json_response(await zm.erkenne(sp, sp.zaehler.hole(req.match_info["id"]), await req.read()))


@R.get("/api/foto/{name:.+}")
async def foto(req):
    return web.FileResponse(zm.foto_pfad(req.match_info["name"]), headers={"Content-Type": "image/jpeg"})


@R.get("/api/zaehler/{id}/abgleich")
async def abgleich(req):
    await sp.lade()
    return web.json_response(await sp.zaehler.abgleich(req.match_info["id"]))


# ---------- Karte fürs Dashboard ----------
@R.get("/api/karte")
async def karten(req):
    """Welche Berichte die Karte zeigen kann, dazu das Wenige, was sie sonst noch braucht"""
    await sp.lade()
    frei = ka.frei()
    return web.json_response({"heute": sp.heute().isoformat(), "anfang": sp.anfang.isoformat(), "erst": {k: v.isoformat() for k, v in sp.erst.items()}, "themen": sp.e.get("themen"), "optionen": sp.e["optionen"], "weg": sp.weg(), "admin": req["admin"], "berichte": [{**x, "frei": x["id"] in frei} for x in ka.liste() if req["admin"] or x["id"] in frei]})


@R.put("/api/karte")
async def karten_frei(req):
    ka.setze((await req.json()).get("frei"))
    return web.json_response({"frei": ka.frei()})


@R.get("/api/karte/{id}")
async def karte_lesen(req):
    if req.match_info["id"] == karte_.HAUS:
        await sp.lade()
        if not profil():
            raise Eingabe("Beantworte zuerst die Fragen zu deinem Zuhause.")
        return web.json_response(await ka.hausdaten(profil(), *spanne(req.query)))

    async def rechne(e, l, von, bis):
        return {b["id"]: await abrechnung.rechne(en_l, b, e["name"], von, bis, e.get("partei", "")) for b in l if b["typ"] in abrechnung.TYPEN}

    def ergebnis(e, von, bis, teile):
        r = abrechnung.ergebnis(abrechnung.kontext(sp, e["name"], von, bis, e.get("partei", ""), ""), teile.values())
        return r if req["admin"] else {k: v for k, v in r.items() if k in ("von", "bis", "zeitraum", "jahr", "titel", "heute")}
    return web.json_response(await ka.bericht(req.match_info["id"], *spanne(req.query), req["admin"], rechne, ergebnis))


# ---------- Entitäten ----------
@R.get("/api/entitaeten")
async def entitaeten_(req):
    await en_l.lade_meta()
    return web.json_response(entitaeten.gefiltert(await entitaeten.bestand(), en_l.meta))


@R.get("/api/entitaeten/{id}")
async def entitaet(req):
    t = req.query.get("tage", "30")
    r = await entitaeten.eine(en_l, req.match_info["id"], int(t) if t in ("7", "30", "365") else 30)
    if not r:
        raise Eingabe("Diese Entität gibt es nicht mehr.")
    return web.json_response(r)


@R.post("/api/entitaeten/liste")
async def entitaeten_liste(req):
    """Die gefilterte Liste als PDF oder Excel ablegen"""
    b = await req.json()
    ids, fo = {str(x) for x in b.get("ids") or []}, [x for x in TYP if x in b.get("formate", [])]
    l = [x for x in (await entitaeten.bestand())["l"] if x["id"] in ids]
    if not l or not fo:
        raise Eingabe("Die Liste ist leer.")
    await sp.lade()
    JETZT.set(bericht_sprache())
    titel = str(b.get("titel") or "").strip()[:80] or T("Entitäten in Home Assistant")
    stand = f"{len(l)} Entitäten, Stand {datetime.now(sp.tz):%d.%m.%Y, %H:%M} Uhr"
    aus = []
    for f in fo:
        aus += await lege_ab(f"{'Entitaeten' if JETZT.get() == 'de' else 'Entities'}_{sp.heute()}", lambda m, f=f: {"pdf": entitaeten.liste_pdf, "xlsx": entitaeten.liste_excel}[f](l, titel, stand), [f])
    return web.json_response({"dateien": aus})


# ---------- Selbst entworfene Berichte ----------
@R.get("/api/werte")
async def werte(req):
    l, oben = await en_l.baum(), {**await topologie.eltern(sp), **await topologie.eltern(sp, "wasser")}
    for g in l:
        for d in g["geraete"]:
            for w in d["werte"]:
                if w["id"] in oben:
                    w["oben"] = oben[w["id"]]
    return web.json_response(l)


@R.get("/api/entwurf/{id}")
async def entwurf(req):
    if req.match_info["id"] == karte_.HAUS:
        return web.json_response(ka.haus())
    return web.json_response(en_l.hole(req.match_info["id"]))


@R.post("/api/entwurf")
async def entwurf_speichern(req):
    b = await req.json()
    if b.pop("eindeutig", False):  # vom Assistenten: gleiche Namen durchzählen
        JETZT.set(bericht_sprache())
        b["name"] = T(b["name"])
        n, k = b["name"], 2
        while any(x["name"].lower() == b["name"].lower() for x in en_l.l):
            b["name"], k = f"{n[:55]} {k}", k + 1
    e = en_l.speichere(b)
    if b.get("zurueck") is True and b.get("plaene"):
        pl.zurueck(b["plaene"], e["id"])
    return web.json_response({"entwurf": e, "entwuerfe": en_kurz(), "seiten": seiten()})


@R.delete("/api/entwurf/{id}")
async def entwurf_weg(req):
    platz = next((n for n, x in enumerate(en_l.l) if x["id"] == req.match_info["id"]), None)
    en_l.loesche(req.match_info["id"])
    # Eine zurückgesetzte Standardseite gibt es weiter, ihre Pläne bleiben
    return web.json_response({"platz": platz, "plaene": [] if req.match_info["id"].startswith("std-") else pl.nimm_weg(req.match_info["id"]), "entwuerfe": en_kurz(), "seiten": seiten()})


@R.post("/api/entwurfsdaten")
async def entwurfsdaten(req):
    b = await req.json()
    l = [(str(w["id"]), bool(w.get("kosten"))) for w in b.get("werte", [])][:200]
    D = await en_l.daten(l, *spanne(b), b.get("stufe") if b.get("stufe") in ("tag", "monat") else None)
    return web.json_response({k: v for k, v in D.items() if k != "_A"})


@R.post("/api/bausteindaten")
async def bausteindaten(req):
    b = await req.json()
    l = en_l.bausteine(b.get("bausteine"))
    name = str(b.get("name") or "Bericht")[:60]
    pa = str(b.get("partei") or "")
    r = {x["id"]: await abrechnung.rechne(en_l, x, name, *spanne(b), pa) for x in l if x["typ"] in abrechnung.TYPEN}
    await sp.lade()
    an = next((x["an"] for x in l if x["typ"] == "briefkopf"), "")
    return web.json_response({**r, "_k": abrechnung.ergebnis(abrechnung.kontext(sp, name, *spanne(b), pa, an), r.values())})


@R.post("/api/vorschau")
async def vorschau(req):
    """Die PDF-Seiten als Bilder, damit sie auch in der Handy-App zu sehen sind"""
    b = await req.json()
    e = {**en_l.pruefe({**b["entwurf"]}), "id": str(b["entwurf"].get("id") or "")}
    von, bis = spanne(b)
    if von > sp.heute():
        raise Eingabe("Für diesen Zeitraum gibt es noch keine Messwerte.")
    JETZT.set(bericht_sprache(e))
    e = vorschlag.ergaenze(en_l, e, "pdf")
    D = await eigene_daten(e, von, bis, "pdf")
    def bilder():
        import pypdfium2
        d = pypdfium2.PdfDocument(entwurf_pdf.bericht(sp, e, D))
        aus = []
        for i in range(min(len(d), 15)):
            f = io.BytesIO()
            d[i].render(scale=1.7).to_pil().save(f, "PNG")
            aus.append(base64.b64encode(f.getvalue()).decode())
        return {"seiten": aus, "anzahl": len(d)}
    async with BILD:  # PDFium verträgt nur einen Aufruf zur Zeit
        return web.json_response(await asyncio.to_thread(bilder))


@R.post("/api/vorschlag")
async def vorschlag_(req):
    """Passendes Layout zum Bericht, wie er gerade im Designer steht"""
    b = await req.json()
    art = "excel" if b.get("art") == "excel" else "pdf"
    e = {**en_l.pruefe({**b["entwurf"], "pdf": None, "excel": None}), "id": str(b["entwurf"].get("id") or "")}
    JETZT.set(bericht_sprache(e))
    return web.json_response({"layout": vorschlag.ergaenze(en_l, e, art).get(art)})


# ---------- Vorlagen ----------
@R.get("/api/vorlagen")
async def vorlagenliste(req):
    return web.json_response(vl.liste())


@R.get("/api/vorlagen/{id}")
async def vorlage(req):
    v = vl.hole(req.match_info["id"])
    return web.json_response({**v, "plaetze": await vl.plaetze(v)})


@R.post("/api/vorlagen")
async def vorlage_neu(req):
    await vl.speichere(await req.json())
    return web.json_response(vl.liste())


@R.delete("/api/vorlagen/{id}")
async def vorlage_weg(req):
    vl.loesche(req.match_info["id"])
    return web.json_response(vl.liste())


@R.post("/api/vorlagen/{id}/fuellen")
async def vorlage_fuellen(req):
    """Vorlage mit den gewählten Geräten, noch nicht gespeichert"""
    zu = {str(k): str(v) for k, v in ((await req.json()).get("zu") or {}).items() if v}
    i = req.match_info["id"]
    for k, w in vorlagen.AUS_QUELLE.items():
        if sp.quellen().get(w):
            zu.setdefault(k, sp.quellen()[w])
    v = vl.ersetze(vl.hole(i), zu)
    if i.startswith("fertig-"):
        await sp.lade()
        v["bausteine"] = en_l.passend(v["bausteine"])
        JETZT.set(bericht_sprache())
        uebersetze(vorlagen.alle_bausteine(v))
        if v["pdf"]:
            v["pdf"]["betreff"] = T(v["pdf"]["betreff"])
    return web.json_response({k: v[k] for k in ("bausteine", "excel", "pdf")})


# ---------- Baukasten ----------
@R.get("/api/baukasten")
async def baukasten_(req):
    """Kapitel, Aufbau und fertige Zusammenstellungen, passend zu den vorhandenen Geräten"""
    await sp.lade()
    l = [{k: v[k] for k in ("id", "gruppe", "name", "was", "themen", "fehlt")} for v in vl.liste() if "bericht" in v["teile"]]
    ok = {v["id"] for v in l if not v["fehlt"] and (not v["themen"] or any(sp.aktiv(t) for t in v["themen"]))}
    p = [{"name": n, "was": w, "kapitel": [f"fertig-{k}" for k in ks if f"fertig-{k}" in ok], "pdf": a, "excel": b, "akzent": c} for n, w, ks, a, b, c in baukasten.PAKETE]
    kurz = lambda x: [{"id": i, "name": n, "was": w} for i, n, w in x]
    return web.json_response({"kapitel": l, "pakete": [x for x in p if len(x["kapitel"]) > 1], "pdf": kurz(baukasten.PDF), "excel": kurz(baukasten.EXCEL)})


@R.post("/api/baukasten")
async def baukasten_bauen(req):
    """Bericht aus den gewählten Kapiteln, noch nicht gespeichert. offen: Plätze ohne Gerät"""
    b = await req.json()
    await sp.lade()
    JETZT.set(bericht_sprache())
    kapitel, offen, zu = [], [], {str(k): str(v) for k, v in (b.get("zu") or {}).items() if v}
    for i in [str(x) for x in (b.get("kapitel") or [])][:20]:
        v = vl.hole(i)
        for p in await vl.plaetze(v):
            if not p["da"] and p["id"] not in zu:
                if p["vorschlag"]:
                    zu[p["id"]] = p["vorschlag"]
                elif p["id"] not in [o["id"] for o in offen]:
                    offen.append(p)
        n = vl.ersetze(v, zu)
        l = n["bausteine"]
        if i.startswith("fertig-"):
            l = en_l.passend(l)
            uebersetze(l)
        kapitel.append((T(v["name"]) if i.startswith("fertig-") else v["name"], l))
    wahl = lambda k, l: b.get(k) if b.get(k) in [x[0] for x in l] else l[0][0]
    e = baukasten.baue(kapitel, str(b.get("name") or "").strip()[:60] or "Mein Bericht", str(b.get("rubrik") or "Eigene Berichte"), wahl("pdf", baukasten.PDF), wahl("excel", baukasten.EXCEL), min(8, max(0, int(b.get("akzent") or 0))))
    return web.json_response({"entwurf": en_l.pruefe(e), "offen": offen})


@R.get("/api/vorlagen/{id}/datei")
async def vorlage_datei(req):
    d = await vl.datei(req.match_info["id"], req.query.get("privat") == "1")
    return web.Response(text=json.dumps(d, ensure_ascii=False, indent=1), content_type="application/json", headers={"Content-Disposition": f'attachment; filename="Vorlage_{zm.slug(d["name"])}.json"'})


@R.post("/api/vorlagen/einlesen")
async def vorlage_einlesen(req):
    try:
        d = json.loads((await req.read()).decode("utf-8-sig"))
    except ValueError as e:
        raise Eingabe("Die Datei ist keine Vorlage.") from e
    v = vl.lies(d)
    return web.json_response({"name": v["name"], "vorlagen": vl.liste()})


async def eigene_daten(e, von, bis, art=""):
    """Alles, was PDF oder Excel für einen entworfenen Bericht braucht"""
    werte, geraete = en.alle_werte(e, art)
    D = await en_l.daten(werte, von, bis, e[art]["stufe"] if art and e.get(art) else None)
    seite = e["id"][4:] if e["id"].startswith("std-") else ""
    teile = {b["id"]: await abrechnung.rechne(en_l, b, e["name"], von, bis, e.get("partei", "")) for b in en.bausteine_von(e, art) if b["typ"] in abrechnung.TYPEN}
    return {**D, "teile": teile, "k": abrechnung.ergebnis(abrechnung.kontext(sp, e["name"], von, bis, e.get("partei", ""), next((b["an"] for b in en.bausteine_von(e, art) if b["typ"] == "briefkopf"), "")), teile.values()), "absender": "\n".join(gd.absender()) or sp.e.get("absender", ""), "seite": "alle" if seite == "uebersicht" else seite, "verbraucher": await sp.verbraucher(von, bis) if geraete else {"geraete": []}}


async def erstelle_eigen(i, von, bis, formate, entwurf_=None, partei=None, merk=None):
    e = {**en_l.pruefe(entwurf_), "id": i} if entwurf_ else en_l.hole(i)
    if partei == "alle":  # je Wohnung eine eigene Abrechnung
        aus = []
        for p in gd.d["parteien"]:
            aus += await erstelle_eigen(i, von, bis, formate, entwurf_, p["id"], merk)
        return aus
    if partei:
        e = {**e, "partei": partei}
    JETZT.set(bericht_sprache(e))
    if von > sp.heute():
        raise Eingabe("Für diesen Zeitraum gibt es noch keine Messwerte.")
    if not e["bausteine"] and not e.get("excel") and not e.get("pdf"):
        raise Eingabe("Der Bericht ist noch leer.")
    aus = []
    fertig = {f: vorschlag.ergaenze(en_l, e, "excel" if f == "xlsx" else "pdf") for f in formate}
    for f in formate:
        e = fertig[f]
        D = await eigene_daten(e, von, bis, "excel" if f == "xlsx" else "pdf")
        if merk is not None and any((t or {}).get("muster") for t in D["teile"].values()):
            merk.append(True)
        n = e["name"].replace("Ü", "Ue") if i.startswith("std-") else dateiname(e) + ("-" + zm.slug(gd.partei(partei)["name"]).replace("_", "-") if partei and gd.partei(partei) else "")
        aus += await lege_ab(f"{n}_{zeitkurz(von, bis, D['titel'])}", lambda m: {pdf: entwurf_pdf, excel: entwurf_excel}[m].bericht(sp, e, D), [f])
    return aus


# ---------- Berichte ----------
def zeitkurz(von, bis, titel):
    return str(von.year) if titel.isdigit() else f"{von:%Y-%m}" if titel.split()[0] in MON else f"{von}_{bis}"


def ablage(name):
    if not re.fullmatch(r"[A-Za-z0-9_-]+\.(pdf|xlsx)", name) or not (ORDNER / name).is_file():
        raise web.HTTPNotFound()
    return ORDNER / name


def namensteil(w):
    return w if JETZT.get() == "de" else {"Zaehlerstaende": "Meter_readings", "Nebenkosten": "Utility_costs", "Strom": "Electricity", "Gas": "Gas", "Wasser": "Water", "Ladestrom": "Car_charging"}[w]


async def erstelle(art, bereiche, von, bis, formate, tarife=True, ausfuehrlich=True):
    JETZT.set(bericht_sprache())
    await sp.lade()
    if art == "zaehler":
        if von > sp.heute():
            raise Eingabe("Der Ablesetag liegt in der Zukunft.")
        namen, bau = namensteil("Zaehlerstaende") + f"_{von}", lambda m: m.zaehlerstaende(sp, von)
    else:
        if von > sp.heute():
            raise Eingabe("Für diesen Zeitraum gibt es noch keine Messwerte.")
        bereiche = [b for b in bereiche if sp.aktiv(b)] or bereiche
        A = sp.auswertung(von, bis)
        z = zeitkurz(von, bis, A["titel"])
        wer = "Nebenkosten" if len(bereiche) > 1 else {"strom": "Strom", "gas": "Gas", "wasser": "Wasser", "pkw": "Ladestrom"}[bereiche[0]]
        namen, bau = f"{namensteil(wer)}_{z}", lambda m: m.bericht(sp, A, bereiche, tarife, eigen[m], mehr)
        mehr = await einblick.details(en_l, von, bis, bereiche) if ausfuehrlich else {}
        # Selbst gestaltete Standardseiten übernehmen, die Abrechnung für den Arbeitgeber bleibt immer im Original
        wahl = [k for k in (["uebersicht"] if len([b for b in bereiche if b != "pkw"]) > 1 else []) + [b for b in bereiche if b != "pkw"] if en_l.seite(k)]
        eigen = {m: {k: (en_l.seite(k), await eigene_daten(en_l.seite(k), von, bis, "excel" if m is excel else "pdf")) for k in wahl} for m in (pdf, excel)}
    return await lege_ab(namen, bau, formate)


async def lege_ab(namen, bau, formate):
    ORDNER.mkdir(parents=True, exist_ok=True)
    aus = []
    for f in formate:
        inhalt = await asyncio.to_thread(bau, {"pdf": pdf, "xlsx": excel}[f])
        ziel = ORDNER / f"{namen}.{f}"
        tmp = ziel.with_suffix(".neu")
        tmp.write_bytes(inhalt)
        tmp.replace(ziel)
        aus.append(ziel.name)
    return aus


@R.get("/api/berichte")
async def berichte(req):
    l = [{"name": f.name, "bytes": f.stat().st_size, "am": f.stat().st_mtime} for f in ORDNER.glob("*") if f.suffix in (".pdf", ".xlsx")] if ORDNER.is_dir() else []
    return web.json_response(sorted(l, key=lambda x: -x["am"]))


@R.post("/api/berichte")
async def bericht_neu(req):
    b = await req.json()
    ber, fo = [x for x in BER if x in b.get("bereiche", [])], [x for x in TYP if x in b.get("formate", [])]
    if not fo:
        raise Eingabe("Wähle PDF, Excel oder beides.")
    if b.get("art") == "eigen":
        merk = []
        return web.json_response({"dateien": await erstelle_eigen(str(b.get("entwurf")), *spanne(b), fo, None, str(b.get("partei") or "") or None, merk), "muster": bool(merk)})
    if b.get("art") != "zaehler" and not ber:
        raise Eingabe("Wähle mindestens einen Bereich.")
    return web.json_response({"dateien": await erstelle(b.get("art"), ber, *spanne(b), fo, b.get("tarife", True), b.get("detail", True))})


@R.get("/api/berichte/{name}")
async def bericht_laden(req):
    f = ablage(req.match_info["name"])
    return web.FileResponse(f, headers={"Content-Type": TYP[f.suffix[1:]], "Content-Disposition": f'{"attachment" if "dl" in req.query else "inline"}; filename="{f.name}"'})


@R.get("/api/berichte/{name}/vorschau")
async def bericht_vorschau(req):
    f = ablage(req.match_info["name"])
    try:
        if f.suffix == ".pdf":
            return web.json_response({"art": "pdf", "seiten": await asyncio.to_thread(vorschau_.seiten, f)})
        return web.json_response({"art": "xlsx", "blaetter": await asyncio.to_thread(vorschau_.blaetter, f, "." if sp.e.get("sprache") == "en" else ",")})
    except Exception as e:  # beschädigte oder fremde Datei
        log.warning("Vorschau von %s: %s", f.name, e)
        raise Eingabe("Für diese Datei gibt es keine Vorschau.") from e


@R.get("/api/berichte/{name}/seite/{nummer:[0-9]{1,4}}")
async def bericht_seite(req):
    f = ablage(req.match_info["name"])
    b = 360 if req.query.get("klein") else 1400
    try:
        d = await asyncio.to_thread(vorschau_.bild, f, f.stat().st_mtime, int(req.match_info["nummer"]), b) if f.suffix == ".pdf" else None
    except Exception as e:
        raise Eingabe("Für diese Datei gibt es keine Vorschau.") from e
    if d is None:
        raise web.HTTPNotFound
    return web.Response(body=d, content_type="image/jpeg", headers={"Cache-Control": "private, max-age=86400"})


@R.delete("/api/berichte/{name}")
async def bericht_weg(req):
    ablage(req.match_info["name"]).unlink()
    return web.json_response({"ok": True})


def lies_neu():
    """Alle Daten noch einmal aus den Dateien lesen"""
    sp.e = lade_einstellungen()
    pl.lade()
    gd.__init__()
    ks.__init__()
    kl.__init__(sp)
    en_l.__init__(sp)
    en_l.kosten, en_l.klima = ks, kl
    sp.zaehler.l = zm.Zaehler(sp).l
    vl.__init__(en_l)
    if len(en_l.l) + len(vl.l) + len(sp.zaehler.l) != sum(len(sicherung.hole("")["teile"].get(n, [])) for n in ("entwuerfe", "vorlagen", "zaehler")):
        raise ValueError("unvollständig")


@R.get("/api/sicherung")
async def sicherung_laden(req):
    return web.json_response(sicherung.hole(VERSION), headers={"Content-Disposition": f'attachment; filename="HA-Entity-Report_{sp.heute()}.json"'})


@R.post("/api/sicherung")
async def sicherung_einspielen(req):
    try:
        d = json.loads((await req.read()).decode("utf-8-sig"))
    except ValueError as e:
        raise Eingabe("Die Datei ist keine Sicherung dieser App.") from e
    async with sp.zaehler.sperre:
        sicherung.spiele_ein(d, lies_neu)
    await sp.lade(True)
    return web.json_response({"ok": True, "berichte": len(en_l.l), "zaehler": len(sp.zaehler.l), "buchungen": len(ks.l), "raeume": len(kl.raeume)})


@R.get("/api/gesund")
async def gesund(req):
    return web.json_response({"ok": True})


def startseite():
    """Nennt dem Browser gleich alle Teile der Oberfläche, damit er sie gleichzeitig lädt statt nacheinander"""
    t, da, offen = (STATISCH / "index.html").read_text("utf-8"), [], ["app.js"]
    while offen:
        n = offen.pop(0)
        if n not in da and (STATISCH / n).is_file():
            da.append(n)
            offen += re.findall(r"""^(?:import|export)\b[^;]*?["']\./([\w-]+\.js)["']""", (STATISCH / n).read_text("utf-8"), re.M)
    vor = '<link rel="preload" href="api/sprache" as="fetch" crossorigin>' + "".join(f'<link rel="modulepreload" href="s/{n}">' for n in da)
    return t.replace("</head>", vor + "</head>").replace('"s/', f'"{FEST[1:]}')


STARTSEITE = startseite()


@R.get("/")
async def start(req):
    return web.Response(text=STARTSEITE, content_type="text/html")


async def fuehre_aus(p, tag):
    """Bericht eines Plans erstellen, so als wäre heute der angegebene Tag"""
    von, bis = plaene.spanne(p, tag)
    i = p["bericht"]
    if i == "zaehler":
        return await erstelle("zaehler", [], bis, bis, p["formate"])
    if i == "gesamt" or i[4:] in BER and not en_l.seite(i[4:]):
        return await erstelle("bericht", (p["bereiche"] or BER) if i == "gesamt" else [i[4:]], von, bis, p["formate"], ausfuehrlich=p.get("detail", True))
    return await erstelle_eigen(i, von, bis, p["formate"], None, p["partei"] or None)


async def laufe_plaene():
    jetzt = datetime.now(sp.tz)
    for p, t in pl.faellig(jetzt):
        try:
            d = await fuehre_aus(p, t.date())
        except ha.HaFehler as e:  # Home Assistant startet vielleicht gerade: später noch einmal, höchstens einen Tag lang
            log.warning("Automatischer Bericht nicht möglich: %s", e)
            if jetzt - t > timedelta(days=1):
                pl.merke(p, jetzt, ok=False, am=jetzt.isoformat(), text=str(e), dateien=[])
            continue
        except Exception as e:
            log.warning("Automatischer Bericht nicht möglich: %s", e)
            pl.merke(p, jetzt, ok=False, am=jetzt.isoformat(), text=str(e) if isinstance(e, (Eingabe, zm.Falsch)) else "Das hat nicht geklappt. Einzelheiten stehen im Protokoll der App.", dateien=[])
            continue
        pl.merke(p, jetzt, ok=True, am=jetzt.isoformat(), text="", dateien=d)
        if p["melden"]:
            JETZT.set(app_sprache())
            await ha.frage({"type": "call_service", "domain": "persistent_notification", "service": "create", "service_data": {"notification_id": f"auswertungen_{p['id']}", "title": T("Neuer Bericht"), "message": T(f"{', '.join(d)} liegt in der App „HA Entity Report“ unter Berichte bereit.")}})


@R.get("/api/plaene")
async def plaene_lesen(req):
    jetzt = datetime.now(sp.tz)
    return web.json_response({"plaene": [pl.zeige(p, jetzt) for p in pl.l], "ordner": str(ORDNER)})


@R.post("/api/plaene/probe")
async def plan_probe(req):
    """Wann der Plan als Nächstes läuft und was dann drinsteht, ohne ihn zu speichern"""
    return web.json_response(pl.zeige(plaene.pruefe({"bericht": "gesamt", "formate": ["pdf"], **{k: v for k, v in (await req.json()).items() if k not in ("bericht", "formate")}}), datetime.now(sp.tz)))


@R.post("/api/plaene")
async def plan_speichern(req):
    jetzt = datetime.now(sp.tz)
    return web.json_response(pl.zeige(pl.speichere(await req.json(), jetzt), jetzt))


@R.delete("/api/plaene/{id}")
async def plan_weg(req):
    pl.loesche(req.match_info["id"])
    return web.json_response({"ok": True})


@R.post("/api/plaene/{id}/jetzt")
async def plan_jetzt(req):
    """Bericht sofort erstellen, der Plan läuft danach wie vorgesehen weiter"""
    p = pl.hole(req.match_info["id"])
    return web.json_response({"dateien": await fuehre_aus(p, sp.heute())})


async def automatik(app):
    """Jede Minute nach fälligen Plänen sehen, dazu alle Viertelstunde das Raumklima zählen"""
    async def lauf():
        runde = -1
        while True:
            runde += 1
            try:
                if not runde % 10 and any(z.get("fuellsensor") for z in sp.zaehler.l):
                    sp.S = {s["entity_id"]: s for s in (await ha.frage({"type": "get_states"}))[0]}
                    sp.ergaenze()
                    if await sp.zaehler.lies_fuellstaende():
                        en_l.vergiss()
                        await sp.lade(True)
                if runde % 15:
                    await laufe_plaene()
                    await asyncio.sleep(60)
                    continue
                if not runde % 60 and (profil() or {}).get("entitaeten"):
                    await ez.melde(runde == 0)
                if not runde % 60 and versprechen.lies():  # Werte von vorher sichern, bevor jemand den alten Zähler ausbaut
                    await sp.lade()
                    versprechen.merke_taeglich(sp)
                if kl.raeume and datetime.now(sp.tz).hour >= 1 or not kl.tage:
                    await kl.zaehle()
                await laufe_plaene()
            except Exception as e:  # noqa: BLE001 – der nächste Lauf versucht es erneut
                log.warning("Automatischer Bericht nicht möglich: %s", e)
            await asyncio.sleep(60)
    async def klima():
        """Kurz nach jeder vollen Stunde, sobald Home Assistant die Stundenwerte gebildet hat"""
        zuletzt = None
        while True:
            jetzt = datetime.now(sp.tz) if sp.tz else None
            try:
                if split_ha.stand(sp.e) and (zuletzt is None or jetzt and jetzt.minute >= 3 and jetzt.hour != zuletzt):
                    JETZT.set(app_sprache())
                    await split_ha.melde(en_l, None, zuletzt is None)
                    sichere_einstellungen(sp.e)
                    zuletzt = datetime.now(sp.tz).hour
            except Exception as e:  # noqa: BLE001 – der nächste Lauf versucht es erneut
                log.warning("Entitäten der Klimageräte nicht möglich: %s", e)
            await asyncio.sleep(60)
    async def korrektur():
        while True:
            try:
                if any(z.get("korrektur") for z in sp.zaehler.l):
                    sp.S = {s["entity_id"]: s for s in (await ha.frage({"type": "get_states"}))[0]} if sp.S else sp.S
                    sp.ergaenze()
                    await sp.zaehler.melde_korrigiert()
            except Exception as e:  # noqa: BLE001 – der nächste Lauf versucht es erneut
                log.warning("Korrigierter Stand nicht möglich: %s", e)
            await asyncio.sleep(300)
    async def vorrat():
        try:  # Messwerte sofort holen, dann ist die erste Seite gleich da
            await sp.lade()
        except Exception as e:  # noqa: BLE001 – dann lädt die Seite selbst
            log.warning("Messwerte noch nicht geladen: %s", e)
        await asyncio.sleep(20)
        try:
            await topologie.vorladen(sp)
        except Exception as e:  # noqa: BLE001 – dann lädt die Seite selbst
            log.warning("Messwerte konnten nicht vorgeladen werden: %s", e)
    t4 = asyncio.create_task(klima())
    t, t2, t3 = asyncio.create_task(lauf()), asyncio.create_task(korrektur()), asyncio.create_task(vorrat())
    yield
    t4.cancel()
    t3.cancel()
    t.cancel()
    t2.cancel()
    await ha.schliesse()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    logging.getLogger("aiohttp.access").setLevel(logging.WARNING)
    app = web.Application(middlewares=[rahmen], client_max_size=40 * 2**20)
    app.add_routes(R)
    app.router.add_static(FEST, STATISCH)
    app.router.add_static("/s/", STATISCH)
    app.cleanup_ctx.append(automatik)
    log.info("Auswertungen gestartet")
    web.run_app(app, port=int(os.environ.get("PORT", "8099")), print=None)
