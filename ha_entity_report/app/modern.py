"""Was sich an Heizung und Strom zu modernisieren lohnt.

Vollkosten in Anlehnung an VDI 2067 (Annuitätsmethode): Anschaffung, Kredit, Energie, Wartung, Reparatur, Ersatz und Restwert über 20 Jahre.
Verglichen wird immer mit „Weiter wie bisher“, und dort ist auch die Heizung fällig, sobald die alte am Ende ist.
Strom wird Stunde für Stunde gerechnet, Haushalt und Heizung getrennt."""
import asyncio
import json
import random
import re
from datetime import date, datetime, timedelta, timezone

import ha
from form import de, eur, mit
from sprache import T, zahl_lesen

N = 20            # Jahre, die betrachtet werden
STAND = "30.12.2026"
# Kennung: (Name, CO₂ in kg je kWh, Nutzungsgrad je Bauart)
TRAEGER = {"gas": ("Gas", 0.182), "oel": ("Heizöl", 0.266), "fluessig": ("Flüssiggas", 0.236), "pellets": ("Pellets", 0.0), "fern": ("Fernwärme", 0.0), "ofen": ("Elektroheizung", 0.0), "wp": ("Wärmepumpe", 0.0)}
KESSEL = {"brennwert": 0.90, "niedertemp": 0.82, "alt": 0.70}  # bezogen auf die abgerechneten Kilowattstunden
JAZ = {35: 4.0, 45: 3.5, 55: 3.0, 65: 2.6}
PV_PREIS = [(5, 2090), (9.5, 1410), (11, 1290), (16, 1010)]
AKKU_PREIS = [(5, 510), (9, 410), (11, 390), (14, 360)]
GROESSEN_AKKU = (0, 3, 5, 7.5, 10, 12.5, 15)
# Antrag ab: (Höchstgrenze der Kosten, Bonus für schnellen Tausch)
KFW = [(date(2026, 7, 21), 28000, 0.16), (date(2027, 2, 1), 27250, 0.12), (date(2027, 8, 1), 26500, 0.08), (date(2028, 2, 1), 25750, 0.04), (date(2028, 8, 1), 25000, 0), (date(2029, 2, 1), 24250, 0), (date(2029, 8, 1), 23500, 0), (date(2030, 2, 1), 22750, 0), (date(2030, 8, 1), 22000, 0)]
EINKOMMEN = {"ueber": 0.0, "bis50": 0.10, "bis40": 0.30, "bis30": 0.40}
BIO = [(2029, 0.10), (2030, 0.15), (2035, 0.30), (2040, 0.60)]
TEMP = [1.5, 2.2, 5.3, 9.6, 14.0, 17.2, 19.2, 18.9, 14.8, 10.2, 5.4, 2.4]
H0 = [.6, .5, .45, .45, .45, .55, .85, 1.1, 1.15, 1.1, 1.1, 1.25, 1.35, 1.2, 1.05, 1.0, 1.05, 1.3, 1.65, 1.75, 1.6, 1.35, 1.05, .8]
H0_MONAT = [1.17, 1.13, 1.06, .98, .92, .87, .85, .87, .93, 1.0, 1.08, 1.15]

VORGABE = {
    "bj": None, "kessel": "", "waerme_kwh": None, "strom_kwh": None, "vorlauf": 55, "ww": 18, "jaz": None, "einkommen": "ueber", "eu": True, "gas_bleibt": False,
    "wp_luft": 36400, "wp_erde": 50000, "gas_neu": 16000, "abgleich": 1200, "pv_kwp": None, "pv_kosten": None, "akku_kwh": None, "akku_kosten": None, "dach": 10, "azimut": None, "neigung": None, "art": "",
    "eigen": 0, "zins": 4.7, "laufzeit": 15, "anlage": 2.5, "wartung_alt": 200, "wartung_gas": 200, "wartung_wp": 200, "leben_heizung": 20, "einsp": 7.0,
    "name": "", "m_kosten": None, "m_heiz": None, "m_strom": None, "m_leben": 20, "m_foerder": None}
GRENZEN = {"bj": (1950, 2100), "waerme_kwh": (0, 1e6), "strom_kwh": (0, 1e6), "vorlauf": (30, 80), "ww": (0, 60), "jaz": (1.5, 6), "wp_luft": (0, 5e5), "wp_erde": (0, 5e5), "gas_neu": (0, 5e5), "abgleich": (0, 1e5), "pv_kwp": (0, 100), "pv_kosten": (0, 5e5), "akku_kwh": (0, 200), "akku_kosten": (0, 5e5), "dach": (0, 100),
           "azimut": (0, 360), "neigung": (0, 90), "eigen": (0, 1e6), "zins": (0, 20), "laufzeit": (1, 35), "anlage": (0, 15), "wartung_alt": (0, 1e4), "wartung_gas": (0, 1e4), "wartung_wp": (0, 1e4), "leben_heizung": (10, 40), "einsp": (0, 50), "m_kosten": (0, 1e6), "m_heiz": (0, 90), "m_strom": (0, 1e5), "m_leben": (1, 60), "m_foerder": (0, 80)}

# Vorsichtig heißt: schlecht für die Maßnahme. Beim Strompreis zählt der jeweils ungünstigere der beiden Werte.
SZENARIEN = {
    "vorsichtig": {"name": "Vorsichtig", "brenn": 0.01, "co2": 95, "co2_danach": 0.01, "bio": 0.04, "strom": (0.01, 0.025), "jaz": -0.3, "rest_mind": 5, "wr": 12, "akku": 12, "einsp": 0.9, "deckel": 0.5, "pv": 0.93, "direkt": 0.92, "kosten": 1.10, "gas_neu": 0.9, "rep": 1.0, "eta": 0.03, "abgleich": 0.03},
    "erwartet": {"name": "Erwartet", "brenn": 0.02, "co2": 130, "co2_danach": 0.024, "bio": 0.06, "strom": (0.02,), "jaz": 0.0, "rest_mind": 2, "wr": 15, "akku": 15, "einsp": 1.0, "deckel": None, "pv": 1.0, "direkt": 0.95, "kosten": 1.0, "gas_neu": 1.0, "rep": 1.0, "eta": 0.0, "abgleich": 0.06},
    "guenstig": {"name": "Günstig", "brenn": 0.03, "co2": 160, "co2_danach": 0.024, "bio": 0.08, "strom": (0.01, 0.03), "jaz": 0.3, "rest_mind": 0, "wr": 18, "akku": 18, "einsp": 1.0, "deckel": None, "pv": 1.05, "direkt": 0.97, "kosten": 0.9, "gas_neu": 1.1, "rep": 0.5, "eta": -0.02, "abgleich": 0.10}}
