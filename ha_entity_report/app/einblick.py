"""Vertiefung für Berichte: erklärt die Kosten, statt sie nur aufzuzählen.

Woran eine Änderung liegt (Preis, Wetter, Verbrauch), wie sich die Jahre entwickeln, was je Tag und Person anfällt,
ob der Abschlag reicht und wie vollständig die Messwerte sind. Ergebnisse wie in analyse.py, dazu „bruecke“:
[[Name, Betrag, ob ganzer Betrag]] für das Diagramm vom Vorjahr bis heute.
"""
import logging
import math
from datetime import timedelta

import analyse  # zuerst: einblick baut darauf auf
import ha
from daten import tage, tageswert, vorjahr
from form import datum, de, eur, marke, mit
from modern import TRAEGER

log = logging.getLogger(__name__)
# Gruppe: (Name, Menge, Einheit, Kosten, Farbe, kWh für CO₂, kg CO₂ je kWh, Verteilung übers Jahr)
GRUPPEN = {
    "strom": ("Strom", "strom_kwh", "kWh", "strom_eur", 4, "strom_kwh", 0.35, None),
    "gas": ("Gas", "gas_kwh", "kWh", "gas_eur", 2, "gas_kwh", TRAEGER["gas"][1], analyse.HEIZEN),
    "wasser": ("Wasser", "wasser_m3", "m³", "wasser_eur", 1, None, 0, None),
    "wp": ("Wärmepumpe", "wp_kwh", "kWh", "wp_eur", 3, "wp_kwh", 0.35, analyse.HEIZEN),
    "oel": ("Heizöl", "oel_l", "L", "oel_eur", 5, "oel_kwh", TRAEGER["oel"][1], analyse.HEIZEN),
    "fluessig": ("Flüssiggas", "flu_l", "L", "flu_eur", 8, "flu_kwh", TRAEGER["fluessig"][1], analyse.HEIZEN),
    "pellets": ("Pellets", "pel_kg", "kg", "pel_eur", 6, None, 0, analyse.HEIZEN),
    "fern": ("Fernwärme", "fern_kwh", "kWh", "fern_eur", 7, None, 0, analyse.HEIZEN),
}
WTAG = ("Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag")


class Wert(str):
    """Fertig geschriebene Zahl, die ihren Zahlenwert behält: Excel rechnet damit weiter"""
    def __new__(cls, text, zahl, einheit=""):
        x = super().__new__(cls, text)
        x.zahl, x.einheit = zahl, einheit
        return x


def geld(x):
    return "–" if x is None else Wert(eur(x), round(x, 2), "€")


def plus(x):
    """Betrag mit Vorzeichen"""
    return "–" if x is None else Wert(("+" if round(x, 2) > 0 else "") + eur(x), round(x, 2), "€")


def menge(x, e, d=0):
    return "–" if x is None else Wert(mit(x, e, d), round(x, 4), e)


def prozent(neu, alt):
    """Änderung in Prozent, ohne Vorjahreswert ein Strich"""
    if neu is None or not alt or alt < 0:
        return "–"
    v = (neu / alt - 1) * 100
    return Wert(("+" if round(v, 1) > 0 else "") + de(v, 1) + " %", round(v, 1), "%")


def gruppen(sp, nur=None):
    """Kostengruppen mit Messwerten. Eine Wärmepumpe ohne eigenen Tarif steckt schon im Strom."""
    weg, da = set(sp.weg()), {f for x in sp.satz.values() for f in x}
    return [g for g, x in GRUPPEN.items() if (not nur or g in nur) and x[3] in da and x[3] not in weg and sp.aktiv(g) and (g != "wp" or sp.P(sp.heute())["h_ap"])]


def zeit(sp, von, bis):
    return tage(von, min(bis, sp.heute())) if von <= sp.heute() else []


def rohwerte(sp, d):
    return {**{k: v.get(d) for k, v in sp.z.items()}, "abzug": sp.abzug.get(d)}


def zu_preisen(sp, d, wann, feld):
    """Was der Verbrauch dieses Tages zu den Preisen eines anderen Tages gekostet hätte"""
    return tageswert(d, rohwerte(sp, d), lambda _: sp.P(wann), sp.erst, sp.dc(), sp.e["optionen"]).get(feld, 0)


