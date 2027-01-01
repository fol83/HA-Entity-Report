"""Auswertungen zu einem Thema: rechnet Kennzahlen, Hinweise und kleine Tabellen aus den vorhandenen Geräten.

Jede Art liefert {"karten": [[Titel, Wert, Zusatz]], "hinweise": [Text], "tabelle": {"kopf", "zeilen"}, "diagramm": {...}}
oder {"fehlt": Text}, wenn ein Gerät oder eine Angabe dafür noch nicht da ist.
"""
import time
from datetime import date, datetime, timedelta

import bedarf
import ha
import modern
import versprechen
import split
from daten import AKKU, HEIZ, OFEN, PV, THEMEN, summe, tage, vorjahr
from form import datum, de, eur, mit
from entitaeten import ausfaelle, batterien, inventur, laufzeiten, ordnung
from geraete import sensorcheck, stromfresser
from sprache import T

# Anteil der Monate am Jahr in Prozent, um aus einem Teil des Jahres hochzurechnen
SONNE = (3, 5, 9, 12, 13, 13, 13, 12, 9, 6, 3, 2)
HEIZEN = (17, 15, 13, 8, 4, 1.3, 1.3, 1.4, 3, 8, 12, 16)
WASSER_SCHNITT = 122  # Liter je Person und Tag, BDEW für 2024
SPEICHER = 0.9        # angenommener Wirkungsgrad beim Speicher-Check
SYSTEME = {"gas": ("Gas", "gas_kwh", "gas_eur"), "wp": ("Wärmepumpe", "wp_waerme", "wp_eur"), "ofen": ("Elektroheizung", "ofen_kwh", "ofen_eur"), "oel": ("Heizöl", "oel_kwh", "oel_eur"), "fluessig": ("Flüssiggas", "flu_kwh", "flu_eur"), "pellets": ("Pellets", "pel_kwh", "pel_eur"), "fern": ("Fernwärme", "fern_kwh", "fern_eur")}
_stunden = {}


def anteil(tl, monate):
    """Welcher Anteil eines Jahres in diesen Tagen steckt, nach Monaten gewichtet"""
    laenge = lambda d: ((d.replace(day=28) + timedelta(4)).replace(day=1) - timedelta(1)).day
    return sum(monate[d.month - 1] / laenge(d) for d in tl) / 100


def jahreswert(sp, feld, monate=None):
    """(Wert je Jahr, Tage mit Messwerten): die letzten 365 Tage, bei kürzerer Messung hochgerechnet"""
    h = sp.heute()
    tl = [d for d in tage(h - timedelta(365), h - timedelta(1)) if feld in sp.satz.get(d, {})]
    if len(tl) < 14:
        return None, len(tl)
    s = sum(sp.satz[d][feld] for d in tl)
    a = anteil(tl, monate) if monate else len(tl) / 365
    return (s if len(tl) >= 360 else s / a if a > 0.02 else None), len(tl)


async def stunden(sp, namen, von, bis):
    """{Name: {Zeitpunkt: kWh oder m³}} je Stunde; mehrere Geräte eines Namens werden addiert"""
    q, h = sp.quellen(), sp.heute()
    bis = min(bis, h)
    ids = {n: [q[x] for x in l if q.get(x)] for n, l in namen.items()}
    alle = sorted({i for l in ids.values() for i in l})
    if not alle or von > bis:
        return {n: {} for n in namen}
    k = (tuple(alle), von, bis)
    if k not in _stunden or time.time() - _stunden[k][0] > 3600:
        while len(_stunden) > 5:
            _stunden.pop(next(iter(_stunden)))
        iso = lambda d: datetime(d.year, d.month, d.day, tzinfo=sp.tz).isoformat()
        r = (await ha.frage({"type": "recorder/statistics_during_period", "start_time": iso(von), "end_time": iso(bis + timedelta(1)), "statistic_ids": alle, "period": "hour", "types": ["change"], "units": {"energy": "kWh", "volume": "m³"}}))[0]
        _stunden[k] = (time.time(), {i: {x["start"]: x["change"] for x in l if x.get("change") is not None and x["change"] >= 0} for i, l in r.items()})
    W, aus = _stunden[k][1], {}
    for n, l in ids.items():
        z = {}
        for i in l:
            for t, v in W.get(i, {}).items():
                z[t] = z.get(t, 0) + v
        aus[n] = z
    return aus


def fehlt(text):
    return {"fehlt": text}


def monate_text(jahre):
    m = max(1, round(jahre * 12))
    j, r = divmod(m, 12)
    return " und ".join([*([f"{j} Jahre" if j > 1 else "1 Jahr"] if j else []), *([f"{r} Monate" if r > 1 else "1 Monat"] if r else [])])


# ---------- Solaranlage ----------
OHNE_PV = "Ordne zuerst den Zähler deiner Solaranlage zu. Das geht unter Einstellungen, Messgeräte."


async def solar(en, von, bis):
    sp = en.sp
    A = sp.auswertung(von, bis)
    s, a, v = A["summe"], sp.e["anlage"], A["vergleich"]
    if s.get("pv_kwh") is None:
        return fehlt(OHNE_PV)
    k = [["Erzeugt", mit(s["pv_kwh"], "kWh"), f"Vorjahr {mit(v['pv_kwh']['alt'], 'kWh')}" if v.get("pv_kwh") and not v["pv_kwh"]["ab"] else "im Zeitraum"]]
    hin = []
    if "eigenquote" in s:
        k.append(["Selbst genutzt", mit(s["eigenquote"], "%"), mit(s["eigen_kwh"], "kWh")])
    if "autarkie" in s:
        k.append(["Autarkiegrad", mit(s["autarkie"], "%"), "vom Verbrauch im Haus"])
    if "solar_eur" in s:
        k.append(["Nutzen", eur(s["solar_eur"]), f"davon {eur(s['einsp_eur'])} Vergütung" if s.get("einsp_eur") else "gesparter Strom"])
    if not sp.quellen().get("einspeisung") and not sp.e["optionen"]["null"]:
        hin.append("Ohne Zähler für die Einspeisung lässt sich nicht sagen, wie viel Strom du selbst nutzt. Ordne ihn unter Einstellungen, Messgeräte zu.")
    elif "autarkie" not in s:
        hin.append("Für den Autarkiegrad fehlt der Zähler für den Netzbezug.")
    if a["kwp"]:
        j, n = jahreswert(sp, "pv_kwh", SONNE)
        if j:
            hin.append(f"Je kWp erzeugt deine Anlage {'' if n >= 360 else 'hochgerechnet '}{de(j / a['kwp'], 0)} kWh im Jahr. In Deutschland sind 800 bis 1.200 kWh üblich, je nach Ort und Ausrichtung.")
    P = sp.P(min(bis, sp.heute()))
    if s.get("einsp_kwh") and P["s_ap"]:
        hin.append(f"Eine selbst genutzte Kilowattstunde spart {de(P['s_ap'] * 100, 1)} ct, eine eingespeiste bringt {de(P['e_ap'] * 100, 1)} ct.")
    if s["pv_kwh"]:
        hin.append(f"Vermieden sind rund {de(s['pv_kwh'] * 0.35, 0)} kg CO₂, mit 0,35 kg je kWh Netzstrom gerechnet.")
    return {"karten": k, "hinweise": hin}