WARTUNG_PLUS = 0.02  # Handwerk wird jedes Jahr teurer
QUELLEN = [
    ("Rechenweg, Lebensdauer und Reparaturen", "VDI 2067: Wärmepumpe und Kessel 18 bis 20 Jahre, Reparaturen 1,5 % (Gas) und 3 % (Wärmepumpe) vom Gerätepreis im Jahr", "https://www.haustechnikdialog.de/SHKwissen/1790/VDI-2067-Wirtschaftlichkeit-gebaeudetechnischer-Anlagen"),
    ("Alte Anlagen", "BDEW-Heizkostenvergleich Altbau: 50 % höherer Reparaturaufwand", "https://www.bdew.de/media/documents/BDEW-HKV_Altbau.pdf"),
    ("Preis der Wärmepumpe", "Verbraucherzentrale Rheinland-Pfalz, 160 Angebote: 21.099 bis 54.168 €, im Mittel 36.400 €", "https://www.verbraucherzentrale-rlp.de/pressemitteilungen/waermepumpenangebote-im-check-grosse-preisunterschiede-und-versteckte-kosten-bleiben-123787"),
    ("Arbeitszahl", "Fraunhofer ISE, gemessen in bestehenden Häusern: Luft 2,6 bis 4,9, im Mittel 3,4, Erdreich im Mittel 4,3", "https://www.ise.fraunhofer.de/de/forschungsprojekte/wp-qs-im-bestand"),
    ("Preise für Solaranlage und Speicher", "Auswertung der Verbraucherzentrale, August 2026: 1.410 € je kWp bei 9 bis 10 kWp, Speicher 360 bis 510 € je kWh", "https://42watt.de/magazin/photovoltaik-im-einfamilienhaus"),
    ("Förderung", "KfW 458: 30 % Grundförderung, Bonus und Höchstgrenze sinken ab Februar 2027 halbjährlich", "https://energieberatung-nds.de/aktuelles/kfw-458-ab-2027-heizungstausch/"),
    ("Einspeisevergütung", "7,0 ct je kWh für neue Dachanlagen unter 20 kW ab 2027, vom Bundestag am 10.12.2026 beschlossen", "https://photovoltaikgenie.de/ratgeber/eeg-2027-aenderungen/"),
    ("Kreditzins", "KfW-Ergänzungskredit 359: 4,49 bis 4,74 %, Programm 358 bis 90.000 € Einkommen: ab 1,49 %", "https://meinhausbau.de/foerdermittel-und-finanzierungen/foerdermittel/kfw/358-359"),
    ("CO₂-Preis und Bio-Anteil", "CO₂ heute 55 bis 65 € je Tonne. Neue Gas- und Ölheizungen brauchen ab 2029 10 %, 2030 15 %, 2035 30 %, 2040 60 % klimafreundlichen Brennstoff", "https://42watt.de/magazin/luftwarmepumpe-oder-gasheizung")]


def zwischen(l, x):
    if x <= l[0][0]:
        return l[0][1]
    for (a, b), (c, d) in zip(l, l[1:]):
        if x <= c:
            return b + (d - b) * (x - a) / (c - a)
    return l[-1][1]


pv_preis = lambda kwp: kwp * zwischen(PV_PREIS, kwp)
akku_preis = lambda kwh: kwh * zwischen(AKKU_PREIS, kwh)
KALENDER = [(date(2025, 1, 1) + timedelta(d), h) for d in range(365) for h in range(24)]


def wetter():
    """Ein gedachtes Jahr, immer dasselbe: je Tag Helligkeit und Temperatur. Trübe Tage folgen gern auf trübe."""
    r, aus, x = random.Random(2067), [], 0.5
    for d in range(365):
        x = 0.55 * x + 0.45 * r.random()
        m = (date(2025, 1, 1) + timedelta(d)).month - 1
        aus.append((max(0.06, min(1.0, (x - 0.12) * 1.32)), TEMP[m] + r.gauss(0, 3.0)))
    return aus


WETTER = wetter()


def waermeprofil(ww, temp):
    """(Anteil Wärme je Stunde, Strombedarf je Stunde bezogen auf den Jahresdurchschnitt): kalte Stunden brauchen mehr Strom je Wärme"""
    heiz = [max(0.0, 15 - t) * (0.8 if h < 5 or h > 21 else 1.05) for (_, h), t in zip(KALENDER, temp)]
    s = sum(heiz)
    warm = [1 / 4 / 365 if h in (5, 6, 17, 18) else 0.0 for _, h in KALENDER]
    q = [x / s * (1 - ww) + y * ww for x, y in zip(heiz, warm)]
    # Je Grad mehr draußen steigt die Arbeitszahl um rund 2,5 %, Warmwasser braucht höhere Temperaturen
    e = [x / s * (1 - ww) / max(0.5, 1 + 0.025 * (t - 5)) + y * ww / 0.85 for t, x, y in zip(temp, heiz, warm)]
    se = sum(e)
    return q, [x / se for x in e]


def haushaltsprofil(kwh):
    roh = [H0[h] * H0_MONAT[d.month - 1] * (1.08 if d.weekday() > 4 else 1) for d, h in KALENDER]
    s = sum(roh)
    return [x / s * kwh for x in roh]


def strom(netz, ueber, pv, wp, akku, z):
    """Ein Jahr Stunde für Stunde. netz: heutiger Netzbezug, ueber: heutige Einspeisung, pv: neuer Solarstrom, wp: Strom der Wärmepumpe.
    Solarstrom geht zuerst in den Haushalt, dann in die Wärmepumpe, dann in den Speicher, der Rest ins Netz."""
    w, voll, r = z["direkt"], 0.0, {"haus_sonne": 0.0, "haus_akku": 0.0, "haus_netz": 0.0, "wp_sonne": 0.0, "wp_akku": 0.0, "wp_netz": 0.0, "einsp": 0.0, "ladung": 0.0, "weg": 0.0}
    eta, leist, stand = 0.95, akku * 0.5, 0.01 if akku else 0.0  # hin und zurück rund 90 %, 10 Watt Eigenbedarf
    deckel = z.get("kwp", 0) * z["deckel"] if z["deckel"] else None
    for n, u, p, q in zip(netz, ueber, pv, wp):
        n += stand
        da = p + u
        a = min(n, p) * w  # innerhalb der Stunde schwanken Sonne und Verbrauch, ein Teil passt nicht zusammen
        n, da = n - a, da - a
        b = min(q, da) * w
        q, da = q - b, da - b
        lade = min(da, leist, max(0.0, (akku - voll) / eta))
        voll += lade * eta
        da -= lade
        c = min(n, leist, voll * eta)
        voll -= c / eta
        d = min(q, leist - c, voll * eta)
        voll -= d / eta
        n, q = n - c, q - d
        if deckel is not None and da > u + deckel:
            r["weg"] += da - u - deckel
            da = u + deckel
        r["haus_sonne"] += a
        r["wp_sonne"] += b
        r["ladung"] += lade
        r["haus_akku"] += c
        r["wp_akku"] += d
        r["haus_netz"] += n
        r["wp_netz"] += q
        r["einsp"] += da
    return r


