"""Selbst entworfene Berichte: Ablage, Baum aus Geräten und Werten, Daten für Oberfläche, PDF und Excel."""
import json
import re
import secrets
import time
from symbole import ZEICHEN
from sprache import SPRACHEN
from datetime import datetime, timedelta

import abrechnung
import ha
from daten import DATEN, QUOTEN, VERHAELTNIS, tage, vorjahr, zeitraum
from zaehler import Falsch

TYPEN = ("kennzahl", "saeulen", "linie", "kreis", "rang", "tabelle", "text", "fest", *abrechnung.TYPEN)
RECHNUNG = ("summe", "mittel", "min", "max", "stand")
EINHEITEN = {"energy": "kWh", "volume": "m³", "distance": "km"}
FARBEN = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
# Fertig gerechnete Größen der App: Gerät im Baum -> [(Feld, Name, Einheit)]
FELDER = {
    "Gesamt": [("summe_eur", "Nebenkosten gesamt", "€"), ("netto_eur", "Nebenkosten nach Erstattung", "€")],
    "Strom": [("strom_kwh", "Netzbezug", "kWh"), ("haus_kwh", "Haushalt", "kWh"), ("strom_eur", "Stromkosten", "€"), ("haus_eur", "Stromkosten Haushalt", "€"), ("pkw_eur", "Stromkosten Ladestrom", "€"), ("last_kwh", "Verbrauch im Haus", "kWh"), ("ht_kwh", "Netzbezug Hochtarif", "kWh"), ("nt_kwh", "Netzbezug Niedertarif", "kWh")],
    "Solaranlage": [("pv_kwh", "Solarstrom erzeugt", "kWh"), ("eigen_kwh", "Selbst genutzt", "kWh"), ("einsp_kwh", "Einspeisung", "kWh"), ("autarkie", "Autarkiegrad", "%"), ("eigenquote", "Eigenverbrauchsquote", "%"), ("solar_eur", "Nutzen gesamt", "€"), ("eigen_eur", "Gesparter Strombezug", "€"), ("einsp_eur", "Einspeisevergütung", "€"), ("akku_ein", "Speicher geladen", "kWh"), ("akku_aus", "Speicher entladen", "kWh"), ("akku_eta", "Wirkungsgrad Speicher", "%")],
    "Heizung": [("heiz_eur", "Heizkosten gesamt", "€"), ("heiz_kwh", "Wärme gesamt", "kWh"), ("wp_kwh", "Wärmepumpe, Strom", "kWh"), ("wp_waerme", "Wärmepumpe, Wärme", "kWh"), ("jaz", "Arbeitszahl", ""), ("wp_eur", "Wärmepumpe, Kosten", "€"), ("ofen_kwh", "Elektroheizung", "kWh"), ("ofen_eur", "Elektroheizung, Kosten", "€"), ("oel_l", "Heizöl", "L"), ("oel_eur", "Heizölkosten", "€"), ("flu_l", "Flüssiggas", "L"), ("flu_eur", "Flüssiggaskosten", "€"), ("pel_kg", "Pellets", "kg"), ("pel_eur", "Pelletkosten", "€"), ("fern_kwh", "Fernwärme", "kWh"), ("fern_eur", "Fernwärmekosten", "€")],
    "Gas": [("gas_m3", "Gasverbrauch", "m³"), ("gas_kwh", "Gas in kWh", "kWh"), ("gas_eur", "Gaskosten", "€"), ("hgt", "Heizgradtage", "Kd"), ("kwh_hgt", "Gas je Heizgradtag", "kWh/Kd")],
    "Wasser": [("wasser_m3", "Wasserverbrauch", "m³"), ("wasser_eur", "Wasserkosten", "€"), ("fw_eur", "Frischwasser", "€"), ("aw_eur", "Abwasser", "€"), ("garten_m3", "Gartenwasser", "m³"), ("garten_eur", "Ersparnis Gartenwasser", "€")],
    "Firmenwagen": [("pkw_kwh", "Ladestrom", "kWh"), ("erst_eur", "Erstattung Ladestrom", "€"), ("km", "Gefahrene Kilometer", "km"), ("auto_ein", "Auto geladen", "kWh"), ("auto_aus", "Auto gibt zurück", "kWh")],
}
APP = {f"app:{f}": (n, e, f) for l in FELDER.values() for f, n, e in l}