def bisher(sp, feld, start, monate):
    """Nutzen seit dem Start: gemessen, dazu geschätzt für die Zeit vor der ersten Messung"""
    tl = [d for d in sorted(sp.satz) if feld in sp.satz[d] and (not start or d >= start)]
    if not tl:
        return None, None, None
    mess = sum(sp.satz[d][feld] for d in tl)
    j, _ = jahreswert(sp, feld, monate)
    vor = anteil(tage(start, tl[0] - timedelta(1)), monate) * j if start and start < tl[0] and j else 0
    return mess, vor, j


def rechne_amortisation(sp, kosten, start, mess, vor, jahr, laufend=0):
    netto = jahr - (laufend or 0)
    seit = (sp.heute() - start).days / 365.25 if start else 0
    da = mess + vor - (laufend or 0) * seit
    rest = kosten - da
    k = [["Kosten", eur(kosten), "nach Förderung"], ["Schon verdient", eur(da), f"{de(max(0, da) / kosten * 100, 0)} % der Kosten"], ["Nutzen im Jahr", eur(netto), "nach laufenden Kosten" if laufend else "letzte 12 Monate oder hochgerechnet"]]
    if rest <= 0:
        return [*k, ["Bezahlt gemacht", "Ja", f"{eur(-rest)} Gewinn"]], []
    if netto <= 0:
        return [*k, ["Bezahlt gemacht", "–", "so nicht absehbar"]], ["Der Nutzen im Jahr deckt die laufenden Kosten nicht."]
    n = rest / netto
    ziel = sp.heute() + timedelta(min(n, 80) * 365.25)
    hin = [f"Noch {monate_text(n)}, dann ist die Anlage bei gleichem Nutzen bezahlt."] if n < 80 else []
    if start:
        hin.append(f"Laufzeit vom Start bis dahin: {monate_text(n + seit)}.")
    hin.append(f"Das entspricht im Jahr {de(netto / kosten * 100, 1)} % der Kosten.")
    return [*k, ["Bezahlt gemacht", f"{ziel:%m/%Y}" if n < 80 else "–", "voraussichtlich"]], hin


async def amortisation(en, von, bis):
    sp = en.sp
    a = sp.e["anlage"]
    if not sp.auswertung(von, bis)["summe"].get("pv_kwh") and not any("pv_kwh" in x for x in sp.satz.values()):
        return fehlt(OHNE_PV)
    if not a["kosten"]:
        return fehlt("Trag unter Einstellungen, Preise ein, was die Solaranlage gekostet hat und seit wann sie läuft.")
    kosten = a["kosten"] - (a["foerderung"] or 0) + (a["akku_kosten"] or 0)
    start = date.fromisoformat(a["start"]) if a["start"] else None
    mess, vor, j = bisher(sp, "solar_eur", start, SONNE)
    if mess is None:
        return fehlt("Für den Nutzen fehlen noch Messwerte von Solaranlage und Einspeisung.")
    if not j:
        return fehlt("Für eine Rechnung braucht die App mindestens zwei Wochen Messwerte.")
    k, hin = rechne_amortisation(sp, max(1, kosten), start, mess, vor, j, a["laufend"])
    if vor:
        hin.append(f"Vor Beginn der Messung sind {eur(vor)} geschätzt, nach der üblichen Verteilung der Sonne übers Jahr.")
    if a["akku_kosten"]:
        hin.append("Der Speicher ist in Kosten und Nutzen enthalten.")
    hin.append("Gerechnet mit den hinterlegten Strompreisen, ohne Steuern und Zinsen.")
    # Verlauf: Was ist nach und nach zusammengekommen?
    jahre, su = {}, vor or 0
    for d in sorted(sp.satz):
        if "solar_eur" in sp.satz[d] and (not start or d >= start):
            jahre[d.year] = jahre.get(d.year, 0) + sp.satz[d]["solar_eur"]
    z = []
    for y, w in jahre.items():
        su += w
        z.append([str(y), eur(w), eur(su), f"{de(max(0, su) / max(1, kosten) * 100, 0)} %"])
    return {"karten": k, "hinweise": hin, "tabelle": {"kopf": ["Jahr", "Nutzen", "Zusammen", "Anteil der Kosten"], "zeilen": z[-12:]}}


