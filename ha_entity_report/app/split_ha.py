"""Klimaanlagen und Wärmepumpen als Geräte in Home Assistant: COP, Wärme, Gradtage und Kosten je Gerät, über MQTT gemeldet.

Angelegt wird nur, was in der App je Gerät eingeschaltet ist. Entfernt wird nur nach einer Bestätigung in der Oberfläche."""
import asyncio
import logging
import time
from datetime import date

import ha
import split
from sprache import T
from zaehler import Falsch, Zaehler, slug

log = logging.getLogger("split_ha")
LABEL = "Klima und Wärmepumpen"
ART = {"heiz": ("COP beim Heizen", "cop_heizen", "Wärme", "waerme", "mdi:radiator"), "kuehl": ("EER beim Kühlen", "eer_kuehlen", "Kälte", "kaelte", "mdi:snowflake"), "wasser": ("COP beim Warmwasser", "cop_warmwasser", "Warmwasser", "warmwasser", "mdi:water-boiler")}
ZEIT = (("heute", "heute"), ("monat", "dieser Monat"), ("jahr", "dieses Jahr"))
LAUF = {"heiz": "Heizen", "kuehl": "Kühlen", "wasser": "Warmwasser", "ruhe": "Leerlauf"}
MIN_HGT, MIN_KGT = 30, 10  # darunter sagt ein Verbrauch je Gradtag nichts


def arten(g):
    """Betriebsarten, die das Gerät nach seinen Angaben haben kann"""
    if g["art"] == "wasser":
        return {"warmwasser": ["wasser"], "heizung": ["heiz"], "beides": ["heiz", "wasser"]}[g["nutzung"]]
    return {"heizen": ["heiz"], "kuehlen": ["kuehl"], "beides": ["heiz", "kuehl"]}[g["zweck"]]


def soll(g):
    """{Kennung: Angaben für Home Assistant}"""
    A, aus = arten(g), {}
    mess = {"state_class": "measurement"}
    summe = {"state_class": "total", "last_reset_value_template": "{{ value_json.anfang }}"}  # Schätzwerte dürfen auch einmal sinken
    aus["cop_letzte_stunde"] = {"name": T("COP letzte Stunde"), "icon": "mdi:heat-pump", "suggested_display_precision": 1, **mess, "_attr": True}
    aus["betriebsart"] = {"name": T("Betriebsart letzte Stunde"), "icon": "mdi:air-conditioner", "device_class": "enum", "options": [T(LAUF[a]) for a in (*A, "ruhe")]}
    for a in A:
        n, k, menge, mk, ic = ART[a]
        for z, zn in ZEIT:
            aus[f"{k}_{z}"] = {"name": f"{T(n)}, {T(zn)}", "icon": ic, "suggested_display_precision": 1, **mess, "_attr": True}
        aus[f"{mk}_jahr"] = {"name": f"{T(menge)}, {T('dieses Jahr')}", "icon": ic, "unit_of_measurement": "kWh", "device_class": "energy", "suggested_display_precision": 0, **summe}
    aus["stromkosten_jahr"] = {"name": f"{T('Stromkosten')}, {T('dieses Jahr')}", "icon": "mdi:cash", "unit_of_measurement": "€", "device_class": "monetary", "suggested_display_precision": 2, **summe}
    if A != ["kuehl"]:
        aus["waermepreis"] = {"name": f"{T('Preis je kWh Wärme')}, {T('dieses Jahr')}", "icon": "mdi:cash", "unit_of_measurement": "ct/kWh", "suggested_display_precision": 1, **mess}
    for a, k, n, je, liefert, lk in (("heiz", "heizgradtage", "Heizgradtage", "Heizgradtag", "Wärme", "waerme"), ("kuehl", "kuehlgradtage", "Kühlgradtage", "Kühlgradtag", "Kälte", "kaelte")):
        if a not in A:
            continue
        ic = "mdi:thermometer-low" if a == "heiz" else "mdi:thermometer-high"
        for z, zn in ZEIT[1:]:
            aus[f"{k}_{z}"] = {"name": f"{T(n)}, {T(zn)}", "icon": ic, "unit_of_measurement": "Kd", "suggested_display_precision": 0, **mess}
            aus[f"strom_je_{k[:-1]}_{z}"] = {"name": f"{T(f'Strom je {je}')}, {T(zn)}", "icon": "mdi:flash", "unit_of_measurement": "kWh/Kd", "suggested_display_precision": 2, **mess}
        aus[f"{lk}_je_{k[:-1]}_jahr"] = {"name": f"{T(f'{liefert} je {je}')}, {T('dieses Jahr')}", "icon": ART[a][4], "unit_of_measurement": "kWh/Kd", "suggested_display_precision": 2, **mess}
        aus[f"kosten_je_{k[:-1]}_jahr"] = {"name": f"{T(f'Kosten je {je}')}, {T('dieses Jahr')}", "icon": "mdi:cash", "unit_of_measurement": "€/Kd", "suggested_display_precision": 2, **mess}
    return aus