def gemessen(sp, tl, G):
    """Tage, an denen es für mindestens eine Gruppe Kosten gibt. Nur sie zählen für Durchschnitte."""
    return [d for d in tl if any(GRUPPEN[g][3] in sp.satz.get(d, {}) for g in G)]


def su(sp, tl, feld):
    l = [sp.satz[d][feld] for d in tl if feld in sp.satz.get(d, {})]
    return sum(l) if l else None


def vergleichbar(sp, tl, feld):
    return [d for d in tl if sp.gueltig(feld, d) and sp.gueltig(feld, vorjahr(d))]


def steigung(l):
    """Mehrverbrauch je Heizgradtag aus [(Heizgradtage, kWh)], wenn beide erkennbar zusammenhängen"""
    n = len(l)
    if n < 20:
        return None
    mx, my = sum(x for x, _ in l) / n, sum(y for _, y in l) / n
    sxx, syy, sxy = sum((x - mx) ** 2 for x, _ in l), sum((y - my) ** 2 for _, y in l), sum((x - mx) * (y - my) for x, y in l)
    if sxx < 1 or syy <= 0 or sxy <= 0 or sxy ** 2 / (sxx * syy) < 0.4:
        return None
    return sxy / sxx


def zerlege(sp, g, tl):
    """Änderung zum Vorjahr in Preis, Wetter und Verbrauch. Die drei Teile ergeben zusammen genau die Änderung."""
    feld = GRUPPEN[g][3]
    gem = vergleichbar(sp, tl, feld)
    if not gem:
        return None
    neu, alt = su(sp, gem, feld), su(sp, [vorjahr(d) for d in gem], feld)
    if neu is None or alt is None:
        return None
    alter_preis = sum(zu_preisen(sp, d, vorjahr(d), feld) for d in gem)
    r = {"neu": neu, "alt": alt, "preis": neu - alter_preis, "wetter": None, "verbrauch": alter_preis - alt, "ab": gem[0] if gem[0] != tl[0] else None}
    if g == "gas":
        S = sp.satz
        paar = [(d, vorjahr(d)) for d in gem if "hgt" in S.get(d, {}) and "hgt" in S.get(vorjahr(d), {})]
        je = steigung([(S[d]["hgt"], S[d]["gas_kwh"]) for d in sorted(S) if "hgt" in S[d] and "gas_kwh" in S[d] and d < sp.heute()][-730:])
        if je and len(paar) >= 0.9 * len(gem):
            r["wetter"] = sum(je * (S[d]["hgt"] - S[v]["hgt"]) * sp.P(v)["g_ap"] for d, v in paar)
            r["verbrauch"] -= r["wetter"]
    return r


def richtung(x, mehr, weniger):
    return mehr if x > 0 else weniger


