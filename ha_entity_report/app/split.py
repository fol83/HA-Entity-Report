"""Split-Klimaanlagen: Leistungszahl (COP) Stunde für Stunde, geschätzt aus Außentemperatur, Raumtemperatur, Stromaufnahme und Datenblatt.

Rechenweg: Das Datenblatt nennt nach EN 14825 vier Punkte fürs Heizen und vier fürs Kühlen. Aus jedem Punkt folgt, wie nah das Gerät
dem physikalisch Möglichen (Carnot) kommt. Zwischen den Punkten wird dieser Anteil über die Außentemperatur interpoliert, dann mit den
gemessenen Temperaturen zurückgerechnet und für die gemessene Leistung angepasst: Volllast ist schlechter als der Teillastpunkt,
Takten auch. Zum Schluss kommt ein Abschlag für die Praxis weg. Das ist eine Schätzung, die Wärme selbst misst hier niemand."""
import math
import re
import secrets
import time
from datetime import date, datetime, timedelta

import bedarf
import ha
from form import de, eur, mit
from sprache import T, zahl_lesen

PUNKTE = {"heiz": (-7, 2, 7, 12), "kuehl": (35, 30, 25, 20)}
INNEN = {"heiz": 20.0, "kuehl": 27.0}           # Raumtemperatur bei der Prüfung
SOLL = {"heiz": 20.0, "kuehl": 25.0}            # angenommen, wenn kein Raumsensor da ist
ABSTAND = {"heiz": (15, 8), "kuehl": (17, 12)}  # um so viel liegt das Kältemittel innen und außen neben der Luft
# Übliche Form der Kennlinie, wenn nur SCOP oder SEER bekannt ist: Verhältnis zum Jahreswert, aus Datenblättern mehrerer Geräte
FORM = {"heiz": (.67, .98, 1.2, 1.48), "kuehl": (.49, .71, 1.12, 1.74)}
# Last am jeweiligen Punkt als Anteil der Auslegungsleistung (EN 14825). Unter 35 % regeln die meisten Geräte nicht weiter herunter
LAST = {"heiz": (.88, .54, .35, .35), "kuehl": (1, .74, .47, .35)}
VOLLLAST = 0.15   # üblicher Abfall des COP mit steigender Leistung, wenn der Nennpunkt fehlt
TAKT = 0.25       # Verlust beim Takten, Vorgabe der EN 14825
# Stunden je Außentemperatur, Verordnung (EU) Nr. 206/2012, Anhang II, mittleres Klima
STUNDEN = {"heiz": dict(zip(range(-10, 16), (1, 25, 23, 24, 27, 68, 91, 89, 165, 173, 240, 280, 320, 357, 356, 303, 330, 326, 348, 335, 315, 215, 169, 151, 105, 74))),
           "kuehl": dict(zip(range(17, 40), (205, 227, 225, 225, 216, 215, 218, 197, 178, 158, 137, 109, 88, 63, 39, 31, 24, 17, 13, 9, 4, 3, 1)))}
KLASSEN = {"heiz": ((-99, -5, "unter −5 °C"), (-5, 0, "−5 bis 0 °C"), (0, 5, "0 bis 5 °C"), (5, 10, "5 bis 10 °C"), (10, 99, "über 10 °C")), "kuehl": ((-99, 25, "unter 25 °C"), (25, 30, "25 bis 30 °C"), (30, 99, "über 30 °C"))}
ZWECK = ("beides", "heizen", "kuehlen")
NUTZUNG = 0.9     # angenommener Nutzungsgrad eines Kessels beim Vergleich der Wärmepreise
MAX = 12
_cache = {}


class Falsch(Exception):
    pass


# ---------- Angaben ----------
def _z(v, lo, hi, was):
    x = zahl_lesen(v) if v not in (None, "") else None
    if v not in (None, "") and (x is None or not lo <= x <= hi):
        raise Falsch(f"{T(was)}: „{v}“ passt hier nicht. Bitte prüf die Zahl.")
    return x


