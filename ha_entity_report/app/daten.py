"""Rechenkern: Tageswerte aus der Langzeitstatistik, Tarife je Tag, Vergleiche und Hochrechnung.

Alles wird je Tag gerechnet und danach zu Monaten oder Zeiträumen summiert. Oberfläche, PDF und Excel
benutzen dieselbe Funktion `auswertung`, damit überall dieselben Zahlen stehen.
"""
import asyncio
import copy
import json
import logging
import os
import pathlib
import time
from calendar import monthrange
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import ha

log = logging.getLogger("auswertungen")
DATEN = pathlib.Path(os.environ.get("DATA_DIR", "/data"))
MON = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"]

# Von manchen Geräten gibt es mehrere: Solarzähler, Speicher, Heizlüfter
PV = ("pv", "pv2", "pv3")
AKKU = tuple(f"akku{i}" for i in range(1, 7))
OFEN = tuple(f"ofen{i}" for i in range(1, 7))
VORGABE = {
    "quellen": {q: "" for q in ("strom", "strom_nt", "einspeisung", "einspeisung2", *PV, *(f"{a}_{x}" for a in AKKU for x in ("ein", "aus")), "pkw", "auto_aus", "wasser", "gas", "garten", "km", "temperatur", "temperatur2", "wp_strom", "wp_waerme", *OFEN, "oel", "fluessig", "pellets", "fern")},
    # Besonderheiten aus „Mein Zuhause“: Auto ist kein Firmenwagen, Anlage speist nichts ein, Hoch- und Niedertarif, Auto gibt Strom zurück
    "optionen": {"privat": False, "null": False, "htnt": False, "rueck": False},
    # Angaben zu den Anlagen: Leistung, Kosten, Datum. akku1_dc: lädt direkt aus den Modulen, der Solarzähler sitzt dahinter
    "anlage": {"kwp": None, "kosten": None, "foerderung": None, "laufend": None, "start": "", "akku_kwh": None, "akku_kosten": None, "akku_start": "", **{f"{a}_dc": False for a in AKKU}},
    "frueher": [],
    "auto": {"monat": False, "jahr": False, "pdf": True, "xlsx": True, "bereiche": ["strom", "gas", "wasser", "pkw"], "melden": True},
    "zuletzt": {},
}
# Preisfeld: (Helfer aktuell, Helfer neu, Gruppe, Name, Einheit)
PREISE = {
    "s_ap": ("input_number.strompreis_aktuell", "input_number.nk_strom_arbeitspreis_neu", "strom", "Arbeitspreis", "€/kWh"),
    "s_nt": ("input_number.hr_strom_niedertarif", None, "strom", "Arbeitspreis Niedertarif", "€/kWh"),
    "s_gp": ("input_number.nk_strom_grundpreis", "input_number.nk_strom_grundpreis_neu", "strom", "Grundpreis", "€/Monat"),
    "g_ap": ("input_number.nk_gas_arbeitspreis", "input_number.nk_gas_arbeitspreis_neu", "gas", "Arbeitspreis", "€/kWh"),
    "g_gp": ("input_number.nk_gas_grundpreis", "input_number.nk_gas_grundpreis_neu", "gas", "Grundpreis", "€/Monat"),
    "g_bw": ("input_number.nk_gas_brennwert", None, "gas", "Brennwert", "kWh/m³"),
    "g_zz": ("input_number.nk_gas_zustandszahl", None, "gas", "Zustandszahl", ""),
    "w_ap": ("input_number.nk_wasser_preis", "input_number.nk_wasser_preis_neu", "wasser", "Frischwasser", "€/m³"),
    "w_gp": ("input_number.nk_wasser_grundpreis", "input_number.nk_wasser_grundpreis_neu", "wasser", "Frischwasser-Grundpreis", "€/Monat"),
    "a_ap": ("input_number.nk_abwasser_preis", "input_number.nk_abwasser_preis_neu", "wasser", "Abwasser", "€/m³"),
    "a_gp": ("input_number.nk_abwasser_grundpreis", "input_number.nk_abwasser_grundpreis_neu", "wasser", "Abwasser-Grundpreis", "€/Monat"),
    "p_ap": ("input_number.nk_pkw_erstattungspreis", None, "pkw", "Erstattungspreis", "€/kWh"),
    "e_ap": ("input_number.hr_einspeiseverguetung", None, "pv", "Einspeisevergütung", "€/kWh"),
    "h_ap": ("input_number.hr_waermepumpe_arbeitspreis", None, "wp", "Eigener Stromtarif, Arbeitspreis", "€/kWh"),
    "h_gp": ("input_number.hr_waermepumpe_grundpreis", None, "wp", "Eigener Stromtarif, Grundpreis", "€/Monat"),
    "o_ap": ("input_number.hr_heizoel_preis", None, "oel", "Heizöl", "€/L"),
    "o_hw": ("input_number.hr_heizoel_heizwert", None, "oel", "Heizwert", "kWh/L"),
    "t_ap": ("input_number.hr_fluessiggas_preis", None, "fluessig", "Flüssiggas", "€/L"),
    "t_hw": ("input_number.hr_fluessiggas_heizwert", None, "fluessig", "Heizwert", "kWh/L"),
    "l_ap": ("input_number.hr_pellets_preis", None, "pellets", "Pellets", "€/kg"),
    "l_hw": ("input_number.hr_pellets_heizwert", None, "pellets", "Heizwert", "kWh/kg"),
    "f_ap": ("input_number.hr_fernwaerme_arbeitspreis", None, "fern", "Arbeitspreis", "€/kWh"),
    "f_gp": ("input_number.hr_fernwaerme_grundpreis", None, "fern", "Grundpreis", "€/Monat"),
}
VORPREIS = {"g_bw": 10, "g_zz": 1, "o_hw": 10, "t_hw": 6.57, "l_hw": 4.8}
AB = {g: f"input_datetime.nk_{g}_aenderung_ab" for g in ("strom", "gas", "wasser")}
ENDE = {g: f"input_datetime.nk_{g}_vertragsende" for g in ("strom", "gas", "wasser")}
ABSCHLAG = {g: f"input_number.nk_{g}_abschlag" for g in ("strom", "gas", "wasser")}
TEXTE = {k: f"input_text.nk_pkw_{k}" for k in ("kennzeichen", "ladepunkt_strasse", "ladepunkt_ort", "bestaetigung", "untertitel")}

