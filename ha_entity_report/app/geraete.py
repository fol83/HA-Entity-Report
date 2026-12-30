"""Rund um die Geräte: Stromfresser, Sensor-Check und welche Entität auf welchen Platz passt."""
import re
import time
from datetime import datetime, timedelta

import ha
from daten import vorjahr
from form import datum, de, eur, mit

TEILWERT = r"stunde|hourly|heute|gestern|taeglich|tages|woche|monat|\bjahr|daily|today|yesterday|weekly|month|\byear"
NAMEN = {"strom": "Netzbezug", "einspeisung": "Einspeisung", "pv": "Solaranlage", "pv2": "Solaranlage 2", "pv3": "Solaranlage 3", "pkw": "Ladestrom", "wasser": "Wasser", "gas": "Gas", "garten": "Gartenwasser", "km": "Kilometerstand", "temperatur": "Außentemperatur", "temperatur2": "Außentemperatur, Ersatz", "wp_strom": "Wärmepumpe, Strom", "wp_waerme": "Wärmepumpe, Wärme",
         "oel": "Heizöl", "fluessig": "Flüssiggas", "strom_nt": "Netzbezug Niedertarif", "einspeisung2": "Einspeisung 2", "auto_aus": "Auto gibt zurück", "pellets": "Pellets", "fern": "Fernwärme", **{f"akku{i}_{x}": f"Speicher {i}, {n}" for i in range(1, 7) for x, n in (("ein", "Laden"), ("aus", "Entladen"))}, **{f"ofen{i}": f"Ofen {i}" for i in range(1, 7)}}