async def speicher(en, von, bis):
    sp = en.sp
    A = sp.auswertung(von, bis)
    s, a = A["summe"], sp.e["anlage"]
    ein, aus = s.get("akku_ein"), s.get("akku_aus")
    if ein is None and aus is None:
        return fehlt("Ordne zuerst Laden und Entladen deines Speichers zu. Das geht unter Einstellungen, Messgeräte.")
    P, n = sp.P(min(bis, sp.heute())), max(1, sum(A["tage"]))
    ein, aus = ein or 0, aus or 0
    nutzen = aus * P["s_ap"] - ein * P["e_ap"]
    k = [["Entladen", mit(aus, "kWh"), f"geladen {mit(ein, 'kWh')}"], ["Wirkungsgrad", mit(s.get("akku_eta"), "%"), "entladen je geladen"]]
    k.append(["Vollzyklen", de(aus / a["akku_kwh"], 0), f"{de(aus / a['akku_kwh'] / n * 365, 0)} im Jahr"] if a["akku_kwh"] else ["Je Tag", mit(aus / n, "kWh", 1), "im Durchschnitt entladen"])
    k.append(["Nutzen", eur(nutzen), "gegenüber Einspeisen"])
    hin = []
    if ein > aus:
        hin.append(f"Verloren gehen beim Laden und Entladen {mit(ein - aus, 'kWh')}, das sind {eur((ein - aus) * P['s_ap'])} zum Strompreis.")
    if s.get("akku_eta") and s["akku_eta"] < 70:
        hin.append("Der Wirkungsgrad ist niedrig. Prüfe, ob Laden und Entladen am selben Punkt gemessen werden. Auch der Eigenverbrauch des Speichers zählt mit.")
    if s.get("akku_eta") and s["akku_eta"] > 100:
        hin.append("Es kommt mehr heraus als hinein. Dann fehlt beim Laden eine Quelle, oder die Zähler sind vertauscht.")
    if a["akku_kwh"] and aus / n < 0.4 * a["akku_kwh"]:
        hin.append(f"Im Schnitt nutzt du {de(aus / n / a['akku_kwh'] * 100, 0)} % der Kapazität am Tag. Mehr Verbrauch am Abend oder in der Nacht lastet ihn besser aus.")
    if a["akku_kosten"] and nutzen > 0:
        start = date.fromisoformat(a["akku_start"] or a["start"]) if a["akku_start"] or a["start"] else None
        tl = [d for d in sorted(sp.satz) if "akku_aus" in sp.satz[d]]
        f = lambda x: (x.get("akku_aus") or 0) * P["s_ap"] - (x.get("akku_ein") or 0) * P["e_ap"]
        letzte = tl[-365:]
        jahr = sum(f(sp.satz[d]) for d in letzte) / (1 if len(letzte) >= 360 else max(0.02, anteil(letzte, SONNE)))
        if jahr > 0 and len(letzte) >= 14:
            hin.append(f"Der Speicher bringt etwa {eur(jahr)} im Jahr. Seine Kosten von {eur(a['akku_kosten'])} wären damit verdient. Dauer: {monate_text(a['akku_kosten'] / jahr)}" + (f", gerechnet ab {start:%m/%Y}." if start else "."))
    tab = je_speicher(sp, von, bis, n)
    return {"karten": k, "hinweise": hin, **({"tabelle": tab} if tab else {})}


def je_speicher(sp, von, bis, n):
    """Bei mehreren Speichern: jeder für sich, damit auffällt, wenn einer schlechter arbeitet"""
    p, namen = sp.e.get("zuhause"), {}
    if p:
        namen = {f"akku{i}": (name, kwh) for i, name, _, kwh in bedarf.speicher(p)}
    z = []
    for i, a in enumerate(AKKU, 1):
        l = [sp.roh.get(f"{a}_{x}") for x in ("ein", "aus")]
        if not any(l):
            continue
        ein, aus = (sum(v for d, v in (x or {}).items() if von <= d <= bis) if x else None for x in l)
        name, kwh = namen.get(a, (T(f"Speicher {i}"), None))
        z.append([T(name), mit(ein, "kWh"), mit(aus, "kWh"), mit(aus / ein * 100, "%") if ein and aus is not None else "–", de(aus / kwh, 0) if kwh and aus is not None else "–", mit(aus / n, "kWh", 1) if aus is not None else "–"])
    return {"kopf": ["Speicher", "Geladen", "Entladen", "Wirkungsgrad", "Vollzyklen", "Entladen je Tag"], "zeilen": z} if len(z) > 1 else None


async def speichercheck(en, von, bis):
    """Rechnet Stunde für Stunde durch, was ein (weiterer) Speicher aus der Einspeisung gemacht hätte"""
    sp = en.sp
    q, h = sp.quellen(), sp.heute()
    if not q.get("einspeisung") or not q.get("strom"):
        return fehlt("Dafür braucht die App die Zähler für Netzbezug und Einspeisung.")
    W = await stunden(sp, {"netz": ["strom", "strom_nt"], "einsp": ["einspeisung", "einspeisung2"]}, h - timedelta(365), h - timedelta(1))
    t = sorted(set(W["netz"]) & set(W["einsp"]))
    if len(t) < 24 * 14:
        return fehlt("Dafür braucht die App mindestens zwei Wochen Stundenwerte.")
    tl = sorted({datetime.fromtimestamp(x / 1000, sp.tz).date() for x in t})
    jahr = 1 if len(tl) >= 360 else 1 / max(0.02, anteil(tl, SONNE))
    P, netz = sp.P(h), sum(W["netz"][x] for x in t)
    last = summe(sp.satz, tl).get("last_kwh") or 0
    alt, z = (1 - netz / last) * 100 if last > netz else 0, []
    for c in (1, 2, 5, 10, 15):
        voll = mehr = ladung = 0.0
        for x in t:
            rein = min(W["einsp"][x], (c - voll) / SPEICHER ** 0.5)
            voll, ladung = voll + rein * SPEICHER ** 0.5, ladung + rein
            raus = min(W["netz"][x], voll * SPEICHER ** 0.5)
            voll, mehr = voll - raus / SPEICHER ** 0.5, mehr + raus
        wert = (mehr * P["s_ap"] - ladung * P["e_ap"]) * jahr
        z.append([f"{c} kWh", mit(mehr * jahr, "kWh"), mit(min(100, (1 - (netz - mehr) / last) * 100), "%") if last else "–", eur(wert), eur(wert * 10)])
    da = any(q.get(f"{a}_aus") for a in AKKU)
    hin = [("Berechnet ist ein zusätzlicher Speicher zu dem, den du schon hast. " if da else "") + f"Grundlage sind {len(tl)} Tage mit Stundenwerten" + ("." if jahr == 1 else ", auf ein Jahr hochgerechnet."),
           "In der letzten Spalte steht, was der Speicher höchstens kosten darf, damit er sich in zehn Jahren bezahlt macht.",
           "Angenommen sind 90 % Wirkungsgrad. In Wirklichkeit ist der Nutzen etwas kleiner, weil Verbrauchsspitzen innerhalb einer Stunde nicht sichtbar sind."]
    return {"karten": [["Autarkiegrad heute", mit(alt, "%") if last else "–", "im gleichen Zeitraum"], ["Eingespeist", mit(sum(W["einsp"][x] for x in t) * jahr, "kWh"), "im Jahr"], ["Aus dem Netz", mit(netz * jahr, "kWh"), "im Jahr"]], "hinweise": hin,
            "tabelle": {"kopf": ["Speicher", "Mehr selbst genutzt", "Autarkiegrad", "Nutzen im Jahr", "Lohnt bis zu"], "zeilen": z}}