def pruefe(b):
    """Ein Gerät aus der Oberfläche, geprüft. Fehlende Angaben sind erlaubt."""
    ok = lambda v: str(v) if re.fullmatch(r"[a-z0-9_]+[.:][a-z0-9_]+", str(v or "")) else ""
    vier = lambda l, lo, hi, w: [_z(x, lo, hi, w) for x in [*(l if isinstance(l, list) else []), *[None] * 4][:4]]
    def seite(o, hi):
        o = o if isinstance(o, dict) else {}
        return {"cop": vier(o.get("cop"), 0.8, hi, "Leistungszahl"), "kw": vier(o.get("kw"), 0.1, 60, "Leistung in kW"), "saison": _z(o.get("saison"), 1, hi, "Jahreswert"), "last": _z(o.get("last"), 0.3, 60, "Auslegungsleistung"), "nenn": _z(o.get("nenn"), 0.8, hi, "Leistungszahl"), "nennkw": _z(o.get("nennkw"), 0.3, 60, "Leistung in kW")}
    innen = b.get("innen") if isinstance(b.get("innen"), list) else [b.get("innen")]
    ab, ruhe = _z(b.get("abschlag"), 0, 60, "Abschlag"), _z(b.get("ruhe"), 0, 300, "Ruheleistung")
    return {"id": re.sub(r"\W", "", str(b.get("id") or ""))[:12] or secrets.token_hex(4), "name": str(b.get("name") or "").strip()[:40], "strom": ok(b.get("strom")), "innen": [ok(x) for x in innen if ok(x)][:8], "aussen": ok(b.get("aussen")),
            "zweck": b.get("zweck") if b.get("zweck") in ZWECK else "beides", "ruhe": 25.0 if ruhe is None else ruhe, "abschlag": 10.0 if ab is None else ab, "heiz": seite(b.get("heiz"), 15), "kuehl": seite(b.get("kuehl"), 40)}


def pruefe_alle(l):
    aus, namen, ids = [], set(), set()
    for i, x in enumerate([x for x in l or [] if isinstance(x, dict)][:MAX], 1):
        g = pruefe(x)
        g["name"] = g["name"] or f"{T('Klimaanlage')} {i}"
        n = g["name"]
        k = 2
        while g["name"].lower() in namen:
            g["name"], k = f"{n} {k}", k + 1
        if g["id"] in ids:
            g["id"] = secrets.token_hex(4)
        namen.add(g["name"].lower())
        ids.add(g["id"])
        aus.append(g)
    return aus


def geraete(sp):
    return (sp.e.get("split") or {}).get("geraete") or []


def setze(sp, l):
    """Liste speichern und mit „Mein Zuhause“ gleichhalten, falls dort Angaben stehen"""
    l = pruefe_alle(l)
    sp.e["split"] = {"geraete": l}
    if sp.e.get("zuhause"):
        sp.e["zuhause"]["klima"] = {"an": bool(l), "geraete": l}
        g = bedarf.gebaut(sp.e)
        g["klima"] = sorted({x["id"] for x in l})
    t = sp.e.get("themen")
    if l and t is not None and "split" not in t:
        sp.e["themen"] = [*t, "split"]
    return l


# ---------- Kennlinie ----------
def carnot(art, innen, aussen):
    a, b = ABSTAND[art]
    warm, kalt = (innen + a, aussen - b) if art == "heiz" else (aussen + b, innen - a)
    return ((warm if art == "heiz" else kalt) + 273.15) / max(8.0, warm - kalt)


def ip(xs, ys, x):
    """Lineare Interpolation, außerhalb der Punkte gilt der Rand"""
    if x <= xs[0]:
        return ys[0]
    for a, b, c, d in zip(xs, xs[1:], ys, ys[1:]):
        if x <= b:
            return c + (d - c) * (x - a) / (b - a)
    return ys[-1]