def werte(g, r, heute, jetzt):
    """Werte zu allen Kennungen, dazu die Spanne je Leistungszahl. None heißt: noch nicht zu berechnen."""
    w, attr, rund = {"anfang": f"{heute.year}-01-01T00:00:00+00:00"}, {}, lambda x, n: None if x is None else round(x, n)
    leer = {**{a: split._leer() for a in split.BETRIEB}, "hgt": 0.0, "kgt": 0.0}
    Z = {"heute": r["heute"] if r["bis"] == heute else leer, "monat": r["monate"].get(heute.isoformat()[:7], leer), "jahr": r}
    l = r["letzte"] if r["letzte"] and jetzt - r["letzte"]["t"] < 3 * 3600 else None  # t ist der Beginn der Stunde
    w["cop_letzte_stunde"] = rund(l and l.get("cop"), 2)
    w["betriebsart"] = T(LAUF[l["art"]]) if l else None
    attr["cop_letzte_stunde"] = {T(k): v for k, v in (("Lufttemperatur", rund(l.get("ta"), 1)), ("Raum- oder Wassertemperatur", rund(l.get("ti"), 1)), ("Leistung in Watt", rund(l.get("watt"), 0))) if v is not None} if l else {}
    for a in arten(g):
        _, k, _, mk, _ = ART[a]
        for z in Z:
            x = Z[z][a]
            w[f"{k}_{z}"] = rund(split.cop(x), 2)
            lo, hi = split.spanne(x)
            attr[f"{k}_{z}"] = {T("Spanne von"): rund(lo, 1), T("Spanne bis"): rund(hi, 1), T("Strom in kWh"): round(x["strom"], 1), T("Betriebsstunden"): x["h"]} if lo else {}
        w[f"{mk}_jahr"] = round(r[a]["nutz"], 1)
    w["stromkosten_jahr"] = round(split.kosten(r), 2)
    warm = split.fasse([r["heiz"], r["wasser"]])
    w["waermepreis"] = round(warm["eur"] / warm["nutz"] * 100, 1) if warm["nutz"] and warm["eur"] else None
    for a, f, k, mini in (("heiz", "hgt", "heizgradtag", MIN_HGT), ("kuehl", "kgt", "kuehlgradtag", MIN_KGT)):
        for z in ("monat", "jahr"):
            w[f"{k}e_{z}"] = round(Z[z][f], 1)
            w[f"strom_je_{k}_{z}"] = split.je_grad(Z[z], a, "strom", mini)
        w[f"{ART[a][3]}_je_{k}_jahr"] = split.je_grad(r, a, "nutz", mini)
        w[f"kosten_je_{k}_jahr"] = split.je_grad(r, a, "eur", mini) if r[a]["eur"] else None
    return w, attr


def stand(e):
    return e.setdefault("split_ent", {})


_thema = lambda i, k: f"homeassistant/sensor/auswertungen_klima_{i}/{k}/config"


async def _registry():
    return await ha.frage({"type": "config/device_registry/list"}, {"type": "config/entity_registry/list"}, {"type": "config/label_registry/list"})


def _bereich(g, ger, ent):
    """Bereich vom Raumfühler, bei Wärmepumpen vom Stromsensor. Erster Treffer zählt."""
    raum = {d["id"]: d.get("area_id") for d in ger}
    E = {x["entity_id"]: x.get("area_id") or raum.get(x.get("device_id")) for x in ent}
    return next((E[i] for i in ([g["strom"], *g["innen"]] if g["art"] == "wasser" else [*g["innen"], g["strom"]]) if E.get(i)), None)


