"""Zahlen und Texte, die PDF und Excel gemeinsam benutzen."""
from datetime import date

from daten import MON, PREISE
from sprache import zahl as schreibe

FARBE = {"haus": "#eda100", "strom": "#eda100", "pkw": "#1baf7a", "fw": "#2a78d6", "aw": "#4a3aa7", "wasser": "#2a78d6", "gas": "#eb6834", "pv": "#1baf7a", "netz": "#2a78d6"}


def de(x, d=2):
    if x is None:
        return "–"
    s = f"{x:,.{d}f}"
    if float(s.replace(",", "")) == 0:
        s = s.replace("-", "")
    return schreibe(s)


def eur(x, d=2):
    return "–" if x is None else de(x, d) + " €"


def mit(x, e, d=0):
    return "–" if x is None else f"{de(x, d)} {e}".strip()


def proz(a, b):
    if a is None or b is None or not b:
        return "–"
    v = (a - b) / b * 100
    return ("+" if v > 0 else "") + de(v, 1) + " %"


def datum(s):
    d = date.fromisoformat(s)
    return f"{d:%d.%m.%Y}"


def marke(k, kurz=False):
    """2026-11 → November 2026 oder 11/26, 2026-11-05 → 05.11.2026 oder 05."""
    if k[:1] == "h":  # Stunde des Tages
        return str(int(k[1:])) if kurz else f"{int(k[1:])} bis {int(k[1:]) + 1} Uhr"
    if k[:1] == "w":  # Wochentag
        t = ("Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag")[int(k[1:])]
        return t[:2] if kurz else t
    if len(k) == 4:
        return k
    if len(k) == 7:
        return f"{k[5:]}/{k[2:4]}" if kurz else f"{MON[int(k[5:]) - 1]} {k[:4]}"
    return k[8:] + "." if kurz else datum(k)


# Bereich: Name, Hauptwert, gestapelte Kosten, Verbrauchsdiagramm, Spalten der Tabelle
BEREICHE = {
    "alle": dict(name="Nebenkosten", haupt="summe_eur", kosten=[("Strom", "strom", "strom_eur"), ("Frischwasser", "fw", "fw_eur"), ("Abwasser", "aw", "aw_eur"), ("Gas", "gas", "gas_eur")], menge=None,
                 spalten=[("Strom", "strom_kwh", "kWh", 0), ("Gas", "gas_m3", "m³", 1), ("Wasser", "wasser_m3", "m³", 1), ("Strom", "strom_eur", "€", 2), ("Gas", "gas_eur", "€", 2), ("Wasser", "wasser_eur", "€", 2), ("Summe", "summe_eur", "€", 2)]),
    "strom": dict(name="Strom", haupt="strom_eur", kosten=[("Haushalt", "haus", "haus_eur"), ("Ladestrom Firmenwagen", "pkw", "pkw_eur")], menge=("kWh", 0, [("Haushalt", "haus", "haus_kwh"), ("Ladestrom Firmenwagen", "pkw", "pkw_kwh")]),
                  spalten=[("Netzbezug", "strom_kwh", "kWh", 1), ("Haushalt", "haus_kwh", "kWh", 1), ("Ladestrom", "pkw_kwh", "kWh", 1), ("Balkon-PV", "pv_kwh", "kWh", 1), ("Einspeisung", "einsp_kwh", "kWh", 1), ("Haushalt", "haus_eur", "€", 2), ("Ladestrom", "pkw_eur", "€", 2), ("Gesamt", "strom_eur", "€", 2)]),
    "gas": dict(name="Gas", haupt="gas_eur", kosten=[("Gas", "gas", "gas_eur")], menge=("kWh", 0, [("Gas", "gas", "gas_kwh")]),
                spalten=[("Verbrauch", "gas_m3", "m³", 1), ("Energie", "gas_kwh", "kWh", 0), ("Heizgradtage", "hgt", "Kd", 0), ("je Heizgradtag", "kwh_hgt", "kWh", 2), ("Kosten", "gas_eur", "€", 2)]),
    "wasser": dict(name="Wasser", haupt="wasser_eur", kosten=[("Frischwasser", "fw", "fw_eur"), ("Abwasser", "aw", "aw_eur")], menge=("m³", 1, [("Wasser", "wasser", "wasser_m3")]),
                   spalten=[("Verbrauch", "wasser_m3", "m³", 2), ("Frischwasser", "fw_eur", "€", 2), ("Abwasser", "aw_eur", "€", 2), ("Gesamt", "wasser_eur", "€", 2)]),
    "pkw": dict(name="Firmenwagen", haupt="erst_eur", kosten=[("Erstattung", "pkw", "erst_eur")], menge=("kWh", 0, [("Ladestrom", "pkw", "pkw_kwh")]),
                spalten=[("Ladestrom", "pkw_kwh", "kWh", 2), ("Erstattung brutto", "erst_eur", "€", 2), ("Gefahren", "km", "km", 0)]),
}