def rate(betrag, zins, jahre):
    return betrag / jahre if zins < 1e-9 else betrag * zins / (1 - (1 + zins) ** -jahre)


def zuschuss(E, kosten, am, bonus):
    """KfW 458 am Tag des Antrags: (Betrag, Satz)"""
    stufe = next((x for x in reversed(KFW) if x[0] <= am), KFW[0])
    grenze = stufe[1] + 15000 * max(0, min(6, int(E["wohnungen"])) - 1)
    satz = 0.30 if E["eu"] or am < date(2027, 4, 1) else 0.15  # Ohne Herkunft aus der EU halbiert sich die Grundförderung im Lauf von 2027
    if E["selbst"]:
        satz += (stufe[2] if bonus else 0) + EINKOMMEN[E["einkommen"]]
    satz = min(0.8 if E["einkommen"] == "bis30" and E["selbst"] else 0.7, satz)
    return min(kosten, grenze) * satz, satz


class Rechnung:
    """E: alle Eingaben und Messwerte, siehe grundlage()"""

    def __init__(self, E):
        self.E, self.jahr0, self._s = E, E["heute"].year + 1, {}
        self.sonne = E["sonne"]
        self.waerme_q, self.waerme_e = waermeprofil(E["ww"] / 100, E["temp"])
        self.nutz = E["waerme_kwh"] * E["eta"] if E["waerme_kwh"] and E["heizart"] in FELD else 0  # das kommt im Haus an
        self.alter = max(0, E["heute"].year - E["bj"]) if E["bj"] else None
        self.rest = max(0, E["leben_heizung"] - self.alter) if self.alter is not None else 0
        self.tausch = E["heizart"] in ("gas", "oel", "fluessig", "pellets", "ofen") and bool(self.nutz) and self.alter is not None
        self.heizlast = self.nutz * (1 - E["ww"] / 100) / 1900 + E["ww"] / 100 * self.nutz / 8760 if self.nutz else 0

    # ---------- Preise in der Zukunft ----------
    def co2(self, jahr, z):
        return zwischen([(2027, 65), (2030, z["co2"])], jahr) * (1 + z["co2_danach"]) ** max(0, jahr - 2030)

    def brennpreis(self, t, z, neu):
        """€ je kWh im Jahr t (1 ist das erste). neu: Kessel nach heutigem Recht, mit steigendem Bio-Anteil"""
        E, jahr = self.E, self.jahr0 + t - 1
        art = E["heizart"]
        if art in ("ofen", "wp"):
            return None
        f = TRAEGER[art][1] * 1.19 / 1000
        bio = next((s for j, s in reversed(BIO) if jahr >= j), 0) if neu and art in ("gas", "oel", "fluessig") else 0
        return (E["brenn_preis"] - f * 65) * (1 + z["brenn"]) ** t + f * self.co2(jahr, z) * (1 - bio) + bio * z["bio"] * (1 + z["brenn"]) ** t

    def simuliere(self, kwp, akku, wpk, z):
        k = (kwp, akku, round(wpk), z["name"])
        if k not in self._s:
            f = kwp * z["pv"]
            self._s[k] = strom(self.E["netz"], self.E["ueber"], [x * f for x in self.sonne], [x * wpk for x in self.waerme_e], akku, {**z, "kwp": kwp})
        return self._s[k]

    # ---------- Eine Variante durchrechnen ----------
    def variante(self, v, z, sp_plus):
        """v: {wp: '', luft oder erde, wann: Jahr, gas: Jahr, kwp, akku, spar_heiz, spar_strom, extra}. Liefert Zahlungen je Jahr."""
        E = self.E
        kred, i = E["zins"] / 100, E["anlage"] / 100
        art = E["heizart"]
        rest = max(self.rest, z["rest_mind"]) if self.tausch else 99
        wann = 1 if v.get("wp") and not v.get("warten") or v.get("gas") else rest + 1
        teile = []  # (Name, Jahr, Kosten, Zuschuss, Lebensdauer)
        wp_ab = wann if v.get("wp") else 99
        neu_ab = wann if not v.get("wp") else 99
        if self.tausch:
            if v.get("wp"):
                k = E["wp_" + v["wp"]] * z["kosten"]
                am = E["heute"] if wann == 1 else date(min(2100, self.jahr0 + wann - 1), 1, 15)
                bonus = art in ("oel", "ofen") or art in ("gas", "pellets") and (self.alter + wann - 1) >= 20
                zu, satz = zuschuss(E, k, am, bonus)
                if z["name"] == "Vorsichtig" and am > date(2030, 8, 1):
                    zu, satz = 0.0, 0.0  # So weit im Voraus ist keine Förderung sicher
                teile.append(("Wärmepumpe", wann, k, zu, E["leben_heizung"], satz))
            elif art == "ofen":
                pass
            else:
                teile.append(("Neue Heizung", wann, E["gas_neu"] * (z["gas_neu"] if not v.get("gas") else 2 - z["gas_neu"]), 0.0, E["leben_heizung"], 0))
        if v.get("kwp"):
            pk = v.get("pv_kosten") or pv_preis(v["kwp"])
            teile.append(("Solaranlage", 1, pk * z["kosten"], 0.0, 25, 0))
            teile.append(("Wechselrichter", z["wr"] + 1, (700 + 90 * v["kwp"]) * (1 + WARTUNG_PLUS) ** z["wr"], 0.0, z["wr"], 0))
        if v.get("akku"):
            ak = (v.get("akku_kosten") or akku_preis(v["akku"])) * z["kosten"]
            teile.append(("Speicher", 1, ak, 0.0, z["akku"], 0))
            if v.get("akku_ersatz", True):
                teile.append(("Speicher, Ersatz", z["akku"] + 1, ak * 0.7, 0.0, z["akku"], 0))
        if v.get("extra"):
            teile.append((v["extra"][0], 1, v["extra"][1] * z["kosten"], v["extra"][2] * v["extra"][1], v["extra"][3], 0))
        eigen, zahl, schuld, bar0 = E["eigen"], [0.0] * (N + 1), [0.0] * (N + 1), 0.0
        zinsen, tilgung = [0.0] * (N + 1), [0.0] * (N + 1)
        restwert = 0.0
        for _, j, k, zu, leben, _ in teile:
            if j > N:
                continue
            netto = k - zu
            bar = min(eigen, netto)
            eigen -= bar
            zahl[j - 1] += bar  # zu Beginn des Jahres
            bar0 += bar if j == 1 else 0
            s = netto - bar
            if s > 0.01:
                r, o = rate(s, kred, E["laufzeit"]), s
                for t in range(j, min(N, j + E["laufzeit"] - 1) + 1):
                    zi = o * kred
                    o -= r - zi
                    zahl[t] += r
                    zinsen[t] += zi
                    tilgung[t] += r - zi
                    schuld[t] += max(0.0, o)
            restwert += max(0.0, netto * (1 - (N - j + 1) / leben))
        jaz = max(1.8, E["jaz"] + (0.9 if v.get("wp") == "erde" else 0) + z["jaz"])
        spar = v.get("spar_heiz", 0)
        spar = spar[z["name"]] if isinstance(spar, dict) else spar
        voll_nutz = self.nutz * (1 + z["eta"] / max(0.5, E["eta"]))
        spart_bis = v["extra"][3] if v.get("extra") else N  # Danach ist die Wirkung verbraucht
        nutz = voll_nutz * (1 - spar)
        wpk = nutz / jaz
        ohne = self.simuliere(v.get("kwp") or 0, v.get("akku") or 0, 0, z)
        mit_ = self.simuliere(v.get("kwp") or 0, v.get("akku") or 0, wpk, z) if v.get("wp") else ohne
        heute = self.simuliere(0, 0, 0, z)
        ofen = nutz if art == "ofen" and self.tausch else 0
        J = []
        for t in range(1, N + 1):
            s = mit_ if t >= wp_ab else ohne
            nutz = voll_nutz * (1 - (spar if t <= spart_bis else 0))
            alt = 1 - 0.005 * (t - 1)  # Module lassen nach
            sp, ap = E["s_ap"] * (1 + sp_plus) ** t, None
            hp = (E["h_ap"] or E["s_ap"]) * (1 + sp_plus) ** t
            neuer = s["einsp"] - heute["einsp"]
            # Alternde Module und Zellen: Was weniger selbst genutzt wird, kommt aus dem Netz
            eigenneu = (s["haus_sonne"] + s["haus_akku"]) * (1 - alt)
            haus = max(0.0, s["haus_netz"] + eigenneu - (v.get("spar_strom", 0) if t <= spart_bis else 0))
            wpn = s["wp_netz"] + (s["wp_sonne"] + s["wp_akku"]) * (1 - alt) if t >= wp_ab else 0.0
            f_haus = haus * sp
            f_wp = wpn * hp + (E["h_gp"] * 12 if E["h_ap"] and t >= wp_ab else 0)
            verg = heute["einsp"] * E["e_ap"] + (neuer * alt * E["einsp"] / 100 if neuer > 0 else neuer * E["e_ap"]) * z["einsp"]
            brenn = 0.0
            if t < wp_ab and self.nutz:
                eta = E["eta"] if t < neu_ab else max(E["eta"], KESSEL["brennwert"] if art != "pellets" else 0.85)
                if art == "ofen":
                    f_wp += 0.0  # steckt schon im Netzbezug
                elif art != "wp":
                    brenn = nutz / eta * self.brennpreis(t, z, t >= neu_ab) + E["brenn_gp"] * 12 * (1 + z["brenn"]) ** t
            elif t >= wp_ab:
                if E["gas_bleibt"]:
                    brenn = E["brenn_gp"] * 12 * (1 + z["brenn"]) ** t
                if art == "ofen":
                    f_haus -= ofen * sp
            hand = (1 + WARTUNG_PLUS) ** t
            wart = 0.0
            if self.tausch:
                if t >= wp_ab:
                    wart += (E["wartung_wp"] + 0.03 * 0.4 * E["wp_" + v["wp"]] * z["rep"]) * hand
                elif art != "ofen":
                    wart += ((E["wartung_gas"] + 0.015 * 0.5 * E["gas_neu"]) if t >= neu_ab else (E["wartung_alt"] + 0.015 * 0.5 * E["gas_neu"] * 1.5)) * hand
            if v.get("kwp"):
                wart += 0.01 * (v.get("pv_kosten") or pv_preis(v["kwp"])) * hand + 20
            J.append({"haus": f_haus, "heizstrom": f_wp, "brenn": brenn, "verguetung": verg, "wartung": wart, "kredit": zahl[t], "zinsen": zinsen[t], "tilgung": tilgung[t], "schuld": schuld[t]})
        # Zahlungen zu Beginn eines Jahres stehen in zahl[j-1], Raten am Ende in zahl[j]: beides steckt in zahl
        kosten = [zahl[0]] + [x["haus"] + x["heizstrom"] + x["brenn"] + x["wartung"] - x["verguetung"] + x["kredit"] for x in J]
        ab = [(1 + i) ** -t for t in range(N + 1)]
        bar = sum(k * a for k, a in zip(kosten, ab)) + (schuld[N] - restwert) * ab[N]
        s1 = mit_
        co2 = [(nutz / (E["eta"] if t < neu_ab else max(E["eta"], KESSEL["brennwert"])) * TRAEGER[art][1] * (1 - (next((b for j, b in reversed(BIO) if self.jahr0 + t - 1 >= j), 0) if t >= neu_ab else 0)) if t < wp_ab and self.nutz and art in TRAEGER else 0) + (s1 if t >= wp_ab else ohne)["haus_netz"] * 0.35 * 0.95 ** t + ((s1["wp_netz"]) * 0.35 * 0.95 ** t if t >= wp_ab else 0) for t in range(1, N + 1)]
        return {"bar": bar, "kosten": kosten, "schuld": schuld, "ab": ab, "jahre": J, "teile": teile, "restwert": restwert, "strom": s1, "jaz": jaz, "wpk": wpk if v.get("wp") else 0, "co2": sum(co2), "nutz": nutz, "wann": wann, "rest": rest}

    def lauf(self, v, z):
        """Gegen „Weiter wie bisher“ mit demselben Strompreis. Vorsichtig zählt der schlechtere, günstig der bessere."""
        l = []
        for s in z["strom"]:
            b, x = self.variante({}, z, s), self.variante(v, z, s)
            l.append((b["bar"] - x["bar"], b, x))
        return (max if z["name"] == "Günstig" else min)(l, key=lambda y: y[0])

    def amortisation(self, b, x):
        """Erstes Jahr, ab dem die Ersparnis Kredit und Einsatz dauerhaft deckt, mit Zins gerechnet"""
        su, l = b["kosten"][0] - x["kosten"][0], []
        for t in range(1, N + 1):
            su += (b["kosten"][t] - x["kosten"][t]) * x["ab"][t]
            l.append(su - (x["schuld"][t] - b["schuld"][t]) * x["ab"][t])
        for t in range(N):
            if all(w >= 0 for w in l[t:]):
                return t + 1
        return None

    # ---------- Größe von Anlage und Speicher ----------
    def groessen(self, wp):
        """(Leistung, Speicher) mit dem größten Vorteil im erwarteten Fall, dazu die ganze Reihe"""
        E, z = self.E, SZENARIEN["erwartet"]
        basis = {"wp": wp} if wp else {}
        dach = E["dach"] or 0
        kl = [E["pv_kwp"]] if E["pv_kwp"] else sorted({min(x, dach) for x in (4, 6, 8, 10, 12, 15, 19.9, dach) if min(x, dach) >= 2 and min(x, dach) <= 19.9})
        w = lambda k, a: self.lauf({**basis, "kwp": k, "akku": a, "pv_kosten": E["pv_kosten"] if E["pv_kwp"] else None, "akku_kosten": E["akku_kosten"] if E["akku_kwh"] and a == E["akku_kwh"] else None}, z)
        null = self.lauf(basis, z)[0] if basis else 0.0
        R = [(k, w(k, 0)[0] - null) for k in kl]
        if not R:
            return None
        k = max(R, key=lambda x: x[1])[0]
        A, vor = [], None
        for a in (sorted({0, E["akku_kwh"]}) if E["akku_kwh"] else GROESSEN_AKKU):
            d, _, x = w(k, a)
            s = x["strom"]
            haus, heiz = s["haus_sonne"] + s["haus_akku"], s["wp_sonne"] + s["wp_akku"]
            A.append({"akku": a, "vorteil": d - null, "mehr": None if vor is None else d - null - vor, "haus": haus, "heiz": heiz, "haus_ges": haus + s["haus_netz"], "heiz_ges": heiz + s["wp_netz"], "einsp": s["einsp"], "kosten": akku_preis(a) if a else 0})
            vor = d - null
        return {"kwp": k, "akku": next(x["akku"] for x in A if x["vorteil"] >= max(y["vorteil"] for y in A) - 300), "reihe_pv": [{"kwp": a, "vorteil": b, "kosten": pv_preis(a)} for a, b in R], "reihe_akku": A}

    # ---------- Alles zusammen ----------
    def alles(self):
        E, V = self.E, []
        wp = "luft" if self.tausch else ""
        g0, g1 = self.groessen(""), self.groessen("luft") if wp else None
        neu = lambda i, name, text, **v: V.append((i, name, text, v))
        if self.tausch:
            if E["heizart"] not in ("ofen",):
                neu("abgleich", "Heizung besser einstellen", "Hydraulischer Abgleich, Heizkurve senken, sparsame Pumpe", spar_heiz={z["name"]: z["abgleich"] for z in SZENARIEN.values()}, extra=("Heizung einstellen", E["abgleich"], 0.0, 15))
                if self.rest > 0:
                    neu("kessel", "Jetzt gleiche Heizung neu", "Heizung sofort gegen eine neue der gleichen Art tauschen", gas=True)
            neu("wp", "Wärmepumpe jetzt", "Luft-Wasser-Wärmepumpe mit Förderung nach heutigem Stand", wp="luft")
            if self.rest > 1:
                neu("wp_spaeter", "Wärmepumpe später", "Alte Heizung bis zum Ende nutzen, dann Wärmepumpe", wp="luft", warten=True)
            neu("wp_erde", "Wärmepumpe mit Erdsonde", "Sparsamer im Betrieb, teurer in der Anschaffung", wp="erde")
        akku0 = E["akku_kwh"] or (g0 or {}).get("akku") or 7.5
        pk = {"pv_kosten": E["pv_kosten"]} if E["pv_kwp"] else {}
        ak = {"akku_kosten": E["akku_kosten"]} if E["akku_kwh"] else {}
        if g0:
            neu("pv", "Solaranlage", f"{de(g0['kwp'], 1)} kWp ohne Speicher", kwp=g0["kwp"], **pk)
            neu("pv_akku", "Solaranlage mit Speicher", f"{de(g0['kwp'], 1)} kWp und {de(akku0, 1)} kWh", kwp=g0["kwp"], akku=akku0, **pk, **ak)
        if sum(E["ueber"]) > 300:
            neu("akku", "Speicher für die vorhandene Anlage", f"{de(akku0, 1)} kWh für den Strom, den du heute einspeist", akku=akku0, **ak)
        if g1:
            akku1 = E["akku_kwh"] or g1["akku"] or 7.5
            neu("wp_pv", "Wärmepumpe und Solaranlage", f"{de(g1['kwp'], 1)} kWp ohne Speicher", wp="luft", kwp=g1["kwp"], **pk)
            neu("wp_pv_akku", "Wärmepumpe, Solaranlage und Speicher", f"{de(g1['kwp'], 1)} kWp und {de(akku1, 1)} kWh", wp="luft", kwp=g1["kwp"], akku=akku1, **pk, **ak)
        if E["m_kosten"] and (E["m_heiz"] or E["m_strom"]):
            neu("eigene", E["name"] or "Eigene Maßnahme", "Mit deinen Angaben", spar_heiz=(E["m_heiz"] or 0) / 100, spar_strom=E["m_strom"] or 0, extra=(E["name"] or "Eigene Maßnahme", E["m_kosten"], (E["m_foerder"] or 0) / 100, E["m_leben"]))
        aus, D = [], {}
        for i, name, text, v in V:
            r = {}
            for k, z in SZENARIEN.items():
                d, b, x = self.lauf(v, z)
                r[k] = {"vorteil": d, "jahre": self.amortisation(b, x)}
                if k == "erwartet":
                    B, X = b, x
            D[i] = {k: y["vorteil"] for k, y in r.items()}
            e, vo, gu = r["erwartet"]["vorteil"], r["vorsichtig"]["vorteil"], r["guenstig"]["vorteil"]
            urteil = "ja" if e > 0 and vo > 0 else "eher" if e > 0 and vo > -e else "offen" if e > 0 else "kaum" if gu > 0 else "nein"
            jetzt = [t for t in X["teile"] if t[1] == (X["wann"] if v.get("warten") else 1)]
            f = E["anlage"] / 100
            ann = rate(1, f, N) / 12
            monat = lambda y, t: (y["jahre"][t]["haus"] + y["jahre"][t]["heizstrom"] + y["jahre"][t]["brenn"] + y["jahre"][t]["wartung"] - y["jahre"][t]["verguetung"]) / 12
            aus.append({"id": i, "name": name, "text": text, "urteil": urteil, "szenarien": r, "invest": sum(t[2] for t in jetzt), "zuschuss": sum(t[3] for t in jetzt), "satz": max((t[5] for t in jetzt), default=0), "rate": rate(max(0, sum(t[2] - t[3] for t in jetzt) - E["eigen"]), E["zins"] / 100, E["laufzeit"]) / 12 if jetzt else 0,
                        "betrieb": monat(X, 0), "betrieb_heute": monat(B, 0), "vollkosten": X["bar"] * ann, "vollkosten_heute": B["bar"] * ann, "zinsen": sum(y["zinsen"] for y in X["jahre"]), "restwert": X["restwert"], "co2": B["co2"] - X["co2"], "jaz": X["jaz"] if v.get("wp") else None, "wann": self.jahr0 + X["wann"] - 1 if v.get("warten") else None,
                        "teile": [{"name": t[0], "jahr": self.jahr0 + t[1] - 1, "kosten": t[2], "zuschuss": t[3]} for t in X["teile"] if t[1] <= N], "plan": self.plan(B, X), "strom": X["strom"], "heizstrom": X["wpk"], "kosten_haus": X["jahre"][0]["haus"], "kosten_heizstrom": X["jahre"][0]["heizstrom"], "verguetung": X["jahre"][0]["verguetung"]})
        for x in aus:  # Pakete aufteilen: Trägt sich jedes Teil selbst?
            if x["id"] in ("wp_pv", "wp_pv_akku"):
                p = D["pv" if x["id"] == "wp_pv" else "pv_akku"]["erwartet"]
                x["aufteilung"] = {"wp": D["wp"]["erwartet"], "pv": p, "zusammen": D[x["id"]]["erwartet"] - D["wp"]["erwartet"] - p}
            if x["id"] == "pv_akku":
                x["aufteilung"] = {"pv": D["pv"]["erwartet"], "akku": D["pv_akku"]["erwartet"] - D["pv"]["erwartet"]}
        _, B, _ = self.lauf({}, SZENARIEN["erwartet"])
        neuwert = E["gas_neu"] if self.tausch and E["heizart"] != "ofen" else 0
        return {"varianten": sorted(aus, key=lambda x: -x["szenarien"]["erwartet"]["vorteil"]), "groessen": {"ohne": g0, "mit": g1}, "heizlast": self.heizlast, "alter": self.alter, "rest": self.rest, "restwert": neuwert * self.rest / E["leben_heizung"] if neuwert else 0, "ende": self.jahr0 + B["rest"] if self.tausch else None, "nutz": self.nutz, "basis": {"plan": self.plan(B, B), "vollkosten": B["bar"] * rate(1, E["anlage"] / 100, N) / 12, "teile": [{"name": t[0], "jahr": self.jahr0 + t[1] - 1, "kosten": t[2]} for t in B["teile"] if t[1] <= N], "strom": B["strom"], "haus": B["jahre"][0]["haus"], "brenn": B["jahre"][0]["brenn"]}, "jahr0": self.jahr0}

    def plan(self, b, x):
        """Jahr für Jahr: alles, was wirklich gezahlt wird, ohne Abzinsung"""
        aus, su, sb = [], x["kosten"][0], b["kosten"][0]
        for t in range(1, N + 1):
            y = x["jahre"][t - 1]
            su, sb = su + x["kosten"][t], sb + b["kosten"][t]
            aus.append({"jahr": self.jahr0 + t - 1, "haus": y["haus"], "heiz": y["heizstrom"] + y["brenn"], "verguetung": y["verguetung"], "wartung": y["wartung"], "zinsen": y["zinsen"], "tilgung": y["tilgung"], "schuld": y["schuld"], "summe": x["kosten"][t], "bisher": b["kosten"][t], "auf": su, "auf_bisher": sb})
        return aus


