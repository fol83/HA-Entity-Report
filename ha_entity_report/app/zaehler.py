"""Zähler ohne Sensor: Ablesungen von Hand oder per Foto, als Geräte und Statistik in Home Assistant."""
import asyncio
import json
import os
import pathlib
import re
import secrets
import time
import unicodedata
from datetime import datetime, timedelta, timezone

import ha
from daten import DATEN
from sprache import T, zahl as schreibe, zahl_lesen as zahl

ABLAGE = pathlib.Path(os.environ.get("BERICHTE", "/media/auswertungen"))
FOTOS = ABLAGE / "fotos"  # frisch aufgenommen, noch nicht bestätigt
NACHWEIS = ABLAGE / "Zaehlerfotos"  # bestätigt: Zaehlerfotos/<Zähler>/<Jahr>/<Datum>_<Uhrzeit>_<Stand>.jpg
# Art: Name, Einheit, Geräteklasse, Einheitenklasse der Statistik, Symbol, Gruppe, Beschreibung, Farbe, Zeichen, Nachkommastellen
_E = ("energy", "energy")
ARTEN = {
    "strom": ("Strom", "kWh", *_E, "mdi:lightning-bolt", "Strom", "Hauptzähler, Netzbezug", "strom", "bolt", 1),
    "strom_ht": ("Strom Hochtarif (HT)", "kWh", *_E, "mdi:weather-sunny", "Strom", "Zählwerk 1.8.1 am Doppeltarifzähler", "strom", "bolt", 1),
    "strom_nt": ("Strom Niedertarif (NT)", "kWh", *_E, "mdi:weather-night", "Strom", "Zählwerk 1.8.2, Nachtstrom", "strom", "bolt", 1),
    "einspeisung": ("Einspeisung", "kWh", *_E, "mdi:transmission-tower-import", "Strom", "Zählwerk 2.8.0", "pv", "sonne", 1),
    "pv": ("Solaranlage, Ertrag", "kWh", *_E, "mdi:solar-power", "Strom", "Erzeugter Strom", "pv", "sonne", 1),
    "zwischen": ("Zwischenzähler Strom", "kWh", *_E, "mdi:meter-electric", "Strom", "Wohnung, Werkstatt, Maschine", "strom", "bolt", 1),
    "wallbox": ("Wallbox", "kWh", *_E, "mdi:ev-station", "Strom", "Ladestrom fürs Auto", "pkw", "auto", 1),
    "wp_strom": ("Wärmepumpe, Strom", "kWh", *_E, "mdi:heat-pump", "Strom", "Für die Arbeitszahl", "strom", "bolt", 1),
    "waerme": ("Wärme", "kWh", *_E, "mdi:radiator", "Heizung", "Wärmezähler in kWh", "waerme", "waerme", 0),
    "waerme_mwh": ("Wärme in MWh", "MWh", *_E, "mdi:radiator", "Heizung", "Wärmezähler in MWh, Fernwärme", "waerme", "waerme", 3),
    "wp_waerme": ("Wärmepumpe, Wärme", "kWh", *_E, "mdi:heat-pump-outline", "Heizung", "Erzeugte Wärme", "waerme", "waerme", 0),
    "kaelte": ("Kälte", "kWh", *_E, "mdi:snowflake", "Heizung", "Kältezähler, Kühlung", "fw", "waerme", 0),
    "hkv": ("Heizkostenverteiler", "Einheiten", None, None, "mdi:radiator-disabled", "Heizung", "Verdunster oder Funkgerät am Heizkörper", "waerme", "waerme", 0),
    "gas": ("Gas", "m³", "gas", "volume", "mdi:fire", "Heizung", "Gaszähler", "gas", "gas", 3),
    "fluessiggas": ("Flüssiggas, Zähler", "m³", "gas", "volume", "mdi:gas-cylinder", "Heizung", "Zähler am Haus", "gas", "gas", 3),
    "oel_tank": ("Heizöl, Tankstand", "L", None, None, "mdi:barrel", "Heizung", "Verbrauch aus sinkendem Tankstand", "gas", "gas", 0),
    "gas_tank": ("Flüssiggas, Tankstand", "L", None, None, "mdi:propane-tank", "Heizung", "Verbrauch aus sinkendem Tankstand", "gas", "gas", 0),
    "pellets": ("Pellets, Vorrat", "kg", None, None, "mdi:grain", "Heizung", "Verbrauch aus sinkendem Vorrat", "gas", "gas", 0),
    "holz": ("Brennholz, Vorrat", "Rm", None, None, "mdi:pine-tree", "Heizung", "Verbrauch aus sinkendem Vorrat, in Raummetern", "waerme", "baum", 1),
    "wasser": ("Wasser", "m³", "water", "volume", "mdi:water", "Wasser", "Hauptzähler oder Kaltwasser", "wasser", "wasser", 3),
    "warmwasser": ("Warmwasser", "m³", "water", "volume", "mdi:water-thermometer", "Wasser", "Zähler in der Wohnung", "waerme", "wasser", 3),
    "garten": ("Gartenwasser", "m³", "water", "volume", "mdi:sprinkler", "Wasser", "Abzugszähler fürs Abwasser", "pv", "wasser", 3),
    "zisterne": ("Regenwasser", "m³", "water", "volume", "mdi:weather-pouring", "Wasser", "Zisterne, Brunnen", "wasser", "wasser", 3),
    "km": ("Kilometerstand", "km", "distance", "distance", "mdi:counter", "Betrieb und Fahrzeug", "Auto, Transporter", "km", "auto", 0),
    "stunden": ("Betriebsstunden", "h", None, None, "mdi:timer-outline", "Betrieb und Fahrzeug", "Maschine, Brenner, Stapler", "aw", "uhr", 1),
    "stueck": ("Stückzahl", "Stück", None, None, "mdi:package-variant", "Betrieb und Fahrzeug", "Produzierte Teile, Kopien", "aw", "liste", 0),
    "druckluft": ("Druckluft", "m³", None, "volume", "mdi:air-filter", "Betrieb und Fahrzeug", "Zähler am Kompressor", "fw", "zaehler", 1),
    "eigen": ("Anderer Zähler", "", None, None, "mdi:counter", "Sonstiges", "Mit eigener Einheit", "aw", "zaehler", 1),
}
# Bei Vorräten zählt, was fehlt: Der Stand sinkt, nach dem Auffüllen beginnt er neu
SINKT = {"oel_tank", "gas_tank", "pellets", "holz"}
# Vorräte, die als Heizung mitrechnen: Platz unter Messgeräte, Preisfeld
VORRAT = {"oel_tank": ("oel", "o_ap"), "gas_tank": ("fluessig", "t_ap"), "pellets": ("pellets", "l_ap")}


