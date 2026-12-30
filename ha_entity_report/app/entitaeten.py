"""Alles rund um die Entitäten in Home Assistant: Verzeichnis, Ordnung, Ausfälle, Batterien, Laufzeiten und Verlauf."""
import re
import time
from collections import Counter
from datetime import datetime, timedelta

import ha
from form import datum, de, mit
from sprache import T

TYP = {"sensor": "Sensor", "binary_sensor": "Kontakt oder Melder", "light": "Licht", "switch": "Schalter", "climate": "Heizung und Klima", "cover": "Rollladen und Tor", "media_player": "Medien", "camera": "Kamera", "automation": "Automation", "script": "Skript", "scene": "Szene", "person": "Person", "zone": "Zone", "device_tracker": "Ortung", "button": "Taste", "number": "Zahl", "select": "Auswahl", "update": "Update", "event": "Ereignis",
       "fan": "Ventilator", "lock": "Schloss", "weather": "Wetter", "vacuum": "Staubsauger", "input_boolean": "Helfer: Schalter", "input_number": "Helfer: Zahl", "input_select": "Helfer: Auswahl", "input_text": "Helfer: Text", "input_datetime": "Helfer: Zeit", "timer": "Timer", "calendar": "Kalender", "todo": "Aufgabenliste", "siren": "Sirene", "valve": "Ventil", "water_heater": "Warmwasser", "humidifier": "Luftbefeuchter", "alarm_control_panel": "Alarmanlage", "remote": "Fernbedienung", "text": "Text", "image": "Bild", "counter": "Zähler"}
# Geräte und Dienste, bei denen ein Bereich keinen Sinn ergibt
OHNE_ORT = {"automation", "script", "scene", "person", "zone", "sun", "weather", "calendar", "conversation", "tts", "stt", "ai_task", "todo", "input_boolean", "input_number", "input_select", "input_text", "input_datetime", "timer", "counter", "schedule", "event", "notify", "update"}
HAUSSPEICHER = r"\bsoc\b|b2500|venus|marstek|speicher|solarbank|fahrzeug|\bpkw\b|\bauto\b|\bcar\b|vehicle"
AUS = {"off", "idle", "standby", "unavailable", "unknown", "closed", "", None}
SCHWACH = 20
_merk = {}


async def bestand():
    """{"l": Entitäten, "geraete", "bereiche", "labels"} aus den Verzeichnissen, eine halbe Minute gemerkt"""
    if _merk and time.time() - _merk["am"] < 30:
        return _merk["b"]
    zust, ger, ent, ber, eta, lab = await ha.frage({"type": "get_states"}, *({"type": f"config/{x}_registry/list"} for x in ("device", "entity", "area", "floor", "label")))
    etage = {f["floor_id"]: f["name"] for f in eta}
    bereich = {a["area_id"]: {"name": a["name"], "etage": etage.get(a.get("floor_id"), "")} for a in ber}
    label = {x["label_id"]: x["name"] for x in lab}
    dev, en, l = {d["id"]: d for d in ger if not d.get("disabled_by")}, {e["entity_id"]: e for e in ent}, []
    for s in zust:
        i, a = s["entity_id"], s.get("attributes") or {}
        e = en.get(i, {})
        if e.get("disabled_by"):
            continue
        d = dev.get(e.get("device_id")) or {}
        b = bereich.get(e.get("area_id") or d.get("area_id")) or {"name": "", "etage": ""}
        try:
            seit = datetime.fromisoformat(s["last_changed"]).timestamp()
        except (KeyError, TypeError, ValueError):
            seit = None
        z = str(s.get("state", ""))
        dom = i.split(".")[0]
        batt = a.get("device_class") == "battery" and dom in ("sensor", "binary_sensor")
        wert = float(z) if batt and re.fullmatch(r"\d+(\.\d+)?", z) and a.get("unit_of_measurement") == "%" else None
        gross = batt and re.search(HAUSSPEICHER, re.sub(r"[_\-.]+", " ", f"{a.get('friendly_name', '')} {i}".lower()))
        l.append({"id": i, "name": str(a.get("friendly_name") or e.get("name") or e.get("original_name") or i), "typ": dom, "art": TYP.get(dom, dom.replace("_", " ").capitalize()), "bereich": b["name"], "etage": b["etage"], "geraet": d.get("name_by_user") or d.get("name") or "", "gid": d.get("id") or "", "dienst": d.get("entry_type") == "service",
                  "labels": sorted({label[x] for x in [*(e.get("labels") or []), *(d.get("labels") or [])] if x in label}, key=str.lower), "integration": e.get("platform") or "", "neben": bool(e.get("entity_category")), "versteckt": bool(e.get("hidden_by")), "zustand": z, "einheit": a.get("unit_of_measurement") or "", "seit": seit,
                  "weg": z == "unavailable", "verwaist": bool(a.get("restored")) and z == "unavailable", "batterie": None if gross else wert, "leer": bool(batt and not gross and (wert < SCHWACH if wert is not None else dom == "binary_sensor" and z == "on"))})
    l.sort(key=lambda x: x["name"].lower())
    b = {"l": l, "geraete": dev, "bereiche": bereich, "labels": sorted(label.values(), key=str.lower)}
    _merk.update(am=time.time(), b=b)
    return b


