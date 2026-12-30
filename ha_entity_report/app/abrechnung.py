"""Bausteine für Abrechnungen: Rechnung, Zählerstände, Rechenwerte, Angaben, Fotonachweis.

Oberfläche, PDF und Excel zeigen dasselbe Ergebnis von `rechne`.
"""
import re
from datetime import datetime, timedelta

from daten import ABSCHLAG, PREISE, VERHAELTNIS, summe, tage, zahl, zeitraum
from form import de, eur
from grunddaten import MUSTER, MUSTER_AN, SCHLUESSEL

TYPEN = ("rechnung", "zaehler", "angaben", "formel", "unterschrift", "fotos", "briefkopf", "gruss", "klima", "analyse")
ID = r"[a-z0-9_]+[.:][a-z0-9_]+"
# Strompreispauschale für Dienstwagen (BMF 11.11.2025): Durchschnittspreis des 1. Halbjahrs im Vorjahr, auf volle Cent abgerundet
PAUSCHALE = {2026: 0.34, 2027: 0.32}
SONDER = {"pauschale": "Strompreispauschale für Dienstwagen", "s_eff": "Stromtarif mit anteiligem Grundpreis"}
NAMEN = {"strom_kwh": "Strom, Netzbezug", "haus_kwh": "Strom, Netzbezug", "einsp_kwh": "Strom, Einspeisung", "pv_kwh": "Balkonkraftwerk", "pkw_kwh": "Ladestrom", "gas_m3": "Gas", "gas_kwh": "Gas", "wasser_m3": "Wasser", "garten_m3": "Gartenwasser", "km": "Kilometerstand"}
# Fertige Größe der App -> Messgerät, aus dem sie stammt
QUELLE = {"strom_kwh": "strom", "haus_kwh": "strom", "einsp_kwh": "einspeisung", "pv_kwh": "pv", "pkw_kwh": "pkw", "gas_m3": "gas", "gas_kwh": "gas", "wasser_m3": "wasser", "garten_m3": "garten", "km": "km"}


def ist_id(v):
    return bool(re.fullmatch(ID, str(v or ""))) and not re.fullmatch(r"\d+\.\d+", str(v))


ZEICHEN = ("+", "-", "*", "/", "(", ")")


def loese(terme, werte):
    """Formel ausrechnen, Punkt vor Strich und mit Klammern. None, wenn ein Wert fehlt oder die Formel nicht aufgeht"""
    l, n = list(terme), 0

    def faktor():
        nonlocal n
        if n >= len(l):
            raise ValueError
        x, n = l[n], n + 1
        if x == "-":
            return -faktor()
        if x == "(":
            r = summe_()
            if n >= len(l) or l[n] != ")":
                raise ValueError
            n += 1
            return r
        if x in ZEICHEN:
            raise ValueError
        r = werte.get(x) if ist_id(x) else _zahl(x)
        if r is None:
            raise ValueError
        return r

    def produkt():
        nonlocal n
        r = faktor()
        while n < len(l) and l[n] in "*/":
            z, n = l[n], n + 1
            r = r * faktor() if z == "*" else r / faktor()
        return r

    def summe_():
        nonlocal n
        r = produkt()
        while n < len(l) and l[n] in "+-":
            z, n = l[n], n + 1
            r = r + produkt() if z == "+" else r - produkt()
        return r

    try:
        r = summe_()
        return r if n == len(l) and abs(r) < 1e15 else None
    except (ValueError, ZeroDivisionError, OverflowError):
        return None


def _zahl(x, vor=None):
    try:
        v = float(str(x).replace(",", ".")) if x not in (None, "") else vor
    except ValueError:
        return vor
    return v if v is None or abs(v) < 1e12 else vor