HINWEISE = {
    "allg": "Verbrauch aus der Langzeitstatistik von Home Assistant. Jeder Tag ist mit dem Preis gerechnet, der an diesem Tag in der App hinterlegt war oder gilt. Grundpreise sind auf Tage verteilt, im laufenden Monat also nur anteilig enthalten. Das Ergebnis ersetzt keine Rechnung des Versorgers.",
    "strom": "Der Ladestrom des Firmenwagens ist im Netzbezug enthalten und hier zum Arbeitspreis bewertet. „Haushalt“ ist der Netzbezug ohne Ladestrom, einschließlich Grundpreis.",
    "gas": "Heizgradtage: je Tag 20 °C minus Tagesmittel, wenn das Tagesmittel unter 15 °C liegt. Sinkt der Verbrauch je Heizgradtag, wurde bei gleichem Wetter sparsamer geheizt.",
    "wasser": "Abwasser ist auf die volle Frischwassermenge berechnet.",
    "garten": "Beim Abwasser ist das Gartenwasser abgezogen. Das gilt nur, wenn der Entsorger den Abzugszähler anerkennt.",
}


def tariftext(P, g):
    z = [f"{n} {de(P[f], 2 if "Monat" in e else 4)} {e}".strip() for f, (_, _, gr, n, e) in PREISE.items() if gr == g and P[f]]
    return ", ".join(z) or "kein Preis hinterlegt"


_FIRMA = BEREICHE["pkw"]


def auto(privat):
    """Ein privates E-Auto hat Ladekosten, ein Firmenwagen eine Erstattung"""
    BEREICHE["pkw"] = _FIRMA if not privat else dict(_FIRMA, name="E-Auto", haupt="pkw_eur", kosten=[("Ladekosten", "pkw", "pkw_eur")], spalten=[("Ladestrom", "pkw_kwh", "kWh", 2), ("Kosten", "pkw_eur", "€", 2), ("Gefahren", "km", "km", 0)])


def bereich(b, A):
    """Aufbau einer Auswertung ohne die Werte, die nicht ausgewählt sind"""
    B, weg = BEREICHE[b], set(A.get("weg") or [])
    if not weg:
        return B
    sp = [x for x in B["spalten"] if x[1] not in weg and not (x[1].startswith("haus_") and "pkw_kwh" in weg)]
    if b == "strom" and "pkw_kwh" in weg:  # ohne Auto ist der Haushalt der ganze Strom
        B = {**B, "kosten": [("Strom", "strom", "strom_eur")], "menge": ("kWh", 0, [("Strom", "strom", "strom_kwh")])}
    return {**B, "kosten": [x for x in B["kosten"] if x[2] not in weg], "menge": B["menge"] and (*B["menge"][:2], [x for x in B["menge"][2] if x[2] not in weg]), "spalten": sp}


def kennzahlen(b, A):
    """Vier Kacheln: Titel, Wert, Zusatz."""
    B, s, v = BEREICHE[b], A["summe"], A["vergleich"]
    h = B["haupt"]
    was = "Erstattung" if b == "pkw" else "Kosten"
    menge = {"alle": "Strom, Gas, Wasser und Abwasser" if not A.get("weg") else ", ".join(n for n, f in (("Strom", "strom_eur"), ("Gas", "gas_eur"), ("Wasser", "wasser_eur")) if f not in A["weg"]), "strom": mit(s.get("strom_kwh"), "kWh"), "gas": f"{mit(s.get('gas_m3'), 'm³', 1)}, {mit(s.get('gas_kwh'), 'kWh')}", "wasser": mit(s.get("wasser_m3"), "m³", 1), "pkw": mit(s.get("pkw_kwh"), "kWh", 2)}[b]
    aus = [(f"{was} {A['titel']}", eur(s.get(h)), menge)]
    x = v.get(h)
    aus.append(("Gegenüber Vorjahr", proz(x["neu"], x["alt"]) if x else "–", (f"ab {datum(x['ab'])}: " if x["ab"] else "") + f"{eur(x['neu'])} statt {eur(x['alt'])}" if x else "keine Vorjahreswerte"))
    if A["vorname"]:
        aus.append((f"Gegenüber {A['vorname']}", proz(s.get(h), A["vor"].get(h)), eur(A["vor"].get(h)) + (" bis zum gleichen Tag" if A["laufend"] else "")))
    else:
        n = sum(A["tage"]) / (365.25 / 12)
        aus.append(("Im Schnitt je Monat", eur(s[h] / n) if s.get(h) and n else "–", f"aus {sum(A['tage'])} Tagen"))
    if A["prognose"] and A["prognose"].get(h):
        aus.append(("Hochrechnung", eur(A["prognose"][h]), f"bis {datum(A['bis'])}"))
    elif b in ("alle", "strom") and "pkw_eur" in (A.get("weg") or []):
        aus.append(("Je Tag", eur(s[h] / sum(A["tage"])) if s.get(h) and sum(A["tage"]) else "–", "im Durchschnitt"))
    elif b in ("alle", "strom"):
        aus.append(("Davon Ladestrom", eur(s.get("pkw_eur")), mit(s.get("pkw_kwh"), "kWh")))
    elif b == "gas":
        aus.append(("Je Heizgradtag", mit(s.get("kwh_hgt"), "kWh", 2), "witterungsbereinigt" + (f", Vorjahr {de(v['kwh_hgt']['alt'], 2)}" if "kwh_hgt" in v else "")))
    elif b == "wasser":
        aus.append(("Je Tag", mit(s["wasser_m3"] * 1000 / sum(A["tage"]) if s.get("wasser_m3") and sum(A["tage"]) else None, "Liter"), "im Durchschnitt"))
    else:
        aus.append(("Gefahren", mit(s.get("km"), "km"), "laut Kilometerstand"))
    return aus
