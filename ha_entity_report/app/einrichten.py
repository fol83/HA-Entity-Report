"""Setzt die Angaben zu „Mein Zuhause“ um: Messgeräte zuordnen, Zähler, Berichte und Kennzahlen anlegen, nach Änderungen aufräumen."""
import copy
import logging
import re
import time

import bedarf
import ha
import split
import split_ha
import vorlagen
import zuhause
from daten import AKKU, THEMEN, sichere_einstellungen
from sprache import T
from zaehler import ARTEN, Falsch

log = logging.getLogger("einrichten")
MESSART = {"kWh": "energie", "MWh": "energie", "m³": "volumen", "km": "strecke", "L": "menge", "kg": "menge", "Rm": "", "Einheiten": ""}
# Wo neue Zähler vermutlich hängen, erster Treffer zählt
ORT = (("wallbox|auto|km|kraftstoff", r"garage|carport|einfahrt|stellplatz"), ("garten|brunnen|zisterne", r"garten|au(ß|ss)en|terrasse"), ("", r"hausanschluss|z(ä|ae)hler|technik|heizung|hwr|hauswirtschaft|keller"))
ALT = ("steckbrief", "solar", "solar_amort", "solar_speicher", "solar_check", "gaswetter", "wpcheck", "ofencheck", "vorrat", "wassercheck", "stromfresser", "tarifcheck", "elektro", "mietspiegel")
MERKT = ("themen", "anlage", "optionen", "quellen", "split")