# Welche Zähler braucht ein Feld? Danach richtet sich, ab wann verglichen werden darf.
BRAUCHT = {
    "strom_kwh": ["strom"], "haus_kwh": ["strom", "pkw"], "pkw_kwh": ["pkw"], "pv_kwh": ["pv"], "einsp_kwh": ["einspeisung"], "eigen_kwh": ["pv", "einspeisung"],
    "wasser_m3": ["wasser"], "garten_m3": ["wasser", "garten"], "garten_eur": ["wasser", "garten"], "gas_m3": ["gas"], "gas_kwh": ["gas"], "hgt": ["temperatur"], "km": ["km"],
    "strom_eur": ["strom"], "haus_eur": ["strom", "pkw"], "pkw_eur": ["pkw"], "erst_eur": ["pkw"], "eigen_eur": ["pv", "einspeisung"], "fw_eur": ["wasser"], "aw_eur": ["wasser"],
    "wasser_eur": ["wasser"], "gas_eur": ["gas"], "summe_eur": ["strom", "wasser", "gas"], "netto_eur": ["strom", "wasser", "gas"],
    "last_kwh": ["strom", "pv"], "einsp_eur": ["einspeisung"], "solar_eur": ["pv", "einspeisung"], "akku_ein": ["akku1_ein"], "akku_aus": ["akku1_aus"],
    "wp_kwh": ["wp_strom"], "wp_waerme": ["wp_waerme"], "wp_eur": ["wp_strom"], "ofen_kwh": ["ofen1"], "ofen_eur": ["ofen1"], "oel_l": ["oel"], "oel_kwh": ["oel"], "oel_eur": ["oel"], "flu_l": ["fluessig"], "flu_kwh": ["fluessig"], "flu_eur": ["fluessig"], "auto_ein": ["pkw"], "auto_aus": ["auto_aus"], "ht_kwh": ["strom"], "nt_kwh": ["strom_nt"], "pel_kg": ["pellets"], "pel_kwh": ["pellets"], "pel_eur": ["pellets"], "fern_kwh": ["fern"], "fern_eur": ["fern"],
    "heiz_kwh": ["gas", "wp_waerme", "ofen1", "oel", "fluessig", "pellets", "fern"], "heiz_eur": ["gas", "wp_strom", "ofen1", "oel", "fluessig", "pellets", "fern"],
}
# Verhältnisse werden aus den Summen gerechnet, nie selbst aufsummiert: (Zähler, Nenner, Faktor)
QUOTEN = {"autarkie": ("eigen_kwh", "last_kwh", 100), "eigenquote": ("eigen_kwh", "pv_kwh", 100), "akku_eta": ("akku_aus", "akku_ein", 100), "jaz": ("wp_waerme", "wp_kwh", 1)}
VERHAELTNIS = ("kwh_hgt", *QUOTEN)
ZAEHLER = {"strom": "Strom", "pkw": "Ladestrom", "wasser": "Wasser", "gas": "Gas"}


# Was beim ersten Start abgefragt wird: Thema -> Messgeräte, die dazu gehören
HEIZ = {"gas": ["gas"], "wp": ["wp_strom", "wp_waerme"], "ofen": list(OFEN), "oel": ["oel"], "fluessig": ["fluessig"], "pellets": ["pellets"], "fern": ["fern"]}
THEMEN = {"strom": ["strom", "strom_nt"], "wasser": ["wasser", "garten"], **{k: [*v, "temperatur", "temperatur2"] for k, v in HEIZ.items()}, "pkw": ["pkw", "km", "auto_aus"], "pv": [*PV, "einspeisung", "einspeisung2", "strom", "strom_nt"], "akku": [f"{a}_{x}" for a in AKKU for x in ("ein", "aus")],
          "klima": [], "split": [], "mieter": [], "kosten": [], "betrieb": [], "zaehler": []}
