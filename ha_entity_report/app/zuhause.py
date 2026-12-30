"""Mein Zuhause: Angaben zur Wohnsituation und was die App daraus macht. Übersicht, Entitäten, Dashboard."""
import asyncio
import json
import math
import re
import secrets
from datetime import date, timedelta

import analyse
import bedarf
import ha
import split
from daten import AKKU, ENDE, PV, datum

MAX_SPEICHER = len(AKKU)
from sprache import T, zahl_lesen
from zaehler import Falsch, Zaehler, slug

LABEL = "Mein Zuhause"
ROLLE = ("eigentuemer", "vermieter", "mieter")
ART = ("efh", "dhh", "rh", "mfh", "whg", "gewerbe")
HEIZ = ("gas", "oel", "fluessig", "fern", "wp", "pellets", "ofen", "kamin")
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


def speicher_plaetze(ak, ba, alt, wahl, ganz):
    """Jeder Speicher behält seinen Platz und damit seine Sensoren, auch wenn ein anderer dazukommt oder wegfällt"""
    l = ak.get("geraete") if isinstance(ak.get("geraete"), list) else None
    if l is None:  # Angaben aus Version 1.17.3 und älter: eine Bauart, eine Kapazität für alle
        n, kwh = ganz(ak.get("anzahl"), 1, 3, 1), _n(ak.get("kwh"), 0, 1000)
        l = [{"aufbau": ak.get("aufbau"), "kwh": round(kwh / n, 3) if kwh else None, "platz": i + 1} for i in range(n)]
    l = [x for x in l if isinstance(x, dict)][:MAX_SPEICHER - bool(ba.get("an") and ba.get("speicher"))] or [{}]
    a, frei = alt.get("akku") or {}, list(range(1, MAX_SPEICHER + 1))
    war = {x["platz"] for x in a.get("geraete") or []} if a.get("an") else set()
    fest = [x.get("platz") if x.get("platz") in frei else None for x in l]
    b = ba.get("platz") or (alt.get("balkon") or {}).get("platz")
    if b is None and ba.get("speicher"):
        b = len(l) + 1 if ak.get("an") else 1
    if b in frei and not (ak.get("an") and b in fest):
        frei.remove(b)
    else:
        b = None
    belegt, aus = set(), []
    for x, w in zip(l, fest):  # erst die bekannten Plätze, damit ein neuer Speicher keinen davon nimmt
        if w in frei and w not in belegt:
            belegt.add(w)
    frei_neu = [i for i in frei if i not in belegt]
    for x, w in zip(l, fest):
        if w in belegt:
            belegt.discard(w)
        else:
            w = next((i for i in frei_neu if i not in war), frei_neu[0])
            frei_neu.remove(w)
        aus.append({"name": str(x.get("name") or "").strip()[:30], "kwh": _n(x.get("kwh"), 0, 1000), "aufbau": wahl(x.get("aufbau"), ("ac", "hybrid", "module"), "ac"), "platz": w})
    if ba.get("speicher") and b is None:
        b = next((i for i in frei_neu if i not in war), frei_neu[0])
    return aus, b