# ---------- Eingaben und Messwerte ----------
SCHALTER, WAHL = {"eu", "gas_bleibt"}, {"kessel": ("", *KESSEL), "einkommen": tuple(EINKOMMEN), "art": ("", "gas", "oel", "fluessig", "pellets", "fern", "ofen")}
ERSATZ = {"gas": 0.12, "oel": 0.11, "fluessig": 0.11, "pellets": 0.075, "fern": 0.16}  # wenn kein Preis eingetragen ist
FELD = {"gas": "gas_kwh", "oel": "oel_kwh", "fluessig": "flu_kwh", "pellets": "pel_kwh", "fern": "fern_kwh", "ofen": "ofen_kwh"}


class Falsch(Exception):
    pass


def pruefe(b, alt):
    """Geänderte Angaben übernehmen. Leer heißt: wieder der gemessene oder übliche Wert."""
    e = dict(alt or {})
    for k, v in b.items():
        if k not in VORGABE:
            continue
        if v in (None, ""):
            e.pop(k, None)
        elif k in SCHALTER:
            e[k] = bool(v)
        elif k in WAHL:
            e[k] = v if v in WAHL[k] else ""
        elif k == "name":
            e[k] = str(v).strip()[:50]
        else:
            if isinstance(v, str) and re.fullmatch(r"\s*\d{1,3}(\.\d{3})+\s*", v):
                v = v.replace(".", "")
            x, (lo, hi) = zahl_lesen(v), GRENZEN[k]
            if x is None or not lo <= x <= hi:
                raise Falsch(f"„{v}“ passt hier nicht. Bitte prüf die Zahl.")
            e[k] = int(x) if k in ("bj", "laufzeit", "leben_heizung", "m_leben", "azimut", "neigung", "vorlauf") else x
    return e


