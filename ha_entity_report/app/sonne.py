"""Solarertrag für eine Dachfläche: aus Wetterdaten für den Standort, aus der eigenen Wetterstation oder geschätzt.

Ins Internet geht nur, was jemand ausdrücklich anstößt: die Suche nach einer Adresse und das Laden von Wetterdaten."""
import asyncio
import json
import math
import re
import time
from datetime import date, datetime, timedelta, timezone

import aiohttp

import ha
import zuhause
from daten import DATEN

DATEI = DATEN / "sonne.json"
KENNUNG = "HA-Entity-Report (https://github.com/fol83/HA-Entity-Report)"
JAHRE = 5
LUX = 120.0  # Lux je W/m² bei Tageslicht
KALENDER = [(date(2025, 1, 1) + timedelta(d), h) for d in range(365) for h in range(24)]  # Stunden in Winterzeit, ohne Schalttag
STELLE = {(d.month, d.day, h): i for i, (d, h) in enumerate(KALENDER)}
_sperre, _zuletzt = asyncio.Lock(), [0.0]


class Falsch(Exception):
    pass


def lies():
    try:
        return json.loads(DATEI.read_text("utf-8"))
    except (OSError, ValueError):
        return {}


def schreibe(d):
    DATEN.mkdir(parents=True, exist_ok=True)
    neu = DATEI.with_suffix(".neu")
    neu.write_text(json.dumps(d, ensure_ascii=False), "utf-8")
    neu.replace(DATEI)


async def hole(url, p):
    try:
        async with aiohttp.ClientSession(trust_env=True, headers={"User-Agent": KENNUNG}, timeout=aiohttp.ClientTimeout(total=60)) as s, s.get(url, params=p) as r:
            if r.status != 200:
                raise Falsch("Der Dienst antwortet gerade nicht. Versuch es später noch einmal.")
            return await r.json(content_type=None)
    except (aiohttp.ClientError, TimeoutError, ValueError) as e:
        raise Falsch("Keine Verbindung ins Internet. Ohne sie rechnet die App mit üblichen Werten.") from e


async def adresse(q):
    """Suche über OpenStreetMap, höchstens eine Anfrage je Sekunde"""
    q = re.sub(r"\s+", " ", str(q or "")).strip()[:150]
    if len(q) < 3:
        raise Falsch("Gib eine Adresse oder einen Ort ein.")
    async with _sperre:
        await asyncio.sleep(max(0, 1.1 - (time.time() - _zuletzt[0])))
        r = await hole("https://nominatim.openstreetmap.org/search", {"q": q, "format": "jsonv2", "limit": "5"})
        _zuletzt[0] = time.time()
    return [{"name": x["display_name"], "breite": float(x["lat"]), "laenge": float(x["lon"])} for x in r]


async def lade_wetter(breite, laenge, name):
    """Stundenwerte der letzten vollen Jahre. Der Standort geht auf rund einen Kilometer gerundet hinaus."""
    b, l = round(float(breite), 2), round(float(laenge), 2)
    if not (-66 <= b <= 66 and -180 <= l <= 180):
        raise Falsch("Für diesen Ort gibt es keine Berechnung.")
    bis = date.today().year - 1
    r = await hole("https://archive-api.open-meteo.com/v1/archive", {"latitude": str(b), "longitude": str(l), "start_date": f"{bis - JAHRE + 1}-01-01", "end_date": f"{bis}-12-31", "hourly": "shortwave_radiation,diffuse_radiation,temperature_2m", "timezone": "GMT"})
    try:
        w = verdichte(r["hourly"])
    except (KeyError, TypeError, ValueError, IndexError) as e:
        raise Falsch("Die Wetterdaten sind unvollständig. Versuch es später noch einmal.") from e
    schreibe({"ort": {"name": str(name or "")[:200], "breite": b, "laenge": l}, "stand": date.today().isoformat(), **w})