async def tagesprofil(en, von, bis):
    sp = en.sp
    q = sp.quellen()
    if not q.get("einspeisung") or not q.get("strom"):
        return fehlt("Dafür braucht die App die Zähler für Netzbezug und Einspeisung.")
    ende = min(bis, sp.heute())
    W = await stunden(sp, {"netz": ["strom", "strom_nt"], "einsp": ["einspeisung", "einspeisung2"], "pv": PV}, max(von, ende - timedelta(365)), ende)
    if len(W["netz"]) < 48:
        return fehlt("Für diesen Zeitraum gibt es noch keine Stundenwerte.")
    n, r = {}, {k: [0.0] * 24 for k in W}
    for k, l in W.items():
        for t, v in l.items():
            d = datetime.fromtimestamp(t / 1000, sp.tz)
            r[k][d.hour] += v
            n.setdefault(d.date(), 1)
    n = len(n)
    r = {k: [round(x / n, 4) for x in l] for k, l in r.items()}
    besser = max(range(22), key=lambda i: sum(r["einsp"][i:i + 3]))
    frei = sum(r["einsp"][besser:besser + 3])
    nacht = sum(r["netz"][18:]) + sum(r["netz"][:7])
    P = sp.P(ende)
    hin = []
    if frei > 0.05:
        hin.append(f"Am meisten Solarstrom ist zwischen {besser} und {besser + 3} Uhr übrig, im Schnitt {de(frei, 1)} kWh am Tag. Lege Geschirrspüler, Waschmaschine oder Laden in diese Zeit.")
        hin.append(f"Verschiebst du davon jeden Tag eine Kilowattstunde aus dem Abend, sparst du etwa {eur(min(1, frei) * 365 * max(0, P['s_ap'] - P['e_ap']))} im Jahr.")
    hin.append(f"Von 18 bis 7 Uhr holst du im Schnitt {de(nacht, 1)} kWh aus dem Netz. So viel könnte ein Speicher höchstens übernehmen.")
    eigen = [max(0, a - b) for a, b in zip(r["pv"], r["einsp"])]
    return {"karten": [], "hinweise": hin, "diagramm": {"einheit": "kWh", "keys": [f"h{i:02d}" for i in range(24)], "reihen": [["Aus dem Netz", 1, r["netz"]], ["Solarstrom selbst genutzt", 3, eigen], ["Eingespeist", 4, r["einsp"]]]}}


