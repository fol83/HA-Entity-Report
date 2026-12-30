"""Das Zeichen vor einem Bericht im Menü: selbst gewählt, sonst aus Namen und Inhalt abgeleitet."""
import re

# Zeichen -> Farbe, zugleich die Auswahl im Designer
ZEICHEN = {"bolt": "strom", "sonne": "pv", "batterie": "pv", "gas": "gas", "waerme": "waerme", "wasser": "wasser", "auto": "pkw", "fenster": "fw", "home": "aw", "euro": "gas", "werkzeug": "aw", "zaehler": "waerme", "liste": "fw", "warnung": "gas", "stern": "strom", "chart": "aw", "bericht": "fw"}
NAME = [("batterie", r"batter|akku|speicher|storage"), ("auto", r"wagen|\bauto|\bcar\b|vehicle|wallbox|lade|charging|\bpkw|kilometer"), ("sonne", r"solar|\bpv\b|photovolt|balkonkraft"), ("home", r"nebenkosten|miet|tenant|utility|wohnung|betriebskosten"), ("gas", r"\bgas|\bmein gas"),
        ("fenster", r"klima|climate|lüft|airing|feucht|humid|schimmel|mould|\braum|room|temperatur"), ("waerme", r"heiz|heat|wärme|\böl\b|pellet"), ("wasser", r"wasser|water"), ("werkzeug", r"maschine|machine|werkstatt|workshop|betrieb"),
        ("warnung", r"ausfall|erreichbar|offline|störung|outage|unavailable"), ("liste", r"inventur|entität|entit|ordnung|label|bestand|inventory"), ("bolt", r"strom|electric|energie|energy|power|standby|leistung"), ("euro", r"kosten|cost|preis|price|rechnung|invoice"), ("zaehler", r"zähler|meter|ablesung|laufzeit|runtime")]
WERT = [("sonne", r"app:(pv|eigen|einsp|akku)"), ("auto", r"app:(pkw|erst|km)"), ("gas", r"app:gas"), ("wasser", r"app:(wasser|fw|aw|garten)"), ("waerme", r"app:(wp|ofen|oel|pel|fern|jaz)"), ("bolt", r"app:(strom|haus)"), ("euro", r"kosten:"), ("fenster", r"klima:|temperat|feucht|humid")]


def symbol(e):
    if e.get("symbol") in ZEICHEN:
        return e["symbol"]
    for z, m in NAME:
        if re.search(m, e["name"], re.I):
            return z
    n = {}
    for b in e["bausteine"]:
        for i in [*(w["id"] for w in b.get("werte") or []), *(x for z in b.get("zeilen") or [] for x in (z.get("wert"), z.get("a"), *(z.get("terme") or [])) if isinstance(x, str))]:
            for z, m in WERT:
                if re.match(m, i) or (m[0] != "a" and re.search(m, i)):
                    n[z] = n.get(z, 0) + 1
                    break
    return max(n, key=n.get) if n else "bericht"