def _b(typ, titel, breite, hoehe, werte=(), **mehr):
    return {"typ": typ, "titel": titel, "breite": breite, "hoehe": hoehe, "werte": [{"id": f"app:{f}", "farbe": c} for f, c in werte], **mehr}


# Ausgangspunkt, wenn eine Standardseite zum ersten Mal bearbeitet wird: das Original als Bausteine
FEST = {"kennzahlen": "Kennzahlen", "verbraucher": "Wer verbraucht was?", "abrechnung": "Abrechnung für den Arbeitgeber"}
_KZ, _VJ = _b("fest", "", 12, 1, teil="kennzahlen"), {"vergleich": True}
SEITEN = {
    "uebersicht": ("Übersicht", ["kennzahlen", "verbraucher"], [
        _KZ, _b("saeulen", "Kosten", 12, 2, [("strom_eur", 4), ("fw_eur", 1), ("aw_eur", 7), ("gas_eur", 2)], **_VJ),
        _b("tabelle", "Nach Bereich", 6, 2, [("strom_eur", 4), ("gas_eur", 2), ("wasser_eur", 1), ("erst_eur", 7)], inhalt="summen"),
        _b("kennzahl", "Unterm Strich", 6, 1, [("summe_eur", 1), ("erst_eur", 2), ("netto_eur", 3), ("eigen_eur", 4)]),
        _b("tabelle", "Alle Werte", 12, 2, [("strom_kwh", 4), ("gas_m3", 2), ("wasser_m3", 1), ("strom_eur", 4), ("gas_eur", 2), ("wasser_eur", 1), ("summe_eur", 3)])]),
    "strom": ("Strom", ["kennzahlen", "verbraucher"], [
        _KZ, _b("saeulen", "Kosten", 6, 2, [("haus_eur", 4), ("pkw_eur", 7)], **_VJ), _b("saeulen", "Verbrauch", 6, 2, [("haus_kwh", 4), ("pkw_kwh", 7)], **_VJ),
        _b("fest", "", 6, 2, teil="verbraucher"), _b("saeulen", "Balkonkraftwerk", 6, 2, [("eigen_kwh", 3), ("einsp_kwh", 1)]),
        _b("tabelle", "Alle Werte", 12, 2, [("strom_kwh", 4), ("pkw_kwh", 7), ("pv_kwh", 3), ("einsp_kwh", 1), ("haus_eur", 4), ("pkw_eur", 7), ("strom_eur", 2)])]),
    "gas": ("Gas", ["kennzahlen"], [
        _KZ, _b("saeulen", "Kosten", 6, 2, [("gas_eur", 2)], **_VJ), _b("saeulen", "Verbrauch", 6, 2, [("gas_kwh", 2)], **_VJ),
        _b("saeulen", "Gas je Heizgradtag", 6, 2, [("kwh_hgt", 2)], **_VJ), _b("saeulen", "Heizgradtage", 6, 2, [("hgt", 1)], **_VJ),
        _b("tabelle", "Alle Werte", 12, 2, [("gas_m3", 2), ("gas_kwh", 2), ("hgt", 1), ("gas_eur", 2)])]),
    "wasser": ("Wasser", ["kennzahlen"], [
        _KZ, _b("saeulen", "Kosten", 6, 2, [("fw_eur", 1), ("aw_eur", 7)], **_VJ), _b("saeulen", "Verbrauch", 6, 2, [("wasser_m3", 1)], **_VJ),
        _b("tabelle", "Alle Werte", 12, 2, [("wasser_m3", 1), ("fw_eur", 1), ("aw_eur", 7), ("wasser_eur", 2)])]),
    "pkw": ("Firmenwagen", ["kennzahlen", "abrechnung"], [
        _KZ, _b("saeulen", "Erstattung", 6, 2, [("erst_eur", 7)], **_VJ), _b("saeulen", "Auto geladen und zurückgegeben", 6, 2, [("auto_ein", 7), ("auto_aus", 3)], gestapelt=False), _b("saeulen", "Ladestrom", 6, 2, [("pkw_kwh", 7)], **_VJ),
        _b("saeulen", "Gefahrene Kilometer", 6, 2, [("km", 1)]), _b("fest", "", 6, 2, teil="abrechnung"),
        _b("tabelle", "Alle Werte", 12, 2, [("pkw_kwh", 7), ("erst_eur", 7), ("km", 1)])]),
}
def _a(art, breite=12, titel=None):
    from analyse import ARTEN
    return {"typ": "analyse", "titel": ARTEN[art][0] if titel is None else titel, "breite": breite, "hoehe": 2, "werte": [], "art": art}