def jahreswert(art, cop):
    """SCOP oder SEER, der sich nach EN 14825 aus vier Punkten ergibt, ohne Bereitschaft und Heizstab"""
    q = e = 0.0
    xs, ys = zip(*sorted(zip(PUNKTE[art], cop)))
    for t, n in STUNDEN[art].items():
        last = (16 - t) / 26 if art == "heiz" else (t - 16) / 19
        q += n * last
        e += n * last / ip(xs, ys, t)
    return q / e


class Kennlinie:
    """COP eines Geräts für Heizen oder Kühlen"""

    def __init__(self, d, art):
        self.art, da = art, [i for i, c in enumerate(d["cop"]) if c]
        self.woher = "punkte" if len(da) >= 2 else "saison" if d["saison"] else ""
        if not self.woher:
            return
        cop = d["cop"] if self.woher == "punkte" else [d["saison"] * f for f in FORM[art]]
        nr = da if self.woher == "punkte" else range(4)
        last = d["last"]
        kw = [d["kw"][i] or (last * LAST[art][i] if last else None) for i in range(4)]
        p = sorted((PUNKTE[art][i], cop[i], kw[i]) for i in nr)
        self.t = [x[0] for x in p]
        self.guete = [c / carnot(art, INNEN[art], t) for t, c, _ in p]
        # Stromaufnahme an den Punkten, in Watt. Fehlt sie irgendwo, bleibt die Last außen vor
        self.watt = [k / c * 1000 for _, c, k in p] if all(k for *_, k in p) else None
        self.max = max(x[1] for x in p) * 1.1
        self.k, self.nenn = VOLLLAST, False
        if art == "heiz" and self.watt and d["nenn"] and d["nennkw"]:
            w, c, wn = ip(self.t, self.watt, 7), ip(self.t, self.guete, 7) * carnot(art, 20, 7), d["nennkw"] / d["nenn"] * 1000
            if wn > w * 1.2:
                self.k, self.nenn = min(0.5, max(0.0, math.log(c / d["nenn"]) / math.log(wn / w))), True

    def __bool__(self):
        return bool(self.woher)

    def cop(self, innen, aussen, watt=None):
        c = carnot(self.art, innen, aussen) * ip(self.t, self.guete, aussen)
        if watt and self.watt:
            r = watt / ip(self.t, self.watt, aussen)
            c *= r ** -self.k if r > 1 else 1 - TAKT * (1 - r)
        return max(1.0, min(self.max, c))


def bedenken(g):
    """Was am Datenblatt nicht zusammenpasst, meistens Tippfehler"""
    l = []
    for art, name in (("heiz", "Heizen"), ("kuehl", "Kühlen")):
        d = g[art]
        c = [x for _, x in sorted(zip(PUNKTE[art], d["cop"])) if x]
        if len(c) >= 2 and (c != sorted(c) if art == "heiz" else c != sorted(c, reverse=True)):
            l.append(f"{g['name']}, {T(name)}: Die Leistungszahl sollte bei kleinerem Temperaturunterschied steigen. Bitte prüf die Werte." )
        elif len(c) == 4 and d["saison"] and abs(jahreswert(art, d["cop"]) / d["saison"] - 1) > 0.2:
            l.append(f"{g['name']}, {T(name)}: Aus den vier Punkten ergibt sich ein Jahreswert von {de(jahreswert(art, d['cop']), 1)}, eingetragen sind {de(d['saison'], 1)}. Bitte prüf die Werte.")
    return l


# ---------- Sensoren ----------
KLIMA = r"klima|split|aircon|air.?con|\bac\b|_ac_|daikin|mitsubishi|panasonic|midea|toshiba|gree|heat.?pump|waermepumpe|wärmepumpe"
DRAUSSEN = r"au(ß|ss)en|outdoor|outside|wetter|weather|vorgarten|garten|draussen|draußen"