# ---------- Auswertungen ----------
async def ursachen(en, von, bis, nur=None):
    """Warum kostet es mehr oder weniger als im Vorjahr?"""
    sp = en.sp
    tl = zeit(sp, von, bis)
    if len(tl) > 366:
        return analyse.fehlt("Für den Vergleich mit dem Vorjahr wähle einen Zeitraum bis zu einem Jahr.")
    Z = [(GRUPPEN[g][0], z) for g in gruppen(sp, nur) if tl and (z := zerlege(sp, g, tl))]
    if not Z:
        return analyse.fehlt("Für den Vergleich fehlen Messwerte aus dem Vorjahr.")
    s = {k: sum(z[k] or 0 for _, z in Z) for k in ("neu", "alt", "preis", "wetter", "verbrauch")}
    wetter = any(z["wetter"] is not None for _, z in Z)
    zeile = lambda n, z: [n, geld(z["alt"]), plus(z["preis"]), *([plus(z["wetter"])] if wetter else []), plus(z["verbrauch"]), geld(z["neu"]), prozent(z["neu"], z["alt"])]
    hin, diff = [], s["neu"] - s["alt"]
    teile = [(abs(s[k]), s[k], n) for k, n in (("preis", "die Preise"), ("wetter", "das Wetter"), ("verbrauch", "der Verbrauch")) if k != "wetter" or wetter]
    _, w, n = max(teile)
    if abs(w) >= 0.5:
        hin.append(f"Den größten Einfluss hatte {n}: {eur(abs(w))} {richtung(w, 'mehr', 'weniger')}." if n != "die Preise" else f"Den größten Einfluss hatten die Preise: {eur(abs(w))} {richtung(w, 'mehr', 'weniger')}.")
    if s["preis"] * s["verbrauch"] < 0 and abs(s["verbrauch"]) >= 1:
        hin.append("Ein Teil der höheren Preise ist durch geringeren Verbrauch aufgefangen." if s["preis"] > 0 else "Die Preise sind gesunken, der Verbrauch ist gestiegen.")
    hin.append("Preis: derselbe Verbrauch zu den Preisen des Vorjahres gerechnet. Der Rest liegt an der Menge.")
    br = [["Vorjahr", s["alt"], True], ["Preise", s["preis"], False], *([["Wetter", s["wetter"], False]] if wetter else []), ["Verbrauch", s["verbrauch"], False], ["Jetzt", s["neu"], True]]
    if wetter:
        hin.append("Wetter: geschätzt aus den Heizgradtagen und deinem eigenen Gasverbrauch der letzten zwei Jahre.")
    hin += [f"{n}: Der Vergleich beginnt erst am {datum(z['ab'].isoformat())}, weil vorher Messwerte fehlen." for n, z in Z if z["ab"]]
    return {"karten": [["Vorjahr", geld(s["alt"]), "gleicher Zeitraum"], ["Jetzt", geld(s["neu"]), f"{plus(diff)}"], ["Durch Preise", plus(s["preis"]), "bei gleichem Verbrauch"], ["Durch Verbrauch", plus(s["verbrauch"]), f"Wetter {plus(s['wetter'])}" if wetter else "bei gleichen Preisen"]],
            "hinweise": hin, "bruecke": br,
            "tabelle": {"kopf": ["", "Vorjahr", "Preis", *(["Wetter"] if wetter else []), "Verbrauch", "Jetzt", "Änderung"], "zeilen": [zeile(n, z) for n, z in Z] + ([zeile("Summe", {**s, "wetter": s["wetter"] if wetter else None})] if len(Z) > 1 else [])}}


def grundlinie(l):
    """Wo die Achse der Brücke beginnt: bei kleinen Änderungen nicht bei 0, sonst wären sie kaum zu sehen"""
    stand, h = 0, []
    for _, v, ganz in l:
        stand = v if ganz else stand + v
        h.append(stand)
    lo, hi = min(h), max(h)
    if lo <= 0 or hi - lo > 0.4 * hi:
        return 0
    st = 10 ** math.floor(math.log10(max(hi - lo, 0.01 * hi)))
    return max(0, math.floor((lo - 0.8 * max(hi - lo, 0.01 * hi)) / st) * st)


def achsentext(l):
    return f"Das Diagramm beginnt bei {eur(grundlinie(l), 0)} statt bei 0, damit die Änderungen zu sehen sind." if grundlinie(l) else ""


def zurueck(d, n):
    for _ in range(n):
        d = vorjahr(d)
    return d