class Einrichten:
    def __init__(self, sp, en, gd, ks, vl, pl, uebersetze):
        self.sp, self.en, self.gd, self.ks, self.vl, self.pl, self.uebersetze = sp, en, gd, ks, vl, pl, uebersetze

    # ---------- Stand ----------
    def profil(self):
        p = self.sp.e.get("zuhause")
        if p and "auto" in p and "geraete" not in p["akku"]:  # bis 1.17.3 galten Bauart und Kapazität für alle Speicher zusammen
            p = self.sp.e["zuhause"] = zuhause.pruefe(p, p)
        if p and "auto" not in p:  # Angaben aus Version 1.16
            p = self.sp.e["zuhause"] = zuhause.pruefe(p, p)
            g = bedarf.gebaut(self.sp.e)
            g["kosten"] = [k["buchung"] for k in p["kosten"] if k["buchung"]]
            if p["entitaeten"]:
                g["entitaeten"] = [k for k in zuhause.ENT if k in ("wohnkosten", "energiekosten", "hochrechnung", "je_m2", "waerme", "klasse", "solar_soll", "solar_monat", "autarkie", "bezahlt", "co2", "termin")]
        g = bedarf.gebaut(self.sp.e)
        if p and not g.get("alt"):  # Berichte und Dashboard, die Version 1.16 angelegt hat, gehören auch dazu
            g["alt"] = True
            if not g["berichte"]:
                name = {x["name"].lower(): x["id"] for x in self.en.l if x["rubrik"] == "Eigene Berichte"}
                for v in self.vl.fertig:
                    k = v["id"][7:]
                    for n in (v["name"], T(v["name"]), *(["Heizöl und Pellets: Vorrat"] if k == "vorrat" else [])):
                        if k in ALT and n.lower() in name:
                            g["berichte"][k] = name[n.lower()]
            if self.sp.e.get("zuhause_dashboard") and "zuhause_dashboard_stand" not in self.sp.e:
                self.sp.e["zuhause_dashboard_stand"] = zuhause.dashboard_stand(self.sp, p)
            sichere_einstellungen(self.sp.e)
        return p

    def uebrig(self):
        e, p = self.sp.e, self.profil()
        l = bedarf.uebrig(e, p, self.sp.zaehler.l, self.en.l, self.ks.l)
        for x in l:
            if x["typ"] == "entitaet":
                x["name"] = zuhause.ENT[x["id"]][0] if x["id"] in zuhause.ENT else x["id"]
                x["entitaet"] = (e["zuhause_gebaut"].get("kennungen") or {}).get(x["id"], "")
            if x["typ"] == "klima" and (n := len(split_ha.stand(e).get(x["id"], {}).get("k", []))):
                x["grund"] = f"Mit den Herstellerangaben verschwinden {n} Entitäten, die diese App dafür angelegt hat. Deine Sensoren bleiben."
            if x["typ"] == "quelle":
                from geraete import NAMEN
                x["name"] = NAMEN.get(x["id"], x["id"])
            if x["typ"] == "bericht":
                x["plaene"] = sum(1 for y in self.pl.l if y["bericht"] == e["zuhause_gebaut"]["berichte"][x["id"]])
        if e.get("zuhause_dashboard") and p and p["entitaeten"] and e.get("zuhause_dashboard_stand") != zuhause.dashboard_stand(self.sp, p):
            l.append({"typ": "dashboard", "id": "dashboard", "name": "Dashboard „Mein Zuhause“ neu aufbauen", "entitaet": "", "werte": 0, "grund": "Es zeigt noch den Stand vor der Änderung. Eigene Änderungen daran gehen verloren."})
        elif e.get("zuhause_dashboard") and not (p and p["entitaeten"]):
            l.append({"typ": "dashboard", "id": "dashboard_weg", "name": "Dashboard „Mein Zuhause“", "entitaet": "", "werte": 0, "grund": "Ohne die Kennzahlen bleibt es leer"})
        return l

    def stand(self):
        v = self.sp.e.get("zuhause_vorher")
        l = self.uebrig()
        return {"liste": l, "zurueck": bool(v and l), "seit": v["seit"] if v else None, "war": self.kurz(v["profil"]) if v else None, "ist": self.kurz(self.profil())}

    @staticmethod
    def kurz(p):
        """Die Angaben in ein paar Stichworten, damit man sieht, was sich geändert hat"""
        if not p:
            return ["Keine Angaben"]
        H = {"gas": "Gas", "oel": "Heizöl", "fluessig": "Flüssiggas", "fern": "Fernwärme", "wp": "Wärmepumpe", "pellets": "Pellets", "ofen": "Elektroheizung", "kamin": "Kamin"}
        l = [{"eigentuemer": "Eigentum", "vermieter": "Vermietung", "mieter": "Miete"}.get(p["rolle"], "")]
        l += ["Zentralheizung"] if p["zentral"] else [H[x] for x in p["heiz"]]
        l += ["Solaranlage"] if p["pv"]["an"] else []
        l += ["Balkonkraftwerk"] if p["balkon"]["an"] else []
        n = len(bedarf.speicher(p))
        l += ["Speicher" if n == 1 else f"{n} Speicher"] if n else []
        l += [{"privat": "E-Auto", "firma": "Firmenwagen", "beides": "Firmenwagen und E-Auto"}[p["auto"]["wer"]]] if p["auto"]["an"] else []
        n = len(bedarf.klima(p))
        l += ["Klima oder Wärmepumpe" if n == 1 else f"{n} Klima- und Wärmepumpengeräte"] if n else []
        l += ["Auto als Speicher"] if p["auto"]["an"] and p["auto"]["rueck"] != "nein" else []
        l += [{"dynamisch": "Dynamischer Tarif", "htnt": "Hoch- und Niedertarif"}[p["strom"]["tarif"]]] if p["strom"]["tarif"] != "fest" else []
        l += [n for k, n in (("garten", "Gartenwasser"), ("zisterne", "Zisterne"), ("brunnen", "Brunnen")) if p["wasser"][k]]
        return [x for x in l if x]

    # ---------- Angaben übernehmen ----------
    def _uebernimm(self, p):
        """Angaben in Grunddaten, Anlage, Optionen, Themen und Kosten übertragen. Gelöscht wird nichts."""
        sp, e = self.sp, self.sp.e
        g, a = bedarf.gebaut(e), e["anlage"]
        vorher = self.profil()
        zuhause.buche(p, self.ks)
        g["kosten"] = sorted({*g["kosten"], *(k["buchung"] for k in p["kosten"] if k["buchung"])})
        e["zuhause"] = p
        if p["flaeche"] or p["personen"]:
            self.gd.setze({"objekt": {**self.gd.d["objekt"], **{k: p[k] for k in ("flaeche", "personen") if p[k]}}})
        kwp = sum(x["kwp"] or 0 for x in p["pv"]["flaechen"]) * p["pv"]["an"] + (p["balkon"]["kwp"] or 0) * p["balkon"]["an"]
        kwh = (p["akku"]["kwh"] or 0) * p["akku"]["an"] + (p["balkon"]["kwh"] or 0) * (p["balkon"]["an"] and p["balkon"]["speicher"])
        for k, v in (("kwp", kwp), ("akku_kwh", kwh), ("start", p["pv"]["start"] if p["pv"]["an"] else ""), ("kosten", p["pv"]["kosten"] if p["pv"]["an"] else None), ("akku_kosten", p["akku"]["kosten"] if p["akku"]["an"] else None)):
            if v:
                a[k] = round(v, 3) if isinstance(v, float) else v
        if not bedarf.speicher(p):
            a["akku_kwh"] = a["akku_kosten"] = None
        dc = {f"akku{i}": x for i, _, x, _ in bedarf.speicher(p)}
        for k in AKKU:
            if dc:
                a[f"{k}_dc"] = dc.get(k, a[f"{k}_dc"] if e["quellen"].get(f"{k}_aus") else False)
        if vorher:  # Weggefallene Speicher: Die Zuordnung steht zum Bestätigen bereit, der Sensor selbst bleibt
            for i in {x[0] for x in bedarf.speicher(vorher)} - {x[0] for x in bedarf.speicher(p)}:
                for k in (f"akku{i}_ein", f"akku{i}_aus"):
                    if e["quellen"].get(k):
                        g["quellen"][k] = e["quellen"][k]
        if (k := bedarf.klima(p)):  # Weggefallene Geräte bleiben stehen, bis das bestätigt ist
            neu = {x["id"] for x in k}
            e["split"] = {"geraete": [*k, *(x for x in split.geraete(sp) if x["id"] not in neu)]}
            g["klima"] = sorted({*g["klima"], *neu})
        e["optionen"] = bedarf.optionen(p)
        alt = e.get("themen")
        if alt is None:  # ohne Auswahl war alles sichtbar: behalten, was schon benutzt wird
            alt = [t for t, l in THEMEN.items() if any(e["quellen"].get(x) for x in l)] + ["klima"] * bool(self.en.klima.raeume) + ["kosten"] * bool(self.ks.l) + ["zaehler"] * bool(sp.zaehler.l) + ["betrieb"] * any(x["art"] != "gebaeude" for x in self.ks.stellen)
        t = bedarf.themen(p, alt, bool(self.gd.d["parteien"]))
        e["themen"] = [x for x in THEMEN if x in t]

    def _merke(self):
        """Stand vor der ersten unbestätigten Änderung aufheben, damit sich alles zurückholen lässt"""
        e = self.sp.e
        if not e.get("zuhause_vorher"):
            e["zuhause_vorher"] = {"profil": copy.deepcopy(self.profil()), **{k: copy.deepcopy(e.get(k)) for k in MERKT}, "seit": time.time(), "neu": [], "entitaeten": list(bedarf.gebaut(e)["entitaeten"]), "anfang": copy.deepcopy(e.get("zuhause_anfang"))}
            if self.profil() is None and "zuhause_anfang" not in e:
                e["zuhause_anfang"] = {k: copy.deepcopy(e.get(k)) for k in MERKT if k not in ("quellen", "split")}

    async def _fertig(self):
        """Sichern und neu rechnen. Bleibt nichts zu bestätigen, ist auch der alte Stand nicht mehr nötig."""
        if not self.uebrig():
            self.sp.e.pop("zuhause_vorher", None)
        sichere_einstellungen(self.sp.e)
        self.en.vergiss()
        await self.sp.lade(True)

    async def speichere(self, b):
        alt = self.profil()
        p = zuhause.pruefe(b, alt)
        if not p["rolle"] or not p["art"]:
            raise Falsch("Sag noch, wie du wohnst.")
        self._merke()
        self._uebernimm(p)
        self._gleiche(p)
        await self._fertig()
        if p["entitaeten"]:
            await self.melde(True)

    def _gleiche(self, p):
        """Volleinspeisung: Ein Zähler misst Ertrag und Einspeisung"""
        q, g = self.sp.e["quellen"], bedarf.gebaut(self.sp.e)
        for x in bedarf.bedarf(p):
            if x.get("gleich") and q.get(x["gleich"]) and not q.get(x["platz"]):
                q[x["platz"]] = g["quellen"][x["platz"]] = q[x["gleich"]]

    async def melde(self, neu=False):
        p = self.profil()
        w = await zuhause.melde(self.en, p, neu)
        if neu and w:
            g = bedarf.gebaut(self.sp.e)
            g["kennungen"] = da = await zuhause.kennungen()  # was es in Home Assistant wirklich gibt
            g["entitaeten"][:] = [k for k in zuhause.ENT if k in da or k in w]
        sichere_einstellungen(self.sp.e)
        return w

    # ---------- Was fehlt noch? ----------
    def zaehler_zu(self, x, p=None):
        """Zähler zum Ablesen, der zu diesem Bedarf gehört: selbst angelegt oder schon vorhanden"""
        i = bedarf.gebaut(self.sp.e)["zaehler"].get(x["id"])
        z = next((z for z in self.sp.zaehler.l if z["id"] == i), None)
        if z or x["platz"] or not x["art"] or x["art"] in ("zwischen", "eigen", "waerme", "wallbox"):
            return z
        fremd = set(bedarf.gebaut(self.sp.e)["zaehler"].values())
        return next((z for z in self.sp.zaehler.l if z["art"] == x["art"] and z["id"] not in fremd), None)

    async def liste(self, p, vorschlag=None):
        """Alle nötigen Messwerte mit dem, was dafür schon da ist"""
        q, S, aus = self.sp.e["quellen"], self.sp.S, []
        for x in bedarf.bedarf(p):
            i = q.get(x["platz"]) if x["platz"] else ""
            z = self.zaehler_zu(x)
            if i and i.startswith("auswertungen:"):
                z = next((y for y in self.sp.zaehler.l if f"auswertungen:{y['id']}" == i), z)
            name = z["name"] if z and (not i or i.startswith("auswertungen:")) else (S.get(i, {}).get("attributes") or {}).get("friendly_name") or i
            einheit = "" if not x["art"] else x.get("einheit") or ARTEN[x["art"]][1]
            aus.append({**{k: x.get(k) for k in ("id", "platz", "name", "art", "pflicht", "warum", "groesse", "vorrat", "gleich")}, "hand": x.get("hand", True) and bool(x["art"]), "messart": "temperatur" if x["id"].startswith("temperatur") else MESSART.get(einheit, "energie"), "einheit": einheit, "farbe": ARTEN[x["art"]][7] if x["art"] else "fw", "ic": "baum" if x["art"] in ("holz", "pellets") else "tank" if x.get("vorrat") else ARTEN[x["art"]][8] if x["art"] else "sonne",
                        "da": {"id": i or f"auswertungen:{z['id']}", "name": name, "hand": bool(z) and (not i or i.startswith("auswertungen:")), "ablesungen": len(z["ablesungen"]) if z else 0, "zaehler": z["id"] if z else ""} if i or z else None, "vorschlag": (vorschlag or {}).get(x["platz"])})
        return aus

    def bereich(self, x, bereiche):
        for w, m in ORT:
            if re.search(w, f"{x['id']}|{x['art']}"):
                b = next((b["area_id"] for b in bereiche if re.search(m, b["name"], re.I)), None)
                if b:
                    return b
        return ""

    async def anlegen(self, b, sprache):
        """Ausgewähltes anlegen: {messen: {id: {art: sensor|hand, id, name, bereich}}, berichte: [...], entitaeten}"""
        p, e, g, fehler, neu = self.profil(), self.sp.e, bedarf.gebaut(self.sp.e), [], {"zaehler": 0, "quellen": 0, "berichte": 0, "entitaeten": 0}
        if not p:
            raise Falsch("Beantworte zuerst die Fragen zu deinem Zuhause.")
        merk = e.get("zuhause_vorher")
        B = {x["id"]: x for x in bedarf.bedarf(p)}
        areas = (await ha.frage({"type": "config/area_registry/list"}))[0]
        for i, w in (b.get("messen") or {}).items():
            x = B.get(i)
            if not x or not isinstance(w, dict):
                continue
            if w.get("art") == "sensor":
                s = str(w.get("id") or "")
                if x["platz"] and re.fullmatch(r"[a-z0-9_]+[.:][a-z0-9_]+", s) and e["quellen"].get(x["platz"]) != s:
                    e["quellen"][x["platz"]] = g["quellen"][x["platz"]] = s
                    neu["quellen"] += 1
            elif w.get("art") == "hand" and x["art"] and x.get("hand", True):
                z = self.zaehler_zu(x)
                try:
                    if not z:
                        n = str(w.get("name") or T(x["name"])).strip()[:50]
                        name, k = n, 2
                        while any(y["name"].lower() == name.lower() for y in self.sp.zaehler.l):
                            name, k = f"{n} {k}", k + 1
                        z = await self.sp.zaehler.speichere({"name": name, "art": x["art"], "einheit": x.get("einheit", ""), "bereich": w.get("bereich") if any(a["area_id"] == w.get("bereich") for a in areas) else self.bereich(x, areas), "nachkomma": ARTEN[x["art"]][9], "groesse": x.get("groesse"), "fuellsensor": w.get("fuellsensor") or ""})
                        g["zaehler"][i] = z["id"]
                        if merk:
                            merk["neu"].append(z["id"])
                        neu["zaehler"] += 1
                    if x["platz"]:
                        e["quellen"][x["platz"]] = g["quellen"][x["platz"]] = f"auswertungen:{z['id']}"
                except (Falsch, ha.HaFehler) as f:
                    fehler.append(f"{x['name']}: {f}")
        if any(e["quellen"].get(k) for k in ("oel", "fluessig")):
            m = {x["statistic_id"] for x in (await ha.frage({"type": "recorder/list_statistic_ids"}))[0] if x.get("unit_class") == "volume"}
            e.update({f"{k}_m3": e["quellen"].get(k) in m for k in ("oel", "fluessig")})
        self._gleiche(p)
        await self._fertig()
        neu["berichte"] = await self.berichte([str(x) for x in b.get("berichte") or []], sprache)
        if b.get("entitaeten") and not p["entitaeten"]:
            p["entitaeten"] = True
        if p["entitaeten"]:
            try:
                neu["entitaeten"] = len(await self.melde(True))
            except (Falsch, ha.HaFehler) as f:
                p["entitaeten"] = False
                fehler.append(str(f))
        await self._fertig()
        return {"neu": neu, "fehler": fehler}

    async def berichte(self, ids, sprache):
        """Passende Vorlagen als eigene Berichte anlegen, angepasst an Tarif, Fläche und Personen"""
        p, q, n = self.profil(), self.sp.quellen(), 0
        erlaubt, g = {k for k, *_ in bedarf.berichte(p)}, bedarf.gebaut(self.sp.e)["berichte"]
        da = {x["id"] for x in self.en.l}
        for i in ids[:30]:
            if i not in erlaubt or g.get(i) in da:
                continue
            v = self.vl.hole(f"fertig-{i}")
            f = self.vl.ersetze(v, {k: q[w] for k, w in vorlagen.AUS_QUELLE.items() if q.get(w)})
            vorlagen.passe_an(f, p, self.sp)
            f["bausteine"] = self.en.passend(f["bausteine"])
            sprache()
            self.uebersetze(vorlagen.alle_bausteine(f))
            if f["pdf"]:
                f["pdf"]["betreff"] = T(f["pdf"]["betreff"])
            name = T(v["name"])
            if any(x["name"].lower() == name.lower() for x in self.en.l):
                continue
            g[i] = self.en.speichere({"name": name, "rubrik": "Eigene Berichte", "bausteine": f["bausteine"], "pdf": f["pdf"], "excel": f["excel"]})["id"]
            if self.sp.e.get("zuhause_vorher"):
                self.sp.e["zuhause_vorher"]["neu"].append(g[i])
            n += 1
        return n

    # ---------- Bestätigen oder zurück ----------
    async def bestaetige(self, weg, bleibt):
        """weg: endgültig entfernen, bleibt: behalten und nicht mehr danach fragen. Jeweils [„typ:id“]"""
        e, g, n = self.sp.e, bedarf.gebaut(self.sp.e), 0
        offen = {f"{x['typ']}:{x['id']}": x for x in self.uebrig()}
        fehler, ent = [], []
        for s in weg:
            x = offen.get(s)
            if not x:
                continue
            t, i = x["typ"], x["id"]
            try:
                if t == "zaehler":
                    z = g["zaehler"][i]
                    for k, v in e["quellen"].items():
                        if v == f"auswertungen:{z}":
                            e["quellen"][k] = ""
                            g["quellen"].pop(k, None)
                    await self.sp.zaehler.loesche(z)
                    g["zaehler"].pop(i)
                elif t == "quelle":
                    e["quellen"][i] = ""
                    g["quellen"].pop(i)
                elif t == "bericht":
                    b = g["berichte"].pop(i)
                    self.en.loesche(b)
                    self.pl.nimm_weg(b)
                elif t == "entitaet":
                    ent.append(i)
                elif t == "kosten":
                    self.ks.loesche(i)
                    g["kosten"].remove(i)
                elif t == "klima":
                    e["split"] = {"geraete": [y for y in split.geraete(self.sp) if y["id"] != i]}
                    g["klima"].remove(i)
                    await split_ha.entferne(self.sp, i)
                elif i == "dashboard":
                    continue  # erst, wenn alles andere erledigt ist
                elif i == "dashboard_weg":
                    l = (await ha.frage({"type": "lovelace/dashboards/list"}))[0]
                    d = next((y for y in l if y.get("url_path") == zuhause.PFAD), None)
                    if d:
                        await ha.frage({"type": "lovelace/dashboards/delete", "dashboard_id": d["id"]})
                    e.pop("zuhause_dashboard", None)
                n += 1
            except (Falsch, ha.HaFehler) as f:
                log.warning("%s konnte nicht entfernt werden: %s", s, f)
                fehler.append(f"{x['name']}: {f}")
        if ent:
            await zuhause.entferne(e, ent)
        for s in bleibt:
            x = offen.get(s)
            if x and s not in weg:
                t, i = x["typ"], x["id"]
                if t in ("zaehler", "quelle", "bericht"):
                    g[{"zaehler": "zaehler", "quelle": "quellen", "bericht": "berichte"}[t]].pop(i, None)
                elif t == "kosten":
                    g["kosten"].remove(i)
                elif t == "klima":
                    g["klima"].remove(i)
                    if "split" not in (e["themen"] or []):
                        e["themen"] = [*(e["themen"] or []), "split"]
                elif t == "entitaet":
                    g["entitaeten"].remove(i)
                elif i == "dashboard" and self.profil():
                    e["zuhause_dashboard_stand"] = zuhause.dashboard_stand(self.sp, self.profil())
                else:
                    e.pop("zuhause_dashboard", None)
        await self.sp.lade(True)
        if "dashboard:dashboard" in weg and "dashboard:dashboard" in offen:
            await self.dashboard()
            n += 1
        await self._fertig()
        return {"erledigt": n, "fehler": fehler}

    async def zurueck(self):
        """Angaben wie vor der Änderung. Was für die Änderung neu angelegt wurde, verschwindet wieder. Zähler mit Ablesungen bleiben zum Bestätigen stehen."""
        e = self.sp.e
        v = e.get("zuhause_vorher")
        if not v:
            raise Falsch("Es gibt nichts, was sich zurückholen lässt.")
        jetzt = {x["id"]: x for x in split.geraete(self.sp)}
        for k in MERKT:
            if k in v:
                e[k] = copy.deepcopy(v[k])
        # Klimaanlagen, die es vorher schon gab, behalten ihre inzwischen ergänzten Werte
        alt = [jetzt.get(x["id"], x) for x in split.geraete(self.sp)]
        if v["profil"]:
            self._uebernimm(copy.deepcopy(v["profil"]))
            for k in MERKT:  # genau der alte Stand, auch wo er von den Regeln abweicht
                if k in v:
                    e[k] = copy.deepcopy(v[k])
        else:
            e["zuhause"] = None
        if "split" in v:
            e["split"] = {"geraete": alt}
            if e["zuhause"] and bedarf.klima(e["zuhause"]):
                e["zuhause"]["klima"]["geraete"] = alt
        e.pop("zuhause_vorher")
        if v.get("anfang"):
            e["zuhause_anfang"] = v["anfang"]
        leer = {z["id"] for z in self.sp.zaehler.l if z["id"] in v["neu"] and not z["ablesungen"]}
        g = bedarf.gebaut(e)
        frisch = lambda x: x["typ"] == "zaehler" and g["zaehler"][x["id"]] in leer or x["typ"] == "bericht" and g["berichte"][x["id"]] in v["neu"] or x["typ"] == "entitaet" and x["id"] not in v.get("entitaeten", [])
        weg = [f"{x['typ']}:{x['id']}" for x in self.uebrig() if frisch(x)]
        await self.sp.lade(True)
        if weg:
            await self.bestaetige(weg, [])
        await self._fertig()
        await split_ha.raeume(self.sp)
        if self.profil() and self.profil()["entitaeten"]:
            await self.melde(True)

    async def loesche_angaben(self):
        """Alles auf Anfang: Die Angaben sind weg, was die App dafür angelegt hat, steht zum Bestätigen bereit"""
        e = self.sp.e
        if not self.profil():
            raise Falsch("Es gibt keine Angaben zum Löschen.")
        self._merke()
        e["zuhause"] = None
        a = e.pop("zuhause_anfang", None)
        if a:
            e.update({k: v for k, v in a.items()})
        else:
            e["optionen"] = {k: False for k in e["optionen"]}
        await self._fertig()

    async def dashboard(self):
        p = self.profil()
        self.sp.e["zuhause_dashboard"] = await zuhause.dashboard(self.sp, p)
        self.sp.e["zuhause_dashboard_stand"] = zuhause.dashboard_stand(self.sp, p)
        sichere_einstellungen(self.sp.e)