async def sensoren(sp):
    """Auswahl für die Oberfläche: Strom, Temperatur drinnen und draußen, passende zuerst"""
    l, aus = (await ha.frage({"type": "recorder/list_statistic_ids"}))[0], {"strom": [], "temperatur": []}
    for x in l:
        i = x["statistic_id"]
        if i.startswith("auswertungen") or ":" in i and "." not in i:
            continue
        a = (sp.S.get(i) or {}).get("attributes") or {}
        e, name = x.get("display_unit_of_measurement") or x.get("statistics_unit_of_measurement") or a.get("unit_of_measurement") or "", a.get("friendly_name") or x.get("name") or i
        k, text = x.get("unit_class"), f"{i} {name}".lower()
        if x.get("has_sum") and (k == "energy" or e in ("kWh", "Wh", "MWh")) or not x.get("has_sum") and (k == "power" or e in ("W", "kW")):
            aus["strom"].append({"id": i, "name": name, "einheit": e or ("kWh" if x.get("has_sum") else "W"), "passt": bool(re.search(KLIMA, text))})
        elif not x.get("has_sum") and (k == "temperature" or e in ("°C", "°F")):
            aus["temperatur"].append({"id": i, "name": name, "einheit": "°C", "passt": bool(re.search(DRAUSSEN, text))})
    for v in aus.values():
        v.sort(key=lambda x: (not x["passt"], x["name"].lower()))
    q = sp.e["quellen"]
    aus["aussen"] = q.get("temperatur") or q.get("temperatur2") or ""
    return aus


async def stunden(sp, l, von, bis):
    """Stundenwerte: {Sensor: {Zeitpunkt in Sekunden: kWh oder °C}}"""
    ids = sorted({i for g in l for i in (g["strom"], *g["innen"], aussen(sp, g)) if i})
    bis = min(bis, sp.heute())
    if not ids or von > bis:
        return {}
    k = (tuple(ids), von, bis)
    if k not in _cache or time.time() - _cache[k][0] > 1800:
        while len(_cache) > 5:
            _cache.pop(next(iter(_cache)))
        iso = lambda d: datetime(d.year, d.month, d.day, tzinfo=sp.tz).isoformat()
        r = (await ha.frage({"type": "recorder/statistics_during_period", "start_time": iso(von), "end_time": iso(bis + timedelta(1)), "statistic_ids": ids, "period": "hour", "types": ["change", "mean"], "units": {"energy": "kWh", "power": "W", "temperature": "°C"}}))[0] or {}
        strom, W = {g["strom"] for g in l}, {}
        for i, x in r.items():
            if i in strom:  # Zähler liefern die Änderung in kWh, Leistungssensoren den Mittelwert in Watt
                W[i] = {int(y["start"] / 1000): v for y in x if (v := y["change"] if y.get("change") is not None else y["mean"] / 1000 if y.get("mean") is not None else None) is not None and 0 <= v <= 20}
            else:
                W[i] = {int(y["start"] / 1000): y["mean"] for y in x if y.get("mean") is not None and -45 <= y["mean"] <= 60}
        _cache[k] = (time.time(), W)
    return _cache[k][1]


def aussen(sp, g):
    q = sp.e["quellen"]
    return g["aussen"] or q.get("temperatur") or q.get("temperatur2") or ""


# ---------- Rechnen ----------
def richtung(g, tag, innen):
    """Heizen oder Kühlen, aus dem Tagesmittel draußen. In der Übergangszeit entscheidet die Raumtemperatur."""
    if g["zweck"] != "beides":
        return "heiz" if g["zweck"] == "heizen" else "kuehl"
    if tag < 15:
        return "heiz"
    return "kuehl" if tag >= 20 or innen is not None and innen >= 23.5 else "heiz"


def _leer():
    return {"strom": 0.0, "nutz": 0.0, "blatt": 0.0, "h": 0, "eur": 0.0}


