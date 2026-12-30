"""Was aus den Angaben zu „Mein Zuhause“ folgt: nötige Messwerte, Zähler, Themen, Berichte, Kennzahlen. Und was nach einer Änderung übrig bleibt."""
from daten import HEIZ, OFEN, PV

VORRAT = {"oel": ("Heizöl", "oel_tank"), "fluessig": ("Flüssiggas", "gas_tank"), "pellets": ("Pellets", "pellets")}
# Themen, die sich allein aus den Angaben ergeben
GELENKT = {*HEIZ, "pv", "akku", "pkw", "split"}


def anlagen(p):
    """Einzeln gemessene Stromerzeuger in der Reihenfolge der Plätze: [("dach" oder "balkon", laufende Nummer)]"""
    n = p["pv"]["zaehler"] if p["pv"]["an"] else 0
    return [("dach", i) for i in range(1, min(n, 2 if p["balkon"]["an"] else 3) + 1)] + ([("balkon", 1)] if p["balkon"]["an"] else [])


def speicher(p):
    """[(Platz, Name, hängt vor dem Wechselrichter, Kapazität)] nach Plätzen geordnet"""
    a, l = p["akku"], []
    if a["an"]:
        g = a["geraete"]
        l = [(x["platz"], x["name"] or ("Speicher" if len(g) == 1 else f"Speicher {i}"), x["aufbau"] == "module" or x["aufbau"] == "hybrid" and p["pv"]["misst"] == "haus", x["kwh"]) for i, x in enumerate(g, 1)]
    if p["balkon"]["an"] and p["balkon"]["speicher"]:
        l.append((p["balkon"]["platz"], "Speicher am Balkonkraftwerk", p["balkon"]["misst"] == "haus", p["balkon"]["kwh"]))
    return sorted(l)


def klima(p):
    """Split-Klimaanlagen aus den Angaben. Vor Version 1.20 wurde danach nicht gefragt."""
    k = p.get("klima") or {}
    return k.get("geraete") or [] if k.get("an") else []


def ohne_einspeisung(p):
    a, b = p["pv"], p["balkon"]
    return (a["an"] or b["an"]) and (not a["an"] or a["betrieb"] == "null") and (not b["an"] or b["betrieb"] == "null")


def optionen(p):
    au = p["auto"]
    return {"privat": au["an"] and au["wer"] == "privat", "null": bool(ohne_einspeisung(p)), "htnt": p["strom"]["tarif"] == "htnt", "rueck": au["an"] and au["rueck"] != "nein"}