def glatt(t):
    return re.sub(r"[_\-./]+", " ", str(t).lower().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss"))


async def statistik(sp, ids, von, bis, stufe, arten):
    iso = lambda d: datetime(d.year, d.month, d.day, tzinfo=sp.tz).isoformat()
    if not ids:
        return {}
    r = (await ha.frage({"type": "recorder/statistics_during_period", "start_time": iso(von), "end_time": iso(bis + timedelta(1)), "statistic_ids": ids, "period": stufe, "types": arten, "units": {"energy": "kWh", "volume": "m³", "distance": "km"}}))[0]
    if stufe == "hour":
        return r
    return {i: {(datetime.fromtimestamp(x["start"] / 1000, sp.tz) + timedelta(hours=12)).date(): x for x in l} for i, l in r.items()}


async def dashboard(sp):
    """Einzelgeräte: [(Kennung, Name, übergeordnete Kennung)]"""
    import topologie
    try:
        prefs = (await ha.frage({"type": "energy/get_prefs"}))[0] or {}
    except ha.HaFehler:
        prefs = {}
    st = topologie.struktur(sp, prefs)
    def echt(e):  # Verteilungen ohne eigenen Zähler überspringen
        while e[:2] == "v:":
            e = st[e][1]
        return e
    return [(i, n, echt(e) or None) for i, (n, e) in st.items() if i[:2] != "v:"][:80]


async def stromfresser(en, von, bis):
    """Welche Geräte viel brauchen, was dauernd läuft und was mehr geworden ist"""
    sp = en.sp
    l, eigen = await dashboard(sp), True
    if not l:
        await en.lade_meta()
        eigen, da = False, set(sp.e["quellen"].values())
        fn = lambda i, m: (sp.S.get(i, {}).get("attributes") or {}).get("friendly_name") or m["name"] or i
        l = [(i, fn(i, m), None) for i, m in en.meta.items() if m["art"] == "summe" and m["klasse"] == "energy" and i not in da and ":" not in i and not re.search(TEILWERT + r"|gesamt|total|einspeis|return|export|solar|\bpv\b|batter|akku", glatt(f"{fn(i, m)} {i}"))][:40]
    if not l:
        return {"fehlt": "Trag deine Geräte in Home Assistant im Energie-Dashboard unter „Einzelne Geräte“ ein. Danach erscheinen sie hier."}
    ende = min(bis, sp.heute())
    n = (ende - von).days + 1
    jahr = n > 62
    v0, v1 = (vorjahr(von), vorjahr(ende)) if jahr else (von - timedelta(n), von - timedelta(1))
    ids = [i for i, *_ in l]
    J = await statistik(sp, ids, von, ende, "day", ["change"])
    A = await statistik(sp, ids, v0, v1, "day", ["change"])
    H = await statistik(sp, ids, max(von, ende - timedelta(13)), ende, "hour", ["change"])
    kinder, preis, z = {e for *_, e in l if e}, sp.P(ende)["s_ap"], []
    for i, name, eltern in l:
        w = [max(0, x["change"]) for x in J.get(i, {}).values() if x.get("change") is not None]
        if not w or sum(w) < 0.01:
            continue
        a = [max(0, x["change"]) for x in A.get(i, {}).values() if x.get("change") is not None]
        s = sorted(max(0, x["change"]) for x in H.get(i, []) if x.get("change") is not None)
        dauer = s[len(s) // 10] * 1000 if len(s) >= 48 else None
        jetzt, frueher = sum(w) / len(w), sum(a) / len(a) if len(a) >= 0.8 * n and len(w) >= 0.8 * n else None
        z.append({"name": name, "kreis": i in kinder, "eltern": eltern, "kwh": sum(w), "jahr": jetzt * 365, "dauer": dauer, "mehr": (jetzt / frueher - 1) * 100 if frueher and frueher * n > 0.5 else None, "plus": (jetzt - frueher) * n if frueher is not None else 0})
    if not z:
        return {"fehlt": "Für diesen Zeitraum gibt es noch keine Messwerte."}
    z.sort(key=lambda x: -x["kwh"])
    einzeln = [x for x in z if not x["kreis"]]
    last = sum(x["dauer"] or 0 for x in einzeln)
    s = sp.auswertung(von, bis)["summe"]
    ges = s.get("last_kwh") or s.get("strom_kwh")
    oben = sum(x["kwh"] for x in z if not x["eltern"])
    auf = [x for x in z if x["mehr"] is not None and x["mehr"] > 25 and x["plus"] > max(1, 0.03 * n)]
    g = einzeln[0] if einzeln else z[0]
    k = [["Größter Verbraucher", g["name"][:28], f"{mit(g['kwh'], 'kWh')}, {eur(g['kwh'] * preis)}"], ["Dauerlast der Geräte", mit(last, "W"), f"{eur(last * 8.76 * preis)} im Jahr"], ["Einzeln gemessen", mit(min(100, oben / ges * 100), "%") if ges else mit(oben, "kWh"), "vom Stromverbrauch" if ges else "im Zeitraum"], ["Mehr geworden", de(len(auf), 0), "Geräte mit über 25 % Anstieg"]]
    hin = [f"{x['name']} braucht {de(x['mehr'], 0)} % mehr als {'im Vorjahr' if jahr else 'im Zeitraum davor'}." for x in sorted(auf, key=lambda x: -x["plus"])[:3]]
    d = sorted((x for x in einzeln if (x["dauer"] or 0) >= 2), key=lambda x: -x["dauer"])[:3]
    if d:
        hin.append(f"Am meisten Dauerlast haben: {'; '.join(x['name'] + ' ' + mit(x['dauer'], 'W') for x in d)}.")
    hin.append("Dauerlast ist, was ein Gerät auch in seinen ruhigsten Stunden zieht. Gemessen an den letzten 14 Tagen im Zeitraum.")
    if not eigen:
        hin.append("Genauer wird es, wenn du deine Geräte im Energie-Dashboard einträgst. Dann weiß die App auch, was hinter welchem Stromkreis hängt.")
    return {"karten": k, "hinweise": hin, "tabelle": {"kopf": ["Gerät", "Verbrauch", "Kosten", "Aufs Jahr", "Dauerlast", "Veränderung"], "zeilen": [
        [x["name"] + (" (Stromkreis)" if x["kreis"] else ""), mit(x["kwh"], "kWh", 1), eur(x["kwh"] * preis), eur(x["jahr"] * preis, 0), "–" if x["dauer"] is None else mit(x["dauer"], "W"), "–" if x["mehr"] is None else f"{'+' if x['mehr'] >= 0 else ''}{de(x['mehr'], 0)} %"] for x in z[:25]]}}


HAUSSPEICHER = r"\bsoc\b|b2500|venus|marstek|speicher|solarbank|fahrzeug|\bpkw\b|\bauto\b|\bcar\b|vehicle"


async def sensorcheck(en, von, bis):
    """Lücken, Sprünge, Stillstand und leere Batterien bei den Sensoren, mit denen gerechnet wird"""
    sp = en.sp
    q = sp.quellen()
    aufgabe = {}
    for k, i in q.items():
        aufgabe.setdefault(i, NAMEN.get(k, k))
    namen = {i: n for i, n, _ in await dashboard(sp)}
    for i in namen:
        aufgabe.setdefault(i, "Einzelgerät")
    if not aufgabe:
        return {"fehlt": "Ordne zuerst Messgeräte zu. Das geht unter Einstellungen, Messgeräte."}
    ende = min(bis, sp.heute())
    ab = max(von, ende - timedelta(365))
    await en.lade_meta()
    W = await statistik(sp, list(aufgabe), ab, ende, "day", ["change", "state", "mean"])
    gestern = min(ende, sp.heute() - timedelta(1))
    zeilen, haupt = [], set(q.values())
    fn = lambda i: namen.get(i) or (sp.S.get(i, {}).get("attributes") or {}).get("friendly_name") or (en.meta.get(i) or {}).get("name") or i
    for i, was in aufgabe.items():
        r, bef, stufe = W.get(i, {}), [], 0
        hand = i.startswith("auswertungen:")
        if not r:
            bef, stufe = ["Keine Messwerte im Zeitraum"], 2
        else:
            erster = max(min(r), ab)
            fehl = [d for d in (erster + timedelta(x) for x in range((gestern - erster).days + 1)) if d not in r] if not hand else []
            if fehl:
                bef.append(f"An {len(fehl)} Tagen fehlen Werte, zuletzt am {datum(fehl[-1].isoformat())}" if len(fehl) > 1 else f"Am {datum(fehl[-1].isoformat())} fehlen Werte")
                stufe = max(stufe, 2 if i in haupt and (len(fehl) > 3 or fehl[-1] == gestern) else 1)
            c = {d: x["change"] for d, x in r.items() if x.get("change") is not None}
            minus = [d for d, v in c.items() if v < -0.01]
            if minus:
                bef.append(f"Zählt an {len(minus)} Tagen rückwärts, zuletzt am {datum(max(minus).isoformat())}" if len(minus) > 1 else f"Zählt am {datum(minus[0].isoformat())} rückwärts")
                stufe = max(stufe, 1)
            pl = sorted(v for v in c.values() if v > 0)
            if len(pl) >= 14 and was != "Kilometerstand":
                grenze = 10 * pl[int(len(pl) * 0.9)]
                spr = [d for d, v in c.items() if v > max(grenze, 1)]
                if spr:
                    bef.append(f"Sprung am {datum(max(spr).isoformat())}: {mit(c[max(spr)], (en.meta.get(i) or {}).get('einheit', ''), 1).strip()} an einem Tag")
                    stufe = max(stufe, 1)
            if i in haupt and was in ("Netzbezug", "Wasser", "Gas", "Solaranlage") and len(pl) > 7:
                still = 0
                while c.get(gestern - timedelta(still)) == 0:
                    still += 1
                if still >= 3:
                    bef.append(f"Steht seit {still} Tagen still")
                    stufe = 2
        if sp.S.get(i, {}).get("state") in ("unavailable", "unknown"):
            bef.append("Gerade nicht erreichbar")
            stufe = max(stufe, 2 if i in haupt else 1)
        if i in haupt and not hand and was not in ("Kilometerstand", "Außentemperatur") and re.search(TEILWERT, glatt(f"{fn(i)} {i}")):
            bef.append("Tages- oder Monatswert, besser den Zählerstand zuordnen")
            stufe = max(stufe, 1)
        zeilen.append((stufe, i not in haupt, [fn(i), was, ("in Ordnung", "beobachten", "handeln")[stufe], ". ".join(bef) or "keine Lücken und Sprünge"]))
    bat = []
    for i, s in sp.S.items():
        a = s.get("attributes") or {}
        if a.get("device_class") == "battery" and a.get("unit_of_measurement") == "%" and re.fullmatch(r"\d+(\.\d+)?", str(s.get("state"))) and float(s["state"]) < 20 and not re.search(HAUSSPEICHER, glatt(f"{a.get('friendly_name', '')} {i}")):
            bat.append((float(s["state"]), a.get("friendly_name", i)))
    abw = []
    for z in sp.zaehler.l:
        if z.get("vergleich"):
            p = [x for x in await sp.zaehler.abgleich(z["id"]) if x["prozent"] is not None]
            if p:
                abw.append((z["name"], p[-1]["prozent"]))
    zeilen.sort(key=lambda x: (-x[0], x[1], x[2][0].lower()))
    gut = sum(x[0] == 0 for x in zeilen)
    k = [["Geprüfte Sensoren", de(len(zeilen), 0), f"{len(haupt)} davon für die Berichte"], ["In Ordnung", de(gut, 0), "keine Lücken und Sprünge"], ["Auffällig", de(len(zeilen) - gut, 0), "siehe Tabelle"], ["Schwache Batterien", de(len(bat), 0), "unter 20 %"]]
    hin = [f"{n}: Der Sensor misst {de(abs(p), 1)} % {'zu viel' if p > 0 else 'zu wenig'}, verglichen mit deiner letzten Ablesung." for n, p in abw if abs(p) >= 1][:4]
    if bat:
        hin.append("Batterie bald wechseln: " + "; ".join(f"{n} {de(v, 0)} %" for v, n in sorted(bat)[:8]) + ".")
    if any(x[0] for x in zeilen):
        hin.append("Fehlende Tage zählen in den Berichten als null. Trag wichtige Zähler ab und zu von Hand ab, dann fällt eine Abweichung auf.")
    return {"karten": k, "hinweise": hin, "tabelle": {"links": 4, "spalten": [3, 2, 2, 5], "kopf": ["Sensor", "Aufgabe", "Zustand", "Befund"], "zeilen": [x[2] for x in zeilen[:30]]}}


# ---------- Welche Entität passt? ----------
# Aufgabe (Platz oder Name) -> was im Namen stehen sollte, was dagegen spricht
ROLLEN = [
    (r"wp waerme|waermemenge|waerme der waermepumpe", r"waermemenge|thermal|erzeugte waerme|heat (output|energy)|waerme.*(waermepumpe|\bwp\b)|(waermepumpe|heat ?pump|\bwp\b).*(waerme(menge)?\b|erzeugt|produced)", r"strom|aufgenommen|consum"),
    (r"wp strom|strom der waermepumpe|heizstrom", r"waermepumpe|heat ?pump|\bwp\b|heizstrom", r"waermemenge|thermal|erzeugt|produced"),
    (r"einspeis", r"einspeis|export|return|2 8 0|rueckliefer|to grid", r"bezug|import"),
    (r"speicher.*entladen|akku\d aus", r"(speicher|akku|batter|marstek|venus|b2500|solarbank).*(entlad|discharg)", r"$^"),
    (r"speicher.*laden|akku\d ein", r"(speicher|akku|batter|marstek|venus|b2500|solarbank).*(\blad|\bcharg|geladen)", r"entlad|discharg"),
    (r"\bpv\d?\b|solar|erzeug|ertrag", r"solar|\bpv\b|photovolt|balkonkraft|wechselrichter|inverter|ertrag|erzeug|production", r"einspeis|batter|akku|speicher|lad(en|ung)|charg"),
    (r"garten", r"garten|bewaesser|sprinkler|irrigation", r"$^"),
    (r"warmwasser", r"warmwasser|hot water", r"$^"),
    (r"wasser", r"wasser|water|hydrus", r"garten|bewaesser|warmwasser|temperatur"),
    (r"\bgas\b|gaszaehler", r"\bgas|gaszaehler", r"gaste|gaeste|abgas"),
    (r"heizoel|\boel\b", r"heizoel|oeltank|\boel\b|\boil\b", r"$^"), (r"pellet", r"pellet", r"$^"), (r"fernwaerme|\bfern\b", r"fernwaerme|district|waermezaehler", r"$^"),
    (r"\bpkw\b|ladestrom|wallbox|fahrzeug", r"wallbox|\bpkw\b|ladestation|charger|\bev\b|elektroauto|firmenwagen|ladestrom", r"handy|phone|speicher|akku|diesel|benzin|kraftstoff|odometer|kilometer"),
    (r"\bkm\b|kilometer", r"odometer|kilometerstand|mileage", r"reichweite|range"),
    (r"aussentemp|^temperatur", r"(aussen|outdoor|wetterstation).*temp|temp.*(aussen|outdoor)", r"taupunkt|dew|feels|gefuehlt|innen|indoor|vorlauf|ruecklauf|cpu"),
    (r"\bofen|elektroheizung|heizluefter", r"heizluefter|elektroheizung|infrarot|radiator|heizstab|nachtspeicher|konvektor|\bofen", r"backofen"),
    (r"hochtarif|\bht\b", r"hochtarif|\bht\b|1 8 1", r"$^"), (r"niedertarif|\bnt\b", r"niedertarif|\bnt\b|1 8 2|nachtstrom", r"$^"),
    (r"kraftstoff|getankt|liter", r"kraftstoff|diesel|benzin|fuel|tank", r"heizoel"), (r"laufzeit|betriebsstunden", r"laufzeit|betriebsstunden|runtime|operating", r"$^"),
    (r"zwischenzaehler|wohnung", r"zwischenzaehler|wohnung|einlieger|apartment|\buv\b", r"$^"),
    (r"^strom\b|netzbezug|hauptzaehler|stromzaehler", r"netzbezug|\bbezug|\bgrid\b|stromzaehler|hauptzaehler|3em|smartmeter|1 8 0|\bmain\b", r"einspeis|return|export|batter|solar"),
]
LEER = {"zaehler", "wert", "waehlen", "verbrauch", "strom", "energie", "gesamt", "neue", "neuer", "geraet", "messgeraet", "aussuchen", "zuordnen", "zweite", "dritte", "anlage", "meter", "energy"}
_merk = {}


async def passend(en, prefs_vorschlag, dash, platz, name):
    """Rangliste der Entitäten für einen Platz: [{id, gruende, sicher}]"""
    sp = en.sp
    if not _merk or time.time() - _merk["am"] > 60:
        _merk.update(am=time.time(), baum=await en.baum())
    rolle, aus = glatt(f"{platz.replace('platz:', '')} {name}").strip(), []
    gut, schlecht = next(((g, s) for m, g, s in ROLLEN if re.search(m, rolle)), (None, None))
    worte = {w for w in re.findall(r"[a-z0-9]{4,}", rolle)} - LEER
    belegt = {i: NAMEN.get(k, k) for k, i in sp.quellen().items() if i and k != platz}
    for g in _merk["baum"]:
        if g["name"] == "Auswertung":
            continue
        for d in g["geraete"]:
            for x in d["werte"]:
                t = glatt(f"{d['name']} {x['name']} {x['id'].split('.')[-1]}")
                p, gr = 0, []
                if prefs_vorschlag == x["id"]:
                    p += 60
                    gr.append("im Energie-Dashboard eingetragen" if x["id"] in dash else "Name passt")
                if gut and re.search(gut, t):
                    p += 50
                    if not gr:
                        gr.append("Name passt")
                if schlecht and re.search(schlecht, t):
                    p -= 60
                tr = [w for w in worte if w in t]
                if tr and not (gut and re.search(gut, t)):
                    p += 25 * len(tr)
                    gr.append("ähnlicher Name")
                if p < 25:
                    continue
                if re.search(TEILWERT, t):
                    p -= 25
                    gr.append("nur ein Teilwert, zum Beispiel je Tag")
                elif x["art"] == "summe":
                    p += 10
                    if x["id"].startswith("auswertungen:"):
                        gr.append("von Hand abgelesen")
                    else:
                        gr.append("zählt fortlaufend")
                if x["id"] in sp.S and sp.S[x["id"]].get("state") in ("unavailable", "unknown"):
                    p -= 30
                    gr.append("gerade nicht erreichbar")
                if x["id"] in belegt:
                    p -= 15
                    gr.append(f"schon zugeordnet als {belegt[x['id']]}")
                if p >= 25:
                    aus.append({"id": x["id"], "name": x["name"], "geraet": d["name"], "einheit": x["einheit"], "art": x["art"], **{k: x[k] for k in ("jetzt", "je") if k in x}, "gruende": gr, "punkte": p})
    aus.sort(key=lambda x: (-x["punkte"], len(x["id"])))
    for n, x in enumerate(aus):
        x["sicher"] = n == 0 and x["punkte"] >= 60 and (len(aus) < 2 or aus[1]["punkte"] < x["punkte"])
    return aus[:60]
