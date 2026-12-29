"""Lüften und Raumklima: Fensterkontakte mit Feuchte und Temperatur je Raum.

Home Assistant hebt Fensterzustände nur wenige Tage auf. Die App zählt deshalb jeden Tag selbst mit und
behält die Ergebnisse dauerhaft. Feuchte und Temperatur kommen aus der Langzeitstatistik.
"""
import json
import logging
import math
import re
from datetime import datetime, timedelta

import ha
from daten import DATEN, datum, tage
from zaehler import Falsch, slug

log = logging.getLogger("auswertungen")
OFFEN = ("window", "door", "opening", "garage_door")
# Kontakte, die nichts mit Lüften zu tun haben, werden nicht vorgeschlagen
FREMD = r"briefkasten|postkasten|garagentor|rolltor|deck_lid|trunk|hood|kofferraum|geschirr|wasch(maschine|trockner)|trockner|kuehlschrank|gefrier|fridge|firmenwagen|dishwasher|tur(_|$)|tuer|haustur|nebeneingang|door"
FRSI = 0.7  # Temperaturfaktor der kältesten Wandstelle, Mindestwert der DIN 4108-2


def absolut(t, rf):
    """Wasser in der Luft in g/m³ (Magnus-Formel)"""
    e = 6.112 * math.exp(17.62 * t / (243.12 + t)) * rf / 100
    return 216.7 * e / (273.15 + t)


def wandfeuchte(t, rf, aussen):
    """Geschätzte relative Feuchte an einer kalten Außenwandstelle"""
    if aussen >= t:
        return rf
    wand = aussen + FRSI * (t - aussen)
    s = lambda x: math.exp(17.62 * x / (243.12 + x))
    return min(100.0, rf * s(t) / s(wand))


