"""Berichtsautomatik: Pläne, wann welcher Bericht für welchen Zeitraum entsteht."""
import re
import secrets
from calendar import monthrange
from datetime import date, datetime, timedelta

from daten import zeitraum
from zaehler import Falsch

TAKT = ("tag", "woche", "monat", "quartal", "halbjahr", "jahr")
MONATE = {"monat": 1, "quartal": 3, "halbjahr": 6, "jahr": 12}
ZEIT = ("gestern", "vorwoche", "vormonat", "vorquartal", "vorhalbjahr", "vorjahr", "monat_bisher", "jahr_bisher", "tage30", "monate12")
VORGABE = {"tag": "gestern", "woche": "vorwoche", "monat": "vormonat", "quartal": "vorquartal", "halbjahr": "vorhalbjahr", "jahr": "vorjahr"}
BER = ("strom", "gas", "wasser", "pkw")


def plus(d, n):
    m = d.month - 1 + n
    return date(d.year + m // 12, m % 12 + 1, 1)


def pruefe(b, alt=None):
    takt = b.get("takt") if b.get("takt") in TAKT else "monat"
    z = lambda k, lo, hi, v: min(hi, max(lo, int(b[k]))) if str(b.get(k, "")).lstrip("-").isdigit() else v
    fo = [f for f in ("pdf", "xlsx") if f in (b.get("formate") or [])]
    if not fo:
        raise Falsch("Wähle PDF, Excel oder beides.")
    bericht = str(b.get("bericht") or "")
    if not re.fullmatch(r"gesamt|zaehler|std-[a-z]+|[0-9a-f]{8}", bericht):
        raise Falsch("Wähl zuerst einen Bericht aus.")
    return {"id": (alt or {}).get("id") or secrets.token_hex(4), "bericht": bericht, "bereiche": [x for x in BER if x in (b.get("bereiche") or [])], "an": bool(b.get("an", True)), "takt": takt, "wochentag": z("wochentag", 0, 6, 0), "tag": z("tag", 1, 28, 1), "stunde": z("stunde", 0, 23, 6), "minute": z("minute", 0, 59, 0),
            "zeitraum": b.get("zeitraum") if b.get("zeitraum") in ZEIT else VORGABE[takt], "formate": fo, "melden": bool(b.get("melden", True)), "detail": bool(b.get("detail", True)), "partei": re.sub(r"\W", "", str(b.get("partei") or ""))[:20], "zuletzt": (alt or {}).get("zuletzt", ""), "stand": (alt or {}).get("stand")}


def termin(p, tag):
    """Fällt auf diesen Tag eine Ausführung?"""
    if p["takt"] == "tag":
        return True
    if p["takt"] == "woche":
        return tag.weekday() == p["wochentag"]
    return tag.day == p["tag"] and (tag.month - 1) % MONATE[p["takt"]] == 0


def _uhr(p, d, tz):
    return datetime(d.year, d.month, d.day, p["stunde"], p["minute"], tzinfo=tz)


def letzter(p, jetzt):
    """Letzter Termin, der schon erreicht ist"""
    for i in range(400):
        t = _uhr(p, jetzt.date() - timedelta(i), jetzt.tzinfo)
        if termin(p, t.date()) and t <= jetzt:
            return t


def naechster(p, jetzt):
    for i in range(400):
        t = _uhr(p, jetzt.date() + timedelta(i), jetzt.tzinfo)
        if termin(p, t.date()) and t > jetzt:
            return t


def spanne(p, tag):
    """Zeitraum des Berichts, wenn er an diesem Tag entsteht"""
    z, erster = p["zeitraum"], tag.replace(day=1)
    if z == "gestern":
        return tag - timedelta(1), tag - timedelta(1)
    if z == "vorwoche":
        mo = tag - timedelta(tag.weekday() + 7)
        return mo, mo + timedelta(6)
    if z in ("vormonat", "vorquartal", "vorhalbjahr", "vorjahr"):
        n = {"vormonat": 1, "vorquartal": 3, "vorhalbjahr": 6, "vorjahr": 12}[z]
        beginn = date(tag.year, (tag.month - 1) // n * n + 1, 1)
        return plus(beginn, -n), beginn - timedelta(1)
    gestern = tag - timedelta(1)
    if z == "monat_bisher":
        return (erster, gestern) if tag.day > 1 else (plus(erster, -1), gestern)
    if z == "jahr_bisher":
        return date(gestern.year, 1, 1), gestern
    if z == "tage30":
        return tag - timedelta(30), gestern
    return plus(erster, -12), erster - timedelta(1)  # monate12


def aus_alt(a):
    """Frühere Einstellung „Jeden Monat“ und „Jedes Jahr“ in Pläne übersetzen"""
    l, fo = [], [f for f in ("pdf", "xlsx") if a.get(f)] or ["pdf"]
    for takt in ("monat", "jahr"):
        if a.get(takt):
            for i in ["gesamt", *a.get("eigene", [])]:
                l.append(pruefe({"bericht": i, "bereiche": a.get("bereiche"), "takt": takt, "formate": fo, "melden": a.get("melden", True)}))
    return l


class Plaene:
    def __init__(self, sp, sichere):
        self.sp, self.sichere = sp, sichere
        self.lade()

    def lade(self):
        if not isinstance(self.sp.e.get("plaene"), list):
            self.sp.e["plaene"] = aus_alt(self.sp.e.get("auto") or {})
            jetzt = datetime.now().astimezone().isoformat()
            for p in self.sp.e["plaene"]:
                p["zuletzt"] = jetzt
        self.sp.e["auto"] = {**self.sp.e["auto"], "monat": False, "jahr": False}

    @property
    def l(self):
        return self.sp.e["plaene"]

    def hole(self, i):
        p = next((p for p in self.l if p["id"] == i), None)
        if not p:
            raise Falsch("Diesen Plan gibt es nicht mehr.")
        return p

    def speichere(self, b, jetzt):
        alt = self.hole(str(b["id"])) if b.get("id") else None
        p = pruefe(b, alt)
        if not alt or not alt["an"] or any(alt[k] != p[k] for k in ("takt", "wochentag", "tag", "stunde", "minute")):
            p["zuletzt"] = jetzt.isoformat()  # nichts nachholen, was vor der Änderung lag
        self.sp.e["plaene"] = [p if x["id"] == p["id"] else x for x in self.l] if alt else [*self.l, p]
        self.sichere(self.sp.e)
        return p

    def loesche(self, i):
        self.hole(i)
        self.sp.e["plaene"] = [p for p in self.l if p["id"] != i]
        self.sichere(self.sp.e)

    def nimm_weg(self, bericht):
        """Mit dem Bericht verschwinden seine Pläne. Liefert sie, damit Rückgängig sie zurückholt."""
        weg = [p for p in self.l if p["bericht"] == bericht]
        if weg:
            self.sp.e["plaene"] = [p for p in self.l if p["bericht"] != bericht]
            self.sichere(self.sp.e)
        return weg

    def zurueck(self, l, bericht):
        for b in l if isinstance(l, list) else []:
            if isinstance(b, dict) and b.get("bericht") == bericht and not any(p["id"] == b.get("id") for p in self.l):
                self.l.append(pruefe(b, {"id": str(b.get("id"))[:8], "zuletzt": str(b.get("zuletzt") or ""), "stand": b.get("stand")}))
        self.sichere(self.sp.e)

    def zeige(self, p, jetzt):
        n = naechster(p, jetzt)
        von, bis = spanne(p, n.date())
        return {**p, "naechste": n.isoformat(), "von": von.isoformat(), "bis": bis.isoformat(), "titel": zeitraum(von, bis)}

    def faellig(self, jetzt):
        """Pläne, deren Termin erreicht und noch nicht erledigt ist"""
        aus = []
        for p in self.l:
            if p["an"] and (t := letzter(p, jetzt)):
                try:
                    war = datetime.fromisoformat(p["zuletzt"]) if p["zuletzt"] else None
                except ValueError:
                    war = None
                if not war or war < t:
                    aus.append((p, t))
        return aus

    def merke(self, p, am, **stand):
        p["zuletzt"] = am.isoformat()
        p["stand"] = stand
        self.sichere(self.sp.e)