async def jahre(en, von, bis, nur=None):
    """Derselbe Zeitraum in bis zu sechs Jahren"""
    sp = en.sp
    tl, G = zeit(sp, von, bis), gruppen(sp, nur)
    if not tl or not G or len(tl) > 366:
        return analyse.fehlt("Für den Vergleich mehrerer Jahre wähle einen Zeitraum bis zu einem Jahr.")
    L = []
    for n in range(6):
        t = [zurueck(d, n) for d in tl]
        k = {g: su(sp, t, GRUPPEN[g][3]) if sp.gueltig(GRUPPEN[g][3], t[0]) else None for g in G}
        if all(v is None for v in k.values()):
            break
        L.append((t[0], t[-1], k, {g: su(sp, t, GRUPPEN[g][1]) if k[g] is not None else None for g in G}))
    if len(L) < 2:
        return analyse.fehlt("Für den Vergleich fehlen Messwerte aus dem Vorjahr.")
    L.reverse()
    ganz = lambda k: sum(k.values()) if all(v is not None for v in k.values()) else None
    viel, z, vor = len(G) > 3, [], None
    for a, b, k, m in L:
        s = ganz(k)
        name = str(a.year) if a.year == b.year else f"{a.year}/{b.year % 100:02d}"
        z.append([name, *[x for g in G for x in ([] if viel else [Wert(de(m[g], 1 if g == "wasser" else 0), round(m[g], 4), GRUPPEN[g][2]) if m[g] is not None else "–"]) + [geld(k[g])]], *([geld(s)] if len(G) > 1 else []), prozent(s, vor)])
        vor = s
    voll = [(a, b, k) for a, b, k, _ in L if ganz(k) is not None]
    hin = []
    if len(voll) > 2:
        x = [(ganz(k), b.year) for _, b, k in voll]
        hin.append(f"Am günstigsten war {min(x)[1]} mit {eur(min(x)[0])}, am teuersten {max(x)[1]} mit {eur(max(x)[0])}.")
    if bis > sp.heute():
        hin.append(f"Verglichen sind in jedem Jahr dieselben Tage, hier bis {tl[-1]:%d.%m.}")
    if any(ganz(k) is None for _, _, k, _ in L):
        hin.append("Ein Strich bedeutet: In diesem Jahr gibt es keine vollständigen Messwerte.")
    return {"hinweise": hin, "diagramm": {"einheit": "€", "keys": [str(b.year) for _, b, _ in voll], "reihen": [[GRUPPEN[g][0], GRUPPEN[g][4], [round(k[g], 2) for _, _, k in voll]] for g in G]} if len(voll) > 1 else None,
            "tabelle": {"kopf": ["Jahr", *[x for g in G for x in ([] if viel else [f"{GRUPPEN[g][0]}\n{GRUPPEN[g][2]}"]) + [f"{GRUPPEN[g][0]}\n€"]], *(["Summe"] if len(G) > 1 else []), "Änderung"], "zeilen": z}}


async def kennwerte(en, von, bis, nur=None):
    """Zahlen zum Vergleichen: je Tag, je Person, je m², Preis mit Grundpreis, CO₂"""
    sp = en.sp
    G = gruppen(sp, nur)
    tl = gemessen(sp, zeit(sp, von, bis), G)
    Z, co2, ges = [], 0, 0
    for g in G:
        name, m, e, k, _, kwh, faktor, _ = GRUPPEN[g]
        da = [d for d in tl if k in sp.satz.get(d, {})]
        if not da:
            continue
        kosten, q, n = su(sp, da, k), su(sp, da, m) or 0, len(da)
        leer = {"wp_strom": 0} if g == "wp" else {}
        grund = sum(tageswert(d, leer, sp.P, sp.erst).get(k, 0) for d in da) if g in ("strom", "gas", "wasser", "fern", "wp") else 0
        c = (su(sp, da, kwh) or 0) * faktor if kwh else None
        co2, ges = co2 + (c or 0), ges + kosten
        Z.append([name, menge(q / n, e, 2 if e == "m³" else 1), geld(kosten / n), Wert(f"{de(kosten / q * (1 if e == 'm³' else 100), 2)} {'€/m³' if e == 'm³' else f'ct/{e}'}", round(kosten / q * (1 if e == "m³" else 100), 2), "€/m³" if e == "m³" else f"ct/{e}") if q > 0.5 else "–", menge(grund / kosten * 100, "%") if kosten > 0 and grund else "–", menge(c, "kg") if c else "–"])
    if not Z:
        return analyse.fehlt("Für diesen Zeitraum gibt es noch keine Messwerte.")
    ps, f, mon = analyse.personen(sp), analyse.flaeche(sp), len(tl) / 30.4375
    k = [["Kosten je Tag", geld(ges / len(tl)), f"aus {len(tl)} Tagen"]]
    k.append(["Je Person und Monat", geld(ges / ps / mon), f"bei {de(ps, 0)} Personen"] if ps else ["Je Person und Monat", "–", "Personen fehlen in den Grunddaten"])
    k.append(["Je m² und Monat", geld(ges / f / mon), f"bei {de(f, 0)} m²"] if f else ["Je m² und Monat", "–", "Wohnfläche fehlt in den Grunddaten"])
    hin = ["Der Preis enthält den Grundpreis. Er sinkt, je mehr du verbrauchst, und eignet sich zum Vergleich mit anderen Tarifen."]
    if co2:
        k.append(["CO₂", menge(co2, "kg"), "geschätzt"])
        hin.append("CO₂ geschätzt mit " + ", ".join(f"{de(GRUPPEN[g][6], 3)} kg je kWh {GRUPPEN[g][0]}" for g in G if GRUPPEN[g][6] and g != "wp") + ". Dein Stromanbieter nennt den genauen Wert auf der Rechnung.")
    return {"karten": k, "hinweise": hin, "tabelle": {"kopf": ["", "Je Tag", "Kosten je Tag", "Preis gesamt", "Anteil Grundpreis", "CO₂"], "zeilen": Z}}