def bedarf(p):
    """[{id, platz, name, art, pflicht, warum, gleich}] art: Vorlage für einen Zähler zum Ablesen, platz: damit rechnet die App"""
    l = []

    def neu(i, name, art, warum, platz=None, pflicht=True, **k):
        l.append({"id": i, "platz": platz, "name": name, "art": art, "pflicht": pflicht, "warum": warum, **k})
    slot = lambda i, name, art, warum, pflicht=True, **k: neu(i, name, art, warum, i, pflicht, **k)

    # ---------- Strom ----------
    if p["strom"]["tarif"] == "htnt":
        slot("strom", "Netzbezug Hochtarif", "strom_ht", "Zählwerk 1.8.1, tagsüber")
        slot("strom_nt", "Netzbezug Niedertarif", "strom_nt", "Zählwerk 1.8.2, nachts")
    else:
        slot("strom", "Netzbezug", "strom", "Hauptzähler, für Verbrauch und Kosten")
    a = anlagen(p)
    dach = sum(1 for x, _ in a if x == "dach")
    for platz, (x, i) in zip(PV, a):
        slot(platz, "Balkonkraftwerk, Ertrag" if x == "balkon" else "Solaranlage, Ertrag" if dach == 1 else f"Solaranlage {i}, Ertrag", "pv", "Zähler am Wechselrichter" if x == "dach" else "Messsteckdose oder Wechselrichter")
    if a and not ohne_einspeisung(p):
        b = p["pv"]["betrieb"] if p["pv"]["an"] else "ueberschuss"
        if b == "gemischt":
            slot("einspeisung", "Einspeisung Überschuss", "einspeisung", "Zählwerk 2.8.0 am Hauszähler")
            slot("einspeisung2", "Einspeisung Volleinspeisung", "einspeisung", "eigener Zähler der zweiten Anlage", gleich="pv2" if dach > 1 else "")
        else:
            slot("einspeisung", "Einspeisung", "einspeisung", "Zählwerk 2.8.0", gleich="pv" if b == "voll" and len(a) == 1 else "")
    for i, n, *_ in speicher(p):
        k = f"akku{i}"
        slot(f"{k}_ein", f"{n}, geladen", "zwischen", "für Wirkungsgrad und Eigenverbrauch", hand=False)
        slot(f"{k}_aus", f"{n}, entladen", "zwischen", "für Wirkungsgrad und Eigenverbrauch", hand=False)
    # ---------- Auto ----------
    au = p["auto"]
    if au["an"]:
        slot("pkw", "Ladestrom" if au["wer"] != "beides" else "Ladestrom Firmenwagen", "wallbox", "eigener Zähler, für den Arbeitgeber nötig" if au["wer"] != "privat" else "Wallbox oder Messsteckdose")
        if au["rueck"] != "nein":
            slot("auto_aus", "Auto gibt zurück", "wallbox", "Strom, der aus dem Auto ins Haus oder Netz fließt", hand=False)
        slot("km", "Kilometerstand", "km", "für Verbrauch und Kosten je 100 km", False)
        if au["wer"] == "beides":
            neu("laden_privat", "Ladestrom Privatauto", "wallbox", "damit nur der Firmenwagen erstattet wird")
        if au["antrieb"] == "hybrid":
            neu("kraftstoff", "Getankter Kraftstoff", "eigen", "für Kosten und Verbrauch je 100 km", pflicht=False, einheit="L")
    # ---------- Heizung ----------
    H = [] if p["zentral"] else p["heiz"]
    if "gas" in H:
        slot("gas", "Gaszähler", "gas", "Hauptzähler im Haus")
    for k, (n, art) in VORRAT.items():
        if k in H:
            slot(k, {"pellets": "Pelletvorrat"}.get(k, f"{n}, Tank"), art, "Füllstand ablesen, der Verbrauch ergibt sich daraus", groesse=p["tank"][k], vorrat=True)
    if "fern" in H:
        slot("fern", "Fernwärme", "waerme_mwh", "Wärmezähler vom Versorger")
    if "wp" in H:
        slot("wp_strom", "Wärmepumpe, Strom", "wp_strom", "aufgenommener Strom" if not p["wp"]["eigen"] else "eigener Zähler mit Wärmepumpentarif")
        slot("wp_waerme", "Wärmepumpe, Wärme", "wp_waerme", "für die Arbeitszahl", p["wp"]["waerme"])
    if "ofen" in H:
        for k in OFEN[:p["ofen"]["n"]]:
            slot(k, "Elektroheizung" if p["ofen"]["n"] == 1 else f"Elektroheizung {k[4:]}", "zwischen", "Messsteckdose oder Zähler im Verteiler")
    if "kamin" in p["heiz"]:
        neu("holz", "Brennholz", "holz", "Vorrat in Raummetern, dann rechnet die App mit dem echten Verbrauch", pflicht=False, vorrat=True)
    if p["warmwasser"] == "solar" or p["thermie"]:
        neu("thermie", "Solarthermie, Wärme", "waerme", "falls ein Wärmezähler eingebaut ist", pflicht=False)
    if p["warmwasser"] in ("strom", "bwwp"):
        neu("warmwasser_strom", "Warmwasser, Strom", "zwischen", "Durchlauferhitzer, Boiler oder Brauchwasser-Wärmepumpe", pflicht=False)
    if p["zentral"]:
        if p["verteilt"] == "waerme":
            neu("waerme", "Wärmezähler der Wohnung", "waerme", "für die Heizkostenabrechnung")
        else:
            neu("hkv", "Heizkostenverteiler", "hkv", "Summe aller Heizkörper", pflicht=False)
        neu("warmwasser", "Warmwasser", "warmwasser", "Zähler in der Wohnung")
    if H and any(x != "kamin" for x in H):
        slot("temperatur", "Außentemperatur", None, "damit das Wetter aus dem Vergleich fällt", False, hand=False)
    # ---------- Wasser ----------
    w = p["wasser"]
    slot("wasser", "Kaltwasser" if p["zentral"] else "Wasser", "wasser", "Zähler in der Wohnung" if p["zentral"] else "Hauptzähler")
    if w["garten"]:
        slot("garten", "Gartenwasser", "garten", "Abzugszähler, spart Abwassergebühr")
    if w["zisterne"]:
        neu("zisterne", "Regenwasser aus der Zisterne", "zisterne", "falls eingebaut, für manche Abwassergebühren nötig", pflicht=False)
    if w["brunnen"]:
        neu("brunnen", "Brunnenwasser", "zisterne", "falls eingebaut", pflicht=False)
    return l


