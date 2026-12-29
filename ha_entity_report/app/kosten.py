"""Kosten von Hand erfassen: Haus und Betrieb, je Maschine oder Kostenstelle, einmalig oder wiederkehrend."""
import json
import re
import secrets
from datetime import timedelta

from daten import DATEN, datum, tage
from sprache import zahl_lesen
from zaehler import Falsch, slug

ARTEN = {"maschine": "Maschine", "fahrzeug": "Fahrzeug", "gebaeude": "Gebäude oder Raum", "sonst": "Sonstiges"}
KATEGORIEN = {"Haus": ["Grundsteuer", "Müllabfuhr", "Straßenreinigung", "Gebäudeversicherung", "Haftpflichtversicherung", "Schornsteinfeger", "Hausmeister", "Gartenpflege", "Gebäudereinigung", "Allgemeinstrom", "Aufzug", "Niederschlagswasser", "Heizungswartung"],
              "Betrieb": ["Wartung", "Reparatur", "Verschleißteile", "Verbrauchsmaterial", "Kraftstoff", "Miete oder Leasing", "Versicherung", "Prüfung und TÜV", "Personal", "Entsorgung"], "Brennstoff": ["Heizöl", "Pellets", "Flüssiggas", "Brennholz"]}
TAKT = {"einmal": "Einmalig", "monat": "Jeden Monat", "quartal": "Jedes Quartal", "jahr": "Jedes Jahr"}
SCHRITT = {"monat": 1, "quartal": 3, "jahr": 12}


def plus(d, n):
    """Datum n Monate später, am Monatsende gekappt"""
    m = d.month - 1 + n
    j, m = d.year + m // 12, m % 12 + 1
    for t in (d.day, 30, 29, 28):
        try:
            return d.replace(year=j, month=m, day=t)
        except ValueError:
            continue