def jahreskosten(sp, g, wann):
    """(Kosten eines Jahres zu den Preisen eines Tages, Tage mit Messwerten) aus dem Verbrauch der letzten zwölf Monate"""
    h, feld, monate = sp.heute(), GRUPPEN[g][3], GRUPPEN[g][7]
    tl = [d for d in tage(h - timedelta(365), h - timedelta(1)) if feld in sp.satz.get(d, {})]
    if len(tl) < 28:
        return None, len(tl)
    s = sum(zu_preisen(sp, d, wann, feld) for d in tl)
    a = analyse.anteil(tl, monate) if monate else len(tl) / 365
    return (s if len(tl) >= 360 else s / a if a > 0.02 else None), len(tl)


async def ausblick(en, von, bis, nur=None):
    """Was das nächste Jahr kostet und ob die Abschläge reichen"""
    sp = en.sp
    h, ab = sp.heute(), sp.auswertung(von, bis)["abschlag"]
    Z, hin, ges, kurz_ = [], [], 0, False
    for g in gruppen(sp, nur):
        j, n = jahreskosten(sp, g, h)
        if j is None:
            continue
        ges, kurz_, a, name = ges + j, kurz_ or n < 360, ab.get(g) or 0, GRUPPEN[g][0]
        d = j - 12 * a
        Z.append([name, geld(j), geld(j / 12), geld(a) if a else "–", geld(abs(d)) if a else "–", ("Nachzahlung" if d > 0 else "Guthaben") if a else "–"])
        if a and d > max(30, 0.05 * j):
            hin.append(f"{name}: Der Abschlag reicht voraussichtlich nicht. Mit {eur(math.ceil(j / 12), 0)} im Monat wärst du auf der sicheren Seite.")
        elif a and d < -max(60, 0.15 * j):
            hin.append(f"{name}: Du zahlst im Monat etwa {eur(-d / 12, 0)} mehr als nötig und bekommst sie mit der Abrechnung zurück.")
        neu = sp.P.ab.get(g)
        if neu and neu > h and any(f in sp.P.neu for f in sp.P.neu if f[0] in {"strom": "s", "gas": "g", "wasser": "wa"}[g]):
            x = jahreskosten(sp, g, neu)[0]
            hin.append(f"{name}: Ab {datum(neu.isoformat())} gelten neue Preise, dann sind es {eur(x)} im Jahr.")
    if not Z:
        return analyse.fehlt("Für eine Hochrechnung braucht die App mindestens vier Wochen Messwerte.")
    hin.append("Grundlage ist der Verbrauch der letzten zwölf Monate mit den Preisen von heute." if not kurz_ else "Für ein volles Jahr fehlen noch Messwerte, deshalb ist ein Teil hochgerechnet. Gerechnet ist mit den Preisen von heute.")
    return {"karten": [["Kosten im Jahr", geld(ges), "mit heutigen Preisen"], ["Im Monat", geld(ges / 12), "im Durchschnitt"]], "hinweise": hin, "tabelle": {"kopf": ["", "Im Jahr", "Je Monat", "Abschlag", "Differenz im Jahr", "Ergebnis"], "zeilen": Z}}