def rechne(g, W, preis, tz, aid):
    """Ein Gerät. W: Stundenwerte, preis: Funktion Tag -> €/kWh, aid: Sensor draußen. „blatt“ ist die Wärme ganz ohne Abschlag."""
    K = {a: Kennlinie(g[a], a) for a in PUNKTE}
    P, A, I = W.get(g["strom"], {}), W.get(aid, {}), [W.get(i, {}) for i in g["innen"]]
    tage = {}
    for t, v in A.items():
        tage.setdefault(datetime.fromtimestamp(t, tz).date(), []).append(v)
    mittel = {d: sum(l) / len(l) for d, l in tage.items()}
    aus = {"heiz": _leer(), "kuehl": _leer(), "ruhe": 0.0, "ruhe_eur": 0.0, "offen": 0.0, "stunden": len(P), "ohne_innen": 0, "monate": {}, "klassen": {a: [_leer() for _ in KLASSEN[a]] for a in PUNKTE}, "ohne_kennlinie": {"heiz": 0.0, "kuehl": 0.0}, "hoch": 0, "ab": None, "bis": None}
    for t, kwh in sorted(P.items()):
        d = datetime.fromtimestamp(t, tz).date()
        aus["ab"], aus["bis"] = aus["ab"] or d, d
        m = aus["monate"].setdefault(d.isoformat()[:7], {"heiz": _leer(), "kuehl": _leer(), "ruhe": 0.0})
        ct = preis(d)
        if kwh * 1000 <= g["ruhe"]:
            aus["ruhe"] += kwh
            aus["ruhe_eur"] += kwh * ct
            m["ruhe"] += kwh
            continue
        ta = A.get(t)
        if ta is None:
            aus["offen"] += kwh
            continue
        l = [x[t] for x in I if t in x]
        ti = sum(l) / len(l) if l else None
        art = richtung(g, mittel[d], ti)
        k = K[art]
        if not k:
            aus["ohne_kennlinie"][art] += kwh
            continue
        if ti is None:
            aus["ohne_innen"] += 1
            ti = SOLL[art]
        c = k.cop(ti, ta, kwh * 1000)
        if k.watt and kwh * 1000 > 4 * max(k.watt):
            aus["hoch"] += 1
        i = next(n for n, (lo, hi, _) in enumerate(KLASSEN[art]) if lo <= ta < hi)
        for z in (aus[art], m[art], aus["klassen"][art][i]):
            z["strom"] += kwh
            z["blatt"] += kwh * c
            z["nutz"] += kwh * c * (1 - g["abschlag"] / 100)
            z["eur"] += kwh * ct
            z["h"] += 1
    aus["woher"] = {a: K[a].woher for a in K}
    aus["last"] = {a: bool(K[a] and K[a].watt) for a in K}
    aus["nenn"] = bool(K["heiz"] and K["heiz"].nenn)
    return aus


def cop(z, feld="nutz"):
    return z[feld] / z["strom"] if z["strom"] else None


def fasse(l):
    z = _leer()
    for x in l:
        for k in z:
            z[k] += x[k]
    return z


def spanne(z):
    """COP vorsichtig und günstig: weitere 15 Prozentpunkte Abschlag, oder genau wie im Datenblatt"""
    c = cop(z, "blatt")
    return (max(1.0, cop(z) - 0.15 * c), c) if c else (None, None)


def waermepreise(sp):
    """[(Name, €/kWh Wärme)] der vorhandenen Heizung, mit 90 % Nutzungsgrad"""
    P, l = sp.P(sp.heute()), []
    for t, n, p, h in (("gas", "Gas", "g_ap", None), ("oel", "Heizöl", "o_ap", "o_hw"), ("fluessig", "Flüssiggas", "t_ap", "t_hw"), ("pellets", "Pellets", "l_ap", "l_hw"), ("fern", "Fernwärme", "f_ap", None)):
        if sp.e.get("themen") is not None and sp.aktiv(t) and P[p]:
            l.append((n, P[p] / (P[h] if h else 1) / (1 if t == "fern" else NUTZUNG)))
    return l