def zusatz(x):
    """Nur bekannte Angaben eines Abrechnungsbausteins übernehmen"""
    t = lambda v, n: str(v or "")[:n]
    kennung = lambda v: v if ist_id(v) and len(v) <= 200 else ""
    typ, l = x["typ"], [z for z in (x.get("zeilen") or [])[:60] if isinstance(z, dict)]
    if typ == "rechnung":
        return {"zeilen": [{"name": t(z.get("name"), 120), "art": z.get("art") if z.get("art") in ("menge", "monat", "fest", "prozent") else "menge", "wert": kennung(z.get("wert")), "menge": _zahl(z.get("menge")), "einheit": t(z.get("einheit"), 12),
                            "preis": _zahl(z.get("preis")), "feld": z.get("feld") if z.get("feld") in PREISE or z.get("feld") in SONDER else "", "minus": bool(z.get("minus")), "teil": _zahl(z.get("teil")), "ganz": _zahl(z.get("ganz")), "vert": z.get("vert") if z.get("vert") in SCHLUESSEL else "", "schluessel": t(z.get("schluessel"), 60)} for z in l],
                "voraus_art": x.get("voraus_art") if x.get("voraus_art") in (*ABSCHLAG, "fest", "monat", "partei") else "", "alle": bool(x.get("alle")), "voraus": _zahl(x.get("voraus")), "mwst": _zahl(x.get("mwst"), 0) or 0, "ergebnis": t(x.get("ergebnis"), 60)}
    if typ == "formel":
        w = lambda v: t(v, 200) if kennung(v) or _zahl(v) is not None else ""
        teil = lambda v: v if v in ZEICHEN or kennung(v) else str(_zahl(v)) if _zahl(v) is not None else ""
        return {"zeilen": [{"name": t(z.get("name"), 80), "terme": [x for x in (teil(str(y)) for y in (z.get("terme") or [])[:120]) if x], "a": w(z.get("a")), "op": z.get("op") if z.get("op") in ("geteilt", "mal", "plus", "minus") else "geteilt", "b": w(z.get("b")), "faktor": _zahl(z.get("faktor"), 1), "einheit": t(z.get("einheit"), 20), "stellen": min(4, max(0, int(_zahl(z.get("stellen"), 1)))), "hinweis": t(z.get("hinweis"), 160)} for z in l]}
    if typ == "angaben":
        return {"zeilen": [{"name": t(z.get("name"), 80), "text": t(z.get("text"), 300)} for z in l]}
    if typ == "briefkopf":
        return {"an": re.sub(r"\W", "", t(x.get("an"), 20)), "ohne_nummer": bool(x.get("ohne_nummer")), "form": "a" if x.get("form") == "a" else "b"}
    if typ == "gruss":
        return {"schrift": bool(x.get("schrift")), "ohne_datum": bool(x.get("ohne_datum"))}
    if typ == "zaehler":
        return {"umrechnung": bool(x.get("umrechnung"))}
    if typ == "analyse":
        from analyse import ARTEN
        return {"art": x.get("art") if x.get("art") in ARTEN else "solar"}
    return {}


def kontext(sp, name, von, bis, partei="", an=""):
    ende = min(bis, sp.heute())
    kurz = "".join(w[0] for w in re.findall(r"\w+", name))[:4].upper() or "B"
    voll = von.day == 1 and (bis + timedelta(1)).day == 1
    nr = f"{kurz}-{von.year}" if voll and von.month == 1 and bis.month == 12 else f"{kurz}-{von:%Y-%m}" if voll and von.month == bis.month and von.year == bis.year else f"{kurz}-{von:%Y%m%d}"
    pa = PAUSCHALE.get(von.year)
    return {**sp.grund.worte(partei, an), "pauschale": f"{pa * 100:.0f} Cent" if pa else "", "betrag": "", "ergebnis": "", "bericht": name, "zeitraum": zeitraum(von, bis), "von": f"{von:%d.%m.%Y}", "bis": f"{bis:%d.%m.%Y}", "messbis": f"{ende:%d.%m.%Y}", "heute": f"{datetime.now(sp.tz):%d.%m.%Y}", "jahr": str(von.year), "nummer": nr,
            "kennzeichen": sp.text("kennzeichen"), "ladepunkt": ", ".join(x for x in (sp.text("ladepunkt_strasse"), sp.text("ladepunkt_ort")) if x), "bestaetigung": sp.text("bestaetigung")}


def fuelle(text, k):
    """{platzhalter} ersetzen, Unbekanntes bleibt sichtbar stehen"""
    return re.sub(r"\{(\w+)\}", lambda m: k.get(m[1].lower(), m[0]) or "–", text or "")


def ergebnis(k, teile):
    """Ergebnis der ersten Rechnung für die Platzhalter {betrag} und {ergebnis}"""
    r = next((x for x in teile if x and "betrag" in x and "ergebnis" in x), None)
    return {**k, "betrag": eur(r["betrag"]), "ergebnis": r["ergebnis"]} if r else k