async def verteilung(en, von, bis, g="strom"):
    """Wochentage, höchster und niedrigster Tag, auffällige Tage"""
    sp = en.sp
    _, feld, e, _, farbe, *_ = GRUPPEN[g]
    was = "Netzbezug"
    if g == "strom" and "haus_kwh" not in sp.weg() and sp.quellen().get("pkw"):
        feld, was = "haus_kwh", "Haushalt ohne Ladestrom"
    elif g != "strom":
        was = GRUPPEN[g][0]
    quelle = {"strom_kwh": "strom", "haus_kwh": "strom"}.get(feld, g)
    if sp.quellen().get(quelle, "").startswith("auswertungen:"):
        return analyse.fehlt("Von Hand abgelesene Zähler haben keine einzelnen Tageswerte.")
    mal, e = (1000, "Liter") if g == "wasser" else (1, e)
    l = [(sp.satz[d][feld] * mal, d) for d in zeit(sp, von, bis) if d < sp.heute() and feld in sp.satz.get(d, {})]
    if len(l) < 14:
        return analyse.fehlt("Für den Vergleich der Wochentage braucht die App mindestens zwei Wochen Messwerte.")
    st = 0 if e == "Liter" else 1
    mi = sum(v for v, _ in l) / len(l)
    je = [[v for v, d in l if d.weekday() == i] for i in range(7)]
    je = [sum(x) / len(x) for x in je]
    hoch, tief = max(l), min(l)
    tag = lambda d: f"{WTAG[d.weekday()]}, {d:%d.%m.%Y}"
    woche, ende = sum(je[:5]) / 5, sum(je[5:]) / 2
    k = [["Je Tag", menge(mi, e, st), was], ["Höchster Tag", menge(hoch[0], e, st), tag(hoch[1])], ["Niedrigster Tag", menge(tief[0], e, st), tag(tief[1])], ["Wochenende", prozent(ende, woche), "gegenüber Montag bis Freitag"]]
    hin = []
    s = sorted(v for v, _ in l)
    mitte = s[len(s) // 2]
    streu = sorted(abs(v - mitte) for v in s)[len(s) // 2] * 1.4826
    auf = sorted((x for x in l if x[0] > mitte + 3.5 * streu and x[0] > 1.5 * mitte), reverse=True)[:5]
    if auf and mitte > 0:
        hin.append("Auffällig hoch waren: " + "; ".join(f"{d:%d.%m.%Y} ({mit(v, e, st)})" for v, d in auf) + f". Üblich sind {mit(mitte, e, st)} am Tag.")
    else:
        hin.append("Auffällig hohe Tage gab es nicht.")
    return {"karten": k, "hinweise": hin, "diagramm": {"einheit": e, "keys": [f"w{i}" for i in range(7)], "reihen": [[was, farbe, [round(x, 3) for x in je]]]}}


async def temperatur(en, von, bis):
    """Gas je Tag bei ähnlichem Wetter, dieses Jahr und im Vorjahr"""
    sp = en.sp
    G, W = sp.z.get("gas", {}), sp.z.get("temperatur", {})
    if sp.quellen().get("gas", "").startswith("auswertungen:"):
        return analyse.fehlt("Von Hand abgelesene Zähler haben keine einzelnen Tageswerte.")
    if not G or not W:
        return analyse.fehlt("Dafür braucht die App den Gaszähler und einen Sensor für die Außentemperatur.")
    tl = [d for d in zeit(sp, von, bis) if d < sp.heute()]
    def faecher(l):
        f = {}
        for d in l:
            if d in G and d in W and "gas_kwh" in sp.satz.get(d, {}):
                f.setdefault(0 if W[d] < 0 else 1 if W[d] < 5 else 2 if W[d] < 10 else 3 if W[d] < 15 else 4, []).append(sp.satz[d]["gas_kwh"])
        return {k: (sum(x) / len(x), len(x)) for k, x in f.items()}
    jetzt, alt = faecher(tl), faecher([vorjahr(d) for d in tl])
    if sum(n for _, n in jetzt.values()) < 14:
        return analyse.fehlt("Für diesen Vergleich braucht die App mindestens zwei Wochen Messwerte.")
    namen = ("unter 0 °C", "0 bis 5 °C", "5 bis 10 °C", "10 bis 15 °C", "ab 15 °C")
    z = [[namen[i], menge(jetzt[i][1], "Tage"), menge(jetzt[i][0], "kWh", 1), menge(alt[i][0], "kWh", 1) if i in alt else "–", prozent(jetzt[i][0], alt[i][0]) if i in alt and min(jetzt[i][1], alt[i][1]) > 2 else "–"] for i in range(5) if i in jetzt]
    hin = ["Jede Zeile vergleicht Tage mit ähnlichem Wetter. Eine Änderung liegt dann am Heizen und nicht am Winter."]
    if 4 in jetzt and jetzt[4][1] > 6:
        hin.append(f"An warmen Tagen brauchst du im Schnitt {de(jetzt[4][0], 1)} kWh. Das ist vor allem warmes Wasser und was die Heizung in Bereitschaft verbraucht.")
    return {"hinweise": hin, "tabelle": {"kopf": ["Außentemperatur", "Tage", "Gas je Tag", "Vorjahr", "Änderung"], "zeilen": z}}


async def datenlage(en, von, bis, nur=None):
    """Wie vollständig sind die Messwerte, auf denen der Bericht beruht?"""
    from vorlagen import QNAME  # baut auf analyse.py auf
    sp = en.sp
    tl, q = [d for d in zeit(sp, von, bis) if d < sp.heute()], sp.quellen()
    dazu = {"strom": ("strom", "pv", "einspeisung", "pkw"), "gas": ("gas", "temperatur"), "wasser": ("wasser",), "pkw": ("pkw",)}
    wahl = [z for g in nur for z in dazu.get(g, ())] if nur else [z for z in q if z in QNAME and z not in ("km", "temperatur2")]
    Z, schlecht = [], []
    for z in dict.fromkeys(wahl):
        if not q.get(z) or not tl:
            continue
        W = sp.z.get(z, {})
        fehl = [d for d in tl if d not in W]
        reihe = lang = 0
        for d in tl:
            reihe = 0 if d in W else reihe + 1
            lang = max(lang, reihe)
        hat = (len(tl) - len(fehl)) / len(tl) * 100
        Z.append([QNAME[z], "von Hand" if q[z].startswith("auswertungen:") else "Sensor", datum(min(W).isoformat()) if W else "–", menge(len(tl) - len(fehl), "Tage"), menge(hat, "%", 0 if hat in (0, 100) else 1), menge(lang, "Tage") if lang else "keine"])
        if hat < 95:
            schlecht.append(QNAME[z])
    if not Z:
        return analyse.fehlt("Für diesen Zeitraum gibt es noch keine Messwerte.")
    return {"hinweise": [f"Unvollständig: {', '.join(schlecht)}. Die Kosten können dort zu niedrig sein." if schlecht else "Die Messwerte sind vollständig genug für eine verlässliche Auswertung."],
            "tabelle": {"kopf": ["Messwert", "Herkunft", "Erster Tag", "Mit Messwert", "Abdeckung", "Längste Lücke"], "links": 2, "zeilen": Z}}


async def kurz(en, von, bis, nur=None):
    """Das Wichtigste in wenigen Sätzen"""
    sp = en.sp
    tl, G = zeit(sp, von, bis), gruppen(sp, nur)
    K = {g: x for g in G if (x := su(sp, tl, GRUPPEN[g][3])) is not None}
    if not K:
        return analyse.fehlt("Für diesen Zeitraum gibt es noch keine Messwerte.")
    ges, l = sum(K.values()), []
    l.append(f"Im Zeitraum sind {eur(ges)} angefallen, im Schnitt {eur(ges / len(gemessen(sp, tl, G)))} am Tag.")
    Z = [z for g in K if (z := zerlege(sp, g, tl))] if len(tl) <= 366 else []
    if Z:
        neu, alt, preis = (sum(z[k] for z in Z) for k in ("neu", "alt", "preis"))
        d = neu - alt
        if abs(d) < 0.01 * abs(alt):
            l.append("Die Kosten sind fast genauso hoch wie im Vorjahr.")
        elif len(Z) == len(K) and not any(z["ab"] for z in Z):
            l.append(f"Das sind {eur(abs(d))} {richtung(d, 'mehr', 'weniger')} als im Vorjahr.")
        else:
            l.append(f"An den vergleichbaren Tagen sind es {eur(abs(d))} {richtung(d, 'mehr', 'weniger')} als im Vorjahr.")
        if abs(preis) >= 1:
            l.append(f"Durch geänderte Preise kostet derselbe Verbrauch {eur(abs(preis))} {richtung(preis, 'mehr', 'weniger')}.")
    if len(K) > 1 and ges > 0:
        g = max(K, key=K.get)
        l.append(f"Der größte Posten ist {GRUPPEN[g][0]} mit {eur(K[g])}, das sind {de(K[g] / ges * 100, 0)} %.")
    mon = {}
    for d in tl:
        mon.setdefault(f"{d:%Y-%m}", []).append(d)
    voll = {k: sum(su(sp, t, GRUPPEN[g][3]) or 0 for g in K) for k, t in mon.items()}
    if len(mon) > 3:
        voll = {k: v for k, v in voll.items() if len(mon[k]) >= 28 and all(sp.gueltig(GRUPPEN[g][3], mon[k][0]) for g in K)}
        if len(voll) > 2:
            a, b = max(voll, key=voll.get), min(voll, key=voll.get)
            l.append(f"Der teuerste Monat war {marke(a)} mit {eur(voll[a])}, der günstigste {marke(b)} mit {eur(voll[b])}.")
    sonne = su(sp, tl, "solar_eur") if (not nur or "strom" in nur) and sp.aktiv("pv") else None
    if sonne and sonne > 0:
        l.append(f"Die Solaranlage hat {eur(sonne)} eingebracht. Ohne sie wären die Kosten höher.")
    voll_ = [d for d in tl if d < sp.heute()]
    luecke = [GRUPPEN[g][0] for g in K if g in sp.z and voll_ and sum(d in sp.z[g] for d in voll_) < 0.95 * len(voll_)]
    if luecke:
        l.append(f"Achtung, es fehlen Messwerte: {', '.join(luecke)}. Die Kosten können dort höher sein als hier gezeigt.")
    return {"hinweise": l, "gross": True}


ARTEN = {
    "kurz": ("Das Wichtigste in Kürze", kurz), "ursachen": ("Warum hat sich etwas geändert?", ursachen), "jahre": ("Jahre im Vergleich", jahre), "kennwerte": ("Kennwerte zum Vergleichen", kennwerte),
    "temperatur": ("Gasverbrauch nach Außentemperatur", temperatur), "ausblick": ("Ausblick und Abschlag", ausblick), "verteilung": ("Wochentage und auffällige Tage", verteilung), "datenlage": ("Wie vollständig sind die Messwerte?", datenlage),
}


async def details(en, von, bis, bereiche):
    """Detailseiten der Standardberichte: {Bereich: [(Überschrift, Ergebnis)]}. Was nichts zu zeigen hat, fehlt.

    Die Abrechnung für den Arbeitgeber bleibt, wie sie ist: Haushaltswerte gehen ihn nichts an.
    """
    sp, aus = en.sp, {}
    neben = [b for b in bereiche if b != "pkw"]
    nur = None if {"strom", "gas", "wasser"} <= set(neben) else neben
    aktuell = bis >= sp.heute() - timedelta(92)
    async def nimm(k, titel, f, *mehr):
        try:
            r = await f(en, von, bis, *mehr)
        except ha.HaFehler as e:  # der Bericht soll auch ohne diesen Teil entstehen
            log.warning("%s fehlt im Bericht: %s", titel, e)
            return
        if not r.get("fehlt"):
            aus.setdefault(k, []).append((titel, {"karten": [], "hinweise": [], "tabelle": None, "diagramm": None, "bruecke": None, "fehlt": "", **r}))
    art = lambda a: (analyse.ARTEN[a][0], analyse.ARTEN[a][2])
    if neben:
        k = "uebersicht" if len(neben) > 1 else neben[0]
        for a in ("kurz", "ursachen", "jahre", "kennwerte", *(["ausblick"] if aktuell else [])):
            await nimm(k, *ARTEN[a], nur)
    for b in neben:
        await nimm(b, *(ARTEN["temperatur"] if b == "gas" else (ARTEN["verteilung"][0], verteilung, b)))
        for a in {"strom": ("grundlast", "stromfresser", "solar", "tagesprofil", "speicher"), "gas": ("heizung",), "wasser": ("wasser",)}[b]:
            if any(sp.aktiv(t) for t in analyse.ARTEN[a][1]):
                await nimm(b, *art(a))
    if "pkw" in bereiche and (sp.e["optionen"]["privat"] or neben):
        await nimm("pkw", *art("wagen"))
    if neben:
        await nimm("daten", *ARTEN["datenlage"], nur)
    return aus