def ohne_ort(x):
    return not x["bereich"] and x["typ"] not in OHNE_ORT and not x["dienst"] and bool(x["gid"])


def gefiltert(b, meta):
    """Für die Oberfläche: Liste und Auswahl der Filter. wert: hat Langzeitstatistik und passt damit in Berichte"""
    return {"liste": [{**{k: x[k] for k in ("id", "name", "typ", "art", "bereich", "geraet", "labels", "integration", "neben", "zustand", "einheit", "seit", "leer")}, "weg": x["weg"] and not x["verwaist"], "waise": x["verwaist"], "ortlos": ohne_ort(x) and not x["verwaist"], "wert": x["id"] in meta} for x in b["l"] if not x["versteckt"]], "labels": b["labels"], "bereiche": sorted({x["name"] for x in b["bereiche"].values()}, key=str.lower)}


def _dauer(sek):
    if sek < 5400:
        return f"{max(1, round(sek / 60))} min"
    return f"{de(sek / 3600, 0)} Stunden" if sek < 172800 else f"{de(sek / 86400, 0)} Tage"


def _seit(t):
    if not t:
        return "–"
    s = time.time() - t
    return f"seit {max(1, round(s / 60))} min" if s < 5400 else f"seit {de(s / 3600, 0)} Stunden" if s < 172800 else f"seit {de(s / 86400, 0)} Tagen"


def _geraete(l):
    """{Gerätekennung: Entitäten}"""
    g = {}
    for x in l:
        if x["gid"]:
            g.setdefault(x["gid"], []).append(x)
    return g


STAND = "Der Stand gilt für den Moment, in dem der Bericht erstellt wurde."


# ---------- Kapitel für Berichte ----------
async def inventur(en, von, bis):
    b = await bestand()
    l, g = b["l"], _geraete(b["l"])
    z = {}
    for x in l:
        r = z.setdefault((x["etage"], x["bereich"]), [set(), 0, 0])
        if x["gid"]:
            r[0].add(x["gid"])
        r[1] += 1
        r[2] += x["weg"]
    zeilen = [[n or "Ohne Bereich", e or "–", de(len(r[0]), 0), de(r[1], 0), de(r[2], 0) if r[2] else "–"] for (e, n), r in sorted(z.items(), key=lambda x: (not x[0][1], x[0][0].lower(), x[0][1].lower()))]
    art = Counter(x["art"] for x in l).most_common(6)
    integ = Counter(x["integration"] for x in l if x["integration"])
    return {"karten": [["Entitäten", de(len(l), 0), "ohne abgeschaltete"], ["Geräte", de(len(g), 0), "mit mindestens einer Entität"], ["Bereiche", de(len(b["bereiche"]), 0), "in Home Assistant angelegt"], ["Integrationen", de(len(integ), 0), "liefern diese Entitäten"]],
            "hinweise": [f"Am häufigsten sind: {'; '.join(f'{T(n)} {de(k, 0)}' for n, k in art)}.", f"Die meisten Entitäten kommen von: {'; '.join(f'{n} {de(k, 0)}' for n, k in integ.most_common(6))}.", STAND],
            "tabelle": {"links": 2, "spalten": [4, 3, 2, 2, 2], "kopf": ["Bereich", "Etage", "Geräte", "Entitäten", "Nicht erreichbar"], "zeilen": zeilen[:60]}}


