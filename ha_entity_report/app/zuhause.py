"""Mein Zuhause: Angaben zur Wohnsituation und was die App daraus macht. Übersicht, Entitäten, Dashboard."""
import asyncio
import json
import math
import re
import secrets
from datetime import date, datetime, timedelta

import analyse
import ha
from daten import ENDE, datum, tage
from sprache import T, zahl_lesen
from zaehler import Falsch, Zaehler, slug

LABEL = "Mein Zuhause"
ROLLE = ("eigentuemer", "vermieter", "mieter")
ART = ("efh", "dhh", "rh", "mfh", "whg", "gewerbe")
HEIZ = ("gas", "oel", "fern", "wp", "pellets", "ofen", "kamin")
# Laufende Kosten: Kennung -> (Kostenart, Zeichen, Farbe, üblicher Verteilerschlüssel oder "" wenn nicht auf Mieter umlegbar)
KOSTEN = {
    "miete": ("Miete", "home", "aw", ""), "kredit": ("Kredit", "home", "aw", ""), "hausgeld": ("Hausgeld", "home", "aw", ""), "grundsteuer": ("Grundsteuer", "bericht", "fw", "flaeche"), "muell": ("Müllabfuhr", "tonne", "pv", "personen"), "gebaeude": ("Gebäudeversicherung", "schild", "fw", "flaeche"),
    "haftpflicht": ("Haftpflichtversicherung", "schild", "fw", "flaeche"), "hausrat": ("Hausratversicherung", "schild", "fw", ""), "schornstein": ("Schornsteinfeger", "waerme", "waerme", "einheiten"), "wartung": ("Heizungswartung", "werkzeug", "waerme", "flaeche"), "strasse": ("Straßenreinigung", "auto", "pkw", "flaeche"),
    "regen": ("Niederschlagswasser", "wasser", "wasser", "flaeche"), "allgemein": ("Allgemeinstrom", "bolt", "strom", "flaeche"), "garten": ("Gartenpflege", "baum", "pv", "flaeche"), "hausmeister": ("Hausmeister", "werkzeug", "aw", "flaeche"), "reinigung": ("Gebäudereinigung", "stern", "fw", "flaeche"), "aufzug": ("Aufzug", "hoch", "aw", "flaeche"),
    "ruecklage": ("Instandhaltungsrücklage", "ordner", "aw", ""), "verwaltung": ("Hausverwaltung", "person", "aw", ""), "internet": ("Internet und Telefon", "fluss", "fw", ""), "rundfunk": ("Rundfunkbeitrag", "karte", "fw", ""),
}
JAHR = {"monat": 12, "quartal": 4, "jahr": 1}
# Übliche Einstrahlung je Monat in kWh/m² auf ebener Fläche (Mitteldeutschland) und Anteil des diffusen Lichts
GLOBAL = (19, 35, 76, 120, 154, 160, 158, 135, 91, 50, 23, 14)
DIFFUS = (.72, .65, .58, .52, .5, .5, .5, .5, .52, .6, .7, .76)
GUETE = 0.85  # Verluste durch Wechselrichter, Wärme und Leitungen
# Endenergie je m² und Jahr nach Gebäudeenergiegesetz, Anlage 10
KLASSEN = ((30, "A+"), (50, "A"), (75, "B"), (100, "C"), (130, "D"), (160, "E"), (200, "F"), (250, "G"), (1e9, "H"))
RAUMMETER, OFEN = 1900, 0.8  # kWh je Raummeter trockenes Laubholz, Wirkungsgrad eines Kaminofens


def _n(v, lo=0.0, hi=1e7):
    x = zahl_lesen(v) if v not in (None, "") else None
    if v not in (None, "") and (x is None or not lo <= x <= hi):
        raise Falsch(f"„{v}“ passt hier nicht. Bitte prüf die Zahl.")
    return x