WEG = {"strom": ["strom_kwh", "strom_eur", "haus_kwh", "haus_eur", "ht_kwh", "nt_kwh"], "gas": ["gas_m3", "gas_kwh", "gas_eur", "kwh_hgt"], "wasser": ["wasser_m3", "wasser_eur", "fw_eur", "aw_eur", "garten_m3", "garten_eur"],
       "pkw": ["pkw_kwh", "pkw_eur", "erst_eur", "km", "auto_ein", "auto_aus"], "pv": ["pv_kwh", "einsp_kwh", "eigen_kwh", "eigen_eur", "einsp_eur", "solar_eur", "last_kwh", "autarkie", "eigenquote"], "akku": ["akku_ein", "akku_aus", "akku_eta"],
       "wp": ["wp_kwh", "wp_waerme", "wp_eur", "jaz"], "ofen": ["ofen_kwh", "ofen_eur"], "oel": ["oel_l", "oel_kwh", "oel_eur"], "fluessig": ["flu_l", "flu_kwh", "flu_eur"], "pellets": ["pel_kg", "pel_kwh", "pel_eur"], "fern": ["fern_kwh", "fern_eur"]}


def lade_einstellungen():
    e = json.loads(json.dumps(VORGABE))
    try:
        da = json.loads((DATEN / "einstellungen.json").read_text("utf-8"))
        for k, v in da.items():
            e[k] = {**e[k], **v} if isinstance(e.get(k), dict) and isinstance(v, dict) else v
    except (OSError, ValueError):
        pass
    return e


def sichere_einstellungen(e):
    DATEN.mkdir(parents=True, exist_ok=True)
    neu = DATEN / "einstellungen.neu"
    neu.write_text(json.dumps(e, ensure_ascii=False, indent=2), "utf-8")
    neu.replace(DATEN / "einstellungen.json")


def vorjahr(d):
    try:
        return d.replace(year=d.year - 1)
    except ValueError:
        return d.replace(year=d.year - 1, day=28)


def tage(von, bis):
    return [von + timedelta(i) for i in range((bis - von).days + 1)]


def zahl(s, d=None):
    try:
        v = float(s)
        return v if v == v and abs(v) != float("inf") else d
    except (TypeError, ValueError):
        return d


def datum(s):
    try:
        d = date.fromisoformat(str(s)[:10])
        return d if d.year > 1970 else None
    except ValueError:
        return None


class Preise:
    """Gültiger Preis je Tag: frühere Tarife (bis Datum), dann der aktuelle, ab Stichtag der neue."""

    def __init__(self, S, frueher, tank=None):
        self.S, self.tank = S, tank or {}  # Mischpreise aus den Tankfüllungen gehen vor
        self.jetzt = {f: zahl(S.get(p[0], {}).get("state"), VORPREIS.get(f, 0.0)) for f, p in PREISE.items()}
        self.ab = {g: datum(S.get(i, {}).get("state")) for g, i in AB.items()}
        self.neu = {}
        for f, (_, n, g, _, _) in PREISE.items():
            v = zahl(S.get(n, {}).get("state"), 0) if n else 0
            if v and v > 0 and self.ab.get(g):
                self.neu[f] = v
        self.alt = {}
        for e in frueher:
            if datum(e.get("bis")):
                self.alt.setdefault(e["gruppe"], []).append((datum(e["bis"]), e["werte"]))
        for l in self.alt.values():
            l.sort(key=lambda x: x[0])
        self._m = {}

    def __call__(self, d):
        if d not in self._m:
            p = dict(self.jetzt)
            for f, v in self.neu.items():
                if d >= self.ab[PREISE[f][2]]:
                    p[f] = v
            # Ohne eigenen Erstattungspreis gilt der Strom-Arbeitspreis des Tages
            for g, l in self.alt.items():
                treffer = next((w for b, w in l if b >= d), None)
                if treffer:
                    p.update({f: float(v) for f, v in treffer.items() if f in p and v not in (None, "")})
            for f, l in self.tank.items():
                p[f] = next((v for ab, v in reversed(l) if ab <= d), l[0][1])
            p["p_ap"] = p["p_ap"] or p["s_ap"]
            self._m[d] = p
        return self._m[d]