SEITEN["pv"] = ("Solaranlage", [], [
    _a("solar", titel=""), _b("saeulen", "Wohin der Solarstrom geht", 6, 2, [("eigen_kwh", 3), ("einsp_kwh", 4)], **_VJ), _b("linie", "Autarkiegrad", 6, 2, [("autarkie", 1)], **_VJ),
    _a("tagesprofil", titel="Der typische Tag"), _a("speicher"), _b("saeulen", "Speicher geladen und entladen", 12, 2, [("akku_ein", 1), ("akku_aus", 3)], gestapelt=False), _a("amortisation"), _a("speichercheck"),
    _b("tabelle", "Alle Werte", 12, 2, [("pv_kwh", 4), ("eigen_kwh", 3), ("einsp_kwh", 4), ("strom_kwh", 1), ("autarkie", 1), ("solar_eur", 3)])])
SEITEN["heizung"] = ("Heizung", [], [
    _a("heizung", titel=""), _b("saeulen", "Heizkosten", 12, 2, [("gas_eur", 2), ("wp_eur", 1), ("ofen_eur", 4), ("oel_eur", 5), ("flu_eur", 8), ("pel_eur", 6), ("fern_eur", 7)], **_VJ),
    _a("waermepumpe"), _b("linie", "Arbeitszahl", 6, 2, [("jaz", 1)], **_VJ), _b("saeulen", "Wärmepumpe: Strom und Wärme", 6, 2, [("wp_kwh", 1), ("wp_waerme", 2)], gestapelt=False), _a("ofen"), _a("vorrat"), _b("saeulen", "Heizgradtage", 12, 1, [("hgt", 1)], **_VJ)])
SCHALTER = ("gross", "vergleich", "summiert", "gefuellt", "prozent", "beschriftung", "punkte", "glatt", "trend", "voll", "filter", "verlauf_klein")
WAHL = {"rechnung": ("", *RECHNUNG), "inhalt": ("verlauf", "summen"), "legende": ("unten", "rechts", "oben", "keine"), "bedingt": ("", "balken", "farben", "pfeile")}


