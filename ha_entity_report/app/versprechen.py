"""Versprechen-Check: Hält eine Modernisierung, was die Rechnung vorher versprochen hat?

Beim Merken friert die App die Prognose ein und sichert die Messwerte von vorher. Nach dem Umbau rechnet sie aus,
was die alte Anlage beim echten Wetter und zu den echten Preisen gekostet hätte, und stellt das den gemessenen Kosten gegenüber.
Das Versprechen wird auf dasselbe Wetter, dieselben Tage und dieselben Preise umgerechnet. Jede Messung hat eine Spanne."""
import json
import math
import secrets
from calendar import monthrange
from datetime import date, timedelta

import daten
import ha
import modern
from form import de, eur, mit
from modern import FELD, KALENDER, KESSEL, SZENARIEN, Falsch
from sprache import T, zahl_lesen

VORHER = 365      # So viele Tage vor dem Umbau dienen als Vergleich
PAUSE = 14        # Direkt vor dem Umbau läuft die alte Anlage oft nicht mehr normal
MIND_TAGE, MIND_HGT, MIND_BLOECKE, MIND_VOR = 28, 300, 8, 84
BRENN = {**FELD, "wp": "wp_kwh"}
STUFEN = tuple(SZENARIEN)
STATUS = {"geplant": "Gemerkt", "frueh": "Noch zu früh", "fehlt": "Messwerte fehlen", "besser": "Übertroffen", "gehalten": "Gehalten", "eher": "Wahrscheinlich gehalten", "offen": "Nicht eindeutig", "nicht": "Nicht gehalten"}
ZAEHLER = {"gas": "Gaszähler", "oel": "Öltank", "fluessig": "Flüssiggastank", "pellets": "Pelletsvorrat", "fern": "Wärmezähler", "ofen": "Stromzähler der Elektroheizung", "wp": "Stromzähler der Wärmepumpe"}


# ---------- Ablage ----------
def _datei(n="versprechen"):
    return daten.DATEN / f"{n}.json"


def lies(n="versprechen"):
    try:
        x = json.loads(_datei(n).read_text("utf-8"))
        return x if isinstance(x, list if n == "versprechen" else dict) else [] if n == "versprechen" else {}
    except (OSError, ValueError):
        return [] if n == "versprechen" else {}


def schreibe(x, n="versprechen"):
    daten.DATEN.mkdir(parents=True, exist_ok=True)
    neu = _datei(n).with_suffix(".neu")
    neu.write_text(json.dumps(x, ensure_ascii=False), "utf-8")
    neu.replace(_datei(n))


def hole(l, i):
    v = next((x for x in l if x["id"] == i), None)
    if not v:
        raise Falsch("Dieses Versprechen gibt es nicht mehr.")
    return v


# ---------- Prognose einfrieren ----------
def _monate(E, v, z):
    """Was Solaranlage und Speicher je Monat bringen sollen: [(weniger Netzbezug, mehr Einspeisung)] in kWh"""
    wpk = 0
    if v.get("wp"):
        jaz = max(1.8, E["jaz"] + (0.9 if v["wp"] == "erde" else 0) + z["jaz"])
        wpk = E["waerme_kwh"] * (E["eta"] + z["eta"]) / jaz
    e = modern.waermeprofil(E["ww"] / 100, E["temp"])[1]
    kwp, aus = v.get("kwp") or 0, []
    for m in range(1, 13):
        st = [i for i, (d, _) in enumerate(KALENDER) if d.month == m]
        netz, ueber, wp = [E["netz"][i] for i in st], [E["ueber"][i] for i in st], [e[i] * wpk for i in st]
        ohne = modern.strom(netz, ueber, [0.0] * len(st), wp, 0, {**z, "kwp": 0})
        mit_ = modern.strom(netz, ueber, [E["sonne"][i] * kwp * z["pv"] for i in st], wp, v.get("akku") or 0, {**z, "kwp": kwp})
        bezug = lambda r: r["haus_netz"] + r["wp_netz"]
        aus.append([round(bezug(ohne) - bezug(mit_), 1), round(mit_["einsp"] - ohne["einsp"], 1)])
    return aus


def mehrstrom(t):
    """Strombedarf je Wärme fürs Heizen bei t °C draußen, bezogen auf 5 °C. Wie in modern.waermeprofil"""
    return 1 / max(0.5, 1 + 0.025 * (t - 5))


WW_STROM = 1 / 0.85  # Warmwasser braucht höhere Temperaturen


def jahresmittel(E):
    """Die Arbeitszahl gilt fürs ganze Jahr. Mit diesem Mittel lässt sie sich auf einzelne kalte oder milde Tage umrechnen."""
    tm = [sum(E["temp"][i:i + 24]) / 24 for i in range(0, 8760, 24)]
    l = [(20 - t, t) for t in tm if t < 15]
    su = sum(x for x, _ in l)
    return round((1 - E["ww"] / 100) * (sum(x * mehrstrom(t) for x, t in l) / su if su else 1) + E["ww"] / 100 * WW_STROM, 4)