def tageswert(d, q, P, erst, dc=(), opt=None):
    """Mengen und Kosten eines Tages. q: Rohwerte, erst: erster Messtag je Zähler."""
    p, n = P(d), monthrange(d.year, d.month)[1]
    aktiv = lambda z: z in erst and d >= erst[z]
    r = {}
    opt = opt or {}
    su = lambda l: None if all(q.get(x) is None for x in l) else sum(q.get(x) or 0 for x in l)
    s, k, w, g, nt, rueck = su(("strom", "strom_nt")), q.get("pkw"), q.get("wasser"), q.get("gas"), q.get("strom_nt"), q.get("auto_aus")
    if nt is not None:
        r["ht_kwh"], r["nt_kwh"] = q.get("strom") or 0, nt
    if rueck is not None:  # Was das Auto ins Haus zurückgibt, ist kein Ladestrom fürs Fahren
        r["auto_ein"], r["auto_aus"] = k or 0, rueck
        k = (k or 0) - rueck
    pv, ein, aus, einsp = su(PV), su([f"{a}_ein" for a in AKKU]), su([f"{a}_aus" for a in AKKU]), su(("einspeisung", "einspeisung2"))
    if einsp is None and opt.get("null"):
        einsp = 0.0
    r["strom_kwh"], r["pkw_kwh"], r["wasser_m3"], r["gas_m3"], r["pv_kwh"], r["einsp_kwh"], r["km"] = s, k, w, g, q.get("pv"), None if opt.get("null") and not einsp else einsp, q.get("km")
    r["akku_ein"], r["akku_aus"] = ein, aus
    if pv is not None:  # Speicher vor dem Wechselrichter: Was hineingeht, sieht der Solarzähler nicht, was herauskommt, schon
        r["pv_kwh"] = max(0.0, pv + sum((q.get(f"{a}_ein") or 0) - (q.get(f"{a}_aus") or 0) for a in dc))
    if s is not None:
        r["haus_kwh"] = s - (k or 0)
    if g is not None:
        r["gas_kwh"] = g * p["g_bw"] * p["g_zz"]
    if pv is not None and einsp is not None:
        netz = [a for a in AKKU if a not in dc and (q.get(f"{a}_ein") is not None or q.get(f"{a}_aus") is not None)]
        e = pv - einsp + sum((q.get(f"{a}_aus") or 0) - (q.get(f"{a}_ein") or 0) for a in netz)
        r["eigen_kwh"] = e if netz else max(0.0, e)
        r["eigen_eur"], r["einsp_eur"] = r["eigen_kwh"] * p["s_ap"], einsp * p["e_ap"]
        r["solar_eur"] = r["eigen_eur"] + r["einsp_eur"]
        if s is not None:
            r["last_kwh"] = max(0.0, s + r["eigen_kwh"])
    t = q.get("temperatur")
    if t is not None:
        r["hgt"] = 20 - t if t < 15 else 0.0
    if aktiv("strom"):
        r["strom_eur"] = ((s or 0) - (nt or 0)) * p["s_ap"] + (nt or 0) * (p["s_nt"] or p["s_ap"]) + p["s_gp"] / n
        r["haus_eur"] = r["strom_eur"] - (k or 0) * p["s_ap"]
    if k is not None:
        r["pkw_eur"] = k * p["s_ap"]
        if not opt.get("privat"):
            r["erst_eur"] = k * p["p_ap"]
    if aktiv("wasser"):
        r["fw_eur"] = (w or 0) * p["w_ap"] + p["w_gp"] / n
        # Gartenwasser läuft nicht in den Kanal
        ga = q.get("abzug") or 0
        if q.get("garten") is not None:
            r["garten_m3"], r["garten_eur"] = q["garten"], ga * p["a_ap"]
        r["aw_eur"] = ((w or 0) - ga) * p["a_ap"] + p["a_gp"] / n
        r["wasser_eur"] = r["fw_eur"] + r["aw_eur"]
    if aktiv("gas"):
        r["gas_eur"] = (r.get("gas_kwh") or 0) * p["g_ap"] + p["g_gp"] / n
    if q.get("wp_strom") is not None:
        r["wp_kwh"], r["wp_eur"] = q["wp_strom"], q["wp_strom"] * (p["h_ap"] or p["s_ap"]) + p["h_gp"] / n
    r["wp_waerme"] = q.get("wp_waerme")
    r["ofen_kwh"] = su(OFEN)
    if r["ofen_kwh"] is not None:
        r["ofen_eur"] = r["ofen_kwh"] * p["s_ap"]
    for z, m, kwh, eur, ap, hw in (("oel", "oel_l", "oel_kwh", "oel_eur", "o_ap", "o_hw"), ("fluessig", "flu_l", "flu_kwh", "flu_eur", "t_ap", "t_hw"), ("pellets", "pel_kg", "pel_kwh", "pel_eur", "l_ap", "l_hw")):
        if q.get(z) is not None:
            r[m], r[kwh], r[eur] = q[z], q[z] * p[hw], q[z] * p[ap]
    if aktiv("fern"):
        r["fern_kwh"], r["fern_eur"] = q.get("fern") or 0, (q.get("fern") or 0) * p["f_ap"] + p["f_gp"] / n
    for f, l in (("heiz_kwh", ("gas_kwh", "wp_waerme", "ofen_kwh", "oel_kwh", "flu_kwh", "pel_kwh", "fern_kwh")), ("heiz_eur", ("gas_eur", "wp_eur", "ofen_eur", "oel_eur", "flu_eur", "pel_eur", "fern_eur"))):
        if any(r.get(x) is not None for x in l):
            r[f] = sum(r.get(x) or 0 for x in l)
    # Strom für Wärmepumpe und Öfen steckt schon im Netzbezug, außer die Wärmepumpe hat einen eigenen Tarif und Zähler
    teile = [r[f] for f in ("strom_eur", "wasser_eur", "gas_eur", "oel_eur", "flu_eur", "pel_eur", "fern_eur", *(["wp_eur"] if p["h_ap"] else [])) if f in r]
    if teile:
        r["summe_eur"] = sum(teile)
        r["netto_eur"] = r["summe_eur"] - (r.get("erst_eur") or 0)
    return {f: v for f, v in r.items() if v is not None}