def themen(p, vorher, mieter=False):
    """Themen der App: Was von den Angaben abhängt, folgt ihnen genau. Alles andere bleibt gewählt."""
    t = (set(vorher or []) - GELENKT) | {"strom", "wasser"} | (set() if p["zentral"] else {x for x in p["heiz"] if x in HEIZ})
    t |= {"pv"} if anlagen(p) else set()
    t |= {"akku"} if speicher(p) else set()
    t |= {"pkw"} if p["auto"]["an"] else set()
    t |= {"split"} if klima(p) else set()
    if p["rolle"] == "vermieter":
        t |= {"mieter", "kosten"}
    elif not mieter:
        t -= {"mieter"}
    return t | ({"kosten"} if p["kosten"] or "kamin" in p["heiz"] else set())


def berichte(p):
    """[(Vorlage, Grund, vorausgewählt)] passend zu dieser Konstellation"""
    l, au, H = [("steckbrief", "Alles auf einer Seite", True)], p["auto"], set() if p["zentral"] else set(p["heiz"]) - {"kamin"}
    neu = lambda k, g, v=True: l.append((k, g, v))
    sonne, b = bool(anlagen(p)), p["pv"]["betrieb"] if p["pv"]["an"] else p["balkon"]["betrieb"]
    if sonne:
        if b != "voll":
            neu("solar", "Ertrag, Eigenverbrauch und Nutzen")
        neu("solar_amort", "Wann die Anlage bezahlt ist")
        if speicher(p):
            neu("solar_speicher", "Was der Speicher bringt")
        elif b not in ("voll", "null"):
            neu("solar_check", "Lohnt sich ein Speicher?")
        if b not in ("voll", "null"):
            neu("solar_profil", "Wann Solarstrom übrig ist", False)
    if len(H) > 1 or H & {"oel", "fluessig", "pellets", "fern"}:
        neu("heizung", "Alle Heizkosten im Vergleich" if len(H) > 1 else "Heizkosten und Verbrauch je m²")
    if "gas" in H:
        neu("gaswetter", "Sparsamer geheizt oder nur milder Winter?")
        neu("gas", "Abrechnung zum Vergleich mit der Rechnung", False)
    if H & set(VORRAT):
        neu("vorrat", "Wie lange der Vorrat reicht")
    if "wp" in H:
        neu("wpcheck", "Arbeitszahl und Preis der Wärme")
        if p["wp"]["eigen"]:
            neu("waermepumpe", "Abrechnung mit eigenem Tarif")
    if klima(p):
        neu("klimaanlage", "COP, Wärme und Kosten je Gerät")
    if "ofen" in H:
        neu("ofencheck", "Was die Elektroöfen kosten")
    if au["an"]:
        neu("wagencheck", "Verbrauch, Kosten und Ladezeiten")
        if au["wer"] != "privat":
            neu("hybrid" if au["antrieb"] == "hybrid" else "elektro", "Ladestrom für den Arbeitgeber")
        if au["rueck"] != "nein":
            neu("autospeicher", "Was das Auto lädt und zurückgibt")
    neu("wassercheck", "Verbrauch je Person und undichte Stellen")
    neu("wasser", "Abrechnung zum Vergleich mit der Rechnung", False)
    neu("strom", "Abrechnung zum Vergleich mit der Rechnung", False)
    neu("stromfresser", "Welche Geräte viel brauchen")
    neu("grundlast", "Was rund um die Uhr läuft", False)
    neu("tarifcheck", "Lohnt sich ein anderer Tarif?", False)
    neu("abschlag", "Ob deine Abschläge reichen", False)
    if p["rolle"] == "vermieter":
        neu("nebenkosten", "Abrechnung für deine Mieter")
        neu("mietspiegel", "Betriebskosten je m²")
    if p["rolle"] == "mieter":
        neu("uebergabe", "Zählerstände beim Ein- und Auszug", False)
    return l