def prognose(E, v):
    """Die Annahmen der Rechnung als Mengen, nicht als Euro. So lassen sie sich später mit echtem Wetter und echten Preisen vergleichen."""
    p = {"s_ap": E["s_ap"], "e_ap": E["einsp"] / 100}
    art = E["heizart"]
    if v.get("wp"):
        extra = 0.9 if v["wp"] == "erde" else 0
        p["heiz"] = {"art": art, "methode": "wp", "preis": E["brenn_preis"] or E["s_ap"], "gp_weg": art == "gas" and not E["gas_bleibt"],
                     "faktor": {k: round((E["eta"] + z["eta"]) / max(1.8, E["jaz"] + extra + z["jaz"]), 4) for k, z in SZENARIEN.items()}, "jaz": round(E["jaz"] + extra, 2), "mittel": jahresmittel(E)}
    elif v.get("gas"):
        f = E["eta"] / max(E["eta"], KESSEL["brennwert"] if art != "pellets" else 0.85)
        p["heiz"] = {"art": art, "methode": "kessel", "preis": E["brenn_preis"], "faktor": {k: round(f, 4) for k in STUFEN}}
    elif v.get("spar_heiz"):
        s = v["spar_heiz"]
        p["heiz"] = {"art": art, "methode": "anteil", "preis": E["brenn_preis"] or E["s_ap"], "faktor": {k: round(1 - (s[z["name"]] if isinstance(s, dict) else s), 4) for k, z in SZENARIEN.items()}}
    if v.get("kwp") or v.get("akku"):
        p["solar"] = {"nur_akku": not v.get("kwp"), "bestand": sum(E["ueber"]) > 300, "monate": {k: _monate(E, v, z) for k, z in SZENARIEN.items()}}
    if v.get("spar_strom"):
        p["strom"] = {"kwh": v["spar_strom"]}
    return p


def _tag(t, heute=None):
    if t in (None, ""):
        return ""
    d = daten.datum(t)
    if not d or d.year < 2000 or d.year > 2100:
        raise Falsch("Bitte trag ein gültiges Datum ein.")
    return d.isoformat()


def _name(t):
    return str(t or "").strip()[:60]


async def merke(en, b, so):
    """Variante aus dem Rechner oder ein eigenes Versprechen, zum Beispiel aus einem Angebot"""
    sp, l = en.sp, lies()
    E, _, _, R = await modern.rechne(en, so)
    if b.get("variante"):
        x = next((x for x in R["varianten"] if x["id"] == b["variante"]), None)
        if not x:
            raise Falsch("Diese Maßnahme gibt es in der Rechnung nicht mehr. Lade die Seite neu.")
        p = prognose(E, x["v"])
        neu = {"variante": x["id"], "name": x["name"], "text": x["text"], "kosten": round(x["invest"] - x["zuschuss"]), "von_hand": False}
        alt = next((y for y in l if y["variante"] == x["id"] and not y["fertig"]), None)  # noch nicht umgesetzt: Prognose auffrischen statt verdoppeln
    else:
        heiz, strom = zahl_lesen(b.get("heiz")), zahl_lesen(b.get("strom"))
        for w, f, hi in ((heiz, b.get("heiz"), 90), (strom, b.get("strom"), 1e5)):
            if f not in (None, "") and (w is None or not 0 <= w <= hi):
                raise Falsch(f"„{f}“ passt hier nicht. Bitte prüf die Zahl.")
        if not heiz and not strom:
            raise Falsch("Trag ein, wie viel Heizenergie oder Strom du sparen sollst.")
        if heiz and E["heizart"] not in BRENN:
            raise Falsch("Wähl zuerst oben deine Heizung aus.")
        v = {"spar_heiz": (heiz or 0) / 100, "spar_strom": strom or 0}
        p = prognose({**E, "brenn_preis": E["brenn_preis"] or sp.P(sp.heute())["h_ap"] if E["heizart"] == "wp" else E["brenn_preis"]}, v)
        teile = [f"{de(heiz, 0 if heiz % 1 == 0 else 1)} % weniger Heizenergie" if heiz else "", f"{de(strom, 0)} kWh weniger Strom im Jahr" if strom else ""]
        neu = {"variante": "", "name": _name(b.get("name")) or "Eigene Maßnahme", "text": ", ".join(t for t in teile if t), "kosten": None, "von_hand": True}
        alt = None
    fertig = _tag(b.get("fertig"))
    v = {"id": alt["id"] if alt else secrets.token_hex(4), **neu, "am": sp.heute().isoformat(), "fertig": fertig, "prognose": p, "tage": alt["tage"] if alt else {}}
    sichere_tage(sp, v)
    schreibe([v if alt and x["id"] == alt["id"] else x for x in l] + ([] if alt else [v]))
    return v