def summe(satz, tl):
    aus = {}
    for d in tl:
        for f, v in satz.get(d, {}).items():
            aus[f] = aus.get(f, 0) + v
    # Heizgradtage zählen nur, wenn fast jeder Tag eine Temperatur hat
    n = sum(1 for d in tl if "hgt" in satz.get(d, {}))
    if n < 0.9 * len(tl):
        aus.pop("hgt", None)
    if aus.get("hgt", 0) >= 30 and aus.get("gas_kwh"):
        aus["kwh_hgt"] = aus["gas_kwh"] / aus["hgt"]
    for f, (z, m, k) in QUOTEN.items():
        l = [satz[d] for d in tl if m in satz.get(d, {}) and z in satz[d]]
        unten = sum(x[m] for x in l)
        if unten > 0.05:
            aus[f] = sum(x[z] for x in l) / unten * k
            if f in ("autarkie", "eigenquote"):
                aus[f] = min(100.0, max(0.0, aus[f]))
    return aus


def summe_von(satz, tl, f):
    """Wie summe, aber nur ein Feld. Fehlt es, kommt None"""
    if f in QUOTEN or f == "kwh_hgt":
        braucht = QUOTEN[f][:2] if f in QUOTEN else ("hgt", "gas_kwh")
        return summe({d: {x: satz[d][x] for x in braucht if x in satz[d]} for d in tl if d in satz}, tl).get(f)
    l = [s[f] for d in tl if (s := satz.get(d)) and f in s]
    return sum(l) if l and (f != "hgt" or len(l) >= 0.9 * len(tl)) else None