async def ordnung(en, von, bis):
    """Was in Home Assistant noch nicht sauber zugeordnet ist"""
    b = await bestand()
    l, g = b["l"], _geraete(b["l"])
    name = lambda x: x[0]["geraet"] or x[0]["name"]
    echt = {i: x for i, x in g.items() if not x[0]["dienst"] and any(y["typ"] not in OHNE_ORT for y in x)}
    ortlos = [x for x in echt.values() if not any(y["bereich"] for y in x)]
    marke = [x for x in echt.values() if not any(y["labels"] for y in x)] if b["labels"] else []
    belegt = {x["bereich"] for x in l}
    leere = [x["name"] for x in b["bereiche"].values() if x["name"] not in belegt]
    etagen = [x["name"] for x in b["bereiche"].values() if not x["etage"]] if any(x["etage"] for x in b["bereiche"].values()) else []
    waise = _geraete([x for x in l if x["verwaist"]])
    lose = [x for x in l if x["verwaist"] and not x["gid"]]
    doppelt = [n for n, k in Counter((x["name"], x["typ"]) for x in l if not x["neben"] and not x["versteckt"]).items() if k > 1]
    z = [[name(x), "Kein Bereich", x[0]["integration"] or "–"] for x in ortlos]
    z += [[name(x), f"{len(x)} verwaiste Entitäten" if len(x) > 1 else "Verwaiste Entität", x[0]["integration"] or "–"] for x in waise.values()] + [[x["name"], "Verwaiste Entität", x["integration"] or "–"] for x in lose]
    z += [[n, "Name kommt mehrfach vor", TYP.get(t, t)] for n, t in doppelt]
    z += [[n, "Bereich ohne Entitäten", "–"] for n in leere] + [[n, "Bereich ohne Etage", "–"] for n in etagen]
    z += [[name(x), "Kein Label", x[0]["bereich"] or "–"] for x in marke]
    n = len(echt)
    zonen = sum(x["typ"] == "zone" for x in l)
    hin = []
    if n:
        p = lambda x: de((n - len(x)) / n * 100, 0)
        hin.append(f"{p(ortlos)} % deiner Geräte haben einen Bereich, {p(marke)} % ein Label." if b["labels"] else f"{p(ortlos)} % deiner Geräte haben einen Bereich. Labels benutzt du noch nicht.")
    if waise or lose:
        hin.append("Verwaiste Entitäten liefert ihre Integration nicht mehr. Du kannst sie in Home Assistant löschen, wenn das Gerät weg ist.")
    if len(z) > 50:
        hin.append(f"Gezeigt sind 50 von {len(z)} Punkten. Die Seite „Entitäten“ zeigt alle.")
    hin.append(f"Angelegt sind: Bereiche {len(b['bereiche'])}; Labels {len(b['labels'])}; Zonen {zonen}.")
    hin.append(STAND)
    return {"karten": [["Ohne Bereich", de(len(ortlos), 0), f"von {n} Geräten"], ["Ohne Label", de(len(marke), 0) if b["labels"] else "–", f"von {n} Geräten"], ["Verwaist", de(sum(x["verwaist"] for x in l), 0), "Entitäten ohne Integration"], ["Doppelte Namen", de(len(doppelt), 0), "schwer zu unterscheiden"]],
            "hinweise": hin, "tabelle": {"links": 3, "spalten": [5, 4, 3], "kopf": ["Name", "Befund", "Integration oder Bereich"], "zeilen": z[:50]} if z else None}