def hinweise(sp, g, r):
    l = [*bedenken(g)]
    n = g["name"]
    if not g["strom"]:
        return [*l, f"{n}: Wähl einen Sensor für die Stromaufnahme, ohne ihn geht es nicht."]
    if not aussen(sp, g):
        return [*l, f"{n}: Wähl einen Sensor für die Außentemperatur, ohne ihn geht es nicht."]
    if not r["stunden"]:
        return [*l, f"{n}: Für diesen Zeitraum gibt es keine Stundenwerte zum Strom."]
    for a, t in (("heiz", "Heizen"), ("kuehl", "Kühlen")):
        if r["ohne_kennlinie"][a] >= 1:
            l.append(f"{n}: {mit(r['ohne_kennlinie'][a], 'kWh')} Strom beim {T(t)} fehlen in der Rechnung, weil dafür die Herstellerangaben fehlen.")
        if r[a]["strom"] and not r["last"][a]:
            l.append(f"{n}, {T(t)}: Ohne die Leistung in kW lässt sich nicht berücksichtigen, wie stark das Gerät läuft.")
    if any(r[a]["strom"] and r["woher"][a] == "saison" for a in PUNKTE):
        l.append(f"{n}: Gerechnet nur mit dem Jahreswert und einer üblichen Kennlinie. Mit den vier Werten aus dem Datenblatt wird es genauer.")
    if r["offen"] >= 1:
        l.append(f"{n}: Für {mit(r['offen'], 'kWh')} Strom fehlt die Außentemperatur. Sie sind nicht mitgerechnet.")
    ges = r["heiz"]["h"] + r["kuehl"]["h"]
    if ges and r["ohne_innen"] > 0.1 * ges:
        l.append(f"{n}: Für {de(r['ohne_innen'] / ges * 100, 0)} % der Stunden gibt es keine Raumtemperatur. Angenommen sind 20 °C beim Heizen und 25 °C beim Kühlen.")
    if ges and r["hoch"] > 0.05 * ges:
        l.append(f"{n}: Die Stromaufnahme liegt oft weit über dem Datenblatt. Prüf, ob der Zähler nur dieses Gerät misst.")
    return l


WEG = ["Geschätzt aus Temperaturen, Stromaufnahme und Datenblatt. Die Wärme selbst misst hier kein Gerät. Verschmutzte Filter, zu wenig Kältemittel oder ein ungünstiger Platz fallen deshalb nicht auf.",
       "Im Feld liegen Split-Geräte meist unter den Herstellerwerten. Deshalb zieht die App den eingestellten Abschlag ab und nennt eine Spanne."]


async def alles(en, von, bis):
    """Rechnung für alle Geräte: [(Gerät, Ergebnis)]"""
    sp = en.sp
    await sp.lade()
    l = geraete(sp)
    W = await stunden(sp, [g for g in l if g["strom"]], von, bis)
    return [(g, rechne(g, W, lambda d: sp.P(d)["s_ap"], sp.tz, aussen(sp, g))) for g in l]


def zusammen(l):
    return {a: fasse([r[a] for _, r in l]) for a in PUNKTE} | {"ruhe": sum(r["ruhe"] for _, r in l), "ruhe_eur": sum(r["ruhe_eur"] for _, r in l)}


def monate(l, von, bis):
    """[(Monat, {heiz, kuehl, ruhe})] lückenlos vom ersten bis zum letzten Monat mit Messwerten"""
    k = sorted({m for _, r in l for m in r["monate"]})
    if not k:
        return []
    d, aus = date.fromisoformat(k[0] + "-01"), []
    while d.isoformat()[:7] <= k[-1]:
        s = d.isoformat()[:7]
        x = [r["monate"][s] for _, r in l if s in r["monate"]]
        aus.append((s, {a: fasse([y[a] for y in x]) for a in PUNKTE} | {"ruhe": sum(y["ruhe"] for y in x)}))
        d = (d + timedelta(32)).replace(day=1)
    return aus