def aendere(sp, i, b):
    l = lies()
    v = hole(l, i)
    if "fertig" in b:
        v["fertig"] = _tag(b["fertig"])
        sichere_tage(sp, v)
    if "name" in b and _name(b["name"]):
        v["name"] = _name(b["name"])
    if "gp_weg" in b and v["prognose"].get("heiz"):
        v["prognose"]["heiz"]["gp_weg"] = bool(b["gp_weg"])
    schreibe(l)


def loesche(i):
    l = lies()
    hole(l, i)
    schreibe([x for x in l if x["id"] != i])


# ---------- Messwerte von vorher sichern ----------
def werte(sp, d, art):
    """[Heizenergie, Heizgradtage, Haushaltsstrom, Eigenverbrauch, Einspeisung, Speicher ein, Speicher aus] eines Tages"""
    s = sp.satz.get(d)
    if not s:
        return None
    haus = s.get("last_kwh")
    if haus is None and not ("pv" in sp.erst and d >= sp.erst["pv"]):
        haus = s.get("strom_kwh")
    if haus is not None:
        haus -= (s.get("pkw_kwh") or 0) + (s.get("ofen_kwh") or 0) + (0 if sp.P(d)["h_ap"] else s.get("wp_kwh") or 0)
    l = [s.get(BRENN.get(art, "")), s.get("hgt"), haus, s.get("eigen_kwh"), s.get("einsp_kwh"), s.get("akku_ein"), s.get("akku_aus")]
    return None if all(x is None for x in l) else [None if x is None else round(x, 3) for x in l]


def _art(v):
    return (v["prognose"].get("heiz") or {}).get("art", "")


def sichere_tage(sp, v):
    """Wer die Heizung tauscht, nimmt oft auch den alten Zähler heraus. Deshalb behält die App die Werte von vorher selbst."""
    ende = min(date.fromisoformat(v["fertig"]), sp.heute()) if v["fertig"] else sp.heute()
    von, alt = ende - timedelta(VORHER), v["tage"]
    neu = {}
    for d in daten.tage(von, ende - timedelta(1)):
        k, w = d.isoformat(), werte(sp, d, _art(v))
        a = alt.get(k)
        if w or a:
            neu[k] = [x if x is not None else y for x, y in zip(w or [None] * 7, a or [None] * 7)]
    v["tage"] = neu
    return neu != alt


def merke_taeglich(sp):
    l = lies()
    if l and any([sichere_tage(sp, v) for v in l]):  # alle durchgehen, nicht beim ersten aufhören
        schreibe(l)


# ---------- Wetter ----------
async def lade_wetter(sp):
    """Tagesmittel der Außentemperatur, nur auf Knopfdruck. Der Standort geht auf rund einen Kilometer gerundet hinaus."""
    import sonne  # baut auf der Auswertung auf, die wiederum diese Datei kennt
    beginn = [date.fromisoformat(v["fertig"]) for v in lies() if v["fertig"]]
    if not beginn:
        raise Falsch("Trag zuerst ein, seit wann die Maßnahme fertig ist.")
    k = (await ha.frage({"type": "get_config"}))[0]
    if k.get("latitude") is None or k.get("longitude") is None:
        raise Falsch("In Home Assistant ist kein Standort eingetragen.")
    bis = sp.heute() - timedelta(2)
    r = await sonne.hole("https://archive-api.open-meteo.com/v1/archive", {"latitude": str(round(float(k["latitude"]), 2)), "longitude": str(round(float(k["longitude"]), 2)), "start_date": (min(min(beginn), bis) - timedelta(VORHER)).isoformat(), "end_date": bis.isoformat(), "daily": "temperature_2m_mean", "timezone": str(sp.tz)})
    try:
        t = {d: round(float(x), 1) for d, x in zip(r["daily"]["time"], r["daily"]["temperature_2m_mean"]) if x is not None}
    except (KeyError, TypeError, ValueError) as e:
        raise Falsch("Die Wetterdaten sind unvollständig. Versuch es später noch einmal.") from e
    if not t:
        raise Falsch("Die Wetterdaten sind unvollständig. Versuch es später noch einmal.")
    schreibe({"stand": sp.heute().isoformat(), "tage": t}, "versprechen_wetter")


hgt = lambda t: None if t is None else 20 - t if t < 15 else 0.0