async def ausfaelle(en, von, bis):
    b = await bestand()
    g, z, teils = _geraete(b["l"]), [], 0
    for x in g.values():
        w = [y for y in x if y["weg"] and not y["verwaist"]]
        if not w:
            continue
        ganz = all(y["weg"] for y in x if y["typ"] not in ("update", "button", "event"))
        teils += not ganz
        t = min((y["seit"] for y in w if y["seit"]), default=None)
        z.append((not ganz, t or 9e12, [x[0]["geraet"] or x[0]["name"], x[0]["bereich"] or "Ohne Bereich", x[0]["integration"] or "–", "ganz" if ganz else f"{len(w)} von {len(x)} Entitäten", _seit(t)]))
    lose = [x for x in b["l"] if x["weg"] and not x["gid"] and not x["verwaist"]]
    z += [(True, x["seit"] or 9e12, [x["name"], x["bereich"] or "Ohne Bereich", x["integration"] or "–", "ganz", _seit(x["seit"])]) for x in lose]
    z.sort(key=lambda x: x[:2])
    art = Counter(x[2][2] for x in z).most_common(1)
    hin = [f"Am meisten betroffen ist {art[0][0]} mit {art[0][1]} Einträgen."] if art and art[0][1] > 2 else []
    hin += ["Nach einem Neustart von Home Assistant zählt die Zeit neu.", STAND]
    n = len(z) - teils
    return {"karten": [["Ganz ausgefallen", de(n, 0), "Geräte und einzelne Entitäten"], ["Teilweise", de(teils, 0), "einzelne Werte fehlen"], ["Erreichbar", mit((1 - n / max(1, len(g) + len(lose))) * 100, "%"), f"von {len(g)} Geräten"]], "hinweise": hin if z else ["Alles ist erreichbar.", STAND],
            "tabelle": {"links": 5, "spalten": [5, 3, 3, 3, 3], "kopf": ["Gerät", "Bereich", "Integration", "Ausfall", "Dauer"], "zeilen": [x[2] for x in z[:60]]} if z else None}


async def batterien(en, von, bis):
    b, sp = await bestand(), en.sp
    l = [x for x in b["l"] if x["batterie"] is not None]
    nur = [x for x in b["l"] if x["leer"] and x["batterie"] is None]
    if not l and not nur:
        return {"fehlt": "Home Assistant meldet keine Batterien."}
    from geraete import statistik
    h, W = sp.heute(), {}
    if l:
        W = await statistik(sp, [x["id"] for x in l], h - timedelta(90), h, "day", ["mean"])
    z = []
    for x in l:
        w = [r["mean"] for _, r in sorted(W.get(x["id"], {}).items()) if r.get("mean") is not None]
        monat = rest = None
        # Nur rechnen, wenn seit Wochen nichts geladen oder gewechselt wurde
        if len(w) >= 21 and max(b_ - a for a, b_ in zip(w, w[1:])) < 8:
            a, e = sum(w[:7]) / 7, sum(w[-7:]) / 7
            monat = max(0, (a - e) / (len(w) - 7) * 30)
            rest = x["batterie"] / monat if monat > 0.3 else None
        z.append((x["batterie"], [x["geraet"] or x["name"], x["bereich"] or "Ohne Bereich", mit(x["batterie"], "%"), "–" if monat is None else mit(monat, "%", 1), "leer" if x["batterie"] < 3 else "–" if monat is None else "über 2 Jahre" if rest is None or rest > 24 else f"etwa {de(max(1, rest), 0)} Monate"]))
    z.sort(key=lambda x: x[0])
    schwach = [x for x in z if x[0] < SCHWACH]
    zeilen = [[x["geraet"] or x["name"], x["bereich"] or "Ohne Bereich", "schwach", "–", "–"] for x in nur] + [x[1] for x in z]
    hin = [f"Bald wechseln: {'; '.join(x[0] for x in zeilen[:len(nur) + len(schwach)][:10])}."] if nur or schwach else ["Keine Batterie ist unter 20 %."]
    hin.append("Die Reichweite ist aus den letzten 90 Tagen geschätzt. Viele Geräte melden ihren Stand nur grob, und bei Kälte sinkt er schneller. Ein Strich heißt: zu wenig Werte oder zwischendurch geladen.")
    return {"karten": [["Batterien", de(len(zeilen), 0), "mit Meldung in Home Assistant"], ["Unter 20 %", de(len(schwach) + len(nur), 0), "bald wechseln"], ["Im Mittel", mit(sum(x[0] for x in z) / len(z), "%") if z else "–", "aller Batterien"]], "hinweise": hin,
            "tabelle": {"links": 2, "spalten": [5, 3, 2, 2, 3], "kopf": ["Gerät", "Bereich", "Stand", "Verlust im Monat", "Reicht noch"], "zeilen": zeilen[:60]}}