def vergleich(sp, z):
    """Hinweise zum Preis der Wärme gegenüber der vorhandenen Heizung"""
    l, s = [], sp.P(sp.heute())["s_ap"]
    if not s or not z["heiz"]["strom"]:
        return l
    for n, p in waermepreise(sp)[:2]:
        l.append(f"Zum heutigen Preis kostet Wärme mit {T(n)} rund {de(p * 100, 1)} ct je kWh. Die Klimaanlage ist ab einem COP von {de(s / p, 1)} günstiger, im Zeitraum waren es geschätzt {de(cop(z['heiz']), 1)}.")
    return l


OHNE = "Leg zuerst unter Auswertungen, Klimaanlagen dein Gerät an."


async def a_uebersicht(en, von, bis):
    l = await alles(en, von, bis)
    if not l:
        return {"fehlt": OHNE}
    z, k = zusammen(l), []
    for a, n, u in (("heiz", "COP beim Heizen", "Wärme"), ("kuehl", "EER beim Kühlen", "Kälte")):
        if z[a]["strom"]:
            lo, hi = spanne(z[a])
            k += [[n, de(cop(z[a]), 1), f"geschätzt, Spanne {de(lo, 1)} bis {de(hi, 1)}"], [u, mit(z[a]["nutz"], "kWh"), f"aus {de(z[a]['strom'], 0)} kWh Strom"]]
    k.append(["Stromkosten", eur(z["heiz"]["eur"] + z["kuehl"]["eur"] + z["ruhe_eur"]), f"davon {eur(z['ruhe_eur'])} im Leerlauf" if z["ruhe_eur"] >= 0.01 else "zum Arbeitspreis"])
    if z["heiz"]["nutz"]:
        k.append(["Preis je kWh Wärme", f"{de(z['heiz']['eur'] / z['heiz']['nutz'] * 100, 1)} ct", "nur Strom, ohne Wartung und Anschaffung"])
    st = lambda x, f="nutz": de(cop(x, f), 1) if x["strom"] else "–"
    t = [[g["name"], mit(r["heiz"]["strom"] + r["kuehl"]["strom"] + r["ruhe"], "kWh"), mit(r["heiz"]["nutz"], "kWh"), st(r["heiz"]), mit(r["kuehl"]["nutz"], "kWh"), st(r["kuehl"]), eur(r["heiz"]["eur"] + r["kuehl"]["eur"] + r["ruhe_eur"])] for g, r in l]
    m = monate(l, von, bis)
    farben = (("Wärme", 2, "heiz", "nutz"), ("Kälte", 1, "kuehl", "nutz"))
    dia = {"einheit": "kWh", "keys": [x for x, _ in m], "reihen": [[n, f, [round(y[a][w], 1) for _, y in m]] for n, f, a, w in farben if z[a]["strom"]]}
    return {"karten": k, "hinweise": [*vergleich(en.sp, z), *(x for g, r in l for x in hinweise(en.sp, g, r)), *WEG], "tabelle": {"spalten": [3, 1, 2, 1, 2, 1, 2], "kopf": ["Gerät", "Strom", "Wärme", "COP", "Kälte", "EER", "Kosten"], "zeilen": t}, "diagramm": dia if dia["reihen"] and dia["keys"] else None}


async def a_temperatur(en, von, bis):
    l = await alles(en, von, bis)
    if not l:
        return {"fehlt": OHNE}
    z = []
    for a, n in (("heiz", "Heizen"), ("kuehl", "Kühlen")):
        for i, (_, _, t) in enumerate(KLASSEN[a]):
            x = fasse([r["klassen"][a][i] for _, r in l])
            if x["h"]:
                lo, hi = spanne(x)
                z.append([T(n), T(t), de(x["h"], 0), mit(x["strom"], "kWh"), mit(x["nutz"], "kWh"), de(cop(x), 1), f"{de(lo, 1)} bis {de(hi, 1)}"])
    if not z:
        return {"fehlt": "Im Zeitraum lief keine Klimaanlage mit vollständigen Angaben."}
    hin = ["Alle Geräte zusammen. Das obere Ende der Spanne entspricht dem Datenblatt, umgerechnet auf deine Temperaturen und die gemessene Leistung."]
    return {"karten": [], "hinweise": hin, "tabelle": {"spalten": [2, 2, 1, 2, 2, 1, 2], "kopf": ["Betriebsart", "Außen", "Stunden", "Strom", "Geliefert", "COP", "Spanne"], "zeilen": z}}