def pruefe(b, alt=None):
    alt = alt or {}
    t = lambda k: b.get(k) if isinstance(b.get(k), dict) else {}
    wahl = lambda w, m, v="": w if w in m else v
    flaeche = lambda x: {"an": bool(x.get("an")), "kwp": _n(x.get("kwp"), 0, 1000), "azimut": int(_n(x.get("azimut"), 0, 360) or 0) if x.get("azimut") not in (None, "") else 180, "neigung": int(_n(x.get("neigung"), 0, 90) or 0) if x.get("neigung") not in (None, "") else 30}
    k, s, w, alte = t("kamin"), t("strom"), t("wasser"), {x["id"]: x for x in alt.get("kosten", [])}
    kosten = []
    for x in (b.get("kosten") or [])[:40]:
        if not isinstance(x, dict):
            continue
        name = KOSTEN[x["art"]][0] if x.get("art") in KOSTEN else str(x.get("name") or "").strip()[:40]
        betrag = _n(x.get("betrag"), 0, 1e7)
        if not name or not betrag:
            continue
        i = re.sub(r"\W", "", str(x.get("id") or ""))[:12] or secrets.token_hex(4)
        kosten.append({"id": i, "art": x["art"] if x.get("art") in KOSTEN else "", "name": name, "betrag": round(betrag, 2), "takt": wahl(x.get("takt"), JAHR, "jahr"), "termin": (datum(x.get("termin")) or date(1970, 1, 1)).isoformat() if datum(x.get("termin")) else "", "buchung": alte.get(i, {}).get("buchung", "")})
    return {"rolle": wahl(b.get("rolle"), ROLLE), "art": wahl(b.get("art"), ART), "flaeche": _n(b.get("flaeche"), 1, 1e6), "personen": _n(b.get("personen"), 1, 1000), "wohnungen": _n(b.get("wohnungen"), 1, 1000), "baujahr": int(_n(b.get("baujahr"), 1000, 2100) or 0) or None,
            "heiz": [x for x in HEIZ if x in (b.get("heiz") or [])], "warmwasser": wahl(b.get("warmwasser"), ("heizung", "strom", "solar")), "kamin": {"rm": _n(k.get("rm"), 0, 1000), "preis": _n(k.get("preis"), 0, 10000), "stunden": _n(k.get("stunden"), 0, 9000), "lohn": _n(k.get("lohn"), 0, 1000)},
            "strom": {"tarif": wahl(s.get("tarif"), ("fest", "dynamisch", "htnt"), "fest"), "wallbox": bool(s.get("wallbox")), "firma": bool(s.get("firma"))}, "pv": flaeche(t("pv")), "balkon": flaeche(t("balkon")), "akku": {"an": bool(t("akku").get("an")), "kwh": _n(t("akku").get("kwh"), 0, 1000)},
            "wasser": {"brunnen": bool(w.get("brunnen")), "zisterne": bool(w.get("zisterne")), "garten": bool(w.get("garten"))}, "kosten": kosten, "entitaeten": bool(b.get("entitaeten", alt.get("entitaeten")))}


# ---------- Rechnen ----------
def ertrag(kwp, azimut, neigung, breite=51.0):
    """Üblicher Solarertrag je Monat in kWh, geschätzt aus Leistung, Ausrichtung, Neigung und geografischer Breite"""
    phi, b, g, aus = math.radians(breite), math.radians(neigung), math.radians(azimut - 180), []
    for m in range(12):
        d = math.radians(23.45 * math.sin(math.radians(360 * (284 + 30.4 * m + 15) / 365)))
        flach = schraeg = 0.0
        for i in range(-48, 49):
            w = math.radians(i * 3.75)
            hoch = math.sin(phi) * math.sin(d) + math.cos(phi) * math.cos(d) * math.cos(w)
            if hoch <= 0.02:
                continue
            sued, west = math.cos(d) * math.cos(w) * math.sin(phi) - math.sin(d) * math.cos(phi), math.cos(d) * math.sin(w)
            flach += hoch
            schraeg += max(0.0, hoch * math.cos(b) + math.sin(b) * (sued * math.cos(g) + west * math.sin(g)))
        r, f = min(5.0, schraeg / flach) if flach else 1, DIFFUS[m]
        licht = GLOBAL[m] * max(0.6, min(1.7, 1 + (51 - abs(breite)) * 0.017)) * ((1 - f) * r + f * (1 + math.cos(b)) / 2 + 0.1 * (1 - math.cos(b)))
        aus.append(kwp * licht * GUETE)
    return aus


def soll(p, breite):
    l = [ertrag(x["kwp"], x["azimut"], x["neigung"], breite) for x in (p["pv"], p["balkon"]) if x["an"] and x["kwp"]]
    return [sum(x) for x in zip(*l)] if l else None