# ---------- Vergleich ----------
def bloecke(tage):
    """Aus [(Tag, Heizenergie, Heizgradtage)] Abschnitte von mindestens einer Woche: (Tage, Energie je Tag, Gradtage je Tag).
    Von Hand abgelesene Zähler haben zwischen zwei Ablesungen jeden Tag denselben Wert. So ein Stück bleibt zusammen."""
    aus, l = [], []
    def fertig():
        if len(l) >= 7:
            aus.append((len(l), sum(x[1] for x in l) / len(l), sum(x[2] for x in l) / len(l)))
        l.clear()
    for x in tage:
        if l and (x[0] - l[-1][0]).days > 1:
            fertig()
        elif len(l) >= 7 and (x[1] == 0 or abs(x[1] - l[-1][1]) > 1e-3 * max(1e-9, abs(x[1]))):
            fertig()
        l.append(x)
    fertig()
    return aus


def gerade(B):
    """Heizenergie je Tag = Grundbedarf + Steigung mal Heizgradtage, gewichtet nach Länge der Abschnitte"""
    W = sum(n for n, _, _ in B)
    mx, my = sum(n * x for n, _, x in B) / W, sum(n * y for n, y, _ in B) / W
    sxx = sum(n * (x - mx) ** 2 for n, _, x in B)
    b = sum(n * (x - mx) * (y - my) for n, y, x in B) / sxx if sxx > 1e-9 else 0.0
    a = my - b * mx
    if a < 0:  # Ohne Warmwasser darf der Grundbedarf nicht unter null fallen
        a, b = 0.0, sum(n * x * y for n, y, x in B) / max(1e-9, sum(n * x * x for n, _, x in B))
    e = [(n, y - a - b * x) for n, y, x in B]
    rest, gesamt = sum(n * r * r for n, r in e), sum(n * (y - my) ** 2 for n, y, _ in B)
    fg = max(1, len(B) - 2)
    var = rest / fg  # Streuung eines Tages, aus den Abschnitten zurückgerechnet
    u = [r * math.sqrt(n) for n, r in e]
    q = sum(x * x for x in u)
    rho = min(0.8, max(0.0, sum(x * y for x, y in zip(u, u[1:])) / q)) if q > 1e-9 else 0.0
    return {"a": a, "b": b, "W": W, "mx": mx, "sxx": sxx, "var": var * (1 + rho) / (1 - rho), "r2": 1 - rest / gesamt if gesamt > 1e-9 else 0.0, "t": 1.645 + 1.6 / fg, "breite": max(x for _, _, x in B) - min(x for _, _, x in B)}


def spanne_energie(G, n, su_h):
    """Halbe Breite der Spanne in kWh, in neun von zehn Fällen liegt der wahre Wert darin. Nie weniger als 3 %."""
    v = G["var"] * n + n * n * G["var"] * (1 / G["W"] + (su_h / n - G["mx"]) ** 2 / G["sxx"])
    return math.hypot(G["t"] * math.sqrt(v), 0.03 * (G["a"] * n + G["b"] * su_h))


def brennpreis(art, p, ersatz):
    """€ je kWh"""
    je = lambda ap, hw: p[ap] / p[hw] if p[hw] else 0
    x = {"gas": lambda: p["g_ap"], "oel": lambda: je("o_ap", "o_hw"), "fluessig": lambda: je("t_ap", "t_hw"), "pellets": lambda: je("l_ap", "l_hw"), "fern": lambda: p["f_ap"], "ofen": lambda: p["s_ap"], "wp": lambda: p["h_ap"] or p["s_ap"]}[art]()
    return x if x > 0 else ersatz


class Teil:
    """Ein Bestandteil der Maßnahme: Heizung, Solaranlage oder Haushaltsstrom"""

    def __init__(self, name):
        self.name, self.fehlt, self.frueh, self.spanne, self.tage, self.fakten = name, "", "", 0.0, 0, []
        self.ist, self.soll = {}, {k: {} for k in STUFEN}

    def buche(self, d, ist, soll):
        m = d.isoformat()[:7]
        self.tage += 1
        self.ist[m] = self.ist.get(m, 0.0) + ist
        for k in STUFEN:
            self.soll[k][m] = self.soll[k].get(m, 0.0) + soll[k]

    def zeig(self):
        return {"name": self.name, "fehlt": self.fehlt, "frueh": self.frueh, "tage": self.tage, "gemessen": sum(self.ist.values()), "spanne": self.spanne, "versprochen": {k: sum(x.values()) for k, x in self.soll.items()}, "fakten": self.fakten}


def _gleicher(d, bis):
    """Derselbe Kalendertag im Jahr vor dem Umbau"""
    while d >= bis:
        d = daten.vorjahr(d)
    return d.isoformat()