class Klima:
    def __init__(self, sp):
        self.sp, self.stand = sp, None
        try:
            d = json.loads((DATEN / "klima.json").read_text("utf-8"))
            self.raeume, self.aussen, self.tage = d["raeume"], d.get("aussen", ""), d.get("tage", {})
        except (OSError, ValueError, KeyError, TypeError):
            self.raeume, self.aussen, self.tage = [], "", {}

    def sichere(self):
        DATEN.mkdir(parents=True, exist_ok=True)
        f = DATEN / "klima.neu"
        f.write_text(json.dumps({"raeume": self.raeume, "aussen": self.aussen, "tage": self.tage}, ensure_ascii=False), "utf-8")
        f.replace(DATEN / "klima.json")

    # ---------- Räume ----------
    async def auswahl(self):
        """Alle passenden Sensoren und ein Vorschlag je Bereich"""
        await self.sp.lade()
        ger, ent, ber, eta = await ha.frage({"type": "config/device_registry/list"}, {"type": "config/entity_registry/list"}, {"type": "config/area_registry/list"}, {"type": "config/floor_registry/list"})
        dev, en, area = {d["id"]: d for d in ger}, {e["entity_id"]: e for e in ent}, {a["area_id"]: a for a in ber}
        etage = {f["floor_id"]: f.get("level") if f.get("level") is not None else 99 for f in eta}
        aus = {"fenster": [], "feuchte": [], "temperatur": []}
        for i, s in self.sp.S.items():
            k = (s.get("attributes") or {}).get("device_class")
            art = "fenster" if i.startswith("binary_sensor.") and k in OFFEN else {"humidity": "feuchte", "temperature": "temperatur"}.get(k) if i.startswith("sensor.") else None
            if not art or art != "fenster" and (s["attributes"].get("state_class") != "measurement"):
                continue
            e = en.get(i, {})
            a = e.get("area_id") or dev.get(e.get("device_id"), {}).get("area_id") or ""
            aus[art].append({"id": i, "name": s["attributes"].get("friendly_name") or i, "bereich": a, "tot": s["state"] in ("unavailable", "unknown"), "klasse": k})
        for l in aus.values():
            l.sort(key=lambda x: (x["tot"], x["name"].lower()))
        vor = []
        for a in sorted(ber, key=lambda x: (etage.get(x.get("floor_id"), 100), x["name"])):
            f = [x for x in aus["fenster"] if x["bereich"] == a["area_id"] and not x["tot"] and x["klasse"] != "garage_door" and not re.search(FREMD, slug(x["id"].split(".")[1] + "_" + x["name"].split("_")[-1]))]
            h = [x for x in aus["feuchte"] if x["bereich"] == a["area_id"] and not x["tot"]]
            t = [x for x in aus["temperatur"] if x["bereich"] == a["area_id"] and not x["tot"]]
            if not h and not f or re.search(r"wetter|garten|aussen|außen|terrasse|gateway|drucker|garage", a["name"].lower()):
                continue
            # Feuchte und Temperatur möglichst vom selben Gerät
            g = en.get(h[0]["id"], {}).get("device_id") if h else None
            t = [x for x in t if g and en.get(x["id"], {}).get("device_id") == g] or t
            vor.append({"id": a["area_id"], "name": a["name"], "fenster": [x["id"] for x in f], "feuchte": h[0]["id"] if h else "", "temperatur": t[0]["id"] if t else ""})
        q = self.sp.e["quellen"]
        wetter = next((x["id"] for x in aus["feuchte"] if not x["tot"] and re.search(r"outdoor|aussen|außen|wetterstation_humidity", x["id"] + x["name"].lower())), "")
        return {**aus, "raeume": self.raeume, "vorschlag": vor, "aussen": self.aussen or wetter, "aussentemperatur": q.get("temperatur") or q.get("temperatur2") or "", "bereiche": [{"id": a["area_id"], "name": a["name"]} for a in sorted(ber, key=lambda x: x["name"].lower())]}

    def setze(self, b):
        ok = lambda v: v if re.fullmatch(r"[a-z_]+\.[a-z0-9_]+", str(v or "")) else ""
        l, namen = [], set()
        for x in (b.get("raeume") or [])[:60]:
            n = str(x.get("name") or "").strip()[:60]
            r = {"id": slug(str(x.get("id") or n))[:50], "name": n, "fenster": [ok(f) for f in (x.get("fenster") or [])[:20] if ok(f)], "feuchte": ok(x.get("feuchte")), "temperatur": ok(x.get("temperatur"))}
            if not n or r["id"] in namen:
                raise Falsch("Jeder Raum braucht einen eigenen Namen.")
            if not r["fenster"] and not r["feuchte"]:
                raise Falsch(f"„{n}“ braucht mindestens einen Fensterkontakt oder einen Feuchtesensor.")
            namen.add(r["id"])
            l.append(r)
        # Andere Fensterkontakte: die gezählten Tage des Raums passen nicht mehr
        alt = {r["id"]: sorted(r["fenster"]) for r in self.raeume}
        for r in l:
            if r["id"] in alt and alt[r["id"]] != sorted(r["fenster"]):
                for t in self.tage.values():
                    t.pop(r["id"], None)
        self.raeume, self.aussen, self.stand = l, ok(b.get("aussen")), None
        self.sichere()

    # ---------- Fenster mitzählen ----------
    async def zaehle(self):
        """Alle abgeschlossenen Tage nachtragen, für die es noch einen Verlauf gibt"""
        heute = self.sp.heute()
        mit = [r for r in self.raeume if r["fenster"]]
        if not mit:
            return 0
        fehlt = [d for d in tage(heute - timedelta(30), heute - timedelta(1)) if any(r["id"] not in self.tage.get(d.isoformat(), {}) for r in mit)]
        if self.stand == heute or not fehlt:
            return 0
        tz, n = self.sp.tz, 0
        null = lambda d: datetime(d.year, d.month, d.day, tzinfo=tz)
        ids = sorted({f for r in mit for f in r["fenster"]})
        v = (await ha.frage({"type": "history/history_during_period", "start_time": null(fehlt[0]).isoformat(), "end_time": null(heute).isoformat(), "entity_ids": ids, "minimal_response": True, "no_attributes": True, "significant_changes_only": False}))[0] or {}
        for r in mit:
            offen, da = [], []
            for f in r["fenster"]:
                l = [(x.get("lc") or x.get("lu"), x.get("s")) for x in v.get(f, []) if x.get("lc") or x.get("lu")]
                if not l:
                    continue
                da.append(l[0][0])
                for (t, s), e in zip(l, [*[x[0] for x in l[1:]], null(heute).timestamp()]):
                    if s == "on":
                        offen.append((t, e))
            if not da:
                continue
            # Mehrere Fenster zusammenfassen: gleichzeitig offen ist einmal Lüften
            zus = []
            for a, e in sorted(offen):
                if zus and a <= zus[-1][1] + 60:
                    zus[-1][1] = max(zus[-1][1], e)
                else:
                    zus.append([a, e])
            zus = [x for x in zus if x[1] - x[0] >= 60]
            for d in fehlt:
                a, e = null(d).timestamp(), null(d + timedelta(1)).timestamp()
                if min(da) > a + 60 or r["id"] in self.tage.get(d.isoformat(), {}):
                    continue  # vor dem Beginn der Aufzeichnung
                st = [(max(x, a), min(y, e), x >= a) for x, y in zus if x < e and y > a]
                dauer = [(y - x) / 60 for x, y, _ in st]
                self.tage.setdefault(d.isoformat(), {})[r["id"]] = {"n": sum(1 for *_, neu in st if neu), "min": round(sum(dauer)), "max": round(max(dauer, default=0)), "um": [int((x - a) // 3600) for x, _, neu in st if neu][:24]}
                n += 1
        self.stand = heute
        if n:
            self.sichere()
            log.info("Lüften: %d Tageswerte nachgetragen", n)
        return n

    # ---------- Werte für Berichte ----------
    def werte(self):
        aus = {}
        for r in self.raeume:
            if r["fenster"]:
                aus[f"klima:n_{r['id']}"] = (f"{r['name']}, Lüften", "Mal", r["name"], "n")
                aus[f"klima:m_{r['id']}"] = (f"{r['name']}, Fenster offen", "min", r["name"], "min")
        return aus

    def reihen(self, ids, von, bis):
        W, aus = self.werte(), {}
        for i in ids:
            aus[i] = {}
            if i in W:
                rid, f = i.split("_", 1)[1], W[i][3]
                for d in tage(von, bis):
                    x = self.tage.get(d.isoformat(), {}).get(rid)
                    if x:
                        aus[i][d] = {"change": x[f]}
        return aus

    # ---------- Auswertung ----------
    async def auswertung(self, von, bis, en):
        """Je Raum: Klima, Lüften, Wirkung und ein Satz, was zu tun ist"""
        await self.zaehle()
        await self.sp.lade()
        await en.lade_meta()
        ende = min(bis, self.sp.heute())
        q = self.sp.e["quellen"]
        t_id = next((q.get(k) for k in ("temperatur", "temperatur2") if q.get(k)), "")
        ids = sorted({i for r in self.raeume for i in (r["feuchte"], r["temperatur"]) if i in en.meta} | ({self.aussen} & set(en.meta)) | {i for i in (q.get("temperatur"), q.get("temperatur2")) if i in en.meta})
        W = await en.tageswerte(ids, von, ende) if ids and von <= ende else {}
        mitt = lambda i, d: (W.get(i, {}).get(d) or {}).get("mean")
        ta = {d: x for d in tage(von, ende) if (x := next((y for y in (mitt(q.get("temperatur"), d), mitt(q.get("temperatur2"), d)) if y is not None), None)) is not None} if von <= ende else {}
        aus = []
        for r in self.raeume:
            K, L = {}, {}
            for d in tage(von, ende) if von <= ende else []:
                rf, t = mitt(r["feuchte"], d), mitt(r["temperatur"], d)
                if rf is not None and 0 < rf <= 100:
                    K[d] = {"rf": rf, "t": t, "wand": wandfeuchte(t, rf, ta[d]) if t is not None and d in ta else None, "innen": absolut(t, rf) if t is not None else None, "aussen": absolut(ta[d], mitt(self.aussen, d)) if d in ta and mitt(self.aussen, d) is not None else None}
                x = self.tage.get(d.isoformat(), {}).get(r["id"])
                if x:
                    L[d] = x
            m = lambda l: sum(l) / len(l) if l else None
            rf = m([k["rf"] for k in K.values()])
            wand = [d for d, k in K.items() if k["wand"] is not None and k["wand"] >= 80]
            nass = [d for d, k in K.items() if k["aussen"] is not None and k["innen"] is not None and k["aussen"] > k["innen"]]
            viel, wenig = [K[d]["rf"] for d, x in L.items() if d in K and x["n"] >= 2], [K[d]["rf"] for d, x in L.items() if d in K and x["n"] < 2]
            kalt_offen = [d for d, x in L.items() if x["max"] >= 60 and ta.get(d, 99) < 10]
            uhr = [0] * 24
            for x in L.values():
                for u in x["um"]:
                    uhr[min(23, u)] += 1
            # Einzelne Lüftung ohne die Tage, an denen durchgehend offen war
            nl = sum(x["n"] for x in L.values())
            z = {"id": r["id"], "name": r["name"], "tage_klima": len(K), "tage_lueften": len(L), "fenster": len(r["fenster"]), "feuchte": rf, "hoch": max((k["rf"] for k in K.values()), default=None), "temperatur": m([k["t"] for k in K.values() if k["t"] is not None]),
                 "feucht": sum(k["rf"] > 60 for k in K.values()), "trocken": sum(k["rf"] < 40 for k in K.values()), "wand": len(wand), "wand_da": sum(k["wand"] is not None for k in K.values()), "aussen_nass": len(nass),
                 "n": nl / len(L) if L else None, "min": m([x["min"] for x in L.values()]), "dauer": sum(x["min"] for x in L.values()) / nl if nl else None, "ohne": sum(x["min"] == 0 for x in L.values()), "kalt_offen": len(kalt_offen), "uhr": uhr if nl else None,
                 "wirkung": {"viel": m(viel), "wenig": m(wenig), "tage_viel": len(viel), "tage_wenig": len(wenig)} if len(viel) >= 5 and len(wenig) >= 5 else None,
                 "reihe": {d.isoformat(): [round(K[d]["rf"], 1) if d in K else None, round(K[d]["t"], 1) if d in K and K[d]["t"] is not None else None, L[d]["n"] if d in L else None, L[d]["min"] if d in L else None] for d in sorted({*K, *L})}}
            z["urteil"], z["rat"] = self.urteil(z)
            aus.append(z)
        return {"raeume": aus, "von": von.isoformat(), "bis": ende.isoformat(), "seit": min((d for d, x in self.tage.items() if x), default=None), "aussen": m2([x for x in ta.values()]), "aussenfeuchte": bool(self.aussen and W.get(self.aussen)), "aussentemperatur": bool(t_id and ta)}

    @staticmethod
    def urteil(z):
        """gut, achtung oder schlecht und dazu höchstens zwei kurze Sätze"""
        k, l, rat = z["tage_klima"], z["tage_lueften"], []
        if not k and not l:
            return "leer", ["Noch keine Messwerte im Zeitraum."]
        stufe = "gut"
        if k:
            an = z["feucht"] / k
            if z["wand"] and z["wand"] / max(1, z["wand_da"]) >= 0.1:
                stufe = "schlecht" if z["wand"] / z["wand_da"] >= 0.3 else "achtung"
                rat.append(f"An {z['wand']} von {z['wand_da']} Tagen kann es an kalten Wandstellen zu feucht gewesen sein. Prüfe Ecken und Fensterlaibungen auf Schimmel.")
            elif an >= 0.3:
                stufe = "achtung"
            if an >= 0.3:
                rat.append("Die Luft ist oft zu feucht." + ("" if l and z["min"] >= 180 else " Lüfte häufiger, morgens und abends fünf bis zehn Minuten mit weit offenem Fenster." if l and z["n"] < 2 else " Zusätzliches Heizen oder ein Entfeuchter kann helfen." if l else " Lüfte mehrmals am Tag kurz und kräftig."))
            elif z["trocken"] / k >= 0.3:
                stufe = "achtung"
                rat.append("Die Luft ist oft zu trocken. Lüfte im Winter kürzer.")
            if z["aussen_nass"] / k >= 0.3 and an >= 0.3:
                rat = [*rat[:1], f"An {z['aussen_nass']} Tagen war die Luft draußen feuchter als drinnen. Dann bringt Lüften Feuchte herein, vor allem im Keller."]
        if l:
            if z["min"] >= 180:
                stufe = "achtung" if stufe == "gut" else stufe
                rat.insert(0, f"Der Kontakt meldet im Schnitt {z['min'] / 60:.0f} Stunden am Tag offen. Sitzt er an einer Zimmertür, wähl ihn ab. Am Fenster hilft kurzes, weites Öffnen mehr.")
            elif z["kalt_offen"] / l >= 0.15:
                stufe = "achtung" if stufe == "gut" else stufe
                rat.append(f"An {z['kalt_offen']} kalten Tagen stand das Fenster eine Stunde oder länger offen. Kurz und weit offen spart Heizwärme.")
            elif z["ohne"] / l >= 0.3 and k and z["feucht"] / k >= 0.1:
                rat.append(f"An {z['ohne']} Tagen blieb das Fenster zu.")
        return stufe, rat[:2] or ["Alles im grünen Bereich." if k else "Fenster werden mitgezählt. Mit einem Feuchtesensor siehst du auch die Wirkung."]


def m2(l):
    return sum(l) / len(l) if l else None