def im_jahr(k):
    return k["betrag"] * JAHR[k["takt"]]


def holz(p):
    k = p["kamin"]
    if "kamin" not in p["heiz"] or not k["rm"]:
        return None
    geld, zeit, waerme = k["rm"] * (k["preis"] or 0), (k["stunden"] or 0) * (k["lohn"] or 0), k["rm"] * RAUMMETER * OFEN
    return {"rm": k["rm"], "geld": round(geld, 2), "stunden": k["stunden"] or 0, "zeit": round(zeit, 2), "waerme": round(waerme), "je": round(geld / waerme * 100, 1), "voll": round((geld + zeit) / waerme * 100, 1)}


def zustandszahl(hoehe):
    """Nach DVGW G 685: 15 °C Gastemperatur, 22 mbar Überdruck, Luftdruck nach der Höhe über dem Meer"""
    return round(273.15 / 288.15 * (1016 - 0.12 * hoehe + 22) / 1013.25, 4)


ENERGIE = [("strom_eur", "Strom", "bolt", "strom"), ("gas_eur", "Gas", "gas", "gas"), ("wasser_eur", "Wasser", "wasser", "wasser"), ("oel_eur", "Heizöl", "wasser", "aw"), ("pel_eur", "Pellets", "waerme", "waerme"), ("fern_eur", "Fernwärme", "home", "fw")]


async def ort():
    try:
        k = (await ha.frage({"type": "get_config"}, zeit=15))[0]
        return float(k.get("latitude") or 51), k.get("elevation")
    except (ha.HaFehler, TypeError, ValueError):
        return 51.0, None