def heizung(sp, v, fenster, wetter):
    H, t = v["prognose"]["heiz"], Teil("Heizung")
    art, wp, start = H["art"], H["methode"] == "wp", date.fromisoformat(v["fertig"])
    vor = [(d, *(v["tage"].get(d.isoformat()) or [None] * 7)[:2]) for d in daten.tage(start - timedelta(VORHER), start - timedelta(PAUSE + 1))]
    nach = [(d, sp.satz.get(d) or {}) for d in fenster]
    # Vorher und nachher muss dieselbe Temperaturquelle gelten, sonst vergleicht man zwei Thermometer
    quote = lambda l: sum(x is not None for x in l) / max(1, len(l))
    eigen = min(quote([h for _, _, h in vor]), quote([s.get("hgt") for _, s in nach]))
    w = {k: hgt(x) for k, x in (wetter.get("tage") or {}).items()}
    fremd = min(quote([w.get(d.isoformat()) for d, _, _ in vor]), quote([w.get(d.isoformat()) for d, _ in nach]))
    t.wetter = "netz" if eigen < 0.9 and fremd > eigen else "sensor"
    t.wetter_fehlt = max(eigen, fremd) < 0.9
    if t.wetter == "netz":
        vor, nach = [(d, b, w.get(d.isoformat())) for d, b, _ in vor], [(d, {**s, "hgt": w.get(d.isoformat())}) for d, s in nach]
    if not any(b is not None for _, b, _ in vor):
        t.fehlt = f"Von vorher gibt es keine Werte für den Heizverbrauch. Gebraucht wird: {ZAEHLER[art]}."
        return t
    B = bloecke([x for x in vor if None not in x])
    if len(B) < MIND_BLOECKE or sum(x[0] for x in B) < MIND_VOR:
        t.fehlt = "Für den Vergleich fehlt die Außentemperatur. Ordne einen Sensor zu oder lade die Wetterdaten." if t.wetter_fehlt else "Von vorher gibt es zu wenige Messwerte. Nötig sind mindestens zwölf Wochen mit kalten und milden Tagen, bei Zählern von Hand mindestens neun Ablesungen."
        return t
    G = gerade(B)
    if G["breite"] < 5 or G["b"] <= 0 or G["r2"] < 0.5:
        t.fehlt = "Der Heizverbrauch von vorher hängt nicht erkennbar vom Wetter ab. Vermutlich fehlen Wintertage, oder der Zähler erfasst nur einen Teil."
        return t
    feld, su_h, n, su_alt, wert, strom, waerme, su_last, geschaetzt = BRENN[art], 0.0, 0, 0.0, 0.0, 0.0, 0.0, 0.0, False
    for d, s in nach:
        if s.get("hgt") is None or s.get("wp_kwh" if wp else feld) is None:
            continue
        p, alt = sp.P(d), max(0.0, G["a"] + G["b"] * s["hgt"])
        pr = brennpreis(art, p, H["preis"])
        geschaetzt = geschaetzt or brennpreis(art, p, 0) <= 0
        pw, tage = p["h_ap"] or p["s_ap"] or v["prognose"]["s_ap"], monthrange(d.year, d.month)[1]
        fest = (p["g_gp"] if H.get("gp_weg") else 0) / tage - (p["h_gp"] if wp else 0) / tage  # gilt für Versprechen und Messung gleich
        if wp:
            jetzt = s["wp_kwh"] * pw + (s.get(feld) or 0) * pr
            # An kalten Tagen braucht jede Wärmepumpe mehr Strom je Wärme, das gehört zum Versprechen
            heiz = G["b"] * s["hgt"]
            last = (heiz * mehrstrom(20 - s["hgt"]) + G["a"] * WW_STROM) / H["mittel"]
            su_last += last
            soll = {k: alt * pr - last * f * pw + fest for k, f in H["faktor"].items()}
        else:
            jetzt, soll = s[feld] * pr, {k: alt * pr * (1 - f) for k, f in H["faktor"].items()}
            fest = 0
        t.buche(d, alt * pr - jetzt + fest, soll)
        su_h, n, su_alt, wert = su_h + s["hgt"], n + 1, su_alt + alt, wert + alt * pr
        strom, waerme = strom + (s.get("wp_kwh") or 0), waerme + (s.get("wp_waerme") or 0)
    if not n:
        t.fehlt = f"Seit dem Umbau gibt es noch keine Werte. Gebraucht wird: {ZAEHLER['wp' if wp else art]}." if not t.wetter_fehlt or any(s.get("hgt") is not None for _, s in nach) else "Für den Vergleich fehlt die Außentemperatur. Ordne einen Sensor zu oder lade die Wetterdaten."
        return t
    t.spanne = spanne_energie(G, n, su_h) * wert / su_alt if su_alt else 0.0
    if su_h < MIND_HGT or n < MIND_TAGE:
        t.frueh = f"Bisher {de(su_h, 0)} Heizgradtage. Ab {MIND_HGT} gibt es ein Urteil, das sind etwa drei bis vier kalte Wochen."
    t.fakten = [["Ohne Umbau", mit(su_alt, "kWh"), "so viel hätte die alte Heizung bei diesem Wetter gebraucht"]]
    if wp:
        t.fakten.append(["Strom der Wärmepumpe", mit(strom, "kWh"), f"versprochen {de(su_last * H['faktor']['erwartet'], 0)} kWh"])
        if waerme > 1 and strom > 1:
            t.fakten.append(["Arbeitszahl", de(waerme / strom, 1), f"versprochen {de(H['jaz'] * su_alt / su_last, 1)} bei diesem Wetter, {de(H['jaz'], 1)} im ganzen Jahr"])
    else:
        ist = sum((s.get(feld) or 0) for _, s in nach if s.get("hgt") is not None)
        t.fakten.append(["Gemessen", mit(ist, "kWh"), f"{de((1 - ist / su_alt) * 100, 0)} % weniger, versprochen {de((1 - H['faktor']['erwartet']) * 100, 0)} %" if su_alt else ""])
    if geschaetzt:
        t.hinweis = f"Für die alte Heizung ist kein Preis mehr eingetragen. Gerechnet ist mit {de(H['preis'] * 100, 1)} ct je kWh."
    return t