async def grundlage(en, so):
    """Alles, was die App weiß, ergänzt um eigene Angaben. Liefert (E, Herkunft, Hinweise)"""
    import analyse
    sp, eigen = en.sp, en.sp.e.get("modern") or {}
    p, h = sp.e.get("zuhause") or {}, sp.heute()
    P, woher, hin = sp.P(h), {}, []
    E = {**VORGABE, **eigen, "heute": h, "h_ap": P["h_ap"], "h_gp": P["h_gp"], "s_ap": P["s_ap"], "e_ap": P["e_ap"]}
    if E["s_ap"] <= 0:
        E["s_ap"] = 0.35
        hin.append("Dein Strompreis fehlt. Gerechnet ist mit 35 ct je kWh, trag ihn unter Einstellungen, Preise ein.")
    # Heizung: was am meisten Wärme liefert
    mess = {k: analyse.jahreswert(sp, f, analyse.HEIZEN) for k, f in FELD.items()}
    da = {k: v for k, (v, _) in mess.items() if v}
    heiz = [x for x in p.get("heiz") or [] if x != "kamin"]
    E["heizart"] = eigen.get("art") or ("wp" if "wp" in heiz else heiz[0] if len(heiz) == 1 else max(da, key=da.get) if da else heiz[0] if heiz else "")
    if p.get("zentral") or p.get("rolle") == "mieter":
        E["heizart"] = ""
        hin.append("Die Heizung gehört nicht dir, deshalb geht es hier nur um Strom.")
    art, fl = E["heizart"], p.get("flaeche") or en.sp.grund.d["objekt"]["flaeche"]
    if art in FELD:
        w, n = mess[art]
        if eigen.get("waerme_kwh"):
            woher["waerme_kwh"] = "deine Angabe"
        elif w:
            E["waerme_kwh"] = round(w)
            woher["waerme_kwh"] = "gemessen, letzte zwölf Monate" if n >= 360 else f"aus {n} Tagen hochgerechnet"
            if fl and w / fl < 40:
                hin.append(f"Gemessen sind hochgerechnet {de(w, 0)} kWh im Jahr, also {de(w / fl, 0)} kWh je m². Das ist sehr wenig, vermutlich erfasst der Zähler nur einen Teil, zum Beispiel das Warmwasser. Trag den Jahresverbrauch von der Rechnung ein, vorher ist jede Aussage zur Heizung unbrauchbar.")
                E["waerme_kwh"] = None
            elif n < 200:
                hin.append(f"Der Heizverbrauch ist aus nur {n} Tagen hochgerechnet. Genauer wird es mit dem Jahresverbrauch von der Rechnung.")
        if not E["waerme_kwh"]:
            woher["waerme_kwh"] = "fehlt"
        if E["bj"] is None:
            woher["bj"] = "fehlt"
        alter = h.year - E["bj"] if E["bj"] else None
        if not E["kessel"]:
            E["kessel"] = "brennwert" if alter is None or alter < 22 else "niedertemp" if alter < 35 else "alt"
            woher["kessel"] = "nach dem Alter geschätzt"
        E["eta"] = 0.85 if art == "pellets" else 0.98 if art in ("fern", "ofen") else KESSEL[E["kessel"]]
        pr = {"gas": P["g_ap"], "oel": P["o_ap"] / P["o_hw"] if P["o_hw"] else 0, "fluessig": P["t_ap"] / P["t_hw"] if P["t_hw"] else 0, "pellets": P["l_ap"] / P["l_hw"] if P["l_hw"] else 0, "fern": P["f_ap"], "ofen": 0}[art]
        if pr <= 0 and art != "ofen":
            pr = ERSATZ[art]
            hin.append(f"Für deine Heizung ist kein Preis eingetragen. Gerechnet ist mit {de(pr * 100, 1)} ct je kWh.")
        E["brenn_preis"], E["brenn_gp"] = pr, {"gas": P["g_gp"], "fern": P["f_gp"]}.get(art, 0)
    else:
        E.update({"eta": 1.0, "brenn_preis": 0, "brenn_gp": 0, "waerme_kwh": None})
    if E["jaz"]:
        woher["jaz"] = "deine Angabe"
    else:
        E["jaz"] = zwischen(sorted(JAZ.items()), E["vorlauf"])
    E.update({"selbst": p.get("rolle") != "vermieter", "wohnungen": p.get("wohnungen") or 1, "flaeche": fl})
    # Strom: ein Jahr Stundenwerte, sonst ein übliches Profil in der Höhe des Verbrauchs
    N1 = [k for k in ("einspeisung", "einspeisung2") if sp.quellen().get(k)]
    W = await analyse.stunden(sp, {"netz": ["strom", "strom_nt"], "einsp": N1}, h - timedelta(365), h - timedelta(1))
    netz, ueber, gef = [0.0] * 8760, [0.0] * 8760, 0
    for t, v in W["netz"].items():
        z = datetime.fromtimestamp(t / 1000, timezone.utc) + timedelta(hours=1)
        if (z.month, z.day) != (2, 29):
            i = (date(2025, z.month, z.day) - date(2025, 1, 1)).days * 24 + z.hour
            netz[i], ueber[i], gef = v, W["einsp"].get(t, 0.0), gef + 1
    su, w = sum(netz), analyse.jahreswert(sp, "strom_kwh")
    if gef >= 24 * 330 and su > 100:
        f = (eigen["strom_kwh"] / su) if eigen.get("strom_kwh") else 8760 / gef
        E["netz"], E["ueber"] = [x * f for x in netz], ueber
        woher["strom_kwh"] = "deine Angabe, verteilt wie gemessen" if eigen.get("strom_kwh") else "gemessen, Stunde für Stunde"
        E["strom_kwh"] = round(su * f)
    else:
        kwh = eigen.get("strom_kwh") or w[0] or 1500 + 800 * (p.get("personen") or 2)
        woher["strom_kwh"] = "deine Angabe" if eigen.get("strom_kwh") else f"aus {w[1]} Tagen hochgerechnet" if w[0] else "üblich für deinen Haushalt"
        E["netz"], E["ueber"], E["strom_kwh"] = haushaltsprofil(kwh), [0.0] * 8760, round(kwh)
        hin.append("Für ein Jahr Stundenwerte fehlen noch Messungen. Bis dahin gilt ein üblicher Tagesverlauf.")
    f = (p.get("pv") or {}).get("flaechen") or [{}]
    E["azimut"] = E["azimut"] if E["azimut"] is not None else f[0].get("azimut", 180)
    E["neigung"] = E["neigung"] if E["neigung"] is not None else f[0].get("neigung", 30)
    E["sonne"], E["temp"] = so.profil(E["azimut"], E["neigung"]), so.temp
    woher["sonne"] = {"wetter": "Wetterdaten für deinen Standort", "station": "deine Wetterstation", "schaetzung": "übliche Werte für deine Region"}[so.quelle]
    return E, woher, hin