async def _verlauf(ids, ab, bis):
    """{id: [(Beginn, Ende, Zustand)]}"""
    if not ids:
        return {}
    r = (await ha.frage({"type": "history/history_during_period", "start_time": ab.isoformat(), "end_time": bis.isoformat(), "entity_ids": ids, "minimal_response": True, "no_attributes": True, "significant_changes_only": False}))[0] or {}
    aus = {}
    for i, l in r.items():
        p = []
        for x in l:
            t, s = x.get("lc") or x.get("lu"), x.get("s")
            if t and (not p or p[-1][1] != s):
                p.append((max(t, ab.timestamp()), s))
        aus[i] = [(t, e, s) for (t, s), e in zip(p, [*[x[0] for x in p[1:]], bis.timestamp()]) if e > t]
    return aus


async def laufzeiten(en, von, bis):
    b, sp = await bestand(), en.sp
    jetzt = datetime.now(sp.tz)
    tag = lambda d: datetime(d.year, d.month, d.day, tzinfo=sp.tz)
    ab, ende = max(tag(von), jetzt - timedelta(10)), min(tag(bis + timedelta(1)), jetzt)
    if ende <= ab:
        return {"fehlt": "Home Assistant hebt den Verlauf nur kurz auf, üblich sind zehn Tage. Wähl einen Zeitraum, der bis heute reicht."}
    l = [x for x in b["l"] if x["typ"] in ("light", "switch", "fan", "media_player", "humidifier") and not x["neben"] and not x["versteckt"] and not x["weg"]]
    l = sorted(l, key=lambda x: x["typ"] != "light")[:900]
    V, z, immer = {}, [], []
    for k in range(0, len(l), 150):  # in Portionen, damit Home Assistant dabei flott bleibt
        V |= await _verlauf([x["id"] for x in l[k:k + 150]], ab, ende)
    for x in l:
        p = V.get(x["id"])
        if not p:
            continue
        an, da = sum(e - t for t, e, s in p if s not in AUS), sum(e - t for t, e, _ in p)
        n = sum(1 for (*_, a), (*_, c) in zip(p, p[1:]) if a in AUS and c not in AUS)
        if an < 60:
            continue
        if an > 0.995 * da:
            immer.append(x["name"])
            continue
        z.append((an / da * 24, n / (da / 86400), x))
    if not z and not immer:
        return {"fehlt": "In diesem Zeitraum war nichts eingeschaltet."}
    z.sort(key=lambda x: -x[0])
    oft = max(z, key=lambda x: x[1]) if z else None
    licht = [x for x in z if x[2]["typ"] == "light"]
    tage = (ende - ab).total_seconds() / 86400
    hin = [f"{x['name']} brennt im Schnitt {de(h, 0)} Stunden am Tag. Hilft hier eine Zeitschaltung oder ein Bewegungsmelder?" for h, _, x in licht if h > 10][:3]
    if immer:
        hin.append(f"Durchgehend an: {'; '.join(immer[:12])}{' …' if len(immer) > 12 else '.'}")
    hin.append(f"Ausgewertet sind die letzten {de(max(1, tage), 0)} Tage. Weiter zurück hebt Home Assistant den Verlauf meist nicht auf.")
    return {"karten": [["Am längsten an", z[0][2]["name"][:28] if z else "–", f"{de(z[0][0], 1)} Stunden am Tag" if z else ""], ["Am häufigsten geschaltet", oft[2]["name"][:28] if oft else "–", f"{de(oft[1], 1)} Mal am Tag" if oft else ""], ["Durchgehend an", de(len(immer), 0), "nie ausgeschaltet"]], "hinweise": hin,
            "tabelle": {"links": 3, "spalten": [5, 3, 3, 2, 2, 2], "kopf": ["Name", "Art", "Bereich", "An je Tag", "Anteil", "Je Tag"], "zeilen": [[x["name"], x["art"], x["bereich"] or "–", mit(h, "h", 1), mit(h / 24 * 100, "%"), f"{de(n, 1)} Mal"] for h, n, x in z[:40]]} if z else None}