def solar(sp, v, fenster):
    S, t = v["prognose"]["solar"], Teil("Speicher" if v["prognose"]["solar"]["nur_akku"] else "Solaranlage")
    start, akku = date.fromisoformat(v["fertig"]), S["nur_akku"]
    a, b = (6, 5) if akku else (3, 4)  # Stellen in werte()
    gab = any(w[a] for w in v["tage"].values())
    vorher_noetig = gab or (S["bestand"] and not akku)
    alt_eur = soll_abs = eigen = einsp = 0.0
    for d in fenster:
        w = werte(sp, d, "")
        alt = v["tage"].get(_gleicher(d, start)) if vorher_noetig else [0.0] * 7
        if not w or w[a] is None or not alt or alt[a] is None:
            continue
        p = sp.P(d)
        s_ap, e_ap, n = p["s_ap"] or v["prognose"]["s_ap"], p["e_ap"] or v["prognose"]["e_ap"], monthrange(d.year, d.month)[1]
        x, y = w[a] - alt[a], (w[b] or 0) - (alt[b] or 0)
        y = -y if akku else y  # Was im Speicher landet, wird nicht eingespeist
        soll = {k: (m[d.month - 1][0] * s_ap + m[d.month - 1][1] * e_ap) / n for k, m in S["monate"].items()}
        t.buche(d, x * s_ap + y * e_ap, soll)
        alt_eur, soll_abs, eigen, einsp = alt_eur + abs(alt[a] * s_ap), soll_abs + abs(soll["erwartet"]), eigen + x, einsp + y
    if not t.tage:
        t.fehlt = "Von vorher fehlen die Werte der vorhandenen Solaranlage." if vorher_noetig and any((werte(sp, d, "") or [None] * 7)[a] is not None for d in fenster) else "Seit dem Umbau gibt es noch keine Werte. Gebraucht werden die Zähler des Speichers." if akku else "Seit dem Umbau gibt es noch keine Werte. Gebraucht werden Solarzähler und Einspeisung."
        return t
    # Die Sonne scheint nicht jedes Jahr gleich: Ein einzelner Monat weicht rund 20 % ab, ein ganzes Jahr deutlich weniger
    wetter = 1.645 * (0.1 if akku else 0.2) / math.sqrt(max(1, t.tage / 30)) * soll_abs
    t.spanne = math.hypot(wetter, 0.03 * abs(sum(t.ist.values())), 0.1 * alt_eur)
    if t.tage < 3 * MIND_TAGE:
        t.frueh = f"Bisher {t.tage} Tage. Ab {3 * MIND_TAGE} Tagen gibt es ein Urteil, vorher hängt zu viel vom Wetter ab."
    t.fakten = [["Weniger Strom gekauft", mit(eigen, "kWh"), "gemessen seit dem Umbau"], ["Weniger eingespeist" if akku else "Mehr eingespeist", mit(abs(einsp), "kWh"), "gemessen seit dem Umbau"]]
    return t