def verdichte(H):
    """Aus mehreren Jahren ein typisches: je Monat das Jahr, dessen Sonne in der Mitte liegt"""
    J = {}
    for t, g, d, c in zip(H["time"], H["shortwave_radiation"], H["diffuse_radiation"], H["temperature_2m"]):
        # Der Wert gilt für die Stunde davor in Weltzeit, das ist dieselbe Stundenzahl als Beginn in Winterzeit
        y, i = int(t[:4]), STELLE.get((int(t[5:7]), int(t[8:10]), int(t[11:13])))
        if i is not None and g is not None:
            J.setdefault(y, {})[i] = (g, d if d is not None else g * 0.5, c if c is not None else 10.0)
    J = {y: w for y, w in J.items() if len(w) > 8700}
    if not J:
        raise ValueError
    ghi, dhi, temp = [0.0] * 8760, [0.0] * 8760, [10.0] * 8760
    for m in range(1, 13):
        st = [i for i, (d, _) in enumerate(KALENDER) if d.month == m]
        su = sorted((sum(w.get(i, (0,))[0] for i in st), y) for y, w in J.items())
        w = J[su[(len(su) - 1) // 2][1]]
        for i in st:
            ghi[i], dhi[i], temp[i] = (round(x, 1) for x in w.get(i, (0.0, 0.0, 10.0)))
    return {"ghi": ghi, "dhi": dhi, "temp": temp, "jahre": {str(y): round(sum(x[0] for x in w.values()) / 1000) for y, w in sorted(J.items())}}


# ---------- Vom waagerechten Sensor auf die Dachfläche ----------
def stand(breite, laenge):
    """[(Sinus der Sonnenhöhe, Richtung Süden, Richtung Westen)] je Stunde"""
    k, phi, aus = (breite, laenge), math.radians(breite), []
    if stand.merk.get("k") == k:
        return stand.merk["w"]
    for d, h in KALENDER:
        n = d.timetuple().tm_yday
        x = math.radians(360 * (n - 81) / 364)
        zeitgl = 9.87 * math.sin(2 * x) - 7.53 * math.cos(x) - 1.5 * math.sin(x)
        w = math.radians((h + 0.5 + (laenge - 15) / 15 + zeitgl / 60 - 12) * 15)
        e = math.radians(23.45 * math.sin(math.radians(360 * (284 + n) / 365)))
        aus.append((math.sin(phi) * math.sin(e) + math.cos(phi) * math.cos(e) * math.cos(w), math.cos(e) * math.cos(w) * math.sin(phi) - math.sin(e) * math.cos(phi), math.cos(e) * math.sin(w)))
    stand.merk = {"k": k, "w": aus}
    return aus


stand.merk = {}


def diffus(g, hoch, tag):
    """Anteil des Streulichts nach Erbs, wenn nur die Gesamtstrahlung bekannt ist"""
    oben = 1361 * (1 + 0.033 * math.cos(2 * math.pi * tag / 365)) * max(0.01, hoch)
    k = min(1.0, g / oben)
    f = 1 - 0.09 * k if k <= 0.22 else 0.9511 - 0.1604 * k + 4.388 * k ** 2 - 16.638 * k ** 3 + 12.336 * k ** 4 if k <= 0.8 else 0.165
    return g * f


def leistung(ghi, dhi, temp, breite, laenge, azimut, neigung):
    """kWh je Stunde für 1 kWp. Wärme mindert die Module, dazu 13 % für Wechselrichter, Leitungen, Schmutz und flaches Licht"""
    b, g = math.radians(neigung), math.radians(azimut - 180)
    aus = []
    for i, (hoch, sued, west) in enumerate(stand(breite, laenge)):
        G = ghi[i]
        if hoch <= 0.02 or G <= 0:
            aus.append(max(0.0, G) / 1000 * 0.8 * (1 + math.cos(b)) / 2)
            continue
        D = min(G, dhi[i]) if dhi else diffus(G, hoch, KALENDER[i][0].timetuple().tm_yday)
        direkt = min(1000.0, (G - D) / max(0.05, hoch))
        auf = direkt * max(0.0, hoch * math.cos(b) + math.sin(b) * (sued * math.cos(g) + west * math.sin(g))) + D * (1 + math.cos(b)) / 2 + G * 0.2 * (1 - math.cos(b)) / 2
        zelle = (temp[i] if temp else 10) + 0.03 * auf
        aus.append(min(0.95, auf / 1000 * 0.87 * (1 - 0.0037 * (zelle - 25))))
    return aus


def monate(p):
    su = [0.0] * 12
    for (d, _), x in zip(KALENDER, p):
        su[d.month - 1] += x
    return su


# ---------- Wetterstation ----------
def sensoren(S, stat):
    """Sensoren für Sonnenstrahlung oder Helligkeit draußen, die besten zuerst"""
    aus = []
    for i, z in S.items():
        a = z.get("attributes") or {}
        e, name = a.get("unit_of_measurement"), a.get("friendly_name") or i
        text = f"{i} {name}".lower()
        if i not in stat or e not in ("W/m²", "W/m2", "lx", "klx") or e not in ("W/m²", "W/m2") and not re.search(r"wetter|weather|solar|sonne|außen|aussen|outdoor|garten", text):
            continue
        aus.append({"id": i, "name": name, "einheit": e, "rang": (0 if e in ("W/m²", "W/m2") else 1, 0 if re.search(r"solar|sonne|wetter|weather", text) else 1, i)})
    return [{k: v for k, v in x.items() if k != "rang"} for x in sorted(aus, key=lambda x: x["rang"])]


_station = {}


async def station(i, einheit):
    """Gemessene Strahlung der letzten drei Jahre, auf die Stunden eines Jahres gelegt. Je Tag zählt das neueste Jahr, denn ein Mittel aus mehreren hätte keine klaren Tage mehr."""
    if _station.get("id") == i and time.time() - _station["zeit"] < 6 * 3600:
        return _station["w"]
    r = (await ha.frage({"type": "recorder/statistics_during_period", "start_time": (datetime.now(timezone.utc) - timedelta(days=3 * 365)).isoformat(), "statistic_ids": [i], "period": "hour", "types": ["mean"]}))[0].get(i, [])
    f = {"lx": 1 / LUX, "klx": 1000 / LUX}.get(einheit, 1.0)
    W = {}
    for x in r:
        if x.get("mean") is not None:
            t = datetime.fromtimestamp(x["start"] / 1000, timezone.utc) + timedelta(hours=1)
            k = STELLE.get((t.month, t.day, t.hour))
            if k is not None:
                W.setdefault((k // 24, t.year), {})[k] = max(0.0, x["mean"] * f)
    w = {}
    for (_, _), l in sorted(W.items()):
        if len(l) >= 22 or not any(k in w for k in l):
            w.update(l)
    _station.update({"id": i, "zeit": time.time(), "w": w})
    return w


def fuelle(w, ref):
    """Stationsjahr: Lücken füllt der übliche Verlauf im gemessenen Verhältnis. Dazu, wie die Station zum Üblichen steht."""
    tage = {i // 24 for i in w}
    voll = {i // 24 for i in w if len([1 for h in range(24) if (i // 24) * 24 + h in w]) >= 22}
    if len(voll) < 60:
        return None
    a, b = sum(w.get(d * 24 + h, 0) for d in voll for h in range(24)), sum(ref[d * 24 + h] for d in voll for h in range(24))
    f = a / b if b else 1.0
    return {"ghi": [w.get(i, ref[i] * f) if i // 24 in tage else ref[i] * f for i in range(8760)], "faktor": f, "tage": len(voll)}


def ueblich(breite, laenge):
    """Waagerechte Strahlung je Stunde ohne Wetterdaten: übliche Monatswerte auf ein Musterjahr verteilt"""
    import modern
    s, roh = stand(breite, laenge), []
    for i, (d, _) in enumerate(KALENDER):
        k = modern.WETTER[d.timetuple().tm_yday - 1][0]
        roh.append(max(0.0, s[i][0]) ** 1.15 * (0.10 + 0.90 * k ** 1.5))
    su, f = monate(roh), max(0.6, min(1.7, 1 + (51 - abs(breite)) * 0.017))
    return [x / su[d.month - 1] * zuhause.GLOBAL[d.month - 1] * f * 1000 if su[d.month - 1] else 0 for (d, _), x in zip(KALENDER, roh)]


class Sonne:
    """Gewählte Grundlage für den Ertrag: wetter, station oder schaetzung"""

    def __init__(self, breite, laenge, e, w=None, st=None):
        import modern
        self.wetter = w or {}
        o = self.wetter.get("ort")
        self.breite, self.laenge = (o["breite"], o["laenge"]) if o else (breite, laenge)
        self.verlust = (e.get("verlust") or 0) / 100
        ghi, dhi = self.wetter.get("ghi"), self.wetter.get("dhi")
        self.temp = self.wetter.get("temp") or [modern.WETTER[d.timetuple().tm_yday - 1][1] for d, _ in KALENDER]
        self.quelle = "wetter" if ghi else "schaetzung"
        ghi = ghi or ueblich(self.breite, self.laenge)
        self.ref = sum(ghi) / 1000
        self.station = fuelle(st, ghi) if st else None
        if self.station:
            self.station["jahr"] = sum(self.station["ghi"]) / 1000
        self.genau = bool(self.station) and 0.85 <= self.station["faktor"] <= 1.15
        if self.station and e.get("quelle") == "station":
            f = 1.0 if self.genau or e.get("roh") else 1 / self.station["faktor"]
            ghi, dhi, self.quelle = [x * f for x in self.station["ghi"]], None, "station"
        self.ghi, self.dhi, self._p = ghi, dhi, {}

    def profil(self, azimut, neigung):
        k = (azimut, neigung)
        if k not in self._p:
            self._p[k] = [x * (1 - self.verlust) for x in leistung(self.ghi, self.dhi, self.temp, self.breite, self.laenge, azimut, neigung)]
        return self._p[k]

    def ertrag(self, flaechen):
        l = [(f["kwp"] or 0, monate(self.profil(f["azimut"], f["neigung"]))) for f in flaechen]
        m = [sum(k * x[i] for k, x in l) for i in range(12)]
        j, kwp = sum(m), sum(k for k, _ in l)
        jl = list((self.wetter.get("jahre") or {}).values())
        mit = sum(jl) / len(jl) if jl else 0
        return {"monate": m, "jahr": j, "kwp": kwp, "je_kwp": j / kwp if kwp else 0, "flaechen": [sum(x) * k for k, x in l], "tief": j * min(jl) / mit if mit else j * 0.9, "hoch": j * max(jl) / mit if mit else j * 1.1, "gemessene_jahre": len(jl)}

    def tafel(self):
        """Ertrag je kWp für übliche Richtungen und Neigungen"""
        return [[a, [sum(self.profil(a, n)) for n in (0, 15, 30, 45, 70, 90)]] for a in (90, 135, 180, 225, 270)]