# ---------- Eine Entität ----------
async def eine(en, i, tage):
    """Verlauf einer Entität: Zahlen aus der Langzeitstatistik, sonst Zustände aus dem Verlauf"""
    from geraete import statistik
    b, sp = await bestand(), en.sp
    x = next((x for x in b["l"] if x["id"] == i), None)
    if not x:
        return None
    await sp.lade()
    await en.lade_meta()
    m, h = en.meta.get(i), sp.heute()
    if m:
        art = "change" if m["art"] == "summe" else "mean"
        W = (await statistik(sp, [i], h - timedelta(tage - 1), h, "day", ["change", "mean", "min", "max", "state"])).get(i, {})
        k = [h - timedelta(n) for n in range(tage - 1, -1, -1)]
        w = [(W.get(d) or {}).get(art) for d in k]
        g = [y for y in w if y is not None]
        lo = [y for y in ((W.get(d) or {}).get("min") for d in k) if y is not None]
        hi = [y for y in ((W.get(d) or {}).get("max") for d in k) if y is not None]
        return {**x, "form": "zahl", "summe": art == "change", "keys": [d.isoformat() for d in k], "werte": w, "einheit": m["einheit"] or x["einheit"], "gesamt": sum(g) if art == "change" and g else None, "mittel": sum(g) / len(g) if g else None, "min": min(lo) if lo else min(g, default=None), "max": max(hi) if hi else max(g, default=None)}
    jetzt = datetime.now(sp.tz)
    p = (await _verlauf([i], jetzt - timedelta(min(tage, 10)), jetzt)).get(i, [])
    d = Counter()
    for t, e, s in p:
        d[str(s)] += e - t
    ges = sum(d.values()) or 1
    return {**x, "form": "zustand", "dauer": [{"s": s[:60], "text": _dauer(v), "teil": v / ges * 100} for s, v in d.most_common(6)], "wechsel": max(0, len(p) - 1), "letzte": [{"t": t, "s": str(s)[:60], "text": _dauer(e - t)} for t, e, s in reversed(p[-12:])], "tage": round(ges / 86400, 1)}


# ---------- Liste als Datei ----------
KOPF = ["Name", "Entität", "Art", "Bereich", "Etage", "Gerät", "Labels", "Integration", "Zustand", "Einheit"]


def _zeile(x):
    return [x["name"], x["id"], T(x["art"]), x["bereich"], x["etage"], x["geraet"], ", ".join(x["labels"]), x["integration"], x["zustand"][:80], x["einheit"]]


def liste_excel(l, titel, stand):
    from xlsxwriter.worksheet import Worksheet
    from excel import Mappe
    m = Mappe()
    s = m.blatt("Entitäten", titel, stand)
    m.kopf(s, 3, KOPF)
    links, rechts = m.f(border_color="#E5E5EA", bottom=1), m.f(border_color="#E5E5EA", bottom=1, align="right")
    for r, x in enumerate(l, 4):
        for c, w in enumerate(_zeile(x)):
            zahl = c == 8 and re.fullmatch(r"-?\d+(\.\d+)?", w) and x["typ"] in ("sensor", "number", "input_number", "counter")
            # Namen aus Home Assistant nie übersetzen
            s.write_number(r, c, float(w), rechts) if zahl else Worksheet._write_string(s, r, c, w, links)
    for c, b in enumerate((38, 44, 20, 22, 16, 30, 26, 18, 18, 9)):
        s.set_column(c, c, b)
    s.autofilter(3, 0, 3 + len(l), len(KOPF) - 1)
    s.freeze_panes(4, 1)
    s.set_landscape()
    s.fit_to_pages(1, 0)
    s.repeat_rows(3)
    return m.fertig()


def liste_pdf(l, titel, stand):
    from html import escape
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph
    import pdf
    st, br = pdf.S(7.2), 267 * mm
    q = lambda t: Paragraph(re.sub(r"([_.])", "\\1\u200b", escape(t)) or "–", st)
    teil = (5, 6, 3, 3, 4, 4, 2.6, 3)
    z = [[q(y) for y in (x["name"], x["id"], T(x["art"]), x["bereich"], x["geraet"], ", ".join(x["labels"]), x["integration"], f"{x['zustand'][:40]} {x['einheit']}".strip())] for x in l]
    return pdf.baue([*pdf.kopf(titel, stand), pdf.tabelle(["Name", "Entität", "Art", "Bereich", "Gerät", "Labels", "Integration", "Zustand"], z, breit=br, links=8, breiten=[br * y / sum(teil) for y in teil])], titel, "", start="quer")