def haushalt(sp, v, fenster):
    t, kwh, start = Teil("Strom im Haushalt"), v["prognose"]["strom"]["kwh"], date.fromisoformat(v["fertig"])
    vor = neu = preis = 0.0
    for d in fenster:
        w, alt = werte(sp, d, ""), v["tage"].get(_gleicher(d, start))
        if not w or w[2] is None or not alt or alt[2] is None:
            continue
        p = sp.P(d)["s_ap"] or v["prognose"]["s_ap"]
        t.buche(d, (alt[2] - w[2]) * p, {k: kwh / 365 * p for k in STUFEN})
        vor, neu, preis = vor + alt[2], neu + w[2], preis + p
    if not t.tage:
        t.fehlt = "Für dieselben Tage im Jahr davor gibt es keine Stromwerte. Ohne sie ist kein Vergleich möglich."
        return t
    preis /= t.tage
    l = [x[2] for _, x in sorted(v["tage"].items()) if x[2] is not None]
    wo = [sum(l[i:i + 7]) / 7 for i in range(0, len(l) - 6, 7)]
    s = math.sqrt(sum((x - y) ** 2 for x, y in zip(wo, wo[1:])) / 2 / max(1, len(wo) - 1)) if len(wo) > 2 else vor / t.tage * 0.2
    t.spanne = math.hypot(1.7 * s * 7 * math.sqrt(2 * t.tage / 7), 0.05 * vor) * preis
    if t.tage < 2 * MIND_TAGE:
        t.frueh = f"Bisher {t.tage} Tage. Ab {2 * MIND_TAGE} Tagen gibt es ein Urteil."
    t.fakten = [["Vorher", mit(vor, "kWh"), "dieselben Tage im Jahr vor dem Umbau"], ["Jetzt", mit(neu, "kWh"), "ohne Auto und Heizung"]]
    return t


def urteil(ist, u, soll):
    """Gehalten heißt: auch am unteren Ende der Messung noch das vorsichtige Versprechen, höchstens 10 % unter dem erwarteten"""
    e = soll["erwartet"]
    unten = min(*soll.values(), e - 0.1 * abs(e))
    if ist - u > max(soll.values()):
        return "besser"
    if ist - u >= unten:
        return "gehalten"
    if ist + u < unten:
        return "nicht"
    return "eher" if ist >= unten and ist > u else "offen"


def pruefe(sp, v, alle=(), wetter=None):
    """Ergebnis für ein Versprechen. Alle Beträge in Euro, positiv heißt gespart."""
    h, p = sp.heute(), v["prognose"]
    r = {**{k: v[k] for k in ("id", "name", "text", "variante", "am", "fertig", "kosten", "von_hand")}, "gp_weg": (p.get("heiz") or {}).get("gp_weg"), "gp_frage": (p.get("heiz") or {}).get("methode") == "wp" and _art(v) == "gas", "hinweise": [], "teile": [], "monate": None, "wetter_fehlt": False, "wetter_noetig": False}
    gut = sum(1 for w in v["tage"].values() if any(x is not None for x in ((w[0],) if p.get("heiz") else (w[2], w[3]))))
    r["vorher"] = gut
    if not v["fertig"] or date.fromisoformat(v["fertig"]) >= h:
        r["status"] = "geplant"
        if p.get("heiz") and not any(w[0] is not None for w in v["tage"].values()):
            r["hinweise"].append(f"Der Heizverbrauch wird noch nicht gemessen. Ordne vor dem Umbau einen Zähler zu: {ZAEHLER[_art(v)]}. Später lässt sich das nicht nachholen.")
        return r
    start = date.fromisoformat(v["fertig"])
    von = max(start, h - timedelta(365))
    fenster = daten.tage(von, h - timedelta(1))
    T_ = [f for f in (heizung(sp, v, fenster, wetter if wetter is not None else lies("versprechen_wetter")) if p.get("heiz") else None, solar(sp, v, fenster) if p.get("solar") else None, haushalt(sp, v, fenster) if p.get("strom") else None) if f]
    r.update({"von": von.isoformat(), "bis": fenster[-1].isoformat(), "jahr": von != start, "teile": [t.zeig() for t in T_]})
    gut = [t for t in T_ if not t.fehlt]
    for t in T_:
        r["wetter_fehlt"] = r["wetter_fehlt"] or getattr(t, "wetter_fehlt", False)
        r["wetter_noetig"] = r["wetter_noetig"] or getattr(t, "wetter", "") == "netz"
        if getattr(t, "hinweis", ""):
            r["hinweise"].append(t.hinweis)
        if not t.fehlt and t.tage < 0.9 * len(fenster):
            r["hinweise"].append(f"{T(t.name)}: Nur {t.tage} von {len(fenster)} Tagen haben vollständige Messwerte. Verglichen sind nur diese Tage.")
    if not gut:
        r["status"] = "fehlt"
        return r
    ms = sorted({m for t in gut for m in t.ist})
    su = lambda f: sum(f(t) for t in gut)
    ist, soll, u = su(lambda t: sum(t.ist.values())), {k: su(lambda t: sum(t.soll[k].values())) for k in STUFEN}, math.hypot(*(t.spanne for t in gut))
    r.update({"gemessen": ist, "spanne": u, "versprochen": soll, "quote": ist / soll["erwartet"] * 100 if soll["erwartet"] > 10 else None,
              "monate": {"keys": ms, "ist": [round(su(lambda t: t.ist.get(m, 0.0)), 2) for m in ms], "soll": [round(su(lambda t: t.soll["erwartet"].get(m, 0.0)), 2) for m in ms]}})
    r["status"] = "frueh" if any(t.frueh for t in gut) else urteil(ist, u, soll)
    if len(gut) < len(T_):
        r["hinweise"].append("Ein Teil der Maßnahme lässt sich nicht messen. Das Urteil gilt nur für den Rest.")
    if p.get("heiz", {}).get("methode") == "wp" and _art(v) != "ofen":
        r["hinweise"].append("Verglichen wird mit dem Preis, der für die alte Heizung eingetragen ist. Halte ihn aktuell, auch wenn du sie nicht mehr nutzt.")
    andere = [x for x in alle if x["id"] != v["id"] and x["fertig"] and start - timedelta(VORHER) < date.fromisoformat(x["fertig"]) < h and set(x["prognose"]) & set(p) - {"s_ap", "e_ap"}]
    for x in andere:
        r["hinweise"].append(f"Im selben Zeitraum kam „{x['name']}“ dazu. Die Wirkung beider Maßnahmen lässt sich nicht sauber trennen.")
    return r