# ---------- Strom ----------
async def grundlast(en, von, bis):
    sp = en.sp
    if not sp.quellen().get("strom"):
        return fehlt("Ordne zuerst deinen Stromzähler zu.")
    ende = min(bis, sp.heute())
    netz = [x for a in AKKU if a not in sp.dc() for x in (f"{a}_aus",)]
    W = await stunden(sp, {"netz": ["strom", "strom_nt"], "pv": PV, "einsp": ["einspeisung", "einspeisung2"], "aus": netz, "ein": [x.replace("_aus", "_ein") for x in netz], "heiz": ["wp_strom", *OFEN]}, max(von, ende - timedelta(365)), ende)
    je = {}
    for t, v in W["netz"].items():
        d = datetime.fromtimestamp(t / 1000, sp.tz)
        if d.hour < 6 and d.date() < sp.heute():  # nachts laufen nur die Dauerläufer
            je.setdefault(d.date(), []).append(max(0, v + W["pv"].get(t, 0) - W["einsp"].get(t, 0) + W["aus"].get(t, 0) - W["ein"].get(t, 0) - W["heiz"].get(t, 0)))
    l = sorted(min(x) for x in je.values() if len(x) >= 4)
    if len(l) < 3:
        return fehlt("Für diesen Zeitraum gibt es noch keine Stundenwerte.")
    kw, P = l[len(l) // 2], sp.P(ende)
    s = sp.auswertung(von, bis)
    ges = s["summe"].get("last_kwh") or s["summe"].get("strom_kwh")
    n = max(1, sum(s["tage"]))
    return {"karten": [["Grundlast", mit(kw * 1000, "W"), "läuft rund um die Uhr"], ["Im Jahr", mit(kw * 8760, "kWh"), "wenn es so bleibt"], ["Kosten im Jahr", eur(kw * 8760 * P["s_ap"]), "zum Arbeitspreis"], ["Anteil", mit(min(100, kw * 24 * n / ges * 100), "%") if ges else "–", "vom Stromverbrauch"]],
            "hinweise": [f"Gemessen ist die ruhigste Stunde zwischen 0 und 6 Uhr, im mittleren Wert aus {len(l)} Nächten.", *(["Wärmepumpe und Elektroheizung sind herausgerechnet."] if any(sp.quellen().get(x) for x in ("wp_strom", *OFEN)) else []), f"Je 10 Watt weniger sparst du {eur(0.01 * 8760 * P['s_ap'])} im Jahr. Typische Dauerläufer sind Netzwerk, Server, Kühlgeräte, Pumpen und Geräte im Standby."]}


# ---------- Heizung ----------
def flaeche(sp):
    o = sp.grund.d["objekt"].get("flaeche")
    return o or sum(p["flaeche"] or 0 for p in sp.grund.d["parteien"]) or None


async def heizung(en, von, bis):
    sp = en.sp
    A = sp.auswertung(von, bis)
    s, v = A["summe"], A["vergleich"]
    z = [(n, s[w] if w in s else None, s[e]) for t, (n, w, e) in SYSTEME.items() if sp.aktiv(t) and e in s]
    if not z:
        return fehlt("Ordne zuerst die Zähler deiner Heizung zu. Das geht unter Einstellungen, Messgeräte.")
    k = [["Heizkosten", eur(s["heiz_eur"]), "im Zeitraum"]]
    x = v.get("heiz_eur")
    k.append(["Zum Vorjahr", f"{'+' if x['neu'] >= x['alt'] else ''}{de((x['neu'] / x['alt'] - 1) * 100, 1)} %", (f"seit {datum(x['ab'])}: " if x["ab"] else "") + f"{eur(x['neu'])} statt {eur(x['alt'])}"] if x and x["alt"] else ["Wärme", mit(s.get("heiz_kwh"), "kWh"), "im Zeitraum"])
    j, n = jahreswert(sp, "heiz_eur", HEIZEN)
    k.append(["Im Jahr", eur(j) if j else "–", "letzte 12 Monate" if n >= 360 else "hochgerechnet"])
    f = flaeche(sp)
    w, _ = jahreswert(sp, "heiz_kwh", HEIZEN)
    k.append(["Je m² im Jahr", mit(w / f, "kWh") if f and w else "–", f"bei {de(f, 0)} m²" if f else "Wohnfläche fehlt in den Grunddaten"])
    hin = []
    if s.get("hgt") and s.get("heiz_kwh"):
        hin.append(f"Auf das Wetter bezogen sind es {de(s['heiz_kwh'] / s['hgt'], 2)} kWh je Heizgradtag.")
        tl = [d for d in tage(von, min(bis, sp.heute())) if "hgt" in sp.satz.get(vorjahr(d), {}) and "heiz_kwh" in sp.satz.get(vorjahr(d), {}) and "hgt" in sp.satz.get(d, {})]
        a, b = summe(sp.satz, tl), summe(sp.satz, [vorjahr(d) for d in tl])
        if a.get("hgt", 0) > 50 and b.get("hgt", 0) > 50:
            u = (a["heiz_kwh"] / a["hgt"]) / (b["heiz_kwh"] / b["hgt"]) - 1
            hin.append("Bei gleichem Wetter hast du ungefähr so viel gebraucht wie im Vorjahr." if abs(u) < 0.01 else f"Bei gleichem Wetter hast du {de(abs(u) * 100, 0)} % {'mehr' if u > 0 else 'weniger'} gebraucht als im Vorjahr.")
    if not any(sp.quellen().get(t) for t in ("temperatur", "temperatur2")):
        hin.append("Mit einem Sensor für die Außentemperatur rechnet die App das Wetter heraus.")
    if any(t in ("wp", "ofen") and sp.aktiv(t) and SYSTEME[t][2] in s for t in SYSTEME) and not sp.P(sp.heute())["h_ap"]:
        hin.append("Der Strom fürs Heizen ist auch in deinen Stromkosten enthalten.")
    return {"karten": k, "hinweise": hin, "tabelle": {"kopf": ["Heizung", "Wärme", "Kosten", "Preis je kWh Wärme"], "zeilen": [[n, mit(w, "kWh") if w is not None else "nicht gemessen", eur(e), f"{de(e / w * 100, 1)} ct" if w else "–"] for n, w, e in z]}}


async def waermepumpe(en, von, bis):
    sp = en.sp
    s = sp.auswertung(von, bis)["summe"]
    if "wp_kwh" not in s:
        return fehlt("Ordne zuerst den Stromzähler der Wärmepumpe zu.")
    P = sp.P(min(bis, sp.heute()))
    k = [["Strom", mit(s["wp_kwh"], "kWh"), eur(s["wp_eur"])]]
    hin = []
    if s.get("jaz"):
        k += [["Arbeitszahl", de(s["jaz"], 2), "Wärme je kWh Strom"], ["Wärme", mit(s["wp_waerme"], "kWh"), "laut Wärmezähler"], ["Preis der Wärme", f"{de(s['wp_eur'] / s['wp_waerme'] * 100, 1)} ct" if s["wp_waerme"] else "–", "je kWh"]]
        gas = P["g_ap"] / 0.9 if P["g_ap"] else 0
        if gas:
            diff = s["wp_waerme"] * gas - s["wp_eur"]
            hin.append(f"Mit deinem Gaspreis und 90 % Wirkungsgrad hätte dieselbe Wärme {eur(s['wp_waerme'] * gas)} gekostet, also {eur(abs(diff))} {'mehr' if diff > 0 else 'weniger'}.")
            hin.append(f"Günstiger als Gas ist die Wärmepumpe ab einer Arbeitszahl von {de((P['h_ap'] or P['s_ap']) / gas, 1)}.")
        hin.append("Über ein ganzes Jahr ist das die Jahresarbeitszahl. Im Winter liegt sie niedriger, weil die Pumpe mehr Unterschied überwinden muss.")
    else:
        k += [["Kosten im Jahr", eur(jahreswert(sp, "wp_eur", HEIZEN)[0]) if jahreswert(sp, "wp_eur", HEIZEN)[0] else "–", "letzte 12 Monate oder hochgerechnet"]]
        hin.append("Mit einem Wärmezähler zeigt die App auch die Arbeitszahl. Viele Wärmepumpen liefern den Wert selbst.")
    if s.get("hgt"):
        hin.append(f"Je Heizgradtag braucht sie {de(s['wp_kwh'] / s['hgt'], 2)} kWh Strom, warmes Wasser eingeschlossen.")
    return {"karten": k, "hinweise": hin}


async def ofen(en, von, bis):
    sp = en.sp
    q, ende = sp.quellen(), min(bis, sp.heute())
    ids = [q[x] for x in OFEN if q.get(x)]
    s = sp.auswertung(von, bis)["summe"]
    if not ids or "ofen_kwh" not in s:
        return fehlt("Ordne zuerst die Zähler deiner Elektroheizungen zu.")
    z = []
    for x in OFEN:
        w = sum(v for d, v in sp.roh.get(x, {}).items() if von <= d <= ende)
        e = sum(v * sp.P(d)["s_ap"] for d, v in sp.roh.get(x, {}).items() if von <= d <= ende)
        if q.get(x):
            z.append((((sp.S.get(q[x], {}).get("attributes") or {}).get("friendly_name") or q[x]), w, e))
    z.sort(key=lambda x: -x[1])
    j, _ = jahreswert(sp, "ofen_eur", HEIZEN)
    k = [["Strom fürs Heizen", mit(s["ofen_kwh"], "kWh"), "im Zeitraum"], ["Kosten", eur(s["ofen_eur"]), "im Zeitraum"], ["Im Jahr", eur(j) if j else "–", "letzte 12 Monate oder hochgerechnet"]]
    if s.get("strom_kwh"):
        k.append(["Anteil", mit(min(100, s["ofen_kwh"] / s["strom_kwh"] * 100), "%"), "vom Netzbezug"])
    hin = ["Eine Elektroheizung macht aus einer Kilowattstunde Strom eine Kilowattstunde Wärme."]
    if j:
        hin.append(f"Eine Wärmepumpe oder Klimaanlage mit Arbeitszahl 3 bräuchte dafür etwa ein Drittel, das wären rund {eur(j * 2 / 3)} weniger im Jahr.")
    return {"karten": k, "hinweise": hin, "tabelle": {"kopf": ["Gerät", "Strom", "Kosten"], "zeilen": [[n, mit(w, "kWh", 1), eur(e)] for n, w, e in z]}}


def reicht(rest, d, jahr):
    """(Rest, Tag), an dem ein Vorrat bei üblichem Verlauf über die Heizmonate leer ist"""
    for _ in range(1500):
        laenge = ((d.replace(day=28) + timedelta(4)).replace(day=1) - timedelta(1)).day
        rest -= jahr * HEIZEN[d.month - 1] / 100 / laenge
        if rest <= 0:
            break
        d += timedelta(1)
    return rest, d


def vorratsstand(sp, platz):
    """Letzter abgelesener Vorrat und wie lange er reicht, für die Kennzahlen"""
    q, feld = sp.quellen().get(platz, ""), {"oel": "oel_l", "fluessig": "flu_l", "pellets": "pel_kg"}[platz]
    z = next((x for x in sp.zaehler.l if f"auswertungen:{x['id']}" == q), None)
    if not z or not z["ablesungen"]:
        return None
    a = z["ablesungen"][-1]
    stand, tag = a["stand"] if a.get("start") is None else a["start"], datetime.fromisoformat(a["zeit"]).date()
    j, _ = jahreswert(sp, feld, HEIZEN)
    rest, d = reicht(stand, tag, j) if j else (1, tag)
    return {"stand": stand, "bis": d.isoformat() if rest <= 0 else None}


async def vorrat(en, von, bis):
    """Heizöl und Pellets: Verbrauch, Kosten und wie lange der Vorrat noch reicht"""
    sp = en.sp
    s, P, k, hin, zeilen = sp.auswertung(von, bis)["summe"], sp.P(min(bis, sp.heute())), [], [], []
    for t, m, eu, n, e in (("oel", "oel_l", "oel_eur", "Heizöl", "L"), ("fluessig", "flu_l", "flu_eur", "Flüssiggas", "L"), ("pellets", "pel_kg", "pel_eur", "Pellets", "kg")):
        if m not in s:
            continue
        k += [[n, mit(s[m], e), eur(s[eu])]]
        j, _ = jahreswert(sp, m, HEIZEN)
        if j:
            k.append([f"{n} im Jahr", mit(j, e), eur(j * P[{"oel": "o_ap", "fluessig": "t_ap"}.get(t, "l_ap")])])
        q = sp.quellen().get(t, "")
        zl = next((x for x in sp.zaehler.l if f"auswertungen:{x['id']}" == q), None)
        y = sp.zaehler.zeige(zl) if zl else None
        if y and y["sinkt"]:
            f, je = (100, "je 100 L") if e == "L" else (1000, "je Tonne")
            if y["mischpreis"] is not None:
                k.append(["Mischpreis im Tank" if e == "L" else "Mischpreis im Lager", eur(y["mischpreis"] * f), je + (f", Vorrat {eur(y['stand'] * y['mischpreis'])}" if y["stand"] else "")])
            for x in [x for x in y["fuellungen"] if x["zeit"][:10] <= bis.isoformat()][-8:]:
                zeilen.append([datum(x["zeit"][:10]), n, mit(x["menge"], e), "–" if x["preis"] is None else eur(x["preis"] * f), "–" if x["betrag"] is None else eur(x["betrag"]), "–" if x["misch"] is None else eur(x["misch"] * f)])
        if y and y["sinkt"] and y["stand"] is not None and j:
            rest, d = reicht(y["stand"], datetime.fromisoformat(y["zeit"]).date(), j)
            k.append(["Reicht bis", datum(d.isoformat()) if rest <= 0 else "über 4 Jahre", f"bei {mit(y['stand'], e)} Vorrat"])
            if rest <= 0:
                hin.append(f"Rechne mit einer Bestellung spätestens im {['Januar', 'Februar', 'März', 'April', 'Mai', 'Juni', 'Juli', 'August', 'September', 'Oktober', 'November', 'Dezember'][(d - timedelta(42)).month - 1]} {(d - timedelta(42)).year}, dann bleiben sechs Wochen Reserve.")
    if not k:
        return fehlt("Leg unter Manuelle Ablesungen deinen Tank oder Pelletvorrat an und ordne ihn unter Einstellungen, Messgeräte zu.")
    hin.append("Im Winter verbraucht das Haus viel mehr als im Sommer. Die App verteilt den Jahresverbrauch nach den üblichen Heizmonaten.")
    if zeilen:
        hin.append("Der Mischpreis ergibt sich aus dem Rest im Tank zum alten Preis und der neuen Menge zum neuen Preis. Preise bei Heizöl je 100 Liter, bei Pellets je Tonne.")
    return {"karten": k[:8], "hinweise": hin, **({"tabelle": {"kopf": ["Getankt am", "Brennstoff", "Menge", "Preis", "Betrag", "Mischpreis danach"], "zeilen": zeilen}} if zeilen else {})}


# ---------- Wasser, Auto, Vermietung ----------
def personen(sp):
    return sp.grund.d["objekt"].get("personen") or sum(p["personen"] or 0 for p in sp.grund.d["parteien"]) or None


async def wasser(en, von, bis):
    sp = en.sp
    A = sp.auswertung(von, bis)
    s, n, ps = A["summe"], max(1, sum(A["tage"])), personen(sp)
    if "wasser_m3" not in s:
        return fehlt("Ordne zuerst deinen Wasserzähler zu.")
    haus = s["wasser_m3"] - (s.get("garten_m3") or 0)
    k, hin = [["Verbrauch", mit(s["wasser_m3"], "m³", 1), eur(s["wasser_eur"])], ["Je Tag", mit(haus * 1000 / n, "Liter"), "ohne Garten" if s.get("garten_m3") else "im Durchschnitt"]], []
    if ps:
        l = haus * 1000 / n / ps
        k += [["Je Person und Tag", mit(l, "Liter"), f"bei {de(ps, 0)} Personen"], ["Kosten je Person", eur(s["wasser_eur"] / ps / n * 365), "im Jahr"]]
        hin.append(f"In Deutschland sind es im Schnitt {WASSER_SCHNITT} Liter je Person und Tag (BDEW, 2024). Du liegst {de(abs(l / WASSER_SCHNITT - 1) * 100, 0)} % {'darüber' if l > WASSER_SCHNITT else 'darunter'}.")
    else:
        hin.append("Trag unter Einstellungen, Grunddaten die Zahl der Personen ein, dann vergleicht die App mit dem Durchschnitt.")
    h = sp.heute()
    W = (await stunden(sp, {"w": ["wasser"]}, h - timedelta(14), h - timedelta(1)))["w"]
    je = {}
    for t, v in W.items():
        je.setdefault(datetime.fromtimestamp(t / 1000, sp.tz).date(), []).append(v * 1000)
    ruhe = [min(x) for x in je.values() if len(x) >= 20]
    if len(ruhe) >= 7:
        immer = [x for x in ruhe if x >= 1]
        if len(immer) >= 0.9 * len(ruhe):
            hin.append(f"In den letzten zwei Wochen floss in jeder Stunde Wasser, mindestens {de(sorted(immer)[len(immer) // 2], 0)} Liter. Prüfe Spülkästen, tropfende Hähne und das Sicherheitsventil.")
        else:
            hin.append("Nachts steht der Zähler still. Hinweise auf eine Undichtigkeit gibt es nicht.")
    if s.get("garten_m3"):
        hin.append(f"In den Garten gingen {de(s['garten_m3'] / s['wasser_m3'] * 100, 0)} % des Wassers.")
    return {"karten": k[:4], "hinweise": hin}


async def wagen(en, von, bis):
    sp = en.sp
    A = sp.auswertung(von, bis)
    s, ende = A["summe"], min(bis, sp.heute())
    if "pkw_kwh" not in s:
        return fehlt("Ordne zuerst den Zähler für den Ladestrom zu.")
    k, hin = [["Zu Hause geladen", mit(s["pkw_kwh"], "kWh"), eur(s.get("erst_eur", s["pkw_eur"]))]], []
    if s.get("auto_aus"):
        k.append(["Zurück ins Haus", mit(s["auto_aus"], "kWh"), f"geladen {mit(s['auto_ein'], 'kWh')}"])
        hin.append("Oben steht, was im Auto geblieben ist. Strom, den das Auto ans Haus zurückgibt, ist abgezogen.")
    if s.get("km"):
        k += [["Gefahren", mit(s["km"], "km"), "laut Kilometerstand"], ["Je 100 km", mit(s["pkw_kwh"] / s["km"] * 100, "kWh", 1), "nur zu Hause geladen"], ["Kosten je 100 km", eur(s.get("erst_eur", s["pkw_eur"]) / s["km"] * 100), "ohne Laden unterwegs"]]
    q = sp.quellen()
    W = await stunden(sp, {"auto": ["pkw"], "pv": PV, "einsp": ["einspeisung", "einspeisung2"]}, max(von, ende - timedelta(365)), ende)
    ges = sum(W["auto"].values())
    if ges > 1:
        nacht = sum(v for t, v in W["auto"].items() if not 6 <= datetime.fromtimestamp(t / 1000, sp.tz).hour < 22)
        hin.append(f"{de(nacht / ges * 100, 0)} % der Energie lädst du nachts zwischen 22 und 6 Uhr.")
        if any(q.get(x) for x in PV) and q.get("einspeisung"):
            sonne = sum(min(v, max(0, W["pv"].get(t, 0) - W["einsp"].get(t, 0))) for t, v in W["auto"].items())
            hin.append(f"Höchstens {de(sonne / ges * 100, 0)} % davon kamen aus deiner Solaranlage, aus Stundenwerten geschätzt. In sonnigen Stunden zu laden erhöht den Anteil.")
    if not s.get("km"):
        hin.append("Mit dem Kilometerstand des Autos zeigt die App auch den Verbrauch je 100 km.")
    return {"karten": k, "hinweise": hin}


async def miete(en, von, bis):
    """Betriebskosten im Haus, wie sie Vermieter vergleichen: je m² und Monat"""
    sp = en.sp
    W = {i: w for i, w in en.kosten.werte().items() if i[:9] == "kosten:k_"}
    if not W:
        return fehlt("Trag zuerst unter Kosten die Betriebskosten des Hauses ein.")
    D = await en.daten([(i, False) for i in [*W, "kosten:alle"]], von, bis)
    A = await en.daten([(i, False) for i in [*W, "kosten:alle"]], vorjahr(von), vorjahr(bis))
    su = lambda x, i: (x["werte"].get(i) or {}).get("summe") or 0
    ges, alt, f = su(D, "kosten:alle"), su(A, "kosten:alle"), sum(p["flaeche"] or 0 for p in sp.grund.d["parteien"]) or flaeche(sp)
    m = max(1, sum(D["tage"]) / 30.4375)
    k = [["Betriebskosten", eur(ges), "im Zeitraum"], ["Zum Vorjahr", f"{'+' if ges >= alt else ''}{de((ges / alt - 1) * 100, 1)} %" if alt else "–", f"{eur(alt)} im Vorjahr" if alt else "keine Vorjahreswerte"], ["Je m² und Monat", eur(ges / f / m) if f else "–", f"bei {de(f, 0)} m²" if f else "Wohnfläche fehlt in den Grunddaten"], ["Wohnungen", de(len(sp.grund.d["parteien"]), 0), "in den Grunddaten"]]
    z = sorted(((w[0], su(D, i), su(A, i)) for i, w in W.items()), key=lambda x: -x[1])
    frist = date(bis.year + 1, bis.month, min(bis.day, 28)) if bis.month == 2 else bis.replace(year=bis.year + 1)
    hin = [f"Eine Abrechnung für diesen Zeitraum muss spätestens am {datum(frist.isoformat())} beim Mieter sein (§ 556 BGB)."]
    hin += [f"{n} ist um {de((a / b - 1) * 100, 0)} % gestiegen. Bei größeren Sprüngen fragen Mieter oft nach dem Beleg." for n, a, b in z if b > 20 and a / b > 1.15][:3]
    voraus = sum((p["voraus"] or 0) for p in sp.grund.d["parteien"]) * m
    if voraus:
        d = ges - voraus
        hin.append(f"Die Vorauszahlungen von {eur(voraus)} {'reichen nicht, es fehlen' if d > 0 else 'reichen, übrig sind'} {eur(abs(d))}.")
    return {"karten": k, "hinweise": hin, "tabelle": {"kopf": ["Kostenart", "Betrag", "Vorjahr", "Je m² und Monat"], "zeilen": [[n, eur(a), eur(b) if b else "–", eur(a / f / m) if f else "–"] for n, a, b in z]}}


# Kennung: (Name, Themen, Rechnung, gebrauchte Messgeräte: je Gruppe reicht eines)
ARTEN = {
    "solar": ("Solaranlage im Überblick", ["pv"], solar, [PV]), "amortisation": ("Amortisation", ["pv"], amortisation, [PV, ("einspeisung",)]), "speicher": ("Speicher", ["akku"], speicher, [tuple(f"{a}_aus" for a in AKKU)]),
    "speichercheck": ("Speicher-Check", ["pv"], speichercheck, [("strom",), ("einspeisung",)]), "tagesprofil": ("Tagesverlauf", ["pv"], tagesprofil, [("strom",), ("einspeisung",)]), "grundlast": ("Grundlast", ["strom", "pv"], grundlast, [("strom",)]),
    "heizung": ("Heizkosten im Überblick", list(HEIZ), heizung, [("gas", "wp_strom", *OFEN, "oel", "fluessig", "pellets", "fern")]), "waermepumpe": ("Wärmepumpe", ["wp"], waermepumpe, [("wp_strom",)]), "ofen": ("Elektroheizung", ["ofen"], ofen, [OFEN]),
    "vorrat": ("Vorrat und Reichweite", ["oel", "fluessig", "pellets"], vorrat, [("oel", "fluessig", "pellets")]), "wasser": ("Wasser-Check", ["wasser"], wasser, [("wasser",)]), "wagen": ("Verbrauch des Autos", ["pkw"], wagen, [("pkw",)]), "miete": ("Betriebskosten-Spiegel", ["mieter", "kosten"], miete, []),
    "split": ("Klima und Wärmepumpen: COP und Kosten", ["split"], split.a_uebersicht, []), "split_temp": ("Klima und Wärmepumpen nach Lufttemperatur", ["split"], split.a_temperatur, []), "split_monat": ("Klima und Wärmepumpen Monat für Monat", ["split"], split.a_monate, []),
    "stromfresser": ("Stromfresser und Dauerläufer", ["strom", "pv", "betrieb"], stromfresser, []), "sensorcheck": ("Sensor-Check", list(THEMEN), sensorcheck, []),
    "modern": ("Was sich zu modernisieren lohnt", list(THEMEN), modern.a_vergleich, []), "modern_plan": ("Finanzplan Jahr für Jahr", list(THEMEN), modern.a_plan, []), "modern_speicher": ("Welche Speichergröße passt?", list(THEMEN), modern.a_speicher, []), "sonnenertrag": ("Solarertrag", list(THEMEN), modern.a_ertrag, []), "versprechen": ("Versprechen-Check", list(THEMEN), versprechen.a_check, []),
    **{k: (n, list(THEMEN), f, []) for k, n, f in (("ent_inventur", "Inventur", inventur), ("ent_ordnung", "Ordnung", ordnung), ("ent_ausfall", "Nicht erreichbar", ausfaelle), ("ent_batterie", "Batterien", batterien), ("ent_laufzeit", "Laufzeiten", laufzeiten))},
}


def _einblick():
    import einblick  # baut auf dieser Datei auf
    themen = {"verteilung": ["strom"], "temperatur": ["gas"], "ausblick": ["strom", "gas", "wasser"]}
    return {k: (n, themen.get(k, ["strom", "wasser", *HEIZ]), f, {"verteilung": [("strom",)], "temperatur": [("gas",), ("temperatur", "temperatur2")]}.get(k, [])) for k, (n, f) in einblick.ARTEN.items()}


ARTEN |= _einblick()


async def rechne(en, art, von, bis):
    await en.sp.lade()
    r = await ARTEN[art][2](en, von, bis)
    return {"karten": [], "hinweise": [], "tabelle": None, "diagramm": None, "bruecke": None, "fehlt": "", **r}


def vorschlaege(prefs, namen, da):
    """Passende Messgeräte: zuerst aus dem Energie-Dashboard, sonst nach dem Namen"""
    aus, n = {}, {"solar": 0, "battery": 0}
    setz = lambda k, i: aus.setdefault(k, i) if i and i in namen else None
    for x in prefs.get("energy_sources", []):
        t = x.get("type")
        if t == "grid":
            setz("strom", x.get("stat_energy_from") or next((y.get("stat_energy_from") for y in x.get("flow_from") or []), None))
            setz("einspeisung", x.get("stat_energy_to") or next((y.get("stat_energy_to") for y in x.get("flow_to") or []), None))
        elif t == "solar" and n["solar"] < 3:
            setz(PV[n["solar"]], x.get("stat_energy_from"))
            n["solar"] += 1
        elif t == "battery" and n["battery"] < len(AKKU):
            setz(f"{AKKU[n['battery']]}_ein", x.get("stat_energy_to"))
            setz(f"{AKKU[n['battery']]}_aus", x.get("stat_energy_from"))
            n["battery"] += 1
        elif t in ("gas", "water"):
            setz({"gas": "gas", "water": "wasser"}[t], x.get("stat_energy_from"))
    import re
    glatt = lambda t: t.lower().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("_", " ")
    for k, muster, art in (("wp_strom", r"^(?!.*(waermemenge|thermal|heiz.?energie|erzeugt|produced)).*(waermepumpe|heat.?pump|\bwp\b)", "energie"), ("wp_waerme", r"(waermepumpe|heat.?pump|\bwp\b).*(waermemenge|thermal|erzeugt|produced)|waermemenge", "energie"), ("fern", r"fernwaerme|district", "energie"),
                           ("pkw", r"wallbox|pkw|charger|ladestation", "energie"), ("temperatur", r"^(?!.*(taupunkt|dew.?point|feels|gefuehlt|wind.?chill|heat.?index|hitzeindex|innen|indoor|vorlauf|ruecklauf|prozessor|cpu)).*((außen|aussen|outdoor|wetterstation).*temp|temp.*(außen|aussen|outdoor))", "temperatur"), ("km", r"odometer|kilometerstand|mileage", "strecke")):
        t = [i for i, (na, a) in namen.items() if a == art and re.search(muster, glatt(f"{na} {i}"))]
        if t:
            aus.setdefault(k, sorted(t, key=lambda i: (bool(re.search(r"tag|monat|jahr|day|month|year|heute|gestern|einspeis|return|export", i + namen[i][0].lower())), len(i)))[0])
    ofen_ = [i for i, (na, a) in namen.items() if a == "energie" and re.search(r"heizluefter|elektroheizung|infrarot|radiator|heizstab|nachtspeicher|konvektor", glatt(f"{na} {i}"))]
    for k, i in zip(OFEN, ofen_):
        aus.setdefault(k, i)
    return {k: i for k, i in aus.items() if not da.get(k)}