async def uebersicht(en, p, von, bis):
    """Alles für die Seite „Mein Zuhause“"""
    sp = en.sp
    await sp.lade()
    A, heute = sp.auswertung(von, bis, "monat"), sp.heute()
    ende = min(bis, heute)
    n, S = max(1, (ende - von).days + 1), A["summe"]
    anteil = n / 365.25
    eigen_wp = sp.P(ende)["h_ap"] > 0
    liste = [*ENERGIE, *([("wp_eur", "Wärmepumpe", "waerme", "fw")] if eigen_wp else [])]
    posten = [{"name": na, "ic": ic, "farbe": f, "wert": round(S[k], 2), "energie": True, "feld": k} for k, na, ic, f in liste if S.get(k)]
    posten += [{"name": k["name"], "ic": KOSTEN.get(k["art"], ("", "euro", "aw"))[1], "farbe": KOSTEN.get(k["art"], ("", "", "aw"))[2], "wert": round(im_jahr(k) * anteil, 2), "energie": False} for k in p["kosten"]]
    h = holz(p)
    if h and h["geld"]:
        posten.append({"name": "Brennholz", "ic": "baum", "farbe": "waerme", "wert": round(h["geld"] * anteil, 2), "energie": False})
    fest = sum(x["wert"] for x in posten if not x["energie"])
    gut = round((S.get("einsp_eur") or 0) + (S.get("erst_eur") or 0), 2)
    ges = sum(x["wert"] for x in posten)
    monate = [{"key": k, "energie": round(sum(A["werte"][f][i] or 0 for f, *_ in liste if f in A["werte"]), 2), "fest": round(fest * t / n, 2)} for i, (k, t) in enumerate(zip(A["keys"], A["tage"])) if t]
    prog = None
    if A["prognose"] and A["laufend"]:
        prog = round(sum(A["prognose"].get(f) or 0 for f, *_ in liste) + fest / n * ((bis - von).days + 1), 0)
    fl, pe = p["flaeche"] or analyse.flaeche(sp), p["personen"] or analyse.personen(sp)
    # Wärme je m² und Jahr mit den Klassen des Energieausweises
    waerme = None
    j, voll = analyse.jahreswert(sp, "heiz_kwh", analyse.HEIZEN)
    if j and fl:
        w = (j + (h["waerme"] if h else 0)) / fl
        waerme = {"wert": round(w), "klasse": next(k for g, k in KLASSEN if w <= g), "kwh": round(j), "holz": h["waerme"] if h else 0}
    breite, hoehe = await ort()
    so, sonne = soll(p, breite), None
    if so or S.get("pv_kwh"):
        l = []
        for i, (k, t) in enumerate(zip(A["keys"], A["tage"])):
            y, m = int(k[:4]), int(k[5:7])
            tm = (date(y + m // 12, m % 12 + 1, 1) - date(y, m, 1)).days
            l.append({"key": k, "ist": A["werte"]["pv_kwh"][i], "soll": round(so[m - 1], 1) if so else None, "bis": round(so[m - 1] * t / tm, 1) if so else None})
        ab = sp.erst.get("pv")
        messbar = [x for x in l if ab and x["key"] >= ab.isoformat()[:7] and x["ist"] is not None]
        su, si = sum(x["bis"] or 0 for x in messbar), sum(x["ist"] or 0 for x in messbar)
        sonne = {"monate": l, "jahr": round(sum(so)) if so else None, "soll": round(su) if so else None, "ist": round(si), "quote": round(si / su * 100) if so and su else None}
        am = await analyse.amortisation(en, von, bis)
        sonne["amort"] = am.get("karten") or None
    termine = [{"name": k["name"], "am": k["termin"], "ic": KOSTEN.get(k["art"], ("", "kalender"))[1]} for k in p["kosten"] if k["termin"] >= heute.isoformat()]
    termine += [{"name": f"{g} Vertragsende", "am": d.isoformat(), "ic": "bericht"} for g, i in (("Strom", ENDE["strom"]), ("Gas", ENDE["gas"]), ("Wasser", ENDE["wasser"])) if (d := datum(sp.S.get(i, {}).get("state"))) and d >= heute]
    if p["rolle"] == "vermieter":
        termine.append({"name": f"Nebenkostenabrechnung {heute.year - 1} zustellen", "am": f"{heute.year}-12-31", "ic": "brief"})
    P = sp.P(ende)
    tipps = []
    if "gas" in p["heiz"] and hoehe is not None and P["g_zz"] and abs(P["g_zz"] - (z := zustandszahl(float(hoehe)))) > 0.008:
        tipps.append({"ic": "gas", "titel": "Zustandszahl prüfen", "text": f"Für deine Höhenlage sind etwa {z:.4f}".replace(".", ",") + " üblich, eingetragen ist ein anderer Wert. Der genaue steht auf deiner Gasrechnung.", "ziel": "preise"})
    if S.get("pv_kwh") and not p["akku"]["an"]:
        tipps.append({"ic": "batterie", "titel": "Lohnt sich ein Speicher?", "text": "Die App rechnet es mit deinen echten Stundenwerten durch.", "ziel": "vorlagen"})
    if not S.get("pv_kwh") and p["rolle"] != "mieter" and p["art"] != "whg" and not p["pv"]["an"]:
        tipps.append({"ic": "sonne", "titel": "Was brächte eine Solaranlage?", "text": f"10 kWp nach Süden liefern bei dir im Jahr rund {round(sum(ertrag(10, 180, 30, breite)), -2):.0f} kWh.", "ziel": ""})
    if p["strom"]["tarif"] == "dynamisch":
        tipps.append({"ic": "bolt", "titel": "Dynamischer Tarif", "text": "Trag unter Preise den Durchschnitt des Monats ein. Die App rechnet mit einem Preis je Tag.", "ziel": "preise"})
    if p["rolle"] == "vermieter" and not sp.grund.d["parteien"]:
        tipps.append({"ic": "home", "titel": "Wohnungen eintragen", "text": "Dann verteilt die App die Kosten und schreibt die Abrechnung für jeden Mieter.", "ziel": "grunddaten"})
    return {"von": A["von"], "bis": A["bis"], "titel": A["titel"], "tage": n, "laufend": A["laufend"], "posten": sorted(posten, key=lambda x: -x["wert"]), "gesamt": round(ges, 2), "gut": gut, "netto": round(ges - gut, 2), "monat": round((ges - gut) / n * 30.4375, 2), "m2": round((ges - gut) / n * 30.4375 / fl, 2) if fl else None, "person": round((ges - gut) / n * 30.4375 / pe, 2) if pe else None, "tag": round((ges - gut) / n, 2), "prognose": prog,
            "monate": monate, "waerme": waerme, "holz": h, "sonne": sonne, "termine": sorted(termine, key=lambda x: x["am"])[:6], "tipps": tipps[:4], "fluss": {k: round(S[k], 1) for k in ("strom_kwh", "pv_kwh", "eigen_kwh", "einsp_kwh", "akku_aus", "last_kwh", "pkw_kwh", "gas_kwh", "gas_m3", "wasser_m3", "wp_kwh", "oel_l", "pel_kg", "fern_kwh", "autarkie") if S.get(k)}, "flaeche": fl, "personen": pe, "co2": round((S.get("gas_kwh") or 0) * 0.1814 + (S.get("strom_kwh") or 0) * 0.35)}


# ---------- Übernehmen ----------
def buche(p, ks):
    """Laufende Kosten zusätzlich auf der Seite „Kosten“ führen, damit Nebenkostenabrechnung und Berichte sie kennen"""
    anfang = date.today().replace(month=1, day=1).isoformat()
    da, n = {x["id"] for x in ks.l}, 0
    for k in p["kosten"]:
        if k["buchung"] and k["buchung"] not in da:
            k["buchung"] = ""
        fremd = any(x["kategorie"].lower() == k["name"].lower() and not x["stelle"] and x["id"] != k["buchung"] for x in ks.l)
        if fremd and not k["buchung"]:
            continue  # schon von Hand erfasst
        alt = next((x for x in ks.l if x["id"] == k["buchung"]), None)
        if alt and abs(alt["betrag"] - k["betrag"]) < 0.005 and alt["takt"] == k["takt"]:
            continue
        k["buchung"] = ks.buche({**(alt or {"datum": anfang}), "id": k["buchung"] or None, "kategorie": k["name"], "betrag": k["betrag"], "takt": k["takt"]})["id"]
        n += 1
    return n


def themen(p, vorher):
    """Passende Themen, Gewähltes bleibt"""
    t = set(vorher or []) | {"strom"} | {x for x in p["heiz"] if x != "kamin"}
    t |= {"pv"} if p["pv"]["an"] or p["balkon"]["an"] else set()
    t |= {"akku"} if p["akku"]["an"] else set()
    t |= {"pkw"} if p["strom"]["firma"] else set()
    t |= {"mieter", "kosten"} if p["rolle"] == "vermieter" else set()
    t |= {"kosten"} if p["kosten"] or "kamin" in p["heiz"] else set()
    return t | {"wasser"}


def berichte(p, q):
    """[(Vorlage, Grund)] passend zu dieser Konstellation, soweit Messgeräte da sind"""
    l = [("steckbrief", "Alles auf einer Seite")]
    if p["pv"]["an"] or p["balkon"]["an"]:
        l += [("solar", "Ertrag, Eigenverbrauch und Nutzen"), ("solar_amort", "Wann die Anlage bezahlt ist")]
        l += [("solar_speicher", "Was der Speicher bringt")] if p["akku"]["an"] else [("solar_check", "Lohnt sich ein Speicher?")]
    if "gas" in p["heiz"]:
        l.append(("gaswetter", "Sparsamer geheizt oder nur milder Winter?"))
    if "wp" in p["heiz"]:
        l.append(("wpcheck", "Arbeitszahl und Preis der Wärme"))
    if "ofen" in p["heiz"]:
        l.append(("ofencheck", "Was die Elektroöfen kosten"))
    if {"oel", "pellets"} & set(p["heiz"]):
        l.append(("vorrat", "Wie lange der Vorrat reicht"))
    l += [("wassercheck", "Verbrauch je Person und undichte Stellen"), ("stromfresser", "Welche Geräte viel brauchen"), ("tarifcheck", "Lohnt sich ein anderer Tarif?")]
    if p["strom"]["firma"]:
        l.append(("elektro", "Ladestrom für den Arbeitgeber"))
    if p["rolle"] == "vermieter":
        l.append(("mietspiegel", "Betriebskosten je m²"))
    return l


# ---------- Entitäten ----------
ENT = {
    "wohnkosten": ("Wohnkosten je Monat", "€", "monetary", "mdi:home-city", "monat"), "energiekosten": ("Energiekosten dieses Jahr", "€", "monetary", "mdi:cash", "energie"), "hochrechnung": ("Wohnkosten Hochrechnung Jahr", "€", "monetary", "mdi:chart-line", "prognose"), "je_m2": ("Wohnkosten je m² und Monat", "€", "monetary", "mdi:ruler-square", "m2"),
    "waerme": ("Heizwärme je m² und Jahr", "kWh/m²", None, "mdi:radiator", "waerme"), "klasse": ("Energieklasse nach Verbrauch", None, None, "mdi:alpha-c-box", "klasse"), "solar_soll": ("Solarertrag im Vergleich zum Üblichen", "%", None, "mdi:solar-power", "quote"), "solar_monat": ("Üblicher Solarertrag diesen Monat", "kWh", None, "mdi:solar-power-variant", "sollmonat"),
    "autarkie": ("Autarkiegrad dieses Jahr", "%", None, "mdi:home-lightning-bolt", "autarkie"), "bezahlt": ("Solaranlage bezahlt", "%", None, "mdi:piggy-bank", "bezahlt"), "co2": ("CO₂ durch Strom und Gas dieses Jahr", "kg", None, "mdi:molecule-co2", "co2"), "termin": ("Nächster Termin ums Haus", None, None, "mdi:calendar", "termin"),
}


async def entwerte(en, p):
    sp = en.sp
    await sp.lade()
    h = sp.heute()
    U = await uebersicht(en, p, date(h.year, 1, 1), date(h.year, 12, 31))
    s, w = U["sonne"] or {}, U["waerme"] or {}
    bezahlt = None
    a = sp.e["anlage"]
    if a["kosten"]:
        start = date.fromisoformat(a["start"]) if a["start"] else None
        mess, vor, _ = analyse.bisher(sp, "solar_eur", start, analyse.SONNE)
        if mess is not None:
            bezahlt = round(max(0, mess + (vor or 0)) / max(1, a["kosten"] - (a["foerderung"] or 0) + (a["akku_kosten"] or 0)) * 100, 1)
    x = {"monat": U["monat"], "energie": round(sum(y["wert"] for y in U["posten"] if y["energie"]), 2), "prognose": U["prognose"], "m2": U["m2"], "waerme": w.get("wert"), "klasse": w.get("klasse"), "quote": s.get("quote"), "sollmonat": next((m["soll"] for m in s.get("monate", []) if m["key"] == h.isoformat()[:7]), None), "autarkie": round(U["fluss"]["autarkie"], 1) if "autarkie" in U["fluss"] else None, "bezahlt": bezahlt, "co2": U["co2"], "termin": f"{U['termine'][0]['name']}, {date.fromisoformat(U['termine'][0]['am']):%d.%m.%Y}" if U["termine"] else None}
    return {k: x[v[4]] for k, v in ENT.items() if x[v[4]] is not None}


def _thema(k):
    return f"homeassistant/sensor/auswertungen_haus/{k}/config"


async def melde(en, p, neu=False):
    """Werte an Home Assistant geben, beim ersten Mal die Entitäten anlegen. Liefert {Kennung: Wert}"""
    w = await entwerte(en, p)
    befehle = []
    if neu:
        ger = {"identifiers": ["auswertungen_haus"], "name": T("Mein Zuhause"), "manufacturer": "HA Entity Report", "model": T("Kennzahlen zur Wohnsituation")}
        for k, (n, e, dk, ic, _) in ENT.items():
            c = {"device": ger, "state_topic": "auswertungen/haus", "origin": {"name": "HA Entity Report"}, "name": T(n), "unique_id": f"auswertungen_haus_{k}", "default_entity_id": f"sensor.{slug(T('Mein Zuhause'))}_{k}", "icon": ic, "value_template": f"{{{{ value_json.{k} }}}}", **({"unit_of_measurement": e} if e else {}), **({"device_class": dk} if dk else {}), **({"state_class": "measurement"} if e and dk != "monetary" else {})}
            befehle.append(Zaehler.sende(_thema(k), c if k in w else ""))
    try:
        await ha.frage(*befehle, Zaehler.sende("auswertungen/haus", w))
    except ha.HaFehler as e:
        raise Falsch("Die Entitäten ließen sich nicht anlegen. Dafür muss in Home Assistant die MQTT-Integration laufen.") from e
    return w


async def raeume_auf():
    await ha.frage(*[Zaehler.sende(_thema(k), "") for k in ENT], Zaehler.sende("auswertungen/haus", ""))


async def kennungen():
    """{Kennung: entity_id} der angelegten Entitäten, dazu Label setzen wie bei den Zählern"""
    for _ in range(10):
        ent, ger, lab = await ha.frage({"type": "config/entity_registry/list"}, {"type": "config/device_registry/list"}, {"type": "config/label_registry/list"})
        d = {x["unique_id"][18:]: x["entity_id"] for x in ent if str(x.get("unique_id") or "").startswith("auswertungen_haus_")}
        g = next((x for x in ger if any(y[1] == "auswertungen_haus" for y in x["identifiers"])), None)
        if d and g:
            l = next((x["label_id"] for x in lab if x["name"].lower() == LABEL.lower()), None) or (await ha.frage({"type": "config/label_registry/create", "name": LABEL, "icon": "mdi:home-heart"}))[0]["label_id"]
            if l not in g.get("labels", []):
                await ha.frage({"type": "config/device_registry/update", "device_id": g["id"], "labels": sorted({*g.get("labels", []), l})})
            return d
        await asyncio.sleep(0.5)
    raise Falsch("Home Assistant hat die Entitäten nicht angelegt. Läuft die MQTT-Integration?")


# ---------- Dashboard in Home Assistant ----------
PFAD = "mein-zuhause"


async def dashboard(sp, p):
    """Eigenes Dashboard mit Karten von Home Assistant, passend zu Wohnsituation und Messgeräten"""
    e, q = await kennungen(), sp.quellen()
    kachel = lambda k, f="blue", **x: {"type": "tile", "entity": e[k], "color": f, **x} if k in e else None
    ueber = lambda t, ic: {"type": "heading", "heading": T(t), "icon": ic}
    graph = lambda t, l, f="bar": {"type": "statistics-graph", "title": T(t), "entities": [x for x in l if x], "chart_type": f, "period": "month", "days_to_show": 365, "stat_types": ["change"], "grid_options": {"columns": "full"}}
    messer = lambda k, lo, hi, gr, **x: {"type": "gauge", "entity": e[k], "min": lo, "max": hi, "needle": True, "severity": gr, **x} if k in e else None
    abschnitt = lambda t, ic, *l: {"type": "grid", "cards": [ueber(t, ic), *[x for x in l if x]]}
    s = [abschnitt("Kosten", "mdi:cash", kachel("wohnkosten", "deep-purple"), kachel("je_m2", "deep-purple"), kachel("hochrechnung", "indigo"), kachel("energiekosten", "amber"), kachel("termin", "blue-grey", grid_options={"columns": "full"}))]
    if q.get("strom"):
        s.append(abschnitt("Strom", "mdi:flash", graph("Netzbezug je Monat", [q["strom"]]), kachel("co2", "green")))
    if q.get("pv"):
        s.append(abschnitt("Solaranlage", "mdi:solar-power", messer("autarkie", 0, 100, {"green": 50, "yellow": 25, "red": 0}), messer("solar_soll", 0, 150, {"green": 90, "yellow": 70, "red": 0}), kachel("bezahlt", "green"), kachel("solar_monat", "amber"), graph("Solarertrag je Monat", [q["pv"], q.get("einspeisung")])))
    if (h := [q[k] for k in ("gas", "wp_strom", "oel", "pellets", "fern", "ofen1") if q.get(k)]):
        s.append(abschnitt("Heizung", "mdi:radiator", kachel("klasse", "orange"), kachel("waerme", "orange"), *[graph("Verbrauch je Monat", [x]) for x in h[:2]]))
    if q.get("wasser"):
        s.append(abschnitt("Wasser", "mdi:water", graph("Wasserverbrauch je Monat", [q["wasser"], q.get("garten")])))
    l = (await ha.frage({"type": "lovelace/dashboards/list"}))[0]
    if not any(x.get("url_path") == PFAD for x in l):
        await ha.frage({"type": "lovelace/dashboards/create", "url_path": PFAD, "title": T("Mein Zuhause"), "icon": "mdi:home-heart", "show_in_sidebar": True, "require_admin": False, "mode": "storage"})
    await ha.frage({"type": "lovelace/config/save", "url_path": PFAD, "config": {"title": T("Mein Zuhause"), "views": [{"title": T("Übersicht"), "type": "sections", "max_columns": 3, "sections": s}]}})
    return PFAD
