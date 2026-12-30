"""Passende PDF- und Excel-Layouts zu jedem Bericht. Sie gelten, solange der Nutzer nichts Eigenes gestaltet."""
import json
import secrets

DIA = ("saeulen", "linie", "kreis", "rang")
WERTE = (*DIA, "kennzahl", "tabelle")
THEMA = {"strom": 4, "haus": 4, "last": 4, "gas": 2, "kwh": 2, "heiz": 2, "hgt": 2, "wp": 1, "wasser": 1, "fw": 1, "aw": 1, "garten": 1, "pv": 3, "eigen": 3, "einsp": 3, "solar": 3, "autarkie": 3, "akku": 3, "pkw": 7, "erst": 7, "km": 7}
ART = {"solar": 3, "amortisation": 3, "speicher": 3, "speichercheck": 3, "tagesprofil": 3, "grundlast": 4, "stromfresser": 4, "heizung": 2, "ofen": 2, "vorrat": 2, "waermepumpe": 1, "wasser": 1, "wagen": 7}


def _neu(b, **k):
    """Kopie eines Bausteins, die mit dem Bericht verbunden bleibt"""
    x = json.loads(json.dumps(b))
    return {**x, "id": secrets.token_hex(4), "quelle": b.get("id") or "", "eigen": False, **k}


def _b(typ, titel, werte=(), breite=12, hoehe=2, **k):
    return {"id": secrets.token_hex(4), "typ": typ, "titel": titel, "breite": breite, "hoehe": hoehe, "werte": list(werte), **k}


def farbe(l):
    """Leitfarbe nach dem, worum es im Bericht geht"""
    n = {}
    for b in l:
        for w in b.get("werte", []):
            if w["id"][:4] == "app:" and (f := THEMA.get(w["id"][4:].split("_")[0])):
                n[f] = n.get(f, 0) + 1
        if b["typ"] == "analyse" and (f := ART.get(b.get("art"))):
            n[f] = n.get(f, 0) + 3
    if len(n) > 2 and max(n.values()) * 2 < sum(n.values()):
        return 1
    return max(n, key=n.get) if n else 1


def alle(l, hoechstens):
    """Jeder Wert des Berichts einmal, für Tabellen"""
    d = {}
    for b in l:
        if b["typ"] in WERTE or b["typ"] == "zaehler":
            for w in b.get("werte", []):
                d.setdefault((w["id"], w.get("kosten")), w)
    return [{**json.loads(json.dumps(w)), "farbe": i % 8 + 1} for i, w in enumerate(list(d.values())[:hoechstens])]


def pdf(l):
    """Erst das Wichtigste, dann Diagramme, Einzelwerte hinten auf einer eigenen Seite"""
    typen = {b["typ"] for b in l}
    grund = {"stufe": "", "quer": False, "kopf": "bericht", "betreff": "", "absender": "", "empfaenger": "", "fuss": "", "akzent": farbe(l), "seitenzahl": True, "logo": ""}
    if "briefkopf" in typen:
        return {**grund, "akzent": 0, "kopf": "ohne", "blaetter": [{"name": "Bericht", "quer": False, "bausteine": [_neu(b) for b in l]}]}
    tab = [b for b in l if b["typ"] == "tabelle" and b.get("inhalt") != "summen"]
    rest = [b for b in l if b not in tab]
    seiten = []
    if "rechnung" in typen:  # Abrechnung: Anschreiben mit Briefkopf, dann die Rechnung, dann der Verlauf
        beleg = [b for b in rest if b["typ"] not in (*DIA, "fotos")]
        bild = [b for b in rest if b["typ"] in (*DIA, "fotos")]
        grund = {**grund, "akzent": 0, "kopf": "ohne"}
        kopf = lambda: _b("text", "", hoehe=1, text="{bericht}\n{zeitraum}", gross=True)
        if sum(b["typ"] == "rechnung" for b in l) == 1:  # mehrere Rechnungen sind ein Vergleich für den eigenen Gebrauch
            seiten.append({"name": "Anschreiben", "quer": False, "bausteine": [_b("briefkopf", "", text="{bericht} {zeitraum}", form="b"), _b("text", "", hoehe=1, text="{anrede}\n\nanbei erhalten Sie die Abrechnung für den Zeitraum {von} bis {bis}. Das Ergebnis: {ergebnis} {betrag}.\n\nDie Aufstellung finden Sie auf den folgenden Seiten."), _b("gruss", "", hoehe=1, text="Mit freundlichen Grüßen", schrift=True)]})
        seiten.append({"name": "Abrechnung", "quer": False, "bausteine": [kopf(), *[_neu(b, breite=12) for b in beleg]]})
        if bild:
            seiten.append({"name": "Verlauf", "quer": False, "bausteine": [_neu(b) for b in bild]})
    else:
        vorn = [b for b in rest if b["typ"] in ("kennzahl", "klima") or b["typ"] == "fest" and b.get("teil") == "kennzahlen" or b["typ"] == "analyse" and not b.get("titel")]
        bilder = [b for b in rest if b not in vorn]
        aus = [_neu(b, breite=12) if b["typ"] != "kennzahl" else _neu(b) for b in vorn]
        dia = [b for b in bilder if b["typ"] in DIA and b.get("werte")]
        if not vorn and dia and not typen & {"analyse", "formel", "zaehler", "text", "fest", "angaben"}:
            aus.append(_b("kennzahl", "Auf einen Blick", alle(dia, 4), hoehe=1, vergleich=True))
        n = 0
        for b in bilder:  # das erste Diagramm groß, danach paarweise
            if b in dia and b["breite"] >= 12 and len(dia) > 2 and dia.index(b):
                n += 1
                letzte = b is dia[-1] and n % 2 == 1
                aus.append(_neu(b, breite=12 if letzte else 6))
            else:
                aus.append(_neu(b))
        seiten.append({"name": "Überblick", "quer": False, "bausteine": aus})
    if tab:
        seiten.append({"name": "Einzelwerte", "quer": max(len(b["werte"]) * (2 if b.get("vergleich") else 1) for b in tab) > 6, "bausteine": [_neu(b, breite=12) for b in tab]})
    elif (w := alle(l, 6)) and typen & set(DIA):
        seiten.append({"name": "Einzelwerte", "quer": False, "bausteine": [_b("tabelle", "Alle Werte", w, inhalt="verlauf")]})
    if not seiten[0]["bausteine"]:
        seiten.pop(0)
    return {**grund, "blaetter": seiten}


