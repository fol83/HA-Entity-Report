"""Verbindet Solarertrag mit den Einstellungen: welche Flächen, welche Quelle, welcher Standort"""
import asyncio

import ha
import sonne
import zuhause
from form import de
from daten import sichere_einstellungen
from sprache import zahl_lesen


def flaechen(sp):
    e = (sp.e.get("sonne") or {}).get("flaechen")
    if e:
        return e
    f = [x for x in ((sp.e.get("zuhause") or {}).get("pv") or {}).get("flaechen") or [] if x.get("kwp")]
    return [{"kwp": x["kwp"], "azimut": x["azimut"], "neigung": x["neigung"]} for x in f] or [{"kwp": 10, "azimut": 180, "neigung": 30}]


def pruefe(b, alt):
    e = dict(alt or {})
    if isinstance(b.get("flaechen"), list):
        l = []
        for x in b["flaechen"][:6]:
            kwp = zahl_lesen(x.get("kwp"))
            if kwp is None or not 0 < kwp <= 1000:
                raise sonne.Falsch("Trag für jede Fläche die Leistung in kWp ein.")
            l.append({"kwp": kwp, "azimut": int(x.get("azimut") or 0) % 360, "neigung": max(0, min(90, int(x.get("neigung") or 0)))})
        e["flaechen"] = l
    if "quelle" in b:
        e["quelle"] = b["quelle"] if b["quelle"] in ("wetter", "station") else "wetter"
    if "verlust" in b:
        v = zahl_lesen(b["verlust"]) if b["verlust"] not in (None, "") else 0
        if v is None or not 0 <= v <= 90:
            raise sonne.Falsch("Der Verlust durch Schatten liegt zwischen 0 und 90 %.")
        e["verlust"] = v
    if "roh" in b:
        e["roh"] = bool(b["roh"])
    if "sensor" in b:
        e["sensor"] = str(b["sensor"] or "")[:200]
    return e


async def sensoren(sp):
    stat = {x["statistic_id"] for x in (await ha.frage({"type": "recorder/list_statistic_ids", "statistic_type": "mean"}))[0]}
    return sonne.sensoren(sp.S, stat)


async def hole(en):
    """Grundlage nach den gespeicherten Einstellungen"""
    sp = en.sp
    await sp.lade()
    e, k = dict(sp.e.get("sonne") or {}), (await ha.frage({"type": "get_config"}))[0]
    w, st, l = await asyncio.to_thread(sonne.lies), None, await sensoren(sp)
    s = next((x for x in l if x["id"] == e.get("sensor")), l[0] if l else None)
    if s:
        st = await sonne.station(s["id"], s["einheit"])
    so = await asyncio.to_thread(sonne.Sonne, float(k.get("latitude") or 51), float(k.get("longitude") or 10), e, w, st)
    so.sensor, so.alle = s, l
    return so


async def ergebnis(en):
    so = await hole(en)
    r = await asyncio.to_thread(so.ertrag, flaechen(en.sp))
    hin = [{"wetter": f"Gerechnet mit Stundenwerten aus {r['gemessene_jahre']} Jahren Wetterdaten für deinen Standort.", "station": "Gerechnet mit den Stundenwerten deiner Wetterstation.", "schaetzung": "Geschätzt nach üblichen Werten für deine Region. Mit Wetterdaten für deinen Standort wird es genauer."}[so.quelle]]
    if so.station:
        x = so.station
        if not so.genau:
            if x["faktor"] < 0.85:
                hin.append(f"Deine Wetterstation misst nur {de(x['faktor'] * 100, 0)} % der Sonne, die hier üblich ist. Vermutlich steht sie zeitweise im Schatten." + (" Übernommen ist deshalb ihr Verlauf, nicht ihre Höhe." if so.quelle == "station" and not (en.sp.e.get("sonne") or {}).get("roh") else ""))
            else:
                hin.append(f"Deine Wetterstation misst {de(x['faktor'] * 100, 0)} % der Sonne, die hier üblich ist. Prüfe, ob sie waagerecht steht und richtig eingestellt ist.")
        if x["tage"] < 330 and so.quelle == "station":
            hin.append(f"Von der Station gibt es {x['tage']} vollständige Tage. Die Lücken füllt der übliche Verlauf.")
    hin.append("Enthalten sind Verluste durch Wärme, Wechselrichter, Leitungen und Schmutz." + (f" Dazu {de(so.verlust * 100, 0)} % für Schatten." if so.verlust else " Schatten von Bäumen, Gauben oder Nachbarhäusern musst du selbst abziehen."))
    r["hinweise"] = hin
    return so, r


async def alles(en):
    so, r = await ergebnis(en)
    e = en.sp.e.get("sonne") or {}
    o = so.wetter.get("ort")
    p = en.sp.e.get("zuhause")
    return {"flaechen": flaechen(en.sp), "quelle": so.quelle if so.quelle != "schaetzung" else "wetter", "verlust": e.get("verlust") or 0, "roh": bool(e.get("roh")), "sensor": so.sensor, "sensoren": so.alle, "ort": {"breite": round(so.breite, 2), "laenge": round(so.laenge, 2), "name": o["name"] if o else ""}, "wetter": {"stand": so.wetter["stand"], "jahre": so.wetter["jahre"]} if o else None,
            "station": {k: v for k, v in so.station.items() if k != "ghi"} if so.station else None, "genau": so.genau, "strahlung": so.ref, "tafel": await asyncio.to_thread(so.tafel), "zuhause": bool(p), **{k: r[k] for k in ("monate", "jahr", "kwp", "je_kwp", "flaechen", "tief", "hoch", "gemessene_jahre", "hinweise") if k != "flaechen"}, "je_flaeche": r["flaechen"]}


def uebernimm(sp):
    """Flächen als eigene Solaranlage in „Mein Zuhause“ und in den Modernisierungsrechner geben"""
    f = max(flaechen(sp), key=lambda x: x["kwp"])
    sp.e["modern"] = {**(sp.e.get("modern") or {}), "azimut": f["azimut"], "neigung": f["neigung"], "dach": round(sum(x["kwp"] for x in flaechen(sp)), 2)}
    sichere_einstellungen(sp.e)