def alle(sp):
    l, w = lies(), lies("versprechen_wetter")
    return [pruefe(sp, v, l, w) for v in sorted(l, key=lambda v: v["fertig"] or "9999", reverse=True)]


# ---------- Bericht ----------
def satz(r):
    """Das Ergebnis in einem Satz"""
    if r["status"] == "geplant":
        return f"Die Prognose ist gespeichert, dazu Messwerte von {r['vorher']} Tagen."
    if r["status"] == "fehlt":
        return " ".join(dict.fromkeys(t["fehlt"] for t in r["teile"]))
    return f"Gemessen {eur(r['gemessen'], 0)} gespart, versprochen waren {eur(r['versprochen']['erwartet'], 0)}." if r["gemessen"] >= 0 else f"Gemessen {eur(-r['gemessen'], 0)} mehr bezahlt, versprochen waren {eur(r['versprochen']['erwartet'], 0)} Ersparnis."


async def a_check(en, von, bis):
    l = alle(en.sp)
    if not l:
        return {"fehlt": "Merk dir zuerst unter Modernisieren ein Versprechen."}
    r = next((x for x in l if x["id"] == en.sp.e.get("versprechen_wahl")), l[0])
    karten = [["Urteil", T(STATUS[r["status"]]), T(r["name"])]]
    tag = lambda s: f"{date.fromisoformat(s):%d.%m.%Y}"
    hin, mess = [satz(r)], r.get("gemessen") is not None
    if mess:
        s = r["versprochen"]
        karten += [["Gemessen gespart", eur(r["gemessen"], 0), f"Spanne {eur(r['gemessen'] - r['spanne'], 0)} bis {eur(r['gemessen'] + r['spanne'], 0)}"], ["Versprochen", eur(s["erwartet"], 0), f"{eur(min(s.values()), 0)} bis {eur(max(s.values()), 0)}"]]
        karten.append(["Letzte zwölf Monate" if r["jahr"] else "Seit dem Umbau", f"{(date.fromisoformat(r['bis']) - date.fromisoformat(r['von'])).days + 1} Tage", f"{tag(r['von'])} bis {tag(r['bis'])}"])
    for t in r["teile"]:
        hin += [x for x in (t["fehlt"] if mess else "", t["frueh"]) if x]
        karten += t["fakten"]
    hin += r["hinweise"] + (["Das Versprechen ist auf dieselben Tage, das echte Wetter und die echten Preise umgerechnet.", "Verglichen sind nur laufende Energiekosten, ohne Anschaffung, Kredit und Wartung.", "In neun von zehn Fällen liegt die wahre Ersparnis in der Spanne. Schätzung, kein Gutachten."] if mess else [])
    z = [[T(STATUS[x["status"]]), T(x["name"]), tag(x["fertig"]) if x["fertig"] else "–", eur(x["versprochen"]["erwartet"], 0) if "versprochen" in x else "–", eur(x["gemessen"], 0) if "gemessen" in x else "–", f"± {eur(x['spanne'], 0)}" if "spanne" in x else "–"] for x in l]
    m = r["monate"]
    return {"karten": karten, "hinweise": hin, "tabelle": {"links": 2, "spalten": [2, 3, 2, 1, 1, 1], "kopf": ["Urteil", "Maßnahme", "Fertig seit", "Versprochen", "Gemessen", "Spanne"], "zeilen": z},
            "diagramm": {"einheit": "€", "art": "gruppe", "keys": m["keys"], "reihen": [["Versprochen", 3, m["soll"]], ["Gemessen", 2, m["ist"]]]} if m else None}