class Kosten:
    def __init__(self):
        self.sp = None
        try:
            d = json.loads((DATEN / "kosten.json").read_text("utf-8"))
            self.stellen, self.l = d["stellen"], d["buchungen"]
        except (OSError, ValueError, KeyError, TypeError):
            self.stellen, self.l = [], []

    def sichere(self):
        DATEN.mkdir(parents=True, exist_ok=True)
        f = DATEN / "kosten.neu"
        f.write_text(json.dumps({"stellen": self.stellen, "buchungen": self.l}, ensure_ascii=False, indent=1), "utf-8")
        f.replace(DATEN / "kosten.json")

    # ---------- Ändern ----------
    def stelle(self, i):
        s = next((s for s in self.stellen if s["id"] == i), None)
        if not s:
            raise Falsch("Diese Kostenstelle gibt es nicht mehr.")
        return s

    def stelle_speichern(self, b):
        n = str(b.get("name") or "").strip()[:60]
        if not n:
            raise Falsch("Bitte gib einen Namen ein, zum Beispiel „Drehmaschine“.")
        if any(s["name"].lower() == n.lower() and s["id"] != b.get("id") for s in self.stellen):
            raise Falsch(f"„{n}“ gibt es schon.")
        wert = lambda k: b.get(k) if re.fullmatch(r"[a-z0-9_]+[.:][a-z0-9_]+", str(b.get(k) or "")) and not str(b.get(k)).startswith("kosten:") else ""
        s = {"id": self.stelle(b["id"])["id"] if b.get("id") else f"{slug(n)[:30]}_{secrets.token_hex(2)}", "name": n, "art": b.get("art") if b.get("art") in ARTEN else "maschine", "notiz": str(b.get("notiz") or "").strip()[:200], "strom": wert("strom"), "laufzeit": wert("laufzeit")}
        self.stellen = [s if x["id"] == s["id"] else x for x in self.stellen] if b.get("id") else [*self.stellen, s]
        self.sichere()
        return s

    def stelle_loeschen(self, i):
        self.stelle(i)
        if any(b["stelle"] == i for b in self.l):
            raise Falsch("Hier sind noch Kosten eingetragen. Lösche oder verschiebe sie zuerst.")
        self.stellen = [s for s in self.stellen if s["id"] != i]
        self.sichere()

    def buche(self, b):
        def zahl(v):
            x = zahl_lesen(v)
            if x is None and v not in (None, "") and str(v).strip():
                raise Falsch(f"„{v}“ ist keine Zahl.")
            return x
        d, betrag, kat = datum(b.get("datum")), zahl(b.get("betrag")), str(b.get("kategorie") or "").strip()[:40]
        bis = datum(b.get("bis")) if b.get("bis") else None
        if not d:
            raise Falsch("Das Datum fehlt.")
        if betrag is None or abs(betrag) > 1e8:
            raise Falsch("Bitte trage einen Betrag ein.")
        if not kat:
            raise Falsch("Wähl aus, wofür die Kosten sind.")
        if bis and bis < d:
            raise Falsch("Das Ende liegt vor dem Anfang.")
        if b.get("stelle"):
            self.stelle(b["stelle"])
        kat = kat[0].upper() + kat[1:]
        # Gleiche Kategorie in anderer Schreibweise nicht doppelt führen
        kat = next((x["kategorie"] for x in self.l if x["kategorie"].lower() == kat.lower()), kat)
        takt = b.get("takt") if b.get("takt") in TAKT else "einmal"
        n = {"id": b.get("id") or secrets.token_hex(4), "datum": d.isoformat(), "stelle": b.get("stelle") or "", "kategorie": kat, "betrag": round(betrag, 2), "menge": zahl(b.get("menge")), "einheit": str(b.get("einheit") or "").strip()[:12], "notiz": str(b.get("notiz") or "").strip()[:200], "takt": takt, "bis": bis.isoformat() if bis else ""}
        if b.get("id"):
            if not any(x["id"] == b["id"] for x in self.l):
                raise Falsch("Diesen Eintrag gibt es nicht mehr.")
            self.l = [n if x["id"] == n["id"] else x for x in self.l]
        else:
            self.l.append(n)
        self.l.sort(key=lambda x: x["datum"], reverse=True)
        self.sichere()
        return n

    def loesche(self, i):
        self.l = [x for x in self.l if x["id"] != i]
        self.sichere()

    # ---------- Rechnen ----------
    @staticmethod
    def verteile(b, von, bis):
        """{Tag: Betrag}. Einmalig zählt am Tag, mit Enddatum und wiederkehrend gleichmäßig verteilt."""
        d, ende, takt = datum(b["datum"]), datum(b["bis"]) if b["bis"] else None, b["takt"]
        if takt == "einmal":
            if not ende:
                return {d: b["betrag"]} if von <= d <= bis else {}
            n = (ende - d).days + 1
            return {t: b["betrag"] / n for t in tage(max(d, von), min(ende, bis))} if max(d, von) <= min(ende, bis) else {}
        aus, i, s = {}, 0, SCHRITT[takt]
        letzter = min(bis, ende) if ende else bis
        while i < 1200:
            a, e = plus(d, i * s), plus(d, (i + 1) * s) - timedelta(1)
            i += 1
            if a > letzter:
                break
            if e < von:
                continue
            je = b["betrag"] / ((e - a).days + 1)
            for t in tage(max(a, von), min(e, letzter)):
                aus[t] = aus.get(t, 0) + je
        return aus

    def werte(self):
        """{Kennung: (Name, Gruppe, Filter)} für Baum, Diagramme und Rechnungen"""
        aus = {}
        if self.l:
            aus["kosten:alle"] = ("Alle erfassten Kosten", "Zusammen", lambda b: True)
        for k in sorted({b["kategorie"] for b in self.l}, key=str.lower):
            aus[f"kosten:k_{slug(k)}"] = (k, "Nach Kostenart", lambda b, k=k: b["kategorie"] == k)
        for s in self.stellen:
            aus[f"kosten:s_{s['id']}"] = (f"{s['name']}, gesamt", s["name"], lambda b, i=s["id"]: b["stelle"] == i)
            for k in sorted({b["kategorie"] for b in self.l if b["stelle"] == s["id"]}, key=str.lower):
                aus[f"kosten:s_{s['id']}_{slug(k)}"] = (f"{s['name']}, {k}", s["name"], lambda b, i=s["id"], k=k: b["stelle"] == i and b["kategorie"] == k)
            if s["strom"]:
                aus[f"kosten:e_{s['id']}"] = (f"{s['name']}, Stromkosten", s["name"], lambda b: False)
        return aus

    def strom_von(self, i):
        """Zähler, dessen Stromkosten in diesem Wert stecken"""
        s = next((s for s in self.stellen if i in (f"kosten:s_{s['id']}", f"kosten:e_{s['id']}")), None)
        return s["strom"] if s else ""

    def reihen(self, ids, von, bis, strom, P):
        """{Kennung: {Tag: Zeile}}; strom: Tageswerte der verknüpften Zähler"""
        W, aus = self.werte(), {}
        for i in ids:
            r = {}
            if i in W:
                for b in self.l:
                    if W[i][2](b):
                        for d, x in self.verteile(b, von, bis).items():
                            r[d] = r.get(d, 0) + x
                for d, x in strom.get(self.strom_von(i), {}).items():
                    if von <= d <= bis and x.get("change"):
                        r[d] = r.get(d, 0) + x["change"] * P(d)["s_ap"]
            aus[i] = {d: {"change": x} for d, x in r.items()}
        return aus