class Entwuerfe:
    def __init__(self, sp):
        self.sp, self.meta, self.meta_am, self.cache = sp, {}, 0, {}
        self.kosten = self.klima = None
        try:
            # Berichte aus älteren Versionen um neue Angaben ergänzen
            self.l = [{**e, **self.pruefe(e)} for e in json.loads((DATEN / "entwuerfe.json").read_text("utf-8"))]
        except (OSError, ValueError):
            self.l = []

    def sichere(self):
        DATEN.mkdir(parents=True, exist_ok=True)
        neu = DATEN / "entwuerfe.neu"
        neu.write_text(json.dumps(self.l, ensure_ascii=False, indent=1), "utf-8")
        neu.replace(DATEN / "entwuerfe.json")

    def hole(self, i):
        e = next((x for x in self.l if x["id"] == i), None)
        if not e and i.startswith("std-") and i[4:] in SEITEN:
            n, _, l = SEITEN[i[4:]]
            return {**self.pruefe({"id": i, "name": n, "bausteine": self.passend([{**b, "id": f"{i[4:]}{k}"} for k, b in enumerate(l, 1)])}), "id": i, "original": True}
        if not e:
            raise Falsch("Diesen Bericht gibt es nicht mehr.")
        return e

    def passend(self, l):
        """Bausteine und Werte weglassen, die zu den ausgewählten Themen und vorhandenen Geräten nichts zeigen"""
        from analyse import ARTEN
        q, weg, aus = self.sp.quellen(), set(self.sp.weg()), []
        gibt = {f for x in self.sp.satz.values() for f in x}
        gibt |= {f for f, (z, n, _) in QUOTEN.items() if z in gibt and n in gibt} | ({"kwh_hgt"} if {"gas_kwh", "hgt"} <= gibt else set())
        for b in l:
            if self.sp.e["optionen"]["privat"]:  # privates Auto: Kosten statt Erstattung
                if b["typ"] == "fest" and b.get("teil") == "abrechnung":
                    continue
                if any(w["id"] == "app:erst_eur" for w in b["werte"]) and not any(w["id"] == "app:strom_eur" or w["id"] == "app:summe_eur" for w in b["werte"]):
                    b = {**b, "titel": "Ladekosten" if b["titel"] == "Erstattung" else b["titel"], "werte": [{**w, "id": "app:pkw_eur"} if w["id"] == "app:erst_eur" else w for w in b["werte"]]}
            if b["typ"] == "analyse":
                _, themen, _, braucht = ARTEN[b["art"]]
                if not any(self.sp.aktiv(t) for t in themen) or (b["titel"] or b["art"] not in ("solar", "heizung")) and b["art"] != "amortisation" and not all(any(q.get(x) for x in g) or g == ("einspeisung",) and self.sp.e["optionen"]["null"] for g in braucht) or b["art"] in ("speichercheck", "tagesprofil") and not q.get("einspeisung"):
                    continue
            elif b["werte"]:
                da = [w for w in b["werte"] if w["id"][:4] != "app:" or w["id"][4:] == "strom_kwh" or w["id"][4:] not in weg and w["id"][4:] in gibt]
                if not da and b["typ"] != "fest":
                    continue
                b = {**b, "werte": da}
            aus.append(b)
        return aus or l

    def seite(self, k):
        """Bearbeitete Standardseite oder None"""
        e = next((x for x in self.l if x["id"] == f"std-{k}"), None)
        return e if e and e["bausteine"] else None

    @staticmethod
    def bausteine(liste, seite=""):
        """Nur bekannte Angaben übernehmen"""
        text = lambda v, n: str(v or "")[:n]
        l = []
        for x in (liste or [])[:60]:
            if x.get("typ") not in TYPEN or x["typ"] == "fest" and x.get("teil") not in FEST:
                continue
            w = [{"id": text(v.get("id"), 200), "name": text(v.get("name"), 80), "farbe": min(8, max(1, int(v.get("farbe") or 1))), "kosten": bool(v.get("kosten")), "linie": bool(v.get("linie")), "nummer": text(v.get("nummer"), 40)} for v in (x.get("werte") or [])[:24] if re.fullmatch(r"[a-z0-9_]+[.:][a-z0-9_]+", text(v.get("id"), 200))]
            l.append({"id": re.sub(r"\W", "", text(x.get("id"), 20)) or secrets.token_hex(4), "typ": x["typ"], "titel": text(x.get("titel"), 100), "breite": min(12, max(3, int(x.get("breite") or 6))), "hoehe": min(3, max(1, int(x.get("hoehe") or 2))), "werte": w, "text": text(x.get("text"), 4000),
                      "gestapelt": bool(x.get("gestapelt", True)), "summenzeile": bool(x.get("summenzeile", True)), "quelle": re.sub(r"\W", "", text(x.get("quelle"), 20)), "eigen": bool(x.get("eigen")), **{k: bool(x.get(k)) for k in SCHALTER}, **{k: x.get(k) if x.get(k) in m else m[0] for k, m in WAHL.items()}, **({"teil": x["teil"], "seite": x.get("seite") if x.get("seite") in SEITEN else seite or "uebersicht"} if x["typ"] == "fest" else {}), **(abrechnung.zusatz(x) if x["typ"] in abrechnung.TYPEN else {})})
        return l

    @classmethod
    def pruefe(cls, b):
        name = str(b.get("name") or "")[:60].strip()
        if not name:
            raise Falsch("Bitte gib dem Bericht einen Namen.")
        i = str(b.get("id") or "")
        feste = i[4:] if i.startswith("std-") and i[4:] in SEITEN else ""
        x, ex = b.get("excel"), None
        if isinstance(x, dict) and x.get("blaetter"):
            bl = [{"id": re.sub(r"\W", "", str(y.get("id") or ""))[:20] or secrets.token_hex(4), "name": re.sub(r"[\[\]:*?/\\]", " ", str(y.get("name") or ""))[:31].strip(" '") or f"Blatt {n}", "quer": bool(y.get("quer")), "bausteine": cls.bausteine(y.get("bausteine"), feste)} for n, y in enumerate(x["blaetter"][:20], 1)]
            ex = {"stufe": x.get("stufe") if x.get("stufe") in ("tag", "monat") else "", "daten": bool(x.get("daten", True)), "blaetter": bl}
        y, pd = b.get("pdf"), None
        if isinstance(y, dict) and y.get("blaetter"):
            t = lambda k, n: str(y.get(k) or "")[:n]
            logo = t("logo", 400000)
            pd = {"stufe": y.get("stufe") if y.get("stufe") in ("tag", "monat") else "", "quer": bool(y.get("quer")), "kopf": y.get("kopf") if y.get("kopf") in ("bericht", "brief", "ohne") else "bericht", "betreff": t("betreff", 160), "absender": t("absender", 400), "empfaenger": t("empfaenger", 400), "fuss": t("fuss", 300),
                  "akzent": min(8, max(0, int(y.get("akzent") or 0))), "seitenzahl": bool(y.get("seitenzahl", True)), "logo": logo if re.fullmatch(r"data:image/(png|jpeg);base64,[A-Za-z0-9+/=]+", logo) else "",
                  "blaetter": [{"id": re.sub(r"\W", "", str(z.get("id") or ""))[:20] or secrets.token_hex(4), "name": str(z.get("name") or "")[:31].strip() or f"Seite {n}", "quer": bool(z.get("quer", y.get("quer"))), "bausteine": cls.bausteine(z.get("bausteine"), feste)} for n, z in enumerate(y["blaetter"][:20], 1)]}
        return {"name": name, "rubrik": str(b.get("rubrik") or "")[:40].strip() or "Eigene Berichte", "symbol": b.get("symbol") if b.get("symbol") in ZEICHEN else "", "sprache": b.get("sprache") if b.get("sprache") in SPRACHEN else "", "partei": re.sub(r"\W", "", str(b.get("partei") or ""))[:20], "bausteine": cls.bausteine(b.get("bausteine"), feste), "excel": ex, "pdf": pd}

    def speichere(self, b):
        neu, i = self.pruefe(b), str(b.get("id") or "")
        std = i.startswith("std-")
        if std:
            if i[4:] not in SEITEN:
                raise Falsch("Diese Seite gibt es nicht.")
            neu = {**neu, "id": i, "name": SEITEN[i[4:]][0]}
            self.l = [*[x for x in self.l if x["id"] != i], neu]
        else:
            if any(x["name"].lower() == neu["name"].lower() and x["id"] != i and not x["id"].startswith("std-") for x in self.l):
                raise Falsch("Einen Bericht mit diesem Namen gibt es schon.")
            if i and b.get("zurueck") is True and re.fullmatch(r"[0-9a-f]{8}", i) and not any(x["id"] == i for x in self.l):  # Löschen rückgängig machen
                neu["id"] = i
                p = b.get("platz")
                self.l.insert(p if isinstance(p, int) and 0 <= p <= len(self.l) else len(self.l), neu)
            elif i:
                alt = self.hole(i)
                neu = {**alt, **neu}
                self.l = [neu if x["id"] == alt["id"] else x for x in self.l]
            else:
                neu["id"] = secrets.token_hex(4)
                self.l.append(neu)
        self.sichere()
        return neu

    def loesche(self, i):
        self.hole(i)
        self.l = [x for x in self.l if x["id"] != i]
        self.sichere()

    # ---------- Werte ----------
    async def lade_meta(self):
        if time.time() - self.meta_am < 300 and self.meta:
            return
        l = (await ha.frage({"type": "recorder/list_statistic_ids"}))[0]
        self.meta = {x["statistic_id"]: {"art": "summe" if x.get("has_sum") else "mittel", "einheit": EINHEITEN.get(x.get("unit_class")) or x.get("display_unit_of_measurement") or x.get("statistics_unit_of_measurement") or "", "klasse": x.get("unit_class"), "name": x.get("name")} for x in l if not self.sp.zaehler.fremd(x["statistic_id"])}
        for i, (n, *_) in self.kosten.werte().items() if self.kosten else ():
            self.meta[i] = {"art": "summe", "einheit": "€", "klasse": None, "name": n}
        for i, (n, e, *_) in self.klima.werte().items() if self.klima else ():
            self.meta[i] = {"art": "summe", "einheit": e, "klasse": None, "name": n}
        self.meta_am = time.time()

    def vergiss(self):
        """Nach einer Ablesung sind Werte und Verzeichnis veraltet"""
        self.cache, self.meta_am = {}, 0

    async def baum(self):
        await self.sp.lade()
        self.meta_am = 0
        await self.lade_meta()
        zust, ger, ent, ber, eta, lab = await ha.frage({"type": "get_states"}, *({"type": f"config/{x}_registry/list"} for x in ("device", "entity", "area", "floor", "label")))
        zust = {s["entity_id"]: s for s in zust}
        label = {x["label_id"]: x["name"] for x in lab}
        dev, en, area = {d["id"]: d for d in ger}, {e["entity_id"]: e for e in ent}, {a["area_id"]: a for a in ber}
        etage = {f["floor_id"]: (f.get("level") if f.get("level") is not None else 99, f["name"]) for f in eta}
        g = {}
        for i, m in self.meta.items():
            mehr = {}
            if i[:7] == "kosten:":
                rein, geraet, name = ("0c", "Erfasste Kosten"), self.kosten.werte()[i][1], m["name"].split(", ")[-1]
            elif i[:6] == "klima:":
                rein, geraet, name = ("0d", "Lüften"), self.klima.werte()[i][2], m["name"].split(", ")[-1]
            elif ":" in i:
                rein, geraet, name = ("0b", "Von Hand abgelesen" if i.startswith("auswertungen:") else "Eigene Statistiken"), "Statistiken", m["name"] or i
            else:
                e = en.get(i, {})
                d = dev.get(e.get("device_id"), {})
                a = area.get(e.get("area_id") or d.get("area_id"))
                et = etage.get((a or {}).get("floor_id"), (100, ""))
                rein = (f"1{et[0] + 50:04d}{et[1]}{a['name']}", a["name"]) if a else ("9", "Ohne Bereich")
                voll = (self.sp.S.get(i, {}).get("attributes") or {}).get("friendly_name") or i
                geraet = d.get("name_by_user") or d.get("name") or "Ohne Gerät"
                name = e.get("name") or e.get("original_name") or voll
                if name.lower().startswith(geraet.lower()) and len(name) > len(geraet) + 1:
                    name = name[len(geraet):].strip(" -–:") or name
                mehr = {"labels": sorted({label[x] for x in [*(e.get("labels") or []), *(d.get("labels") or [])] if x in label}, key=str.lower), "integration": e.get("platform") or ""}
                if i in zust:
                    mehr |= {"jetzt": str(zust[i].get("state", "")), "je": (zust[i].get("attributes") or {}).get("unit_of_measurement") or ""}
            g.setdefault(rein, {}).setdefault(geraet, []).append({"id": i, "name": name, "einheit": m["einheit"], "art": m["art"], **mehr})
        weg = self.sp.weg()
        aus = [{"name": "Auswertung", "geraete": [{"name": k, "werte": [{"id": f"app:{f}", "name": n, "einheit": e, "art": "mittel" if f in VERHAELTNIS else "summe"} for f, n, e in l if f not in weg]} for k, l in FELDER.items() if any(f not in weg for f, _, _ in l) and self.sp.quellen()]}]
        for (_, n), gl in sorted(g.items()):
            aus.append({"name": n, "geraete": [{"name": k, "werte": sorted(w, key=lambda x: x["name"].lower())} for k, w in sorted(gl.items(), key=lambda x: x[0].lower())]})
        return aus

    async def tageswerte(self, ids, von, bis):
        """{id: {Tag: Zeile}} aus der Langzeitstatistik, fünf Minuten gemerkt"""
        jetzt = time.time()
        self.cache = {k: v for k, v in self.cache.items() if jetzt - v[0] < 300}
        eigen = {i for i in ids if i[:7] == "kosten:" or i[:6] == "klima:"}
        ks, kl = [i for i in eigen if i[:7] == "kosten:"], [i for i in eigen if i[:6] == "klima:"]
        extra = {}
        if ks:
            strom = sorted({x for x in map(self.kosten.strom_von, ks) if x in self.meta})
            extra |= self.kosten.reihen(ks, von, bis, await self.tageswerte(strom, von, bis) if strom else {}, self.sp.P)
        if kl:
            await self.klima.zaehle()
            extra |= self.klima.reihen(kl, von, bis)
        ids = [i for i in ids if i not in eigen]
        fehlt = [i for i in ids if (i, von, bis) not in self.cache]
        if fehlt:
            tz = self.sp.tz
            iso = lambda d: datetime(d.year, d.month, d.day, tzinfo=tz).isoformat()
            r = (await ha.frage({"type": "recorder/statistics_during_period", "start_time": iso(von), "end_time": iso(bis + timedelta(1)), "statistic_ids": fehlt, "period": "day", "types": ["change", "mean", "min", "max", "state"], "units": EINHEITEN}))[0]
            for i in fehlt:
                z = {}
                for x in r.get(i, []):
                    if self.meta.get(i, {}).get("klasse") == "distance" and not 0 <= (x.get("change") or 0) <= 2500:
                        continue
                    z[(datetime.fromtimestamp(x["start"] / 1000, tz) + timedelta(hours=12)).date()] = x
                self.cache[(i, von, bis)] = (jetzt, z)
        return {**extra, **{i: self.cache[(i, von, bis)][1] for i in ids}}

    async def daten(self, werte, von, bis, stufe=None):
        """werte: [(id, kosten)]. Liefert je Wert Reihe, Vorjahr und Kennzahlen."""
        sp = self.sp
        await sp.lade()
        await self.lade_meta()
        A = sp.auswertung(von, bis, stufe or None)
        heute, ende = sp.heute(), min(bis, sp.heute())
        ids = sorted({i for i, _ in werte if i in self.meta})
        jetzt = await self.tageswerte(ids, von, ende) if ids and von <= heute else {}
        alt = await self.tageswerte(ids, vorjahr(von), vorjahr(bis)) if ids else {}
        eimer = {}
        for d in tage(von, bis):
            eimer.setdefault(d.isoformat() if A["stufe"] == "tag" else d.isoformat()[:7], []).append(d)
        ist = [d for d in tage(von, bis) if d <= ende]
        rund = lambda v: None if v is None else round(v, 4)
        aus = {}
        for i, kosten in dict.fromkeys(werte):
            k = i + ("|eur" if kosten else "")
            if i in APP:
                n, e, f = APP[i]
                if f in VERHAELTNIS:  # Verhältnis: hier gibt es keine Summe
                    x, v = A["summe"].get(f), A["vergleich"].get(f) or {}
                    l = [y for y in A["werte"][f] if y is not None]
                    aus[k] = {"name": n, "einheit": e, "art": "mittel", "reihe": A["werte"][f], "vorjahr": A["vorjahr"][f], "summe": None, "mittel": rund(x), "min": min(l, default=None), "max": max(l, default=None), "stand": None, "alt": v.get("alt"), "neu": v.get("neu")}
                    continue
                v, su = A["vergleich"].get(f), A["summe"].get(f)
                r = A["werte"][f]
                da = [sp.satz[d][f] for d in ist if f in sp.satz.get(d, {})]
                nt = sum(A["tage"])
                v = v if v and not v["ab"] else None  # nur vergleichen, wenn das Vorjahr vollständig ist
                aus[k] = {"name": n, "einheit": e, "art": "summe", "reihe": r, "vorjahr": A["vorjahr"][f], "summe": su, "mittel": rund(su / nt) if su is not None and nt else None, "min": rund(min(da, default=None)), "max": rund(max(da, default=None)), "stand": None, "alt": v["alt"] if v else None, "neu": v["neu"] if v else None}
                continue
            m = self.meta.get(i)
            if not m:
                aus[k] = {"name": i, "einheit": "", "art": "summe", "reihe": [None] * len(eimer), "vorjahr": [None] * len(eimer), "fehlt": True, **dict.fromkeys(("summe", "mittel", "min", "max", "stand", "alt", "neu"))}
                continue
            su = m["art"] == "summe"
            geld = kosten and su and m["einheit"] == "kWh"
            Z, V = jetzt.get(i, {}), alt.get(i, {})
            wert = lambda z, d: None if d not in z else ((z[d].get("change") or 0) * (sp.P(d)["s_ap"] if geld else 1) if su else z[d].get("mean"))
            def fasse(z, tl):
                l = [x for x in (wert(z, d) for d in tl) if x is not None]
                return None if not l else sum(l) if su else sum(l) / len(l)
            voll = bool(V) and min(V) <= vorjahr(von) + timedelta(3)
            tage_alt = [vorjahr(d) for d in ist]
            reihe = [fasse(Z, [d for d in t if d <= ende]) for t in eimer.values()]
            erst = min(V) if V else None
            vj = [fasse(V, [vorjahr(d) for d in t]) if erst and vorjahr(t[0]) >= erst - timedelta(1) else None for t in eimer.values()]
            ges = fasse(Z, ist)
            tw = [x for x in (wert(Z, d) for d in ist) if x is not None]
            mi = [Z[d].get("min") for d in Z if Z[d].get("min") is not None] if not su else tw
            ma = [Z[d].get("max") for d in Z if Z[d].get("max") is not None] if not su else tw
            name = (sp.S.get(i, {}).get("attributes") or {}).get("friendly_name") or m["name"] or i
            stand = next((Z[d].get("state") for d in sorted(Z, reverse=True) if Z[d].get("state") is not None), None)
            aus[k] = {"name": name, "einheit": "€" if geld else m["einheit"], "art": m["art"], "reihe": [rund(x) for x in reihe], "vorjahr": [rund(x) for x in vj], "summe": rund(ges) if su else None, "mittel": rund(sum(tw) / len(tw)) if tw else None,
                      "min": rund(min(mi, default=None)), "max": rund(max(ma, default=None)), "stand": rund(stand) if su and not geld else None, "alt": rund(fasse(V, tage_alt)) if voll else None, "neu": rund(ges)}
        return {"von": von.isoformat(), "bis": bis.isoformat(), "ende": ende.isoformat(), "stufe": A["stufe"], "titel": zeitraum(von, bis), "keys": A["keys"], "tage": A["tage"], "laufend": A["laufend"], "werte": aus, "_A": A}


def schluessel(w):
    return w["id"] + ("|eur" if w["kosten"] else "")


def bausteine_von(e, art=""):
    """Bausteine des Berichts oder seines eigenen Excel- oder PDF-Layouts"""
    return [b for x in e[art]["blaetter"] for b in x["bausteine"]] if art and e.get(art) else e["bausteine"]


def alle_werte(e, art=""):
    l = bausteine_von(e, art)
    return [(w["id"], w["kosten"]) for b in l for w in b["werte"]], any(b.get("teil") == "verbraucher" for b in l)


def rechnung(b, v):
    """Welche Kennzahl ein Baustein zeigt: Zähler werden summiert, Messwerte gemittelt"""
    r = b["rechnung"]
    return r if r and not (r == "summe" and v["art"] == "mittel") and not (r == "stand" and v["stand"] is None) else ("summe" if v["art"] == "summe" else "mittel")


RNAME = {"summe": "Summe", "mittel": "Mittelwert", "min": "Minimum", "max": "Maximum", "stand": "Zählerstand"}


def stellen(x, e):
    """Sinnvolle Nachkommastellen"""
    if x is None:
        return 0
    return 2 if e == "€" else 0 if abs(x) >= 1000 else 1 if abs(x) >= 10 else 2