_merk = {}


async def rechne(en, so):
    """Ergebnis mit Gedächtnis: gleiche Eingaben, gleiches Ergebnis"""
    E, woher, hin = await grundlage(en, so)
    k = json.dumps([{a: b for a, b in E.items() if a not in ("netz", "ueber", "sonne", "temp", "heute")}, str(E["heute"]), round(sum(E["netz"]), 1), round(sum(E["ueber"]), 1), round(sum(E["sonne"]), 1), round(sum(x * i for i, x in enumerate(E["sonne"])), 0)], sort_keys=True, default=str)
    if _merk.get("k") != k:
        r = await asyncio.to_thread(lambda: Rechnung(E).alles())
        _merk.update({"k": k, "r": r})
    return E, woher, hin, _merk["r"]


URTEIL = {"ja": "Lohnt sich", "eher": "Lohnt sich wahrscheinlich", "offen": "Unsicher", "kaum": "Nur, wenn es gut läuft", "nein": "Lohnt sich nicht"}


def hinweise(E, R):
    """Was man vor einer Unterschrift wissen sollte"""
    l, V = [], {x["id"]: x for x in R["varianten"]}
    if R["ende"] and R["alter"] is not None:
        l.append(f"Deine Heizung ist {R['alter']} Jahre alt. Üblich sind {E['leben_heizung']} Jahre, " + (f"rechnerisch bleiben {R['rest']} Jahre und ein Restwert von {eur(R['restwert'], 0)}." if R["rest"] else "rechnerisch ist sie abgeschrieben.") + " Der Restwert steckt im Vergleich, weil „Weiter wie bisher“ sie bis zum Ende nutzt.")
    p = V.get("wp_pv_akku")
    if p and p["szenarien"]["erwartet"]["vorteil"] > 0 > p["aufteilung"]["wp"]:
        l.append(f"Beim Paket trägt die Solaranlage die Wärmepumpe mit: Allein brächte die Wärmepumpe {eur(p['aufteilung']['wp'], 0)}, die Solaranlage mit Speicher {eur(p['aufteilung']['pv'], 0)}.")
    if p and p["heizstrom"]:
        s = p["strom"]
        g = s["wp_sonne"] + s["wp_akku"] + s["wp_netz"]
        l.append(f"Vom Strom für die Wärmepumpe kommen {de((s['wp_sonne'] + s['wp_akku']) / g * 100, 0)} % vom Dach, {de(s['wp_netz'] / g * 100, 0)} % aus dem Netz. Geheizt wird vor allem, wenn wenig Sonne scheint.")
    g = R["groessen"]["mit"] or R["groessen"]["ohne"]
    if g:
        a = g["reihe_akku"]
        if len(a) > 1:
            l.append("Ein Speicher verbessert die Rechnung im erwarteten Fall nicht nennenswert." if not g["akku"] else f"Beim Speicher reichen {de(g['akku'], 1)} kWh. Ein größerer brächte über 20 Jahre höchstens 300 € mehr oder kostet mehr, als er einspielt.")
    if R["heizlast"]:
        l.append(f"Grob geschätzt braucht dein Haus {de(R['heizlast'], 0)} kW Heizleistung. Die genaue Heizlast muss ein Fachbetrieb berechnen, zu große Wärmepumpen laufen schlecht.")
        if E["vorlauf"] >= 60:
            l.append("Bei über 55 °C Vorlauf arbeitet eine Wärmepumpe schlecht. Prüfe zuerst, ob größere Heizkörper oder eine niedrigere Heizkurve reichen.")
    return l


