"""Berichte aus fertigen Kapiteln zusammenstellen, mit wählbarem Aufbau für PDF und Excel."""
import json
import re
import secrets

from sprache import T
from zaehler import Falsch

PDF = [("kapitel", "Kapitel für Kapitel", "Jedes Thema beginnt auf einer neuen Seite"), ("fortlaufend", "Fortlaufend", "Alles hintereinander, spart Papier"), ("kurz", "Kurzfassung", "Nur Kennzahlen und je Thema ein Diagramm"), ("quer", "Querformat", "Breite Tabellen und Diagramme, gut für den Bildschirm"), ("brief", "Mit Anschreiben", "Briefkopf, Text und Gruß auf Seite 1, dann die Kapitel")]
EXCEL = [("kapitel", "Ein Blatt je Kapitel", "Diagramme und Kennzahlen wie im Bericht, dazu ein Datenblatt"), ("eins", "Alles auf einem Blatt", "Zum Durchscrollen und Ausdrucken"), ("zahlen", "Nur Zahlen", "Tabellen mit Filter und Summen zum Weiterrechnen")]
DIA = ("saeulen", "linie", "kreis", "rang")
# Fertige Zusammenstellungen: Name, Beschreibung, Kapitel, PDF, Excel, Akzentfarbe
PAKETE = [
    ("Home-Assistant-Check", "Inventur, Ordnung, Ausfälle, Batterien und Laufzeiten", ("ent_inventur", "ent_ordnung", "ent_ausfall", "ent_batterie", "ent_laufzeit"), "kapitel", "kapitel", 1),
    ("Spar-Check", "Stromfresser, Grundlast und Tarif", ("stromfresser", "grundlast", "tarifcheck"), "kapitel", "kapitel", 4),
    ("Jahresbericht fürs Haus", "Kosten, Heizung, Wasser und Solaranlage", ("seite-uebersicht", "heizung", "wassercheck", "solar"), "kapitel", "kapitel", 1),
    ("Solaranlage komplett", "Ertrag, Speicher, Amortisation, beste Zeiten", ("solar", "solar_speicher", "solar_amort", "solar_profil"), "kapitel", "kapitel", 3),
    ("Heizung im Detail", "Kosten, Wetter, Wärmepumpe, Öfen, Vorrat", ("heizung", "gaswetter", "wpcheck", "ofencheck", "vorrat"), "kapitel", "kapitel", 2),
    ("Daten-Kontrolle", "Sensor-Check mit Zählerständen, dahinter die Zahlen", ("sensorcheck", "seite-strom", "seite-gas", "seite-wasser"), "quer", "zahlen", 3),
]


def _neu(x, **k):
    return {**json.loads(json.dumps(x)), "id": secrets.token_hex(4), **k}


def ueberschrift(t):
    return {"id": secrets.token_hex(4), "typ": "text", "titel": "", "breite": 12, "hoehe": 1, "werte": [], "text": t, "gross": True}


def _kopie(l):
    return [_neu(x, quelle=x["id"]) for x in l]


def _tabellen(l):
    """Diagramme werden zu Tabellen, gleiche nur einmal"""
    aus, da = [], set()
    for x in l:
        if x["typ"] in (*DIA, "kennzahl", "tabelle") and x["werte"]:
            k = tuple(w["id"] for w in x["werte"])
            if k in da:
                continue
            da.add(k)
            aus.append(_neu(x, typ="tabelle", breite=12, hoehe=2, inhalt="verlauf", summenzeile=True, bedingt="balken", vergleich=False, quelle="", eigen=True))
        elif x["typ"] not in ("fest", "fotos", "unterschrift"):
            aus.append(_neu(x, breite=12, quelle=x["id"]))
    for n, x in enumerate(t for t in aus if t["typ"] == "tabelle"):
        x["filter"] = n == 0
    return aus


def _kurz(l):
    """Überschrift, erste Kennzahlen und ein flaches Diagramm"""
    aus = [_neu(x, quelle=x["id"]) for x in l[:1]]
    k = next((x for x in l[1:] if x["typ"] in ("analyse", "kennzahl", "formel") or x["typ"] == "fest" and x.get("teil") == "kennzahlen"), None)
    d = next((x for x in l[1:] if x["typ"] in DIA), None)
    aus += [_neu(x, breite=12, quelle=x["id"], **k_) for x, k_ in ((k, {}), (d, {"hoehe": 1, "eigen": True})) if x]
    return aus if len(aus) > 1 else aus + [_neu(x, quelle=x["id"]) for x in l[1:2]]


def blattname(n, da):
    n = re.sub(r"[\[\]:*?/\\]", " ", n)[:31].strip(" '") or "Blatt"
    g, k = n, 2
    while n.lower() in da:
        n, k = f"{g[:27]} {k}", k + 1
    da.add(n.lower())
    return n


def baue(kapitel, name, rubrik, pdf="kapitel", excel="kapitel", akzent=1):
    """kapitel: [(Name, Bausteine)]"""
    if not kapitel:
        raise Falsch("Wähl mindestens ein Kapitel aus.")
    teile = [(n, [ueberschrift(n), *l]) for n, l in kapitel]
    if (menge := sum(len(l) for _, l in teile)) > 60:
        raise Falsch(f"Das sind {menge} Bausteine, höchstens 60 passen in einen Bericht. Nimm ein Kapitel heraus.")
    E = {"name": name, "rubrik": rubrik, "bausteine": [x for _, l in teile for x in l]}
    seite = lambda n, l: {"name": n[:31], "bausteine": l}
    P = {"stufe": "", "quer": pdf == "quer", "kopf": "bericht", "betreff": "", "akzent": akzent, "seitenzahl": True}
    if pdf in ("fortlaufend", "kurz"):
        P["blaetter"] = [seite("Bericht", [y for _, l in teile for y in (_kurz(l) if pdf == "kurz" else _kopie(l))])]
    else:
        P["blaetter"] = [seite(n, _kopie(l)) for n, l in teile]
    if pdf == "brief":
        P["kopf"] = "ohne"
        b = lambda typ, **k: {"typ": typ, "titel": "", "breite": 12, "hoehe": 1, "werte": [], **k}
        P["blaetter"].insert(0, seite("Anschreiben", [b("briefkopf", form="b", an="", hoehe=2), b("text", text=T("{anrede}\n\nanbei erhalten Sie die Auswertung für den Zeitraum {von} bis {bis}.")), b("gruss", text=T("Mit freundlichen Grüßen"))]))
    da = set()
    if excel == "eins":
        bl = [{"name": "Bericht", "quer": False, "bausteine": _kopie(E["bausteine"])}]
    else:
        bl = [{"name": blattname(n, da), "quer": excel == "zahlen", "bausteine": _tabellen(l) if excel == "zahlen" else _kopie(l)} for n, l in teile]
    return {**E, "pdf": P, "excel": {"stufe": "monat" if excel == "zahlen" else "", "daten": excel != "zahlen", "blaetter": bl}}