def einheit_von(z):
    return ARTEN[z["art"]][1] or z.get("einheit") or "Einheiten"


LABEL = "Zähler"


class Falsch(Exception):
    pass


class Rueckfrage(Exception):
    """Der Stand ist möglich, sieht aber nach einem Tippfehler aus: erst nachfragen, dann speichern"""
    def __init__(self, fragen):
        super().__init__("Rückfrage")
        self.fragen = fragen


# So viel am Tag ist ohne Vergleichswerte noch glaubhaft
HOECHST = {"strom": 200, "strom_ht": 200, "strom_nt": 200, "einspeisung": 300, "pv": 300, "zwischen": 200, "wallbox": 250, "wp_strom": 150, "waerme": 500, "waerme_mwh": 0.5, "wp_waerme": 500, "kaelte": 500, "gas": 60, "fluessiggas": 30, "oel_tank": 80, "gas_tank": 100, "pellets": 150, "holz": 0.5, "wasser": 5, "warmwasser": 3, "garten": 20, "zisterne": 20, "km": 1500, "stunden": 24}
# Übers Jahr sehr verschieden: Hier sagt ein niedriger Wert nichts, ein hoher erst bei großem Abstand
SAISON = {"einspeisung", "pv", "wp_strom", "waerme", "waerme_mwh", "wp_waerme", "kaelte", "hkv", "gas", "fluessiggas", "garten", "zisterne", "wallbox", "zwischen", "km", "stunden", "stueck", "druckluft", "eigen", *SINKT}