async def _einrichten(sp, g):
    """Auf das neue Gerät warten, dann Bereich und Label setzen. Beides nur einmal, danach entscheidet der Benutzer."""
    i, m = g["id"], stand(sp.e)[g["id"]]
    for _ in range(20):
        await asyncio.sleep(0.5)
        ger, ent, lab = await _registry()
        d = next((d for d in ger if any(x[1] == f"auswertungen_klima_{i}" for x in d["identifiers"])), None)
        p = f"auswertungen_klima_{i}_"
        ids = {x["unique_id"][len(p):]: x["entity_id"] for x in ent if str(x.get("unique_id") or "").startswith(p)}
        if d and all(k in ids for k in m["k"]):
            break
    else:
        raise Falsch("Home Assistant hat die Entitäten nicht angelegt. Läuft die MQTT-Integration?")
    m["ids"] = ids
    if not m.get("fertig"):
        l = next((x["label_id"] for x in lab if x["name"].lower() in (LABEL.lower(), T(LABEL).lower())), None) or (await ha.frage({"type": "config/label_registry/create", "name": T(LABEL), "icon": "mdi:heat-pump"}))[0]["label_id"]
        await ha.frage({"type": "config/device_registry/update", "device_id": d["id"], "area_id": d.get("area_id") or _bereich(g, ger, ent), "labels": sorted({*d.get("labels", []), l})})
        m["fertig"] = True


async def melde(en, nur=None, neu=False):
    """Werte an Home Assistant geben. neu: auch die Beschreibung der Entitäten, zum Beispiel nach einer Änderung am Gerät."""
    sp = en.sp
    S = stand(sp.e)
    l = [g for g in split.geraete(sp) if g["id"] in S and (nur is None or g["id"] == nur)]
    if not l:
        return
    heute = sp.heute()
    split.vergiss()
    R = {g["id"]: r for g, r in await split.alles(en, date(heute.year, 1, 1), heute)}
    for g in l:
        i, m, C = g["id"], S[g["id"]], soll(g)
        w, attr = werte(g, R[i], heute, time.time())
        fehlt = [k for k in C if k not in m["k"]]
        befehle = []
        for k in (C if neu else fehlt):
            c = {x: y for x, y in C[k].items() if x != "_attr"}
            if C[k].get("_attr"):
                c |= {"json_attributes_topic": f"auswertungen/klima/{i}", "json_attributes_template": f"{{{{ value_json.attr.{k} | default({{}}) | tojson }}}}"}
            befehle.append(Zaehler.sende(_thema(i, k), {"device": {"identifiers": [f"auswertungen_klima_{i}"], "name": g["name"], "manufacturer": "HA Entity Report", "model": T("Wärmepumpe, geschätzte Werte" if g["art"] == "wasser" else "Klimaanlage, geschätzte Werte")}, "origin": {"name": "HA Entity Report"}, "unique_id": f"auswertungen_klima_{i}_{k}", "default_entity_id": f"sensor.{slug(g['name'])}_{k}", "state_topic": f"auswertungen/klima/{i}", "value_template": f"{{{{ value_json.{k} | default(none) }}}}", **c}))
        try:
            await ha.frage(*befehle, Zaehler.sende(f"auswertungen/klima/{i}", {**{k: v for k, v in w.items() if k in C or k in m["k"] or k == "anfang"}, "attr": attr}))
        except ha.HaFehler as f:
            raise Falsch("Die Entitäten ließen sich nicht anlegen. Dafür muss in Home Assistant die MQTT-Integration laufen.") from f
        m["k"] += fehlt
        if fehlt or neu:
            await _einrichten(sp, g)


async def an(en, i):
    sp = en.sp
    g = next((x for x in split.geraete(sp) if x["id"] == i), None)
    if not g:
        raise Falsch("Dieses Gerät gibt es nicht mehr.")
    if not g["strom"] or not split.aussen(sp, g):
        raise Falsch("Wähl beim Gerät zuerst einen Sensor für die Stromaufnahme und einen für die Außentemperatur. Ohne sie blieben die Entitäten leer.")
    stand(sp.e).setdefault(i, {"k": [], "ids": {}})
    try:
        await melde(en, i, True)
    except Exception:
        if not stand(sp.e)[i]["ids"]:  # nichts Halbes stehen lassen
            await entferne(sp, i)
        raise


async def entferne(sp, i):
    """Entitäten eines Geräts aus Home Assistant nehmen. Nur aufrufen, wenn das bestätigt ist."""
    m = stand(sp.e).get(i)
    if m:
        await ha.frage(*[Zaehler.sende(_thema(i, k), "") for k in m["k"]], Zaehler.sende(f"auswertungen/klima/{i}", ""))
        stand(sp.e).pop(i)


async def raeume(sp):
    """Zu Geräten, die in der App bestätigt entfernt wurden, gehören auch keine Entitäten mehr"""
    da = {g["id"] for g in split.geraete(sp)}
    for i in [i for i in stand(sp.e) if i not in da]:
        await entferne(sp, i)


def anzeige(e, g):
    m = stand(e).get(g["id"])
    C = soll(g)
    return {"an": bool(m), "liste": [{"name": C[k]["name"] if k in C else k, "id": m["ids"].get(k, "")} for k in m["k"]] if m else []}