async def rechne(en, b, name, von, bis, partei=""):
    sp = en.sp
    gd = sp.grund
    await sp.lade()
    await en.lade_meta()
    k, ende = kontext(sp, name, von, bis, partei, b.get("an", "")), min(bis, sp.heute())
    typ = b["typ"]
    if typ == "angaben":
        return {"zeilen": [{"name": z["name"], "text": fuelle(z["text"], k)} for z in b["zeilen"]]}
    if typ == "briefkopf":
        a, p = gd.d["absender"], gd.partei(partei)
        an = gd.kontakt(b["an"]) or gd.kontakt((p or {}).get("kontakt"))
        muster = ["absender"] * (not a["name"]) + ["an"] * (not an)
        a, an = a if a["name"] else {**a, **MUSTER}, an or MUSTER_AN
        nr, ihre = "" if b["ohne_nummer"] else k["nummer"], (an or {}).get("nummer", "")
        info = [(n, w) for n, w in (("Ihr Zeichen", ihre), ("Unser Zeichen", nr), ("Name", a["name"]), ("Telefon", a["telefon"]), ("E-Mail", a["email"]), ("Datum", k["heute"])) if w]
        fuss = [gd.zeilen(a), [x for x in (a["telefon"], a["email"]) if x], [x for x in (a["bank"], a["iban"] and f"IBAN {a['iban']}", a["steuernummer"] and f"Steuernummer {a['steuernummer']}") if x]]
        return {"form": b["form"], "info": info, "fuss": fuss, "absender": gd.zeilen(a), "kontakt": [x for x in (a["telefon"], a["email"]) if x], "an": gd.zeilen(an), "ort": ", ".join(x for x in (a["ort"], k["heute"]) if x), "nummer": nr, "ihre": ihre, "betreff": fuelle(b["text"], k) or f"{name} {k['zeitraum']}", "logo": a["logo"], "muster": muster}
    if typ == "gruss":
        a = gd.d["absender"]
        a = a if a["name"] else {**a, **MUSTER}
        return {"gruss": fuelle(b["text"], k) or "Mit freundlichen Grüßen", "name": a["name"], "bild": a["schrift"] if b["schrift"] else "", "ort": "" if b["ohne_datum"] else ", ".join(x for x in (a["ort"], k["heute"]) if x)}
    if typ == "analyse":
        import analyse
        return await analyse.rechne(en, b["art"], von, bis)
    if typ == "klima":
        r = await sp.klima.auswertung(von, bis, en)
        return {"raeume": [{x: z[x] for x in z if x not in ("reihe", "uhr")} for z in r["raeume"]]}
    if typ == "unterschrift":
        return {"zeilen": [fuelle(t, k) for t in b["text"].split("\n") if t.strip()] or ["Ort, Datum", "Unterschrift"]}
    if typ == "fotos":
        nur, l = {w["id"] for w in b["werte"]}, []
        for z in sp.zaehler.l:
            if nur and f"auswertungen:{z['id']}" not in nur:
                continue
            for a in z["ablesungen"]:
                t = datetime.fromisoformat(a["zeit"]).astimezone(sp.tz)
                if a.get("foto") and von - timedelta(2) <= t.date() <= bis + timedelta(2):
                    l.append({"name": z["name"], "zeit": f"{t:%d.%m.%Y, %H:%M} Uhr", "stand": a["stand"], "einheit": sp.zaehler.zeige(z)["einheit"], "foto": a["foto"]})
        return {"zeilen": l[:24]}
    ist = tage(von, ende) if von <= ende else []
    brauch = {w["id"] for w in b["werte"]} | {z.get(f) for z in b.get("zeilen", []) for f in ("wert", "a", "b") if ist_id(z.get(f))} | {x for z in b.get("zeilen", []) for x in z.get("terme") or [] if ist_id(x)}
    q = sp.e["quellen"]
    echt = lambda i: (q.get(QUELLE[i[4:]]) or "") if i[:4] == "app:" and i[4:] in QUELLE else i
    ids = sorted({i for i in ({echt(i) for i in brauch} if typ == "zaehler" else brauch) if i in en.meta})
    W = await en.tageswerte(ids, von - timedelta(40), ende) if ids and ist else {}

    def je_tag(i):
        """{Tag: Menge}, None wenn der Wert nicht (mehr) vorhanden ist"""
        if i[:4] == "app:":
            r = {d: sp.satz[d][i[4:]] for d in ist if i[4:] in sp.satz.get(d, {})}
            return r or None
        if i not in W:
            return None
        f = "change" if en.meta[i]["art"] == "summe" else "mean"
        return {d: W[i][d][f] for d in ist if W[i].get(d, {}).get(f) is not None}

    def einheit(i):
        from entwurf import APP
        return APP[i][1] if i in APP else en.meta.get(i, {}).get("einheit", "")

    if typ == "zaehler":
        hand, l = {f"auswertungen:{z['id']}": z for z in sp.zaehler.l}, []
        for w in b["werte"]:
            i = echt(w["id"])
            if not i and w["id"][:4] == "app:":  # Gerät gibt es in diesem Haus nicht, zum Beispiel Gartenwasser
                continue
            n = w["name"] or NAMEN.get(w["id"][4:]) or hand.get(i, {}).get("name") or (sp.S.get(i, {}).get("attributes") or {}).get("friendly_name") or en.meta.get(i, {}).get("name") or i or w["id"]
            z = {"name": n, "nummer": w.get("nummer") or hand.get(i, {}).get("nummer") or "", "einheit": einheit(i), "anfang": None, "ende": None, "menge": None, "art": "von Hand abgelesen" if i in hand else "Fernablesung", "hinweis": "", "gas": None, "fehlt": i not in en.meta}
            x = W.get(i, {})
            st = {d: r["state"] for d, r in x.items() if r.get("state") is not None}
            nach = [d for d in st if von <= d <= ende]
            if nach:
                z["ende"], z["menge"] = st[max(nach)], sum(x[d].get("change") or 0 for d in x if von <= d <= ende)
                vor = [d for d in st if d < von]
                z["anfang"] = st[max(vor)] if vor else z["ende"] - z["menge"]
                if z["anfang"] < -0.01:
                    z["anfang"] = None
                    z["hinweis"] = "Der Zähler wurde im Zeitraum neu gestartet. Die Menge ist fortlaufend gemessen."
                if z["anfang"] is not None and abs(z["ende"] - z["anfang"] - z["menge"]) > max(0.02, 0.001 * abs(z["menge"])):
                    z["hinweis"] = "Im Zeitraum wurde der Zähler getauscht oder neu gestartet. Die Menge ist fortlaufend gemessen."
                if b["umrechnung"] and i == q.get("gas"):
                    kwh, P = sum(sp.satz[d].get("gas_kwh") or 0 for d in ist if d in sp.satz), sp.P(ende)
                    glatt = abs(z["menge"] * P["g_bw"] * P["g_zz"] - kwh) < max(0.5, kwh * 0.002)
                    z["gas"] = f"{de(z['menge'], 3)} m³ × Brennwert {de(P['g_bw'], 3)} kWh/m³ × Zustandszahl {de(P['g_zz'], 4)} = {de(kwh, 0)} kWh" if glatt else f"{de(z['menge'], 3)} m³ entsprechen {de(kwh, 0)} kWh, mit den am jeweiligen Tag gültigen Werten für Brennwert und Zustandszahl"
            l.append(z)
        return {"zeilen": l, "von": k["von"], "bis": k["messbis"]}

    if typ == "formel":
        def wert(v):
            if ist_id(v):
                if v[:4] == "app:" and v[4:] in VERHAELTNIS:
                    return summe(sp.satz, ist).get(v[4:])
                r = je_tag(v)
                return None if not r else sum(r.values()) / (len(r) if v[:4] != "app:" and en.meta[v]["art"] != "summe" else 1)
            return _zahl(v)
        l = []
        for z in b["zeilen"]:
            if z.get("terme"):
                da = {i: wert(i) for i in dict.fromkeys(z["terme"]) if ist_id(i)}
                l.append({"name": z["name"], "wert": loese(z["terme"], da), "einheit": z["einheit"], "stellen": z["stellen"], "hinweis": z["hinweis"], "einzeln": da})
                continue
            x, y = wert(z["a"]), wert(z["b"])
            r = None if x is None or y is None or z["op"] == "geteilt" and not y else {"geteilt": lambda: x / y, "mal": lambda: x * y, "plus": lambda: x + y, "minus": lambda: x - y}[z["op"]]()
            l.append({"name": z["name"], "wert": None if r is None else r * z["faktor"], "einheit": z["einheit"], "stellen": z["stellen"], "hinweis": z["hinweis"]})
        return {"zeilen": l}

    # ---------- Rechnung ----------
    im_monat = lambda d: ((d.replace(day=28) + timedelta(4)).replace(day=1) - timedelta(1)).day
    eff = {}
    def sonder(feld, d):
        if feld == "pauschale":
            return PAUSCHALE.get(d.year)
        m = (d.year, d.month)
        if m not in eff:
            l = [sp.satz[x] for x in tage(d.replace(day=1), min(d.replace(day=im_monat(d)), sp.heute())) if x in sp.satz]
            kwh = sum(x.get("strom_kwh") or 0 for x in l)
            eff[m] = round(sum(x.get("strom_eur") or 0 for x in l) / kwh, 4) if kwh else None
        return eff[m]
    def abschnitte(menge, feld, preis):
        """[(von, bis, Menge, Preis)], bei einer Preisänderung im Zeitraum mehrere Zeilen"""
        aus = []
        for d in ist:
            pr = sonder(feld, d) if feld in SONDER else sp.P(d)[feld] if feld else preis or 0
            if pr is None:
                return None
            if aus and abs(aus[-1][3] - pr) < 1e-9:
                aus[-1][1], aus[-1][2] = d, aus[-1][2] + menge.get(d, 0)
            else:
                aus.append([d, d, menge.get(d, 0), pr])
        return aus
    roh = []  # [(Position, Zeilen)], noch ohne Verteilung
    P = gd.partei(partei) or (gd.d["parteien"][0] if gd.d["parteien"] and any(z["vert"] for z in b["zeilen"]) and len(gd.d["parteien"]) == 1 else None)
    for z in b["zeilen"]:
        n, vz = fuelle(z["name"], k) or "Position", -1 if z["minus"] else 1
        zeile = lambda **x: {"name": n, "zusatz": "", "menge": None, "einheit": "", "preis": None, "gesamt": None, "schluessel": "", "betrag": None, "fehlt": False, **x}
        neu = []
        if not z["wert"] and not z["feld"] and not z["preis"] or z["art"] == "menge" and not z["wert"] and not z["menge"]:
            continue  # noch nicht ausgefüllt
        if z["wert"][:4] == "app:" and z["wert"][4:] in QUELLE and not echt(z["wert"]):
            continue  # Gerät gibt es in diesem Haus nicht
        if z["art"] == "prozent":
            neu = [zeile(menge=z["preis"] or 0, einheit="%")]
        elif z["art"] == "fest":
            neu = [zeile(gesamt=round(vz * (z["preis"] or 0), 2))]
        elif z["art"] == "menge" and z["wert"] and einheit(z["wert"]) == "€":  # Wert ist schon Geld, zum Beispiel erfasste Kosten
            m = je_tag(z["wert"])
            neu = [zeile(gesamt=round(vz * sum(m.values()) * (z["preis"] or 1), 2)) if m is not None else zeile(fehlt=True, zusatz="keine Kosten im Zeitraum")]
        else:
            if z["art"] == "monat":
                m, e = {d: 1 / im_monat(d) for d in ist}, "Monate"
            elif z["wert"]:
                m, e = je_tag(z["wert"]), z["einheit"] or einheit(z["wert"])
            else:
                m, e = {ist[0]: z["menge"] or 0} if ist else {}, z["einheit"]
            if m is None:
                neu = [zeile(fehlt=True, zusatz="Wert nicht zugeordnet" if z["wert"][:6] == "platz:" else "keine Messwerte")]
            else:
                ab = abschnitte(m, z["feld"], z["preis"]) if z["feld"] or z["wert"] or z["art"] == "monat" else [[von, ende, z["menge"] or 0, z["preis"] or 0]]
                if ab is None:
                    roh.append((z, [zeile(fehlt=True, zusatz="Für dieses Jahr ist keine Strompreispauschale hinterlegt" if z["feld"] == "pauschale" else "Preis nicht berechenbar")]))
                    continue
                ab = [x for x in ab if not (z["feld"] and not x[3])]  # Grundpreis 0 nicht aufführen
                for v, bi, me, pr in ab:
                    neu.append(zeile(zusatz=f"{v:%d.%m.} bis {bi:%d.%m.%Y}" if len(ab) > 1 else "", menge=round(me, 3), einheit=e, preis=pr, preiseinheit=f"€/{'Monat' if e == 'Monate' else e}" if e else "€", gesamt=round(vz * round(me, 3) * pr, 2)))
        roh.append((z, neu))

    kz = lambda x: de(x, 2).rstrip("0").rstrip(",.")
    def teile(p):
        """Zeilen mit dem Anteil einer Wohnung, ohne Wohnung die Gesamtkosten"""
        aus, netto = [], 0.0
        for z, zl in roh:
            for r in zl:
                r = dict(r)
                teil, ganz, wort = z["teil"], z["ganz"], z["schluessel"]
                if z["vert"]:
                    teil, ganz, wort = gd.teil(z["vert"], p) if p else None, gd.ganz(z["vert"]), SCHLUESSEL[z["vert"]][1]
                if z["art"] == "prozent":
                    r["gesamt"] = r["betrag"] = round((-1 if z["minus"] else 1) * netto * (z["preis"] or 0) / 100, 2)
                elif z["vert"] and not p:
                    r["schluessel"], r["betrag"] = f"nach {SCHLUESSEL[z['vert']][0]}" if z["vert"] != "gleich" else "zu gleichen Teilen", r["gesamt"]
                elif z["vert"] and (not ganz or teil is None):
                    r["fehlt"], r["zusatz"], r["betrag"] = True, f"{SCHLUESSEL[z['vert']][0]} fehlt in den Grunddaten", None
                elif ganz:
                    r["schluessel"] = f"{kz(teil or 0)} von {kz(ganz)} {wort}".strip()
                    r["betrag"] = None if r["gesamt"] is None else round(r["gesamt"] * (teil or 0) / ganz, 2)
                else:
                    r["betrag"] = r["gesamt"]
                netto = round(netto + (r["betrag"] or 0), 2)
                aus.append(r)
        return aus, netto
    aus, netto = teile(P)
    anteile = any(z["ganz"] or z["vert"] for z in b["zeilen"])
    alle = [{"name": x["name"], "wer": (gd.kontakt(x["kontakt"]) or {}).get("name", ""), "betrag": teile(x)[1], "voraus": round((x["voraus"] or 0) * len({(d.year, d.month) for d in ist}), 2)} for x in gd.d["parteien"]] if b["alle"] else []
    va, monate = b["voraus_art"], len({(d.year, d.month) for d in ist})
    if va == "partei":
        mon = (P or {}).get("voraus") or 0
    else:
        mon = (zahl(sp.S.get(ABSCHLAG[va], {}).get("state"), 0) or 0) if va in ABSCHLAG else b["voraus"] or 0
    ohne = va in ABSCHLAG and not mon
    hinweis = "Kein Abschlag hinterlegt. Du trägst ihn unter Einstellungen, Preise ein." if ohne else "Für diese Wohnung ist keine Vorauszahlung hinterlegt. Du trägst sie unter Einstellungen, Grunddaten ein." if va == "partei" and P and not mon else "Wähl die Wohnung aus, dann rechnet die App ihren Anteil." if any(z["vert"] for z in b["zeilen"]) and not P else ""
    voraus = None if not va or not mon and va != "fest" or va == "fest" and not b["voraus"] else round(b["voraus"] or 0, 2) if va == "fest" else round(mon * monate, 2)
    rest = None if voraus is None else round(netto - voraus, 2)
    return {"zeilen": aus, "anteile": anteile, "summe": netto, "voraus": voraus, "voraus_text": "" if not va or va == "fest" else f"{monate} × {de(mon)} €", "rest": rest,
            "ergebnis": b["ergebnis"] or ("Rechnungsbetrag" if rest is None else "Nachzahlung" if rest > 0 else "Guthaben" if rest < 0 else "Ausgeglichen"), "betrag": netto if rest is None else abs(rest),
            "mwst": round(netto - netto / (1 + b["mwst"] / 100), 2) if b["mwst"] else None, "mwst_satz": b["mwst"], "laufend": ende < bis, "hinweis": hinweis, "wohnung": (P or {}).get("name", ""), "alle": alle, "leer": not aus, "messbis": k["messbis"]}