def excel(l):
    """Übersicht mit Diagrammen, dazu Tabellen zum Weiterrechnen"""
    nicht = ("briefkopf", "gruss", "unterschrift")
    tab = [b for b in l if b["typ"] == "tabelle" and b.get("inhalt") != "summen"]
    rest = [b for b in l if b not in tab and b["typ"] not in nicht and not (b["typ"] == "text" and not b.get("gross") and len(b.get("text", "")) > 300)]
    beleg = [b for b in rest if b["typ"] in ("rechnung", "zaehler", "angaben", "formel")]
    w, bl = alle(l, 12), []
    if any(b["typ"] == "rechnung" for b in beleg):
        bl.append({"name": "Abrechnung", "quer": False, "bausteine": [_neu(b, breite=12) for b in beleg]})
        rest = [b for b in rest if b not in beleg]
    if rest:
        aus = [_neu(b, **({"beschriftung": True} if b["typ"] == "kreis" else {})) for b in rest]
        if w and not any(b["typ"] in ("kennzahl", "fest", "analyse") for b in rest):
            aus.insert(0, _b("kennzahl", "Auf einen Blick", alle(l, 4), hoehe=1, vergleich=True))
        bl.append({"name": "Übersicht", "quer": True, "bausteine": aus})
    if tab:
        bl.append({"name": "Einzelwerte", "quer": True, "bausteine": [_neu(b, breite=12, bedingt=b.get("bedingt") or "balken", filter=not i) for i, b in enumerate(tab)]})
    elif w:
        bl.append({"name": "Einzelwerte", "quer": True, "bausteine": [_b("tabelle", "Alle Werte", w, inhalt="verlauf", bedingt="balken", filter=True)]})
    if w:
        bl.append({"name": "Vergleich", "quer": False, "bausteine": [_b("tabelle", "Vergleich zum Vorjahr", w, inhalt="summen", bedingt="balken", verlauf_klein=True)]})
    return {"stufe": "", "daten": True, "blaetter": bl or [{"name": "Bericht", "quer": False, "bausteine": [_neu(b) for b in l]}]}


def ergaenze(en, e, art):
    """Bericht mit Layout für PDF oder Excel. Eigenes geht vor, sonst gilt der Vorschlag."""
    if e.get(art) or not e["bausteine"]:
        return e
    from entwurf_text import worte
    roh = {"pdf": pdf, "excel": excel}[art](e["bausteine"])
    worte(roh)
    return {**e, art: en.pruefe({"id": e.get("id") or "", "name": e["name"], "bausteine": [], art: roh})[art]}