async def fuer_bericht(en):
    import server_sonne
    return await rechne(en, await server_sonne.hole(en))


async def a_vergleich(en, von, bis):
    E, _, hin, R = await fuer_bericht(en)
    if not R["varianten"]:
        return {"fehlt": "Trag zuerst unter Modernisieren deine Heizung und deinen Verbrauch ein."}
    v = R["varianten"]
    b = next((x for x in v if x["urteil"] == "ja"), v[0])
    karten = [["Größter sicherer Vorteil" if b["urteil"] == "ja" else "Am ehesten", T(b["name"]), URTEIL[b["urteil"]]], ["Vorteil in 20 Jahren", eur(b["szenarien"]["erwartet"]["vorteil"], 0), f"vorsichtig gerechnet {eur(b['szenarien']['vorsichtig']['vorteil'], 0)}"], ["Bezahlt nach", f"{b['szenarien']['erwartet']['jahre']} Jahren" if b["szenarien"]["erwartet"]["jahre"] else "nicht in 20 Jahren", "mit Zinsen gerechnet"]]
    if R["alter"] is not None:
        karten.append(["Heizung", f"{R['alter']} Jahre", f"Restwert {eur(R['restwert'], 0)}"])
    j = lambda x: str(x) if x else "–"
    z = [[T(x["name"]), eur(x["invest"] - x["zuschuss"], 0), eur(x["szenarien"]["vorsichtig"]["vorteil"], 0), eur(x["szenarien"]["erwartet"]["vorteil"], 0), eur(x["szenarien"]["guenstig"]["vorteil"], 0), j(x["szenarien"]["erwartet"]["jahre"]), T(URTEIL[x["urteil"]])] for x in v]
    return {"karten": karten, "hinweise": hin + hinweise(E, R) + ["Kosten sind nach Abzug des Zuschusses angegeben.", "Vorteil heißt: weniger Gesamtkosten als „Weiter wie bisher“, in heutigem Geld, nach Kredit, Wartung, Reparaturen und Ersatz.", "Schätzung nach VDI 2067, keine Energieberatung und kein Angebot."], "tabelle": {"spalten": [3, 1, 2, 1, 1, 1, 3], "kopf": ["Maßnahme", "Kosten", "Vorsichtig", "Erwartet", "Günstig", "Jahre", "Urteil"], "zeilen": z}}


