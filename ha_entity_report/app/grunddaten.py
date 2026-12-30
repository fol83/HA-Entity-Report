"""Grunddaten: Absender, Kontakte, Objekt und Wohnungen. Einmal erfasst, in Briefkopf, Texten und Aufteilung benutzt."""
import json
import re
import secrets

from daten import DATEN
from sprache import komma, zahl_lesen
from zaehler import Falsch

ABSENDER = {"name": 80, "zusatz": 80, "strasse": 80, "plz": 12, "ort": 60, "telefon": 40, "email": 80, "iban": 42, "bank": 60, "steuernummer": 40}
KONTAKT = {"name": 80, "zusatz": 80, "strasse": 80, "plz": 12, "ort": 60, "email": 80, "anrede": 120, "nummer": 60}
ROLLEN = {"arbeitgeber": "Arbeitgeber", "mieter": "Mieter", "vermieter": "Vermieter", "versorger": "Versorger", "kunde": "Kunde", "sonst": "Sonstiger Kontakt"}
# Aufteilungsschlüssel: Kennung -> (Name, Einheit auf der Abrechnung)
SCHLUESSEL = {"flaeche": ("Wohnfläche", "m²"), "personen": ("Personen", "Personen"), "einheiten": ("Wohneinheiten", "Einheiten"), "anteile": ("Miteigentumsanteile", "Anteile"), "gleich": ("Zu gleichen Teilen", "Wohnungen")}
BILD = r"data:image/(png|jpeg);base64,[A-Za-z0-9+/=]+"


def _zahl(v):
    x = zahl_lesen(v)
    if x is None and v not in (None, "") and str(v).strip():
        raise Falsch(f"„{v}“ ist keine Zahl.")
    if x is not None and not 0 <= x < 1e7:
        raise Falsch("Eine Zahl liegt außerhalb des Üblichen.")
    return x


def _kennung(v):
    return re.sub(r"\W", "", str(v or ""))[:20] or secrets.token_hex(4)


# Steht im Briefkopf, bis eigene Angaben eingetragen sind
MUSTER = {"name": "Erika Mustermann", "zusatz": "", "strasse": "Musterstraße 12", "plz": "12345", "ort": "Musterstadt", "telefon": "01234 567890", "email": "erika@example.com", "bank": "Musterbank", "iban": "DE00 0000 0000 0000 0000 00", "steuernummer": ""}
MUSTER_AN = {"name": "Muster GmbH", "zusatz": "Frau Martina Beispiel", "strasse": "Beispielweg 34", "plz": "54321", "ort": "Beispielstadt", "nummer": "K-1234"}


class Grunddaten:
    def __init__(self):
        try:
            self.d = self.pruefe(json.loads((DATEN / "grunddaten.json").read_text("utf-8")))
        except (OSError, ValueError, TypeError, AttributeError, Falsch):
            self.d = self.pruefe({})

    @staticmethod
    def pruefe(d):
        t = lambda x, felder: {k: str(x.get(k) or "").strip()[:n] for k, n in felder.items()}
        ab = d.get("absender") or {}
        bild = lambda k: ab.get(k) if isinstance(ab.get(k), str) and len(ab[k]) <= 400000 and re.fullmatch(BILD, ab[k]) else ""
        kontakte, namen = [], set()
        for x in (d.get("kontakte") or [])[:200]:
            k = {"id": _kennung(x.get("id")), "rolle": x.get("rolle") if x.get("rolle") in ROLLEN else "sonst", **t(x, KONTAKT)}
            if not k["name"]:
                raise Falsch("Ein Kontakt hat noch keinen Namen.")
            kontakte.append(k)
        da = {k["id"] for k in kontakte}
        parteien = []
        for x in (d.get("parteien") or [])[:200]:
            n = str(x.get("name") or "").strip()[:60]
            if not n:
                raise Falsch("Eine Wohnung hat noch keinen Namen.")
            if n.lower() in namen:
                raise Falsch(f"„{n}“ gibt es zweimal.")
            namen.add(n.lower())
            parteien.append({"id": _kennung(x.get("id")), "name": n, "kontakt": x.get("kontakt") if x.get("kontakt") in da else "", **{k: _zahl(x.get(k)) for k in ("flaeche", "personen", "einheiten", "anteile", "voraus")}})
        o = d.get("objekt") or {}
        return {"absender": {**t(ab, ABSENDER), "logo": bild("logo"), "schrift": bild("schrift")}, "kontakte": kontakte, "parteien": parteien,
                "objekt": {**t(o, {"name": 80, "strasse": 80, "plz": 12, "ort": 60}), "flaeche": _zahl(o.get("flaeche")), "personen": _zahl(o.get("personen"))},
                "texte": [{"id": _kennung(x.get("id")), "name": str(x.get("name") or "").strip()[:80] or "Ohne Namen", "text": str(x.get("text") or "")[:4000]} for x in (d.get("texte") or [])[:100]]}

    def setze(self, teil):
        """Nur die mitgeschickten Teile ersetzen"""
        neu = self.pruefe({**self.d, **{k: teil[k] for k in self.d if k in teil}})
        DATEN.mkdir(parents=True, exist_ok=True)
        f = DATEN / "grunddaten.neu"
        f.write_text(json.dumps(neu, ensure_ascii=False, indent=1), "utf-8")
        f.replace(DATEN / "grunddaten.json")
        self.d = neu
        return neu

    # ---------- Benutzen ----------
    def kontakt(self, i):
        return next((k for k in self.d["kontakte"] if k["id"] == i), None)

    def partei(self, i):
        return next((p for p in self.d["parteien"] if p["id"] == i), None)

    @staticmethod
    def zeilen(k):
        return [z for z in (k["name"], k["zusatz"], k["strasse"], f"{k['plz']} {k['ort']}".strip()) if z]

    def absender(self):
        return self.zeilen(self.d["absender"])

    def ganz(self, s):
        """Gesamtwert eines Schlüssels: Summe aller Wohnungen"""
        l = self.d["parteien"]
        if s == "gleich":
            return float(len(l))
        su = sum(p[s] or 0 for p in l)
        return max(su, self.d["objekt"]["flaeche"] or 0) if s == "flaeche" else su

    def teil(self, s, p):
        return 1.0 if s == "gleich" else p[s]

    def worte(self, partei="", an=""):
        """Platzhalter für Texte"""
        a, p = self.d["absender"], self.partei(partei)
        k = self.kontakt(an) or self.kontakt((p or {}).get("kontakt")) or {}
        z = lambda v: "" if v is None else komma(f"{v:g}")
        return {"absender": a["name"], "strasse": a["strasse"], "ort": a["ort"], "telefon": a["telefon"], "email": a["email"], "iban": a["iban"], "bank": a["bank"], "steuernummer": a["steuernummer"],
                "empfaenger": k.get("name", ""), "anrede": k.get("anrede") or "Sehr geehrte Damen und Herren,", "kundennummer": k.get("nummer", ""), "wohnung": (p or {}).get("name", ""),
                "flaeche": z((p or self.d["objekt"])["flaeche"]), "personen": z((p or self.d["objekt"])["personen"]), "objekt": ", ".join(x for x in (self.d["objekt"]["strasse"] or a["strasse"], f"{self.d['objekt']['plz'] or a['plz']} {self.d['objekt']['ort'] or a['ort']}".strip()) if x)}