def kennzahlen(p):
    """Kennungen der Entitäten, die zu dieser Konstellation gehören"""
    k = {"wohnkosten", "energiekosten", "hochrechnung", "je_m2", "co2", "termin", "wasser_person"}
    H, s = set() if p["zentral"] else set(p["heiz"]) - {"kamin"}, anlagen(p)
    if H:
        k |= {"waerme", "klasse", "heizkosten", "waermepreis", "heizgradtage", "heizgradtage_monat", "waerme_je_hgt", "kosten_je_hgt"}
    if "wp" in H and p["wp"]["waerme"]:
        k.add("arbeitszahl")
    if klima(p):
        k.add("klima_kosten")
        g = klima(p)
        k |= {"klima_cop"} if any(x["zweck"] != "kuehlen" if x.get("art") != "wasser" else x["nutzung"] != "warmwasser" for x in g) else set()
        k |= {"ww_cop"} if any(x.get("art") == "wasser" and x["nutzung"] != "heizung" for x in g) else set()
    for x in VORRAT:
        if x in H:
            k |= {f"vorrat_{x}", f"reicht_{x}"}
    if s:
        k |= {"solar_soll", "solar_monat", "solar_nutzen", "bezahlt"}
        if not (p["pv"]["an"] and p["pv"]["betrieb"] == "voll" and len(s) == p["pv"]["zaehler"]):
            k |= {"autarkie", "eigenquote"}
    if speicher(p):
        k |= {"speicher_eta", "speicher_zyklen"}
    if p["auto"]["an"]:
        k |= {"ladestrom", "ladekosten"} | ({"erstattung"} if p["auto"]["wer"] != "privat" else set()) | ({"auto_zurueck"} if p["auto"]["rueck"] != "nein" else set())
    return k


# ---------- Verzeichnis dessen, was die App selbst angelegt hat ----------
LEER = {"zaehler": {}, "berichte": {}, "quellen": {}, "kosten": [], "entitaeten": [], "klima": []}


def gebaut(e):
    g = e.setdefault("zuhause_gebaut", {})
    for k, v in LEER.items():
        g.setdefault(k, type(v)())
    return g


def uebrig(e, p, zaehler, entwuerfe, buchungen):
    """Was die App angelegt hat und was zu den Angaben nicht mehr passt. Gelöscht wird davon nichts von selbst."""
    g, q, l = gebaut(e), e["quellen"], []
    B = {x["id"]: x for x in bedarf(p)} if p else {}
    da = {z["id"]: z for z in zaehler}
    for k, i in g["zaehler"].items():
        z = da.get(i)
        if not z:
            continue
        platz = B.get(k, {}).get("platz")
        ersetzt = platz and q.get(platz) and q[platz] != f"auswertungen:{i}"
        if k in B and not ersetzt:
            continue
        n = len(z["ablesungen"])
        l.append({"typ": "zaehler", "id": k, "name": z["name"], "entitaet": z.get("entitaet") or "", "werte": n, "grund": "Ein anderer Sensor ist zugeordnet" if ersetzt else "Passt nicht mehr zu deinen Angaben"})
    for k, i in g["quellen"].items():
        if k not in B and q.get(k) == i and not i.startswith("auswertungen:"):
            l.append({"typ": "quelle", "id": k, "name": k, "entitaet": i, "werte": 0, "grund": "Zuordnung in der App. Die Entität selbst bleibt."})
    wer, en = {k for k, *_ in berichte(p)} if p else set(), {x["id"]: x for x in entwuerfe}
    for k, i in g["berichte"].items():
        if k not in wer and i in en:
            l.append({"typ": "bericht", "id": k, "name": en[i]["name"], "entitaet": "", "werte": 0, "grund": "Passt nicht mehr zu deinen Angaben"})
    soll = kennzahlen(p) if p and p["entitaeten"] else set()
    for k in g["entitaeten"]:
        if k not in soll:
            l.append({"typ": "entitaet", "id": k, "name": k, "entitaet": "", "werte": 0, "grund": "Passt nicht mehr zu deinen Angaben" if p and p["entitaeten"] else "Kennzahlen sind ausgeschaltet"})
    mein = {x["id"] for x in klima(p)} if p else set()
    for x in (e.get("split") or {}).get("geraete") or []:
        if x["id"] in g["klima"] and x["id"] not in mein:
            l.append({"typ": "klima", "id": x["id"], "name": x["name"], "entitaet": x["strom"], "werte": 0, "grund": "Herstellerangaben und Zuordnung in der App. Die Sensoren bleiben."})
    mein = {x["buchung"] for x in p["kosten"]} if p else set()
    for b in buchungen:
        if b["id"] in g["kosten"] and b["id"] not in mein:
            l.append({"typ": "kosten", "id": b["id"], "name": b["kategorie"], "entitaet": "", "werte": 0, "betrag": b["betrag"], "takt": b["takt"], "grund": "Steht nicht mehr in deinen Angaben"})
    return l