async def a_plan(en, von, bis):
    E, _, _, R = await fuer_bericht(en)
    if not R["varianten"]:
        return {"fehlt": "Trag zuerst unter Modernisieren deine Heizung und deinen Verbrauch ein."}
    x = next((x for x in R["varianten"] if x["id"] == en.sp.e.get("modern_wahl")), R["varianten"][0])
    z = [[str(y["jahr"]), eur(y["haus"], 0), eur(y["heiz"], 0), eur(y["verguetung"], 0), eur(y["wartung"], 0), eur(y["zinsen"], 0), eur(y["tilgung"], 0), eur(y["schuld"], 0), eur(y["bisher"] - y["summe"], 0)] for y in x["plan"]]
    return {"karten": [["Maßnahme", T(x["name"]), T(x["text"])], ["Anschaffung", eur(x["invest"], 0), f"Zuschuss {eur(x['zuschuss'], 0)}"], ["Rate im Monat", eur(x["rate"], 0), f"{E['laufzeit']} Jahre, {de(E['zins'], 1)} %"], ["Betrieb im Monat", eur(x["betrieb"], 0), f"heute {eur(x['betrieb_heute'], 0)}"]],
            "hinweise": ["Erwarteter Fall, Beträge im jeweiligen Jahr. Die letzte Spalte zeigt, was gegenüber „Weiter wie bisher“ übrig bleibt."], "tabelle": {"kopf": ["Jahr", "Haushaltsstrom", "Heizen", "Vergütung", "Wartung", "Zinsen", "Tilgung", "Restschuld", "Gespart"], "zeilen": z}}


async def a_speicher(en, von, bis):
    E, _, _, R = await fuer_bericht(en)
    g = R["groessen"]["mit"] or R["groessen"]["ohne"]
    if not g:
        return {"fehlt": "Trag zuerst unter Modernisieren ein, wie viel auf dein Dach passt."}
    pr = lambda a, b: mit(a / b * 100, "%") if b else "–"
    z = [[f"{de(a['akku'], 1)} kWh" if a["akku"] else T("Ohne Speicher"), eur(a["kosten"], 0), pr(a["haus"], a["haus_ges"]), pr(a["heiz"], a["heiz_ges"]), mit(a["einsp"], "kWh"), eur(a["vorteil"], 0), eur(a["mehr"], 0) if a["mehr"] is not None else "–"] for a in g["reihe_akku"]]
    return {"karten": [["Solaranlage", mit(g["kwp"], "kWp", 1), "mit dem größten Vorteil"], ["Speicher", mit(g["akku"], "kWh", 1) if g["akku"] else "keiner", "größer bringt kaum mehr"]], "hinweise": ["Haushalt und Heizung sind getrennt, weil Solarstrom im Winter knapp ist. „Schritt“ zeigt, was die nächste Größe zusätzlich bringt."],
            "tabelle": {"spalten": [2, 1, 2, 2, 2, 2, 1], "kopf": ["Speicher", "Preis", "Haushalt vom Dach", "Heizstrom vom Dach", "Eingespeist", "Vorteil", "Schritt"], "zeilen": z}}


async def a_ertrag(en, von, bis):
    import server_sonne
    so, r = await server_sonne.ergebnis(en)
    return {"karten": [["Im Jahr", mit(r["jahr"], "kWh"), f"{de(r['tief'], 0)} bis {de(r['hoch'], 0)} kWh"], ["Je kWp", mit(r["je_kwp"], "kWh"), "Ertrag je Kilowatt Leistung"], ["Leistung", mit(r["kwp"], "kWp", 1), "alle Flächen zusammen"]], "hinweise": r["hinweise"], "diagramm": {"einheit": "kWh", "keys": [f"{date.today().year}-{m:02d}" for m in range(1, 13)], "reihen": [["Erwarteter Ertrag", 3, [round(x, 1) for x in r["monate"]]]]}}