async def a_monate(en, von, bis):
    l = await alles(en, von, bis)
    if not l:
        return {"fehlt": OHNE}
    st = lambda x: de(cop(x), 1) if x["strom"] else "–"
    z = [[m, mit(x["heiz"]["strom"], "kWh"), mit(x["heiz"]["nutz"], "kWh"), st(x["heiz"]), mit(x["kuehl"]["strom"], "kWh"), mit(x["kuehl"]["nutz"], "kWh"), st(x["kuehl"]), mit(x["ruhe"], "kWh", 1)] for m, x in monate(l, von, bis)]
    if not z:
        return {"fehlt": "Für diesen Zeitraum gibt es keine Stundenwerte zum Strom."}
    from form import marke
    return {"karten": [], "hinweise": [], "tabelle": {"spalten": [1, 2, 2, 1, 2, 2, 1, 1], "kopf": ["Monat", "Heizstrom", "Wärme", "COP", "Kühlstrom", "Kälte", "EER", "Leerlauf"], "zeilen": [[marke(x[0], True), *x[1:]] for x in z]}}


# ---------- Oberfläche ----------
def _kurz(z):
    if not z["strom"]:
        return None
    lo, hi = spanne(z)
    return {"strom": round(z["strom"], 1), "nutz": round(z["nutz"], 1), "cop": round(cop(z), 2), "von": round(lo, 2), "bis": round(hi, 2), "eur": round(z["eur"], 2), "h": z["h"]}


async def seite(en, von, bis):
    sp = en.sp
    l = await alles(en, von, bis)
    s, z = await sensoren(sp), zusammen(l)
    name = {x["id"]: x["name"] for v in ("strom", "temperatur") for x in s[v]}
    m = monate(l, von, bis)
    karten = [{"geraet": g, "heiz": _kurz(r["heiz"]), "kuehl": _kurz(r["kuehl"]), "ruhe": round(r["ruhe"], 1), "ruhe_eur": round(r["ruhe_eur"], 2), "kosten": round(r["heiz"]["eur"] + r["kuehl"]["eur"] + r["ruhe_eur"], 2), "hinweise": hinweise(sp, g, r), "ab": r["ab"].isoformat() if r["ab"] else "", "klassen": {a: [{"name": KLASSEN[a][i][2], **k} for i, x in enumerate(r["klassen"][a]) if (k := _kurz(x))] for a in PUNKTE}} for g, r in l]
    return {"geraete": karten, "gesamt": {a: _kurz(z[a]) for a in PUNKTE} | {"ruhe": round(z["ruhe"], 1), "kosten": round(z["heiz"]["eur"] + z["kuehl"]["eur"] + z["ruhe_eur"], 2), "waermepreis": round(z["heiz"]["eur"] / z["heiz"]["nutz"] * 100, 1) if z["heiz"]["nutz"] else None}, "monate": [{"key": k, "waerme": round(x["heiz"]["nutz"], 1), "kaelte": round(x["kuehl"]["nutz"], 1), "cop": round(cop(x["heiz"]), 2) if x["heiz"]["strom"] else None, "eer": round(cop(x["kuehl"]), 2) if x["kuehl"]["strom"] else None} for k, x in m],
            "sensoren": s, "namen": name, "hinweise": vergleich(sp, z), "weg": WEG, "vorgabe": pruefe({}), "max": MAX, "zuhause": bool(sp.e.get("zuhause"))}