class Speicher:
    """Hält Tageswerte und Zustände vor und holt nur das Neue nach."""

    def __init__(self):
        self.e = lade_einstellungen()
        self.roh, self.stand, self.voll, self.S, self.tz, self.staende = {}, 0, 0, {}, ZoneInfo("Europe/Berlin"), {}
        self.sperre = asyncio.Lock()
        self.ha_sprache = ""
        self.quellen_stand = None
        self.fassung, self.gemerkt, self.nachholen = 0, {}, None

    def heute(self):
        fest = os.environ.get("HEUTE")
        return date.fromisoformat(fest) if fest else datetime.now(self.tz).date()

    def aktiv(self, thema):
        """Ausgewähltes Thema. Ohne Auswahl gilt alles, so bleibt eine ältere Einrichtung, wie sie war."""
        t = self.e.get("themen")
        return t is None or thema in t

    def dc(self):
        return [a for a in AKKU if self.e["anlage"].get(f"{a}_dc")]

    def quellen(self):
        ja = {z for t, l in THEMEN.items() if self.aktiv(t) for z in l}
        o = self.e["optionen"]
        ja -= {k for k, f in (("strom_nt", "htnt"), ("auto_aus", "rueck")) if not o[f]} | ({"einspeisung", "einspeisung2"} if o["null"] else set())
        return {k: v for k, v in self.e["quellen"].items() if v and k in ja}

    def weg(self):
        """Werte, die nicht ausgewählt sind und deshalb nirgends auftauchen sollen"""
        return [f for t, l in WEG.items() if not self.aktiv(t) for f in l] + (["erst_eur"] if self.e["optionen"]["privat"] and self.aktiv("pkw") else []) + ([] if any(self.aktiv(t) for t in HEIZ) else ["hgt", "heiz_kwh", "heiz_eur"])

    def frisch(self):
        return time.time() - self.stand < 300 and self.quellen() == self.quellen_stand

    async def lade(self, neu=False):
        if not neu and self.frisch():  # nicht auf eine laufende Aktualisierung warten
            return
        async with self.sperre:
            if not neu and self.frisch():
                return
            if neu:
                ha.vergiss()
            q = self.quellen()
            jetzt = time.time()
            # Ein paar Tage nachzuholen geht schnell. Der ganze Verlauf wird nur sofort gelesen, wenn es nicht anders geht
            ganz = neu or q != self.quellen_stand or not self.voll or jetzt - self.stand > 2 * 86400
            konf = (await ha.frage({"type": "get_config"}))[0]
            self.ha_sprache = konf.get("language") or "de"
            self.tz = ZoneInfo(konf.get("time_zone") or "Europe/Berlin")
            *stat, zust = await ha.frage(*self.abfrage(q, date(2000, 1, 1) if ganz else self.heute() - timedelta(3)), {"type": "get_states"})
            self.roh, self.staende = self.lies_tage(q, stat[0] if stat else {}, {} if ganz else self.roh, {} if ganz else self.staende)
            self.S, self.quellen_stand = {s["entity_id"]: s for s in zust}, q
            self.ergaenze()
            self.stand = jetzt
            if ganz:
                self.voll = jetzt
            self.rechne()
            if jetzt - self.voll > 6 * 3600 and (not self.nachholen or self.nachholen.done()):
                self.nachholen = asyncio.create_task(self.hole_ganz(q, self.voll))

    def abfrage(self, q, start):
        """Ohne zugeordnete Messgeräte gibt es nichts abzufragen, Home Assistant lehnt leere Listen ab"""
        return [{"type": "recorder/statistics_during_period", "start_time": datetime(start.year, start.month, start.day, tzinfo=self.tz).isoformat(),
                 "statistic_ids": sorted(set(q.values())), "period": "day", "types": ["change", "state", "mean"],
                 "units": {"energy": "kWh", "volume": "m³", "distance": "km", "temperature": "°C"}}] if q else []

    def lies_tage(self, q, stat, roh, staende):
        for name, sid in q.items():
            z = roh.setdefault(name, {})
            st = staende.setdefault(name, {})
            for r in stat.get(sid, []):
                d = (datetime.fromtimestamp(r["start"] / 1000, self.tz) + timedelta(hours=12)).date()
                if name in ("oel", "fluessig") and r.get("change") is not None and self.e.get(f"{name}_m3"):
                    r = {**r, "change": r["change"] * 1000}  # Home Assistant liefert Volumen in m³
                v = r.get("mean") if name.startswith("temperatur") else r.get("change")
                if r.get("state") is not None:
                    st[d] = r["state"]
                # Zählersprünge (neu angelernter Zähler, zurückgesetzter Kilometerstand) sind kein Verbrauch
                if v is None or (not name.startswith("temperatur") and v < 0) or (name == "km" and v > 2500):
                    continue
                z[d] = v
        return roh, staende

    async def hole_ganz(self, q, voll):
        """Alle sechs Stunden den ganzen Verlauf neu lesen, im Hintergrund: Ältere Werte können sich in Home Assistant ändern"""
        beginn = time.time()
        try:
            stat = await ha.frage(*self.abfrage(q, date(2000, 1, 1)))
            async with self.sperre:
                if self.voll != voll or q != self.quellen() or q != self.quellen_stand:
                    return  # inzwischen hat sich etwas geändert, dann gilt das Neuere
                self.roh, self.staende = self.lies_tage(q, stat[0] if stat else {}, {}, {})
                self.voll = beginn
                self.stand = min(self.stand, beginn)
                self.rechne()
        except ha.HaFehler as e:
            log.warning("Verlauf konnte nicht aufgefrischt werden: %s", e)

    def ergaenze(self):
        """Wer die Helfer in Home Assistant nicht hat, speichert Preise und Angaben in der App"""
        eigen = self.e.setdefault("werte", {})
        for f, (i, n, _, name, _) in PREISE.items():
            for k in (i, n):
                if k and k not in self.S:
                    self.S[k] = {"entity_id": k, "state": str(eigen.get(k, VORPREIS.get(f, 0) if k == i else 0)), "attributes": {"friendly_name": name, "min": 0, "max": 100000}, "app": True}
        for i in ABSCHLAG.values():
            if i not in self.S:
                self.S[i] = {"entity_id": i, "state": str(eigen.get(i, 0)), "attributes": {"friendly_name": "Abschlag", "min": 0, "max": 100000}, "app": True}
        for i in (*AB.values(), *ENDE.values()):
            if i not in self.S:
                self.S[i] = {"entity_id": i, "state": str(eigen.get(i, "1970-01-01")), "attributes": {}, "app": True}
        for i in TEXTE.values():
            if i not in self.S:
                self.S[i] = {"entity_id": i, "state": str(eigen.get(i, "")), "attributes": {"max": 255}, "app": True}

    def rechne(self):
        self.fassung, self.gemerkt = self.fassung + 1, {}
        self.P = Preise(self.S, self.e["frueher"], self.zaehler.tankpreise(self.quellen()) if getattr(self, "zaehler", None) else None)
        t2 = self.roh.get("temperatur2", {})
        temp = {**t2, **self.roh.get("temperatur", {})}
        self.z = {k: v for k, v in self.roh.items() if not k.startswith("temperatur") and v}
        if temp:
            self.z["temperatur"] = temp
        self.erst = {k: min(v) for k, v in self.z.items()}
        anfang = min([v for k, v in self.erst.items() if k not in ("temperatur", "km")], default=self.heute())
        self.anfang = anfang
        # Von Hand abgelesenes Gartenwasser ist gleichmäßig verteilt und kann an einem Tag über dem
        # Wasserverbrauch liegen. Der Überschuss zählt dann an den folgenden Tagen.
        abzug, rest = {}, 0.0
        for d in sorted(set(self.z.get("garten", {})) | set(self.z.get("wasser", {}))):
            rest += self.z.get("garten", {}).get(d) or 0
            abzug[d] = max(0.0, min(rest, self.z.get("wasser", {}).get(d) or 0))
            rest -= abzug[d]
        self.abzug = abzug
        self.satz = {d: tageswert(d, {**{k: v.get(d) for k, v in self.z.items()}, "abzug": abzug.get(d)}, self.P, self.erst, self.dc(), self.e["optionen"]) for d in tage(anfang, self.heute())}

    # ---------- Auswertung ----------
    def gueltig_ab(self, feld, q):
        """Erster Tag, ab dem gueltig zutrifft, sonst None"""
        if feld in QUOTEN:
            l = [self.gueltig_ab(x, q) for x in QUOTEN[feld][:2]]
            return None if None in l else max(l)
        z = BRAUCHT.get(feld, [])
        if len(z) > 1:
            z = [x for x in z if x in q]
        return None if any(x not in self.erst for x in z) else max((self.erst[x] for x in z), default=date.min)

    def gueltig(self, feld, d):
        z = BRAUCHT.get(feld, [])
        if feld in QUOTEN:
            return all(self.gueltig(x, d) for x in QUOTEN[feld][:2])
        if len(z) > 1:  # Summen gelten auch, wenn es zum Beispiel kein Gas gibt
            z = [x for x in z if x in self.quellen()]
        return all(x in self.erst and d >= self.erst[x] for x in z)

    def auswertung(self, von, bis, stufe=None):
        """Ergebnis merken, bis neue Messwerte oder andere Einstellungen kommen. Jeder Aufrufer bekommt eine eigene Kopie."""
        k = (self.fassung, von, bis, stufe, self.heute(), json.dumps([self.quellen(), self.e.get("themen"), self.e["optionen"], self.dc(), [self.S.get(i, {}).get("state") for i in ABSCHLAG.values()]], default=str))
        if k not in self.gemerkt:
            while len(self.gemerkt) >= 40:
                self.gemerkt.pop(next(iter(self.gemerkt)))
            self.gemerkt[k] = self.werte_aus(von, bis, stufe)
        return copy.deepcopy(self.gemerkt[k])

    def werte_aus(self, von, bis, stufe=None):
        heute, q = self.heute(), self.quellen()
        ab = {f: self.gueltig_ab(f, q) for f in (*BRAUCHT, *VERHAELTNIS)}
        ende = min(bis, heute)
        stufe = stufe or ("tag" if (bis - von).days < 62 else "monat")
        alle = tage(von, bis)
        eimer = {}
        for d in alle:
            eimer.setdefault(d.isoformat() if stufe == "tag" else d.isoformat()[:7], []).append(d)
        keys = list(eimer)
        jetzt = [summe(self.satz, [d for d in eimer[k] if d <= ende]) for k in keys]
        frueher = []
        for k in keys:
            tl = [vorjahr(d) for d in eimer[k]]
            s = summe(self.satz, tl)
            frueher.append({f: v for f, v in s.items() if f not in ab or ab[f] and tl[0] >= ab[f]})
        felder = [*BRAUCHT, *VERHAELTNIS]
        reihe = lambda l: {f: [None if f not in s else round(s[f], 4) for s in l] for f in felder}
        ist = [d for d in alle if d <= ende]
        ges = summe(self.satz, ist)
        # Vergleich nur über Tage, für die es in beiden Jahren Messwerte gibt
        vgl = {}
        alt = {d: vorjahr(d) for d in ist}
        for f in BRAUCHT:
            gem = [d for d in ist if alt[d] >= ab[f]] if ab[f] else []
            if f == "km":  # Kilometerstand hat lange Lücken
                gem = gem if gem and all(vorjahr(d) in self.z["km"] or d not in self.z["km"] for d in gem) else []
            if not gem:
                continue
            a, b = summe_von(self.satz, gem, f), summe_von(self.satz, [alt[d] for d in gem], f)
            if a is not None and b is not None:
                vgl[f] = {"neu": round(a, 4), "alt": round(b, 4), "ab": gem[0].isoformat() if gem[0] != ist[0] else None}
        if ist and self.gueltig("gas_kwh", vorjahr(ist[0])):
            a, b = ges, summe(self.satz, [vorjahr(d) for d in ist])
            if "kwh_hgt" in a and "kwh_hgt" in b:
                vgl["kwh_hgt"] = {"neu": round(a["kwh_hgt"], 4), "alt": round(b["kwh_hgt"], 4), "ab": None}
        for f in QUOTEN:
            gem = [d for d in ist if alt[d] >= ab[f]] if ab[f] else []
            a, b = summe_von(self.satz, gem, f), summe_von(self.satz, [alt[d] for d in gem], f)
            if gem and a is not None and b is not None:
                vgl[f] = {"neu": round(a, 4), "alt": round(b, 4), "ab": gem[0].isoformat() if gem[0] != ist[0] else None}
        # Vormonat bzw. Zeitraum davor mit gleich vielen Tagen
        if von.day == 1 and bis == date(von.year, von.month, monthrange(von.year, von.month)[1]):
            vm = (von - timedelta(1)).replace(day=1)
            n = monthrange(vm.year, vm.month)[1]
            vor_t, vor_n = [d for d in tage(vm, vm.replace(day=n)) if ende == bis or d.day <= ende.day], MON[vm.month - 1]
        else:
            vor_t, vor_n = [], ""
        vor = {f: round(v, 4) for f, v in summe(self.satz, vor_t).items() if vor_t and f not in VERHAELTNIS and self.gueltig(f, vor_t[0])}
        # Hochrechnung: fehlende Tage wie im Vorjahr, sonst Mittel der letzten 28 Tage
        prog = None
        rest = [d for d in alle if d > heute]
        if rest and von <= heute:
            letzte = [d for d in tage(heute - timedelta(28), heute - timedelta(1))]
            def menge(z, d):
                w = self.z.get(z, {})
                if vorjahr(d) in w:
                    return w[vorjahr(d)]
                m = [w[x] for x in letzte if x in w]
                return sum(m) / len(m) if m else None
            kunst = {d: tageswert(d, {z: menge(z, d) for z in self.z if z not in ("km", "temperatur")}, self.P, self.erst, self.dc(), self.e["optionen"]) for d in rest}
            prog = summe({**self.satz, **kunst}, alle)
            prog = {f: round(v, 4) for f, v in prog.items() if f not in ("hgt", "km", *VERHAELTNIS)}
        luecken = []
        for z, n in ZAEHLER.items():
            if not self.aktiv(z):
                continue
            if z not in self.erst:
                luecken.append(f"{n}: keine Messwerte vorhanden")
                continue
            if ist and self.erst[z] > ist[0]:
                luecken.append(f"{n}: Messwerte erst ab {self.erst[z]:%d.%m.%Y}")
            fehl = [d for d in ist if d >= self.erst[z] and d < heute and d not in self.z[z]]
            if fehl:
                luecken.append(f"{n}: {len(fehl)} {'Tag' if len(fehl) == 1 else 'Tage'} ohne Messwert")
        return {"von": von.isoformat(), "bis": bis.isoformat(), "ende": ende.isoformat(), "laufend": bool(rest) and von <= heute, "stufe": stufe, "titel": zeitraum(von, bis), "keys": keys,
                "tage": [len([d for d in eimer[k] if d <= ende]) for k in keys], "werte": reihe(jetzt), "vorjahr": reihe(frueher),
                "summe": {f: round(v, 4) for f, v in ges.items()}, "vergleich": vgl, "vor": vor, "vorname": vor_n, "prognose": prog, "luecken": luecken, "weg": self.weg(),
                "abschlag": {g: (zahl(self.S.get(i, {}).get("state"), 0) or 0) for g, i in ABSCHLAG.items()}}

    def zaehlerstaende(self, d):
        aus = []
        for z, n, u in (("strom", "Strom, Netzbezug", "kWh"), ("einspeisung", "Strom, Einspeisung", "kWh"), ("pkw", "Ladestrom Firmenwagen", "kWh"), ("gas", "Gas", "m³"), ("wasser", "Wasser", "m³"), ("km", "Kilometerstand Firmenwagen", "km")):
            sid = self.quellen().get(z)
            if not sid:
                continue
            st = self.staende.get(z, {})
            tag = max((x for x in st if x <= d), default=None)
            name = (self.S.get(sid, {}).get("attributes") or {}).get("friendly_name", sid)
            if not sid.startswith("auswertungen:"):
                aus.append({"zaehler": z, "name": n, "geraet": name, "id": sid, "stand": st.get(tag), "tag": tag.isoformat() if tag else None, "einheit": u})
        for z in self.zaehler.l:
            a = [x for x in z["ablesungen"] if x["zeit"][:10] <= d.isoformat()]
            s = self.zaehler.zeige(z)
            aus.append({"zaehler": z["id"], "name": z["name"], "geraet": "von Hand abgelesen" + (f", Nr. {z['nummer']}" if z["nummer"] else ""), "id": z.get("entitaet") or "", "stand": (a[-1]["stand"] if a[-1].get("start") is None else a[-1]["start"]) if a else None, "tag": a[-1]["zeit"][:10] if a else None, "einheit": s["einheit"]})
        return aus

    def text(self, k):
        s = self.S.get(TEXTE[k], {}).get("state")
        return s if s not in (None, "unknown", "unavailable") else ""

    # ---------- Stromverbraucher ----------
    async def verbraucher(self, von, bis):
        prefs, ger, ent, ber = await ha.lies({"type": "energy/get_prefs"}, {"type": "config/device_registry/list"}, {"type": "config/entity_registry/list"}, {"type": "config/area_registry/list"})
        import topologie  # baut auf dieser Datei auf
        st = topologie.struktur(self, prefs)
        ids = [i for i in st if i[:2] != "v:"]
        if not ids:
            return {"geraete": [], "bereiche": []}
        stat = await topologie.werte(self, ids, von, bis)
        dev = {d["id"]: d for d in ger}
        en = {e["entity_id"]: e for e in ent}
        area = {a["area_id"]: a["name"] for a in ber}
        def bereich(i):
            e = en.get(i, {})
            return area.get(e.get("area_id") or dev.get(e.get("device_id"), {}).get("area_id")) or "Ohne Bereich"
        kwh = {i: sum(stat[i].values()) for i in ids}
        # Ein Zähler, hinter dem weitere sitzen, zählt nur mit dem Rest, der nicht schon einzeln gemessen ist
        rest, _ = topologie.rest(st, kwh)
        hat = {e for _, e in st.values() if e}
        name = {i: st[i][0] for i in st}
        g = [{"name": f"{name[i]}, Rest" if i in hat else name[i], "kwh": round(rest[i], 3), "bereich": bereich(i), "in": name.get(st[i][1])} for i in ids if rest[i] > max(0.0005, 0.01 * kwh[i] if i in hat else 0)]
        rest = {i: rest[i] for i in ids}
        b = {}
        for i, v in rest.items():
            b[bereich(i)] = b.get(bereich(i), 0) + max(0, v)
        return {"geraete": sorted(g, key=lambda x: -x["kwh"]), "bereiche": sorted(({"name": k, "kwh": round(v, 3)} for k, v in b.items() if v > 0.0005), key=lambda x: -x["kwh"])}


def zeitraum(von, bis):
    if von.month == 1 and von.day == 1 and bis == date(von.year, 12, 31):
        return str(von.year)
    if von.day == 1 and bis == date(von.year, von.month, monthrange(von.year, von.month)[1]):
        return f"{MON[von.month - 1]} {von.year}"
    return f"{von:%d.%m.%Y} bis {bis:%d.%m.%Y}"