def pruefe(b, alt=None):
    alt = alt or {}
    t = lambda k, o=b: o.get(k) if isinstance(o.get(k), dict) else {}
    wahl = lambda w, m, v="": w if w in m else v
    ganz = lambda v, lo, hi, d: int(_n(v, lo, hi)) if v not in (None, "") else d
    dach = lambda x, n=30: {"name": str(x.get("name") or "").strip()[:30], "kwp": _n(x.get("kwp"), 0, 1000), "azimut": ganz(x.get("azimut"), 0, 360, 180), "neigung": ganz(x.get("neigung"), 0, 90, n)}
    k, s, w, pv, ba, ak, wp, au, alte = t("kamin"), t("strom"), t("wasser"), t("pv"), t("balkon"), t("akku"), t("wp"), t("auto"), {x["id"]: x for x in alt.get("kosten", [])}
    fl = pv.get("flaechen") if isinstance(pv.get("flaechen"), list) and pv["flaechen"] else [pv] if pv.get("kwp") not in (None, "") else [{}]
    if "auto" not in b and (s.get("wallbox") or s.get("firma")):  # Angaben aus Version 1.16
        au = {"an": True, "wer": "firma" if s.get("firma") else "privat"}
    kl = t("klima") if "klima" in b else alt.get("klima") or {}
    ger, bplatz = speicher_plaetze(ak, ba, alt, wahl, ganz)
    kosten = []
    for x in (b.get("kosten") or [])[:40]:
        if not isinstance(x, dict):
            continue
        name = KOSTEN[x["art"]][0] if x.get("art") in KOSTEN else str(x.get("name") or "").strip()[:40]
        betrag = _n(x.get("betrag"), 0, 1e7)
        if not name or not betrag:
            continue
        i = re.sub(r"\W", "", str(x.get("id") or ""))[:12] or secrets.token_hex(4)
        kosten.append({"id": i, "art": x["art"] if x.get("art") in KOSTEN else "", "name": name, "betrag": round(betrag, 2), "takt": wahl(x.get("takt"), JAHR, "jahr"), "termin": datum(x.get("termin")).isoformat() if datum(x.get("termin")) else "", "buchung": alte.get(i, {}).get("buchung", "")})
    auto = {"an": bool(au.get("an")), "wer": wahl(au.get("wer"), ("privat", "firma", "beides"), "privat"), "antrieb": wahl(au.get("antrieb"), ("elektro", "hybrid"), "elektro"), "rueck": wahl(au.get("rueck"), ("nein", "haus", "netz"), "nein"), "kwh": _n(au.get("kwh"), 0, 1000)}
    return {"rolle": wahl(b.get("rolle"), ROLLE), "art": wahl(b.get("art"), ART), "flaeche": _n(b.get("flaeche"), 1, 1e6), "personen": _n(b.get("personen"), 1, 1000), "wohnungen": _n(b.get("wohnungen"), 1, 1000), "baujahr": ganz(b.get("baujahr"), 1000, 2100, None),
            "heiz": [x for x in HEIZ if x in (b.get("heiz") or [])], "zentral": bool(b.get("zentral")), "verteilt": wahl(b.get("verteilt"), ("hkv", "waerme"), "hkv"), "warmwasser": wahl(b.get("warmwasser"), ("heizung", "strom", "bwwp", "solar")), "thermie": bool(b.get("thermie")),
            "wp": {"art": wahl(wp.get("art"), ("luft", "erde", "wasser")), "eigen": bool(wp.get("eigen")), "waerme": bool(wp.get("waerme", True))}, "ofen": {"n": ganz(t("ofen").get("n"), 1, 6, 1), "nacht": bool(t("ofen").get("nacht"))}, "tank": {x: _n(t("tank").get(x), 0, 1e6) for x in ("oel", "fluessig", "pellets")},
            "kamin": {"rm": _n(k.get("rm"), 0, 1000), "preis": _n(k.get("preis"), 0, 10000), "stunden": _n(k.get("stunden"), 0, 9000), "lohn": _n(k.get("lohn"), 0, 1000)},
            "strom": {"tarif": wahl(s.get("tarif"), ("fest", "dynamisch", "htnt"), "fest"), "wallbox": auto["an"], "firma": auto["an"] and auto["wer"] != "privat"}, "auto": auto,
            "pv": {"an": bool(pv.get("an")), "flaechen": [dach(x) for x in fl[:6] if isinstance(x, dict)], "betrieb": wahl(pv.get("betrieb"), ("ueberschuss", "voll", "gemischt", "null"), "ueberschuss"), "zaehler": max(2 if pv.get("betrieb") == "gemischt" else 1, ganz(pv.get("zaehler"), 1, 3, 1)), "misst": wahl(pv.get("misst"), ("module", "haus"), "module"), "start": datum(pv.get("start")).isoformat() if datum(pv.get("start")) else "", "kosten": _n(pv.get("kosten"), 0, 1e7)},
            "balkon": {"an": bool(ba.get("an")), **dach(ba, 70), "betrieb": wahl(ba.get("betrieb"), ("ueberschuss", "null"), "ueberschuss"), "speicher": bool(ba.get("speicher")), "kwh": _n(ba.get("kwh"), 0, 100), "misst": wahl(ba.get("misst"), ("module", "haus"), "haus"), "platz": bplatz},
            "akku": {"an": bool(ak.get("an")), "geraete": ger, "kwh": round(sum(x["kwh"] or 0 for x in ger), 3) or None, "netz": bool(ak.get("netz")), "kosten": _n(ak.get("kosten"), 0, 1e7)},
            "klima": {"an": bool(kl.get("an")), "geraete": split.pruefe_alle(kl.get("geraete") or [{}]) if kl.get("an") else []},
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
    l = [ertrag(x["kwp"], x["azimut"], x["neigung"], breite) for x in [*(p["pv"]["flaechen"] if p["pv"]["an"] else []), *([p["balkon"]] if p["balkon"]["an"] else [])] if x["kwp"]]
    return [sum(x) for x in zip(*l)] if l else None


def im_jahr(k):
    return k["betrag"] * JAHR[k["takt"]]


def holz(p, gemessen=None):
    k = {**p["kamin"], **({"rm": gemessen} if gemessen else {})}
    if "kamin" not in p["heiz"] or not k["rm"]:
        return None
    geld, zeit, waerme = k["rm"] * (k["preis"] or 0), (k["stunden"] or 0) * (k["lohn"] or 0), k["rm"] * RAUMMETER * OFEN
    return {"rm": k["rm"], "geld": round(geld, 2), "stunden": k["stunden"] or 0, "zeit": round(zeit, 2), "waerme": round(waerme), "je": round(geld / waerme * 100, 1), "voll": round((geld + zeit) / waerme * 100, 1)}


def zustandszahl(hoehe):
    """Nach DVGW G 685: 15 °C Gastemperatur, 22 mbar Überdruck, Luftdruck nach der Höhe über dem Meer"""
    return round(273.15 / 288.15 * (1016 - 0.12 * hoehe + 22) / 1013.25, 4)


def holzverbrauch(sp):
    """Raummeter in den letzten zwölf Monaten, sobald der Vorrat fast ein Jahr lang abgelesen ist"""
    ab, su = (sp.heute() - timedelta(365)).isoformat()[:7], 0
    for z in sp.zaehler.l:
        if z["art"] == "holz" and len(z["ablesungen"]) > 1 and z["ablesungen"][0]["zeit"][:10] <= (sp.heute() - timedelta(330)).isoformat():
            su += sum(v for k, v in sp.zaehler.zeige(z)["monate"].items() if k > ab)
    return round(su, 1) or None


ENERGIE = [("strom_eur", "Strom", "bolt", "strom"), ("gas_eur", "Gas", "gas", "gas"), ("wasser_eur", "Wasser", "wasser", "wasser"), ("oel_eur", "Heizöl", "wasser", "aw"), ("flu_eur", "Flüssiggas", "gas", "gas"), ("pel_eur", "Pellets", "waerme", "waerme"), ("fern_eur", "Fernwärme", "home", "fw")]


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
    h = holz(p, holzverbrauch(sp))
    if h and h["geld"]:
        posten.append({"name": "Brennholz", "ic": "baum", "farbe": "waerme", "wert": round(h["geld"] * anteil, 2), "energie": False})
    fest = sum(x["wert"] for x in posten if not x["energie"])
    gut = round((S.get("einsp_eur") or 0) + (S.get("erst_eur") or 0), 2)
    ges = sum(x["wert"] for x in posten)
    monate = [{"key": k, "energie": round(sum(A["werte"][f][i] or 0 for f, *_ in liste if f in A["werte"]), 2), "fest": round(fest * t / n, 2)} for i, (k, t) in enumerate(zip(A["keys"], A["tage"])) if t]
    if (bis - von).days < 62:  # kurze Zeiträume Tag für Tag, ein einzelner Balken sagt nichts
        B = sp.auswertung(von, bis, "tag")
        monate = [{"key": k, "energie": round(sum(B["werte"][f][i] or 0 for f, *_ in liste if f in B["werte"]), 2), "fest": round(fest / n, 2)} for i, k in enumerate(B["keys"]) if B["tage"][i]]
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
    if S.get("pv_kwh") and not bedarf.speicher(p) and not bedarf.ohne_einspeisung(p) and p["pv"]["betrieb"] != "voll":
        tipps.append({"ic": "batterie", "titel": "Lohnt sich ein Speicher?", "text": "Die App rechnet es mit deinen echten Stundenwerten durch.", "ziel": "vorlagen"})
    if not S.get("pv_kwh") and p["rolle"] != "mieter" and p["art"] != "whg" and not p["pv"]["an"]:
        tipps.append({"ic": "sonne", "titel": "Was brächte eine Solaranlage?", "text": f"10 kWp nach Süden liefern bei dir im Jahr rund {round(sum(ertrag(10, 180, 30, breite)), -2):.0f} kWh.", "ziel": ""})
    if p["strom"]["tarif"] == "dynamisch":
        tipps.append({"ic": "bolt", "titel": "Dynamischer Tarif", "text": "Trag unter Preise den Durchschnitt des Monats ein. Die App rechnet mit einem Preis je Tag.", "ziel": "preise"})
    if p["rolle"] == "vermieter" and not sp.grund.d["parteien"]:
        tipps.append({"ic": "home", "titel": "Wohnungen eintragen", "text": "Dann verteilt die App die Kosten und schreibt die Abrechnung für jeden Mieter.", "ziel": "grunddaten"})
    return {"von": A["von"], "bis": A["bis"], "titel": A["titel"], "stufe": "tag" if (bis - von).days < 62 else "monat", "tage": n, "laufend": A["laufend"], "posten": sorted(posten, key=lambda x: -x["wert"]), "gesamt": round(ges, 2), "gut": gut, "netto": round(ges - gut, 2), "monat": round((ges - gut) / n * 30.4375, 2), "m2": round((ges - gut) / n * 30.4375 / fl, 2) if fl else None, "person": round((ges - gut) / n * 30.4375 / pe, 2) if pe else None, "tag": round((ges - gut) / n, 2), "prognose": prog,
            "monate": monate, "waerme": waerme, "holz": h, "sonne": sonne, "termine": sorted(termine, key=lambda x: x["am"])[:6], "tipps": tipps[:4], "fluss": {k: round(S[k], 1) for k in ("strom_kwh", "pv_kwh", "eigen_kwh", "einsp_kwh", "akku_aus", "last_kwh", "pkw_kwh", "gas_kwh", "gas_m3", "wasser_m3", "wp_kwh", "oel_l", "flu_l", "auto_aus", "pel_kg", "fern_kwh", "autarkie") if S.get(k)}, "flaeche": fl, "personen": pe, "co2": round((S.get("gas_kwh") or 0) * 0.1814 + (S.get("strom_kwh") or 0) * 0.35)}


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


# ---------- Entitäten ----------
_EN = ("€", "monetary")
# Kennung: (Name, Einheit, Geräteklasse, Zeichen)
ENT = {
    "wohnkosten": ("Wohnkosten je Monat", *_EN, "mdi:home-city"), "energiekosten": ("Energiekosten dieses Jahr", *_EN, "mdi:cash"), "hochrechnung": ("Wohnkosten Hochrechnung Jahr", *_EN, "mdi:chart-line"), "je_m2": ("Wohnkosten je m² und Monat", *_EN, "mdi:ruler-square"),
    "waerme": ("Heizwärme je m² und Jahr", "kWh/m²", None, "mdi:radiator"), "klasse": ("Energieklasse nach Verbrauch", None, None, "mdi:alpha-c-box"), "heizkosten": ("Heizkosten dieses Jahr", *_EN, "mdi:radiator"), "waermepreis": ("Preis je kWh Wärme", "ct/kWh", None, "mdi:thermometer-lines"), "heizgradtage": ("Heizgradtage dieses Jahr", "Kd", None, "mdi:thermometer-low"), "heizgradtage_monat": ("Heizgradtage diesen Monat", "Kd", None, "mdi:thermometer-low"), "waerme_je_hgt": ("Heizenergie je Heizgradtag dieses Jahr", "kWh/Kd", None, "mdi:radiator"), "kosten_je_hgt": ("Heizkosten je Heizgradtag dieses Jahr", "€/Kd", None, "mdi:cash"), "arbeitszahl": ("Arbeitszahl der Wärmepumpe dieses Jahr", None, None, "mdi:heat-pump"),
    **{f"vorrat_{k}": (f"{n}, Füllstand", "%", None, "mdi:barrel" if k != "pellets" else "mdi:grain") for k, (n, _) in bedarf.VORRAT.items()}, **{f"reicht_{k}": (f"{n} reicht bis", None, "date", "mdi:calendar-alert") for k, (n, _) in bedarf.VORRAT.items()},
    "solar_soll": ("Solarertrag im Vergleich zum Üblichen", "%", None, "mdi:solar-power"), "solar_monat": ("Üblicher Solarertrag diesen Monat", "kWh", None, "mdi:solar-power-variant"), "solar_nutzen": ("Nutzen der Solaranlage dieses Jahr", *_EN, "mdi:piggy-bank-outline"), "autarkie": ("Autarkiegrad dieses Jahr", "%", None, "mdi:home-lightning-bolt"), "eigenquote": ("Eigenverbrauchsquote dieses Jahr", "%", None, "mdi:home-import-outline"), "bezahlt": ("Solaranlage bezahlt", "%", None, "mdi:piggy-bank"),
    "klima_cop": ("COP beim Heizen dieses Jahr, geschätzt", None, None, "mdi:air-conditioner"), "ww_cop": ("COP beim Warmwasser dieses Jahr, geschätzt", None, None, "mdi:water-boiler"), "klima_kosten": ("Stromkosten Klima und Wärmepumpen dieses Jahr", *_EN, "mdi:air-conditioner"),
    "speicher_eta": ("Wirkungsgrad des Speichers dieses Jahr", "%", None, "mdi:battery-sync"), "speicher_zyklen": ("Vollzyklen des Speichers dieses Jahr", None, None, "mdi:battery-charging-100"),
    "ladestrom": ("Ladestrom diesen Monat", "kWh", None, "mdi:ev-station"), "ladekosten": ("Ladekosten diesen Monat", *_EN, "mdi:ev-station"), "erstattung": ("Erstattung Ladestrom diesen Monat", *_EN, "mdi:cash-refund"), "auto_zurueck": ("Strom aus dem Auto diesen Monat", "kWh", None, "mdi:car-electric"),
    "wasser_person": ("Wasser je Person und Tag", "L", None, "mdi:water"), "co2": ("CO₂ durch Strom und Gas dieses Jahr", "kg", None, "mdi:molecule-co2"), "termin": ("Nächster Termin ums Haus", None, None, "mdi:calendar"),
}


async def entwerte(en, p):
    """{Kennung: Wert} für alles, was zu dieser Konstellation gehört und sich schon berechnen lässt"""
    sp = en.sp
    await sp.lade()
    h = sp.heute()
    U = await uebersicht(en, p, date(h.year, 1, 1), date(h.year, 12, 31))
    s, w, S = U["sonne"] or {}, U["waerme"] or {}, sp.auswertung(date(h.year, 1, 1), h)["summe"]
    M = sp.auswertung(h.replace(day=1), h)["summe"]
    bezahlt, a, r = None, sp.e["anlage"], lambda v, n=1: None if v is None else round(v, n)
    if a["kosten"]:
        start = date.fromisoformat(a["start"]) if a["start"] else None
        mess, vor, _ = analyse.bisher(sp, "solar_eur", start, analyse.SONNE)
        if mess is not None:
            bezahlt = round(max(0, mess + (vor or 0)) / max(1, a["kosten"] - (a["foerderung"] or 0) + (a["akku_kosten"] or 0)) * 100, 1)
    x = {"wohnkosten": U["monat"], "energiekosten": round(sum(y["wert"] for y in U["posten"] if y["energie"]), 2), "hochrechnung": U["prognose"], "je_m2": U["m2"], "waerme": w.get("wert"), "klasse": w.get("klasse"), "heizkosten": r(S.get("heiz_eur"), 2), "waermepreis": r(S["heiz_eur"] / S["heiz_kwh"] * 100) if S.get("heiz_kwh") and S.get("heiz_eur") else None, "arbeitszahl": r(S.get("jaz"), 2),
         "heizgradtage": r(S.get("hgt"), 0), "heizgradtage_monat": r(M.get("hgt"), 0), **{k: round(S[f] / S["hgt"], 2) if S.get("hgt", 0) >= 30 and S.get(f) else None for k, f in (("waerme_je_hgt", "heiz_kwh"), ("kosten_je_hgt", "heiz_eur"))},
         "solar_soll": s.get("quote"), "solar_monat": next((m["soll"] for m in s.get("monate", []) if m["key"] == h.isoformat()[:7]), None), "solar_nutzen": r(S.get("solar_eur"), 2), "autarkie": r(S.get("autarkie")), "eigenquote": r(S.get("eigenquote")), "bezahlt": bezahlt, "speicher_eta": r(S.get("akku_eta")), "speicher_zyklen": r(S["akku_aus"] / a["akku_kwh"]) if S.get("akku_aus") and a["akku_kwh"] else None,
         "ladestrom": r(M.get("pkw_kwh")), "ladekosten": r(M.get("pkw_eur"), 2), "erstattung": r(M.get("erst_eur"), 2), "auto_zurueck": r(M.get("auto_aus")), "wasser_person": r(S["wasser_m3"] * 1000 / max(1, h.timetuple().tm_yday) / (p["personen"] or 1), 0) if S.get("wasser_m3") and p["personen"] else None, "co2": U["co2"], "termin": f"{U['termine'][0]['name']}, {date.fromisoformat(U['termine'][0]['am']):%d.%m.%Y}" if U["termine"] else None}
    if bedarf.klima(p):
        z = split.zusammen(await split.alles(en, date(h.year, 1, 1), h))
        x["klima_cop"], ges = r(split.cop(z["heiz"]), 2), split.kosten(z)
        x["ww_cop"] = r(split.cop(z["wasser"]), 2)
        x["klima_kosten"] = round(ges, 2) if ges else None
    for k in bedarf.VORRAT:
        v = analyse.vorratsstand(sp, k)
        if v:
            x[f"reicht_{k}"] = v["bis"]
            x[f"vorrat_{k}"] = round(v["stand"] / p["tank"][k] * 100, 1) if p["tank"][k] else None
    soll = bedarf.kennzahlen(p)
    return {k: v for k, v in x.items() if v is not None and k in soll}


def _thema(k):
    return f"homeassistant/sensor/auswertungen_haus/{k}/config"


async def melde(en, p, neu=False):
    """Werte an Home Assistant geben, beim ersten Mal die Entitäten anlegen. Entfernt wird hier nichts, das geschieht erst nach Bestätigung."""
    w = await entwerte(en, p)
    da = bedarf.gebaut(en.sp.e)["entitaeten"]
    befehle = []
    for k in w:
        if neu or k not in da:
            n, e, dk, ic = ENT[k]
            c = {"device": {"identifiers": ["auswertungen_haus"], "name": T("Mein Zuhause"), "manufacturer": "HA Entity Report", "model": T("Kennzahlen zur Wohnsituation")}, "state_topic": "auswertungen/haus", "origin": {"name": "HA Entity Report"}, "name": T(n), "unique_id": f"auswertungen_haus_{k}", "default_entity_id": f"sensor.{slug(T('Mein Zuhause'))}_{k}", "icon": ic, "value_template": f"{{{{ value_json.{k} | default(none) }}}}", **({"unit_of_measurement": e} if e else {}), **({"device_class": dk} if dk else {}), **({"state_class": "measurement"} if e and dk != "monetary" else {})}
            befehle.append(Zaehler.sende(_thema(k), c))
    try:
        await ha.frage(*befehle, Zaehler.sende("auswertungen/haus", w))
    except ha.HaFehler as e:
        raise Falsch("Die Entitäten ließen sich nicht anlegen. Dafür muss in Home Assistant die MQTT-Integration laufen.") from e
    da += [k for k in w if k not in da]
    return w


async def entferne(e, ids):
    """Entitäten aus Home Assistant nehmen, erst nach Bestätigung"""
    da = bedarf.gebaut(e)["entitaeten"]
    if ids:
        await ha.frage(*[Zaehler.sende(_thema(k), "") for k in ids])
        weg = {f"auswertungen_haus_{k}" for k in ids}
        for _ in range(20):  # Home Assistant braucht einen Moment, sonst gälten sie gleich wieder als vorhanden
            if not any(x.get("unique_id") in weg for x in (await ha.frage({"type": "config/entity_registry/list"}))[0]):
                break
            await asyncio.sleep(0.25)
    da[:] = [k for k in da if k not in ids]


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


def dashboard_stand(sp, p):
    """Woran man erkennt, ob das Dashboard noch zu Angaben und Messgeräten passt"""
    return json.dumps([sorted(bedarf.kennzahlen(p)), sorted(sp.quellen().items())])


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
        s.append(abschnitt("Strom", "mdi:flash", graph("Netzbezug je Monat", [q["strom"], q.get("strom_nt")]), kachel("co2", "green")))
    if any(q.get(k) for k in PV):
        s.append(abschnitt("Solaranlage", "mdi:solar-power", messer("autarkie", 0, 100, {"green": 50, "yellow": 25, "red": 0}), messer("solar_soll", 0, 150, {"green": 90, "yellow": 70, "red": 0}), kachel("solar_nutzen", "green"), kachel("bezahlt", "green"), kachel("eigenquote", "amber"), kachel("solar_monat", "amber"), graph("Solarertrag je Monat", [*(q.get(k) for k in PV), q.get("einspeisung")])))
    if (h := [(q[f"{a}_ein"], q[f"{a}_aus"]) for a in AKKU if q.get(f"{a}_ein") and q.get(f"{a}_aus")]):
        s.append(abschnitt("Speicher", "mdi:home-battery", kachel("speicher_eta", "teal"), kachel("speicher_zyklen", "teal"), graph("Geladen und entladen", [x for y in h for x in y])))
    if q.get("pkw"):
        s.append(abschnitt("Auto", "mdi:car-electric", kachel("ladestrom", "pink"), kachel("ladekosten", "pink"), kachel("erstattung", "green"), kachel("auto_zurueck", "teal"), graph("Ladestrom je Monat", [q["pkw"], q.get("auto_aus")])))
    if (h := [q[k] for k in ("gas", "wp_strom", "oel", "fluessig", "pellets", "fern", "ofen1") if q.get(k)]):
        s.append(abschnitt("Heizung", "mdi:radiator", *[messer(f"vorrat_{k}", 0, 100, {"green": 30, "yellow": 15, "red": 0}) for k in bedarf.VORRAT], *[kachel(f"reicht_{k}", "orange") for k in bedarf.VORRAT], kachel("heizkosten", "orange"), kachel("waermepreis", "orange"), kachel("arbeitszahl", "green"), kachel("klasse", "orange"), kachel("waerme", "orange"), *[graph("Verbrauch je Monat", [x]) for x in h[:2]]))
    if any(k in e for k in ("klima_cop", "ww_cop", "klima_kosten")):
        s.append(abschnitt("Klima und Wärmepumpen", "mdi:air-conditioner", kachel("klima_cop", "light-blue"), kachel("ww_cop", "light-blue"), kachel("klima_kosten", "amber")))
    if q.get("wasser"):
        s.append(abschnitt("Wasser", "mdi:water", kachel("wasser_person", "light-blue"), graph("Wasserverbrauch je Monat", [q["wasser"], q.get("garten")])))
    l = (await ha.frage({"type": "lovelace/dashboards/list"}))[0]
    da = any(x.get("url_path") == PFAD for x in l)
    if da and not sp.e.get("zuhause_dashboard"):
        raise Falsch("Unter der Adresse „mein-zuhause“ gibt es schon ein Dashboard, das nicht von dieser App stammt. Es bleibt unverändert.")
    if not da:
        await ha.frage({"type": "lovelace/dashboards/create", "url_path": PFAD, "title": T("Mein Zuhause"), "icon": "mdi:home-heart", "show_in_sidebar": True, "require_admin": False, "mode": "storage"})
    await ha.frage({"type": "lovelace/config/save", "url_path": PFAD, "config": {"title": T("Mein Zuhause"), "views": [{"title": T("Übersicht"), "type": "sections", "max_columns": 3, "sections": s}]}})
    return PFAD