def mitte(l):
    l = sorted(l)
    return (l[(len(l) - 1) // 2] + l[len(l) // 2]) / 2


def slug(s):
    s = s.lower().translate(str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"}))
    return re.sub(r"[^a-z0-9]+", "_", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()).strip("_") or "zaehler"


def de(x):
    return schreibe(f"{x:,.3f}".rstrip("0").rstrip("."))


class Zaehler:
    def __init__(self, sp):
        self.sp, self.sperre = sp, asyncio.Lock()
        try:
            self.l = json.loads((DATEN / "zaehler.json").read_text("utf-8"))
        except (OSError, ValueError):
            self.l = []
        vorher = json.dumps(self.l)
        for z in self.l:  # Fotos aus früheren Versionen in die neue Ablage holen
            self.ordne_fotos(z)
        if json.dumps(self.l) != vorher:
            self.sichere()

    def sichere(self):
        DATEN.mkdir(parents=True, exist_ok=True)
        neu = DATEN / "zaehler.neu"
        neu.write_text(json.dumps(self.l, ensure_ascii=False, indent=1), "utf-8")
        neu.replace(DATEN / "zaehler.json")

    def hole(self, i):
        z = next((z for z in self.l if z["id"] == i), None)
        if not z:
            raise Falsch("Diesen Zähler gibt es nicht mehr.")
        return z

    def zeit(self, s):
        try:
            t = datetime.fromisoformat(s)
        except (TypeError, ValueError):
            raise Falsch("Datum oder Uhrzeit fehlt.") from None
        t = (t if t.tzinfo else t.replace(tzinfo=self.sp.tz)).astimezone(self.sp.tz).replace(second=0, microsecond=0)
        if t > datetime.now(self.sp.tz) + timedelta(minutes=5):
            raise Falsch("Der Zeitpunkt liegt in der Zukunft.")
        if t.year < 2000:
            raise Falsch("Das Datum liegt zu weit zurück.")
        return t

    # ---------- Verlauf ----------
    def punkte(self, z):
        """[(Zeit in UTC, aufsummierter Verbrauch, Zählerstand davor, Zählerstand danach)]"""
        aus, su, vor = [], 0.0, None
        for a in z["ablesungen"]:
            if vor is not None:
                su += (vor - a["stand"]) if z["art"] in SINKT else a["stand"] - vor
            nach = a["stand"] if a.get("start") is None else a["start"]
            aus.append((datetime.fromisoformat(a["zeit"]).astimezone(timezone.utc), su, a["stand"], nach))
            vor = nach
        return aus

    def stundenwerte(self, z):
        """Zwischen zwei Ablesungen gleichmäßig verteilt: ein Wert je Tagesende und je Ablesung."""
        p = self.punkte(z)
        if not p:
            return []
        stunde = lambda t: t.replace(minute=0, second=0, microsecond=0)
        marken = {stunde(t) for t, *_ in p}
        d = p[0][0].astimezone(self.sp.tz).date() + timedelta(1)
        ende = p[-1][0].astimezone(self.sp.tz).date()
        while d <= ende:
            marken.add(datetime(d.year, d.month, d.day, tzinfo=self.sp.tz).astimezone(timezone.utc) - timedelta(hours=1))
            d += timedelta(1)
        aus, i = [], 0
        for s in sorted(marken):
            t = min(s + timedelta(hours=1), p[-1][0])  # die Statistik meint den Stand am Ende der Stunde
            if s < stunde(p[0][0]):
                continue
            while i + 1 < len(p) and p[i + 1][0] <= t:
                i += 1
            t0, su, _, nach = p[i]
            v = 0.0
            if i + 1 < len(p) and t > t0:
                t1, su1, *_ = p[i + 1]
                v = (su1 - su) * ((t - t0) / (t1 - t0))
            aus.append((s, nach - v if z["art"] in SINKT else nach + v, su + v))
        # Grundwert, damit schon der erste Tag nur den echten Verbrauch zählt
        return [(aus[0][0] - timedelta(hours=1), p[0][3], 0.0), *aus]

    def fuellungen(self, z):
        """Auffüllungen mit Mischpreis: Rest zum alten Preis plus neue Menge zum neuen Preis"""
        aus, misch = [], None
        for n, a in enumerate(z["ablesungen"]):
            if not n:
                misch = a.get("vorpreis")
            if a.get("start") is None:
                continue
            menge, preis, vor = a.get("menge") or max(0.0, a["start"] - a["stand"]), a.get("preis"), misch
            if preis is not None:
                misch = preis if misch is None or a["stand"] + menge <= 0 else (a["stand"] * misch + menge * preis) / (a["stand"] + menge)
            aus.append({"id": a["id"], "zeit": a["zeit"], "rest": a["stand"], "menge": round(menge, 3), "preis": preis, "betrag": None if preis is None else round(menge * preis, 2), "vorher": vor, "misch": misch})
        return aus

    def mischpreis(self, z):
        l = self.fuellungen(z)
        return l[-1]["misch"] if l else z["ablesungen"][0].get("vorpreis") if z["ablesungen"] else None

    def tankpreise(self, quellen):
        """{Preisfeld: [(gültig ab, Preis)]} für die Vorräte, mit denen gerechnet wird. Der neue Mischpreis gilt ab dem Tag nach dem Auffüllen."""
        aus = {}
        for z in self.l:
            platz, feld = VORRAT.get(z["art"], (None, None))
            if not platz or quellen.get(platz) != f"auswertungen:{z['id']}" or not z["ablesungen"]:
                continue
            tag = lambda t: datetime.fromisoformat(t).astimezone(self.sp.tz).date()
            l = [(tag(z["ablesungen"][0]["zeit"]), z["ablesungen"][0].get("vorpreis"))] + [(tag(f["zeit"]) + timedelta(1), f["misch"]) for f in self.fuellungen(z)]
            l = [x for x in l if x[1] is not None]
            if l:
                aus[feld] = l
        return aus

    def tempo(self, z, p, i):
        """(Tage, Verbrauch, Verbrauch je Tag, übliche Werte je Tag) für den Abschnitt vor Ablesung i. Kurze Abschnitte zählen als ein Tag."""
        tage = lambda n: (p[n][0] - p[n - 1][0]).total_seconds() / 86400
        v = p[i][1] - p[i - 1][1]
        ueblich = [(p[n][1] - p[n - 1][1]) / tage(n) for n in range(1, len(p)) if n not in (i, i + 1) and tage(n) >= 0.5]
        return tage(i), v, v / max(1, tage(i)), ueblich

    def grenze(self, z, ueblich):
        """Ab diesem Verbrauch am Tag lohnt eine Rückfrage"""
        hoch = HOECHST.get(z["art"])
        if z["art"] == "stunden":
            return 24.05
        if not any(x > 0 for x in ueblich):
            return hoch
        faktor = 5 if z["art"] in SAISON and len(ueblich) < 6 else 3 if z["art"] in SAISON or len(ueblich) < 3 else 2
        return max(max(ueblich) * faktor, (hoch or 0) / 40)

    def vorschlag(self, z, p, i, a, ueblich):
        """Der wahrscheinlich gemeinte Stand: Komma vergessen oder zwei Ziffern vertauscht"""
        if a.get("start") is not None:
            return None
        vor, t = p[i - 1][3], max(1, (p[i][0] - p[i - 1][0]).total_seconds() / 86400)
        nach = p[i + 1][2] if i + 1 < len(p) else None
        ziel = mitte(ueblich) if ueblich else None
        s, gut = f"{a['stand']:.4f}".rstrip("0").rstrip("."), []
        kand = [(a["stand"] / 10 ** n, 0) for n in (1, 2, 3)]
        for n in range(len(s) - 1):
            if s[n] != s[n + 1] and "." not in s[n:n + 2]:
                kand.append((float(s[:n] + s[n + 1] + s[n] + s[n + 2:]), 1))
        for w, rang in kand:
            v = vor - w if z["art"] in SINKT else w - vor
            if v <= 0 or nach is not None and (w < nach if z["art"] in SINKT else w > nach):
                continue
            je, g = v / t, self.grenze(z, ueblich)
            if g and je <= g / 2 and (ziel is None or v <= max(ziel * t * 3, 0)) and (rang == 0 or ziel):
                gut.append((abs(je - (ziel or 0)), rang, round(w, 4)))
        return min(gut)[2] if gut else None

    def bedenken(self, z, a, danach=True):
        """Was an dieser Ablesung nicht zu den übrigen passt: [{text, vorschlag}]"""
        p, i = self.punkte(z), z["ablesungen"].index(a)
        e, aus, frage = einheit_von(z), [], lambda t, v=None: aus.append({"text": T(t), "vorschlag": v})
        if z["art"] in SINKT and z.get("groesse"):
            voll = max(a["stand"], a["start"] or 0)
            if voll > z["groesse"] * 1.02:
                frage(f"In den Tank passen nur {de(z['groesse'])} {T(e)}, hier stehen {de(voll)} {T(e)}.")
        elif a["start"] is not None and z["art"] not in SINKT and a["start"] > max(100, a["stand"] * 0.5):
            frage(f"Neue Zähler beginnen meist nahe null. Hier steht {de(a['start'])} als Anfangsstand.")
        for n in (i, i + 1) if danach else (i,):
            if not 0 < n < len(p):
                continue
            tage, v, je, ueblich = self.tempo(z, p, n)
            g, m = self.grenze(z, ueblich), mitte(ueblich) if ueblich else 0
            if g and je > g:
                w = self.vorschlag(z, p, i, a, ueblich) if n == i else None
                if z["art"] == "stunden":
                    frage(f"Das wären {de(round(je, 1))} Stunden am Tag. Mehr als 24 gehen nicht.", w)
                elif m > 0:
                    frage(f"Das wären {de(round(je, 2))} {T(e)} am Tag, etwa {de(round(je / m))}-mal so viel wie sonst.", w)
                else:
                    frage(f"Das wären {de(round(je, 2))} {T(e)} am Tag. Das ist ungewöhnlich viel.", w)
                break
            if n == i and z["art"] not in SAISON and m > 0 and len(ueblich) > 2 and tage >= 7:
                if v == 0:
                    frage(f"Der Stand ist seit {round(tage)} Tagen unverändert, sonst sind es {de(round(m, 2))} {T(e)} am Tag.")
                elif je < m * 0.1:
                    frage(f"Das wären nur {de(round(je, 2))} {T(e)} am Tag, sonst sind es {de(round(m, 2))}. Vielleicht fehlt eine Ziffer.")
        return aus

    async def sensorfrage(self, z, a):
        """Passt der Stand zu dem Sensor, der denselben Zähler misst?"""
        i = z["ablesungen"].index(a)
        if not z.get("vergleich") or not i:
            return []
        try:
            x = (await self.abgleich(z["id"], {**z, "ablesungen": z["ablesungen"][i - 1:i + 1]}))[0]
        except (ha.HaFehler, IndexError):
            return []  # Ohne Sensorwerte bleibt es bei den übrigen Prüfungen
        if x["sensor"] is None or x["luecken"] > 2 or abs(x["prozent"]) < 20 or abs(x["sensor"] - x["hand"]) < HOECHST.get(z["art"], 10) / 100:
            return []
        e = T(einheit_von(z))
        return [{"text": T(f"Der Sensor hat seit der letzten Ablesung {de(round(x['sensor'], 2))} {e} gezählt, nach diesem Stand wären es {de(round(x['hand'], 2))} {e}."), "vorschlag": None}]

    def zeige(self, z):
        p = self.punkte(z)
        s = {}
        for t, _, su in self.stundenwerte(z):
            s[(t + timedelta(minutes=30)).astimezone(self.sp.tz).strftime("%Y-%m")] = su
        monate, vor = {}, 0.0
        for k in sorted(s):
            monate[k] = round(s[k] - vor, 3)
            vor = s[k]
        je_tag = None
        if len(p) > 1:
            dauer = (p[-1][0] - p[-2][0]).total_seconds() / 86400
            je_tag = round((p[-1][1] - p[-2][1]) / dauer, 4)
        return {**z, "artname": ARTEN[z["art"]][0], "einheit": einheit_von(z), "farbe": ARTEN[z["art"]][7], "zeichen": ARTEN[z["art"]][8], "sinkt": z["art"] in SINKT, "entitaet": z.get("entitaet"), "statistik": f"auswertungen:{z['id']}", "stand": p[-1][3] if p else None, "zeit": z["ablesungen"][-1]["zeit"] if p else None,
                "je_tag": je_tag, "gesamt": round(p[-1][1], 3) if p else None, "monate": monate, "ordner": f"{NACHWEIS.name}/{self.ordner(z)}", "auffaellig": {a["id"]: b[0]["text"] for a in z["ablesungen"][-60:] if a.get("von") != "sensor" and not a.get("geprueft") and (b := self.bedenken(z, a, False))},
                **({"fuellungen": self.fuellungen(z), "mischpreis": self.mischpreis(z), "platz": VORRAT.get(z["art"], (None,))[0], "zaehlt": f"auswertungen:{z['id']}" in self.sp.e["quellen"].values()} if z["art"] in SINKT else {})}

    async def abgleich(self, i, z=None):
        """Verbrauch laut Ablesung gegen Verbrauch laut Sensor, je Zeitraum zwischen zwei Ablesungen"""
        z = z or self.hole(i)
        p = self.punkte(z)
        if not z.get("vergleich") or len(p) < 2:
            return []
        einheit = {"energy": "kWh", "volume": "m³", "distance": "km"}
        stunde = lambda t: t.replace(minute=0, second=0, microsecond=0)
        r = (await ha.frage({"type": "recorder/statistics_during_period", "start_time": (stunde(p[0][0]) - timedelta(hours=1)).isoformat(), "end_time": (stunde(p[-1][0]) + timedelta(hours=1)).isoformat(), "statistic_ids": [z["vergleich"]], "period": "hour", "types": ["change"], "units": einheit}))[0].get(z["vergleich"], [])
        w = {datetime.fromtimestamp(x["start"] / 1000, timezone.utc): x.get("change") or 0 for x in r}
        aus = []
        for (t0, s0, *_), (t1, s1, *_) in zip(p, p[1:]):
            su, da = 0.0, 0
            t = stunde(t0)
            stunden = 0
            while t < t1:
                teil = (min(t + timedelta(hours=1), t1) - max(t, t0)).total_seconds() / 3600
                stunden += 1
                if t in w:
                    da += 1
                    su += w[t] * teil
                t += timedelta(hours=1)
            hand = s1 - s0
            ok = da > 0 and min(w) <= stunde(t0) and hand > 0
            aus.append({"von": t0.astimezone(self.sp.tz).isoformat(), "bis": t1.astimezone(self.sp.tz).isoformat(), "hand": round(hand, 3), "sensor": round(su, 3) if ok else None, "prozent": round((su - hand) / hand * 100, 2) if ok else None, "luecken": stunden - da})
        return aus

    async def korrigiert(self, z):
        """Letzter abgelesener Stand plus was der Sensor seitdem zählt, angepasst um seine gemessene Abweichung"""
        if not z.get("korrektur") or not z.get("vergleich") or not z["ablesungen"]:
            return None
        s = self.sp.S.get(z["vergleich"], {})
        t, _, _, stand = self.punkte(z)[-1]
        p = [x["prozent"] for x in await self.abgleich(z["id"]) if x["prozent"] is not None and x["hand"] > 0]
        # Eine kurze oder lückenhafte Messung taugt nicht als Maßstab
        faktor = 1 / (1 + p[-1] / 100) if p and abs(p[-1]) <= 30 else 1.0
        stunde = t.replace(minute=0, second=0, microsecond=0)
        r = (await ha.frage({"type": "recorder/statistics_during_period", "start_time": stunde.isoformat(), "end_time": datetime.now(timezone.utc).isoformat(), "statistic_ids": [z["vergleich"]], "period": "hour", "types": ["change", "state"], "units": {"energy": einheit_von(z) if ARTEN[z["art"]][3] == "energy" else "kWh", "volume": "m³", "distance": "km"}}))[0].get(z["vergleich"], [])
        su = 0.0
        for x in r:
            a = datetime.fromtimestamp(x["start"] / 1000, timezone.utc)
            su += max(0, x.get("change") or 0) * (1 - (t - a).total_seconds() / 3600 if a <= t < a + timedelta(hours=1) else 1)
        e = (s.get("attributes") or {}).get("unit_of_measurement")
        m = {("L", "m³"): 0.001, ("l", "m³"): 0.001, ("Wh", "kWh"): 0.001, ("MWh", "kWh"): 1000}.get((e, einheit_von(z)), 1 if e == einheit_von(z) else None)
        jetzt = zahl(s.get("state")) if s.get("state") not in ("unavailable", "unknown", None) else None
        if r and jetzt is not None and m and r[-1].get("state") is not None:
            su += max(0, jetzt * m - r[-1]["state"]) if jetzt * m - r[-1]["state"] < max(5, su) else 0  # seit der letzten vollen Stunde
        return {"stand": round(stand + su * faktor, 4), "faktor": round(faktor, 4), "seit": t.isoformat()}

    # ---------- Füllstand vom Sensor ----------
    def fuellstand(self, z):
        """Aktueller Stand laut Sensor im Tank, umgerechnet in die Einheit des Zählers"""
        s = self.sp.S.get(z.get("fuellsensor") or "", {})
        v, e = zahl(s.get("state")) if s.get("state") not in ("unavailable", "unknown", None, "") else None, (s.get("attributes") or {}).get("unit_of_measurement") or ""
        if v is None or v < 0:
            return None
        ziel = einheit_von(z)
        if e == "%":
            return round(v / 100 * z["groesse"], 1) if z.get("groesse") else None
        f = 1 if e == ziel else {("m³", "L"): 1000, ("l", "L"): 1, ("mL", "L"): 0.001, ("gal", "L"): 3.78541, ("t", "kg"): 1000, ("g", "kg"): 0.001}.get((e, ziel))
        return round(v * f, 1) if f else None

    async def lies_fuellstaende(self):
        """Trägt Stände vom Tanksensor ein: beim Auffüllen sofort, sonst bei spürbarer Änderung, höchstens einmal am Tag"""
        n = 0
        for z in list(self.l):
            v = self.fuellstand(z) if z.get("fuellsensor") else None
            if v is None:
                continue
            a, jetzt = z["ablesungen"][-1] if z["ablesungen"] else None, datetime.now(self.sp.tz)
            if a:
                alt = a["stand"] if a.get("start") is None else a["start"]
                alter = (jetzt - datetime.fromisoformat(a["zeit"])).total_seconds() / 3600
                stufe = max((z.get("groesse") or alt) * 0.01, 0.1)
                if v > alt + 4 * stufe and alter >= 1:
                    b = {"stand": alt, "wechsel": True, "start": v, "menge": round(v - alt, 1)}
                elif alter >= 20 and (alt - v >= stufe or alter >= 7 * 24):
                    b = {"stand": min(v, alt)}  # Der Sensor schwankt, der Vorrat wird aber nie von selbst mehr
                else:
                    continue
            else:
                b = {"stand": v}
            await self.ablesen(z["id"], {**b, "zeit": jetzt.replace(second=0, microsecond=0).isoformat(), "sensor": True})
            n += 1
        return n

    async def melde_korrigiert(self, nur_id=None):
        """Läuft alle fünf Minuten und nach jeder Ablesung"""
        for z in self.l:
            if nur_id in (None, z["id"]) and z.get("korrektur"):
                k = await self.korrigiert(z)
                if k:
                    await ha.frage(self.sende(f"auswertungen/{z['id']}/korrigiert", k))

    # ---------- Ändern ----------
    async def speichere(self, b):
        name, art = str(b.get("name", "")).strip()[:60], b.get("art")
        if not name or art not in ARTEN:
            raise Falsch("Bitte gib dem Zähler einen Namen und eine Art.")
        if any(z["name"].lower() == name.lower() and z["id"] != b.get("id") for z in self.l):
            raise Falsch("Einen Zähler mit diesem Namen gibt es schon.")
        async with self.sperre:
            if b.get("id"):
                z = self.hole(b["id"])
                if z["art"] != art and z["ablesungen"]:
                    raise Falsch("Die Art lässt sich nur ändern, solange es keine Ablesungen gibt.")
            else:
                z = {"id": f"{slug(name)[:40]}_{secrets.token_hex(2)}", "ablesungen": []}
            neu = {**z, "name": name, "art": art, "einheit": str(b.get("einheit") or "").strip()[:12] if art == "eigen" else "", "bereich": str(b.get("bereich") or ""), "nummer": str(b.get("nummer") or "").strip()[:40], "vergleich": str(b.get("vergleich") or "") if re.fullmatch(r"[a-z0-9_]+[.:][a-z0-9_]+", str(b.get("vergleich") or "")) else "", "korrektur": bool(b.get("korrektur")) and bool(b.get("vergleich")) and art not in SINKT, "nachkomma": max(0, min(4, int(zahl(b.get("nachkomma")) or 0)))}
            fs = str(b.get("fuellsensor") or "")
            neu["groesse"] = max(0, min(1e6, zahl(b.get("groesse")) or 0)) or None if art in SINKT else None
            neu["fuellsensor"] = fs if art in SINKT and re.fullmatch(r"[a-z0-9_]+\.[a-z0-9_]+", fs) else ""
            if neu["fuellsensor"] and not neu["groesse"] and (self.sp.S.get(fs, {}).get("attributes") or {}).get("unit_of_measurement") == "%":
                raise Falsch("Der Sensor misst Prozent. Trag noch ein, wie viel in den Tank passt.")
            try:
                await self.melde_an(neu)
            except (Falsch, ha.HaFehler):
                if not b.get("id"):  # nichts Halbes in Home Assistant zurücklassen
                    await ha.frage(*[self.sende(f"homeassistant/sensor/auswertungen_{neu['id']}/{k}/config", "") for k in ("stand", "zeit", "tag", "preis")])
                raise
            await self.melde_stand(neu)
            self.ordne_fotos(neu)
            if neu["ablesungen"]:
                await self.statistik(neu)
            self.l = [neu if x["id"] == neu["id"] else x for x in self.l] if b.get("id") else [*self.l, neu]
            self.sichere()
            await self.melde_korrigiert(neu["id"])
            return neu

    def fremd(self, sid):
        """Statistik eines Zählers, den es in dieser App nicht (mehr) gibt"""
        return sid.startswith("auswertungen:") and sid[13:] not in {z["id"] for z in self.l}

    async def ablesen(self, i, b):
        async with self.sperre:
            z = self.hole(i)
            t = self.zeit(b.get("zeit"))
            lies = zahl
            stand, start = lies(b.get("stand")), lies(b.get("start"))
            if stand is None or stand < 0 or stand > 1e10:
                raise Falsch("Bitte trage einen gültigen Zählerstand ein.")
            if b.get("wechsel") and (start is None or start < 0):
                raise Falsch("Bitte trage den Anfangsstand des neuen Zählers ein.")
            rest = [a for a in z["ablesungen"] if a["id"] != b.get("id")]
            alt = next((a for a in z["ablesungen"] if a["id"] == b.get("id")), {})
            a = {"id": b.get("id") or secrets.token_hex(4), "zeit": t.isoformat(), "stand": round(stand, 4), "start": round(start, 4) if b.get("wechsel") else None, "foto": alt.get("foto"), "von": "foto" if b.get("foto") else "sensor" if b.get("sensor") else alt.get("von", "hand")}
            uhr = lambda x: datetime.fromisoformat(x["zeit"])
            if z["art"] in SINKT:
                self.kosten(a, b, all(uhr(x) > t for x in rest))
            if any(uhr(x) == t for x in rest):
                raise Falsch("Für diesen Zeitpunkt gibt es schon eine Ablesung.")
            vor = max((x for x in rest if uhr(x) < t), key=uhr, default=None)
            nach = min((x for x in rest if uhr(x) > t), key=uhr, default=None)
            grenze = vor and (vor["stand"] if vor.get("start") is None else vor["start"])
            sinkt = z["art"] in SINKT
            if vor and sinkt and a["stand"] > grenze:
                raise Falsch(f"Am {uhr(vor):%d.%m.%Y} waren es nur {de(grenze)}. Wurde aufgefüllt? Dann trag oben den Stand vor dem Auffüllen ein und wähle „Wurde aufgefüllt“.")
            if vor and not sinkt and a["stand"] < grenze:
                raise Falsch(f"Am {uhr(vor):%d.%m.%Y} stand der Zähler schon auf {de(grenze)}. Prüfe den Wert oder wähle „Zähler wurde gewechselt“.")
            if nach and not sinkt and (a["stand"] if a["start"] is None else a["start"]) > nach["stand"]:
                raise Falsch(f"Am {uhr(nach):%d.%m.%Y} stand der Zähler erst auf {de(nach['stand'])}. Prüfe Wert und Datum.")
            if nach and sinkt and (a["stand"] if a["start"] is None else a["start"]) < nach["stand"]:
                raise Falsch(f"Am {uhr(nach):%d.%m.%Y} waren es noch {de(nach['stand'])}. Prüfe Wert und Datum.")
            if b.get("foto"):
                if not str(b["foto"]).startswith("entwurf-"):
                    raise Falsch("Das Foto ist nicht mehr da. Nimm es noch einmal auf.")
                foto_pfad(b["foto"])
                a["foto"] = b["foto"]
            neu = {**z, "ablesungen": sorted([*rest, a], key=uhr)}
            if b.get("geprueft"):
                a["geprueft"] = True
            elif not b.get("sensor"):
                fragen = self.bedenken(neu, a) + await self.sensorfrage(neu, a)
                if fragen:
                    raise Rueckfrage(fragen)
            self.ordne_fotos(neu)
            if str(a["foto"]).startswith("entwurf-"):
                raise Falsch("Das Foto konnte nicht abgelegt werden. Prüfe, ob in Home Assistant noch Speicherplatz frei ist.")
            if alt.get("foto") and b.get("foto") and alt["foto"] != a["foto"]:
                foto_weg(alt["foto"])
            await self.uebernimm(z, neu)
            return neu

    def kosten(self, a, b, erste):
        """Angaben zum Tanken: Menge und Preis oder Rechnungsbetrag, bei der ersten Ablesung auch der Preis des Vorrats"""
        def lies(k, name, hoch):
            v = zahl(b.get(k)) if str(b.get(k) if b.get(k) is not None else "").strip() else None
            if str(b.get(k) if b.get(k) is not None else "").strip() and (v is None or not 0 < v < hoch):
                raise Falsch(f"Bitte prüfe die Angabe „{name}“.")
            return v
        if a["start"] is not None:
            if a["start"] < a["stand"]:
                raise Falsch("Nach dem Auffüllen muss mehr im Tank sein als davor.")
            menge, preis, betrag = lies("menge", "Getankte Menge", 1e7), lies("preis", "Preis", 1000), lies("betrag", "Rechnungsbetrag", 1e7)
            menge = menge or round(a["start"] - a["stand"], 4)
            if betrag:
                if not menge:
                    raise Falsch("Trag die getankte Menge ein, dann lässt sich der Preis berechnen.")
                preis = betrag / menge
            a.update({"menge": menge, "preis": preis})
        if erste:
            g = str(b.get("getankt") or "")
            if g and (not re.fullmatch(r"\d{4}-\d\d-\d\d", g) or g > a["zeit"][:10]):
                raise Falsch("Das Datum der letzten Lieferung liegt nach der Ablesung.")
            a.update({"vorpreis": lies("vorpreis", "Preis des Vorrats", 1000), "getankt": g})

    # ---------- Fotos als Nachweis ----------
    def ordner(self, z):
        n = datei(z["name"]) + (f"_Nr_{datei(z['nummer'])}" if z.get("nummer") else "")
        doppelt = any(x["id"] != z["id"] and datei(x["name"]).lower() == datei(z["name"]).lower() and x.get("nummer") == z.get("nummer") for x in self.l)
        return f"{n}_{z['id'][-4:]}" if doppelt else n

    def ordne_fotos(self, z):
        """Jedes bestätigte Foto an seinen Platz legen, auch wenn sich Name, Zeit oder Stand geändert haben"""
        for a in z["ablesungen"]:
            if not a.get("foto"):
                continue
            t = datetime.fromisoformat(a["zeit"]).astimezone(self.sp.tz)
            stand = f"{a['stand']:.4f}".rstrip("0").rstrip(".").replace(".", "-")
            name = f"{ordner_jahr(self.ordner(z), t)}/{t:%Y-%m-%d_%H-%M}_{stand}_{datei(einheit_von(z).replace('³', '3'))}.jpg"
            if a["foto"] == name:
                continue
            try:
                alt, neu = foto_pfad(a["foto"]), NACHWEIS / name
                neu.parent.mkdir(parents=True, exist_ok=True)
                alt.replace(neu)
                a["foto"] = name
                leere_weg(alt.parent)
            except (Falsch, OSError):
                continue  # von Hand gelöscht oder verschoben: Die Ablesung bleibt gültig

    async def loesche_ablesung(self, i, a):
        async with self.sperre:
            z = self.hole(i)
            weg = next((x for x in z["ablesungen"] if x["id"] == a), None)
            if not weg:
                raise Falsch("Diese Ablesung gibt es nicht mehr.")
            neu = {**z, "ablesungen": [x for x in z["ablesungen"] if x["id"] != a]}
            uhr = [(x["stand"], x["stand"] if x.get("start") is None else x["start"]) for x in neu["ablesungen"]]
            if any(n[0] > v[1] if z["art"] in SINKT else n[0] < v[1] for v, n in zip(uhr, uhr[1:])):
                raise Falsch("Ohne diesen Zählerwechsel passen die übrigen Stände nicht zusammen. Lösche zuerst die späteren Ablesungen.")
            await self.uebernimm(z, neu)
            foto_weg(weg.get("foto"))

    async def uebernimm(self, alt, neu):
        """Erst speichern, dann nach Home Assistant. Scheitert das, bleibt die Ablesung trotzdem erhalten."""
        self.l = [neu if x["id"] == neu["id"] else x for x in self.l]
        self.sichere()
        await self.statistik(neu)
        await self.melde_stand(neu)
        if neu.get("korrektur"):
            await self.melde_korrigiert(neu["id"])

    async def loesche(self, i):
        async with self.sperre:
            z = self.hole(i)
            if f"auswertungen:{i}" in self.sp.e["quellen"].values():
                raise Falsch("Der Zähler ist unter Messgeräte noch ausgewählt. Wähle dort zuerst einen anderen Sensor.")
            await ha.frage(*[self.sende(f"homeassistant/sensor/auswertungen_{i}/{k}/config", "") for k in ("stand", "zeit", "tag", "preis", "korrigiert")], self.sende(f"auswertungen/{i}", ""), self.sende(f"auswertungen/{i}/korrigiert", ""))
            await ha.frage({"type": "recorder/clear_statistics", "statistic_ids": [f"auswertungen:{i}"]})
            self.l = [x for x in self.l if x["id"] != i]
            self.sichere()
            for a in z["ablesungen"]:
                foto_weg(a.get("foto"))

    # ---------- Home Assistant ----------
    @staticmethod
    def sende(topic, inhalt):
        return {"type": "call_service", "domain": "mqtt", "service": "publish", "service_data": {"topic": topic, "payload": inhalt if isinstance(inhalt, str) else json.dumps(inhalt, ensure_ascii=False), "retain": True, "qos": 1}}

    async def melde_an(self, z):
        i, einheit, (artname, _, klasse, _, symbol) = z["id"], einheit_von(z), ARTEN[z["art"]][:5]
        ger = {"identifiers": [f"auswertungen_{i}"], "name": z["name"], "manufacturer": "HA Entity Report", "model": T(f"{artname}, von Hand abgelesen"), **({"serial_number": z["nummer"]} if z["nummer"] else {})}
        basis = {"device": ger, "state_topic": f"auswertungen/{i}", "origin": {"name": "Auswertungen"}}
        e = f"sensor.{slug(z['name'])}"
        teile = {
            "stand": {"name": T("Zählerstand"), "default_entity_id": f"{e}_zaehlerstand", **({"device_class": klasse} if klasse else {}), "unit_of_measurement": einheit, "icon": symbol, "value_template": "{{ value_json.stand }}", "json_attributes_topic": f"auswertungen/{i}", "json_attributes_template": "{{ {'abgelesen_am': value_json.zeit, 'erfasst': value_json.von, 'statistik': value_json.statistik} | tojson }}"},
            "zeit": {"name": T("Letzte Ablesung"), "default_entity_id": f"{e}_letzte_ablesung", "device_class": "timestamp", "entity_category": "diagnostic", "value_template": "{{ value_json.zeit }}"},
            "tag": {"name": T("Verbrauch je Tag"), "default_entity_id": f"{e}_verbrauch_je_tag", "unit_of_measurement": T(f"{einheit}/Tag"), "icon": "mdi:chart-line", "value_template": "{{ value_json.je_tag }}"},
            **({"preis": {"name": T("Mischpreis"), "default_entity_id": f"{e}_mischpreis", "unit_of_measurement": f"€/{einheit}", "icon": "mdi:currency-eur", "suggested_display_precision": 3, "value_template": "{{ value_json.preis }}"}} if z["art"] in SINKT else {}),
        }
        if z.get("korrektur"):
            teile["korrigiert"] = {"name": T("Korrigierter Stand"), "default_entity_id": f"{e}_korrigiert", "state_topic": f"auswertungen/{i}/korrigiert", **({"device_class": klasse} if klasse else {}), "state_class": "total", "unit_of_measurement": einheit, "icon": symbol, "expire_after": 3600, "value_template": "{{ value_json.stand }}", "json_attributes_topic": f"auswertungen/{i}/korrigiert", "json_attributes_template": "{{ {'faktor': value_json.faktor, 'seit_ablesung': value_json.seit, 'sensor': '" + z["vergleich"] + "'} | tojson }}"}
        else:
            await ha.frage(self.sende(f"homeassistant/sensor/auswertungen_{i}/korrigiert/config", ""))
        await ha.frage(*[self.sende(f"homeassistant/sensor/auswertungen_{i}/{k}/config", {**basis, "unique_id": f"auswertungen_{i}_{k}", **t}) for k, t in teile.items()])
        # Bereich und Label am Gerät setzen
        for _ in range(12):
            await asyncio.sleep(0.5)
            ger_l, ent_l, lab = await ha.frage({"type": "config/device_registry/list"}, {"type": "config/entity_registry/list"}, {"type": "config/label_registry/list"})
            d = next((d for d in ger_l if any(x[1] == f"auswertungen_{i}" for x in d["identifiers"])), None)
            en = next((x for x in ent_l if x.get("unique_id") == f"auswertungen_{i}_stand" or (d and x.get("device_id") == d["id"] and x["entity_id"].endswith("zaehlerstand"))), None)
            if d and en:
                break
        else:
            raise Falsch("Home Assistant hat den Zähler nicht angelegt. Läuft die MQTT-Integration?")
        label = next((x["label_id"] for x in lab if x["name"].lower() == LABEL.lower()), None)
        if not label:
            label = (await ha.frage({"type": "config/label_registry/create", "name": LABEL, "icon": "mdi:counter"}))[0]["label_id"]
        await ha.frage({"type": "config/device_registry/update", "device_id": d["id"], "area_id": z["bereich"] or None, "labels": sorted({*d.get("labels", []), label})})
        z["entitaet"], z["geraet"] = en["entity_id"], d["id"]

    async def melde_stand(self, z):
        a = z["ablesungen"][-1] if z["ablesungen"] else None
        s = self.zeige(z)
        await ha.frage(self.sende(f"auswertungen/{z['id']}", {"stand": s["stand"], "zeit": a and a["zeit"], "je_tag": s["je_tag"], "von": a and a["von"], "statistik": s["statistik"], **({"preis": s["mischpreis"] and round(s["mischpreis"], 4)} if z["art"] in SINKT else {})}))

    async def statistik(self, z):
        """Eigene Langzeitstatistik neu schreiben, sie lässt sich auch im Energie-Dashboard auswählen."""
        sid, einheit, klasse = f"auswertungen:{z['id']}", einheit_von(z), ARTEN[z["art"]][3]
        await ha.frage({"type": "recorder/clear_statistics", "statistic_ids": [sid]})
        w = self.stundenwerte(z)
        if w:
            await ha.frage({"type": "recorder/import_statistics", "metadata": {"has_mean": False, "mean_type": 0, "has_sum": True, "name": z["name"], "source": "auswertungen", "statistic_id": sid, "unit_class": klasse, "unit_of_measurement": einheit},
                            "stats": [{"start": t.isoformat(), "state": round(st, 5), "sum": round(su, 5)} for t, st, su in w]})
        self.sp.voll = self.sp.stand = 0


# ---------- Fotos ----------
def datei(s):
    """Lesbarer Dateiname ohne Umlaute und Sonderzeichen"""
    s = str(s).translate(str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "Ä": "Ae", "Ö": "Oe", "Ü": "Ue", "ß": "ss"}))
    return re.sub(r"[^A-Za-z0-9]+", "_", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()).strip("_") or "Zaehler"


def ordner_jahr(ordner, t):
    return f"{ordner}/{t:%Y}"


def foto_pfad(n):
    """Neue Aufnahmen liegen ohne Ordner in fotos, bestätigte unter Zähler und Jahr"""
    n = str(n)
    f = FOTOS / n if re.fullmatch(r"[a-z0-9_-]+\.jpg", n) else NACHWEIS / n if re.fullmatch(r"[A-Za-z0-9_]+/\d{4}/[A-Za-z0-9_-]+\.jpg", n) else None
    if not f or not f.is_file():
        raise Falsch("Das Foto ist nicht mehr da. Nimm es noch einmal auf.")
    return f


def leere_weg(p):
    """Leere Jahres- und Zählerordner aufräumen"""
    while NACHWEIS in p.parents and p.is_dir() and not any(p.iterdir()):
        p.rmdir()
        p = p.parent


def foto_weg(n):
    try:
        f = foto_pfad(n)
        f.unlink(missing_ok=True)
        leere_weg(f.parent)
    except (Falsch, OSError):
        pass


def ki_liste(S):
    """KI-Dienste in Home Assistant, die Bilder lesen und Daten liefern können"""
    return [{"id": i, "name": s["attributes"].get("friendly_name", i)} for i, s in S.items() if i.startswith("ai_task.") and (s["attributes"].get("supported_features") or 0) & 3 == 3 and s["state"] != "unavailable"]


async def erkenne(sp, z, daten):
    if daten[:2] != b"\xff\xd8":
        raise Falsch("Das Bild konnte nicht gelesen werden.")
    FOTOS.mkdir(parents=True, exist_ok=True)
    for f in FOTOS.glob("entwurf-*.jpg"):
        if time.time() - f.stat().st_mtime > 86400:
            f.unlink(missing_ok=True)
    f = FOTOS / f"entwurf-{secrets.token_hex(6)}.jpg"
    f.write_bytes(daten)
    aus = {"foto": f.name, "stand": None, "hinweise": []}
    await sp.lade()
    ki = sp.e.get("ki") or "lokal"
    if ki == "aus":
        return aus
    if ki != "lokal" and ki not in [k["id"] for k in ki_liste(sp.S)]:
        ki = "lokal"
    letzter = je = None
    tage = 1.0
    if z["ablesungen"]:
        a = z["ablesungen"][-1]
        letzter, je = a["stand"] if a.get("start") is None else a["start"], sp.zaehler.zeige(z)["je_tag"]
        tage = max(0.5, (datetime.now(sp.tz) - datetime.fromisoformat(a["zeit"])).total_seconds() / 86400)
    d = {}
    if ki != "lokal":
        try:
            d = await frage_ki(z, ki, f.name)
            aus["stand"] = zahl(re.sub(r"[^\d.,]", "", str(d.get("stand") or "")).replace(",", "."))
        except ha.HaFehler as e:
            grund = "Das Guthaben ist aufgebraucht." if re.search(r"credit|fund|quota|billing", str(e), re.I) else "Der Dienst antwortet nicht."
            aus["hinweise"].append(f"{grund} Gelesen wurde deshalb ohne Internet auf deinem Home Assistant.")
            ki = "lokal"
    if ki == "lokal":
        import lesen
        folgen, texte = await asyncio.to_thread(lesen.finde, daten)
        aus["stand"] = lesen.deute(folgen, z["nachkomma"], letzter, je, tage)
        d["nummer"] = "" if not z["nummer"] or not texte else (z["nummer"] if nur(z["nummer"]) in nur("".join(texte)) else "")
    if aus["stand"] is None:
        aus["hinweise"].append("Der Stand ist auf dem Foto nicht sicher lesbar. Geh näher heran, vermeide Spiegelungen oder trag ihn von Hand ein.")
    if str(d.get("problem") or "").strip():
        aus["hinweise"].append(str(d["problem"]).strip()[:200])
    if z["nummer"] and nur(d.get("nummer")) and nur(z["nummer"]) not in nur(d["nummer"]) and nur(d["nummer"]) not in nur(z["nummer"]):
        aus["hinweise"].append(f"Auf dem Foto steht die Zählernummer {d['nummer']}, hinterlegt ist {z['nummer']}. Ist es der richtige Zähler?")
    if aus["stand"] is not None and letzter is not None:
        if aus["stand"] < letzter and z["art"] not in SINKT:
            aus["hinweise"].append(f"Der erkannte Stand liegt unter der letzten Ablesung ({de(letzter)}).")
        elif je and z["art"] not in SINKT and (aus["stand"] - letzter) / tage > 8 * je:
            aus["hinweise"].append("Der Verbrauch wäre ungewöhnlich hoch. Prüfe Ziffern und Komma.")
    return aus


def nur(s):
    return re.sub(r"\W", "", str(s or "")).lower()


async def frage_ki(z, ki, name):
    artname, einheit = ARTEN[z["art"]][0], einheit_von(z)
    text = (f"Lies den Zählerstand vom Foto eines Zählers ({artname}, Einheit {einheit}) ab. Gib nur wieder, was wirklich zu sehen ist, und rate nicht. "
            "Schreibe alle Stellen des Zählwerks von links nach rechts. Rote oder rot umrandete Rollen und Stellen hinter einem Komma sind Nachkommastellen, trenne sie mit einem Punkt. "
            + (f"Dieser Zähler hat {z['nachkomma']} Nachkommastellen. " if z["nachkomma"] else "")
            + "Steht eine Rolle zwischen zwei Ziffern, nimm die kleinere. Zeigt ein Display mehrere Werte, nimm den Gesamtstand (OBIS 1.8.0, Summe, Total), nicht die Leistung oder den Durchfluss. "
            "Kleine Zeigerkreise gehören nicht zum Zählwerk. Ist der Stand nicht sicher lesbar, lass ihn leer.")
    feld = lambda t: {"description": t, "required": False, "selector": {"text": {}}}
    r = (await ha.frage({"type": "call_service", "domain": "ai_task", "service": "generate_data", "return_response": True, "service_data": {
        "task_name": "Zählerstand ablesen", "entity_id": ki, "instructions": text, "attachments": [{"media_content_id": f"media-source://media_source/local/auswertungen/fotos/{name}", "media_content_type": "image/jpeg"}],
        "structure": {"stand": feld("Zählerstand als Zahl mit Punkt vor den Nachkommastellen, leer wenn nicht lesbar"), "nummer": feld("Zählernummer (Seriennummer), leer wenn nicht lesbar"), "problem": feld("Kurzer deutscher Hinweis, falls etwas unsicher oder unscharf ist, sonst leer")}}}, zeit=90))[0]
    return dict((r.get("response") or {}).get("data") or {})
