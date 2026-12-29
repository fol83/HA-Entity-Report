"""Neue Auswertung: aus wenigen Antworten einen fertigen Bericht bauen, auf Wunsch mit Anschreiben."""
from vorlagen import VORJAHR, angaben, b, f, formel, pos, rechnung, text
from zaehler import Falsch

PLATZ = {"strom": ("strom_kwh", "s_ap", "s_gp"), "gas": ("gas_kwh", "g_ap", "g_gp"), "wasser": ("wasser_m3", "w_ap", "w_gp")}
KOPF = lambda: text("{bericht}\n{zeitraum}", gross=True)


def brief(an="", betreff="", inhalt="{anrede}\n\n"):
    """Erste Seite: Briefkopf, Text, Gruß"""
    return {"name": "Anschreiben", "bausteine": [b("briefkopf", "", 12, 2, an=an, text=betreff), text(inhalt), b("gruss", "", 12, 1, text="Mit freundlichen Grüßen")]}


def layout(bausteine, anschreiben=None):
    if not anschreiben:
        return None
    return {"kopf": "ohne", "blaetter": [anschreiben, {"name": "Bericht", "bausteine": [KOPF(), *bausteine]}]}


def baue(art, a, gd, ks, kl, en):
    """art: was ausgewertet wird, a: Antworten aus dem Assistenten. Liefert (Name, Bausteine, Anschreiben)."""
    wert = str(a.get("wert") or "")
    teile = a.get("teile") or ["kosten", "verlauf", "zaehler"]
    an = str(a.get("an") or "")
    if art in ("strom", "gas", "wasser"):
        feld, ap, gp = PLATZ[art]
        eigen = wert and wert != en.sp.e["quellen"].get(art)
        w = wert if eigen else feld
        l = []
        if "kosten" in teile:
            p = [pos("Arbeitspreis" if art != "wasser" else "Frischwasser", w, ap)]
            if not eigen:
                p.append(pos("Grundpreis", feld=gp, art="monat"))
                if art == "wasser":
                    p += [pos("Abwasser", w, "a_ap"), pos("Abzug Gartenwasser", "garten_m3", "a_ap", minus=True), pos("Grundpreis Abwasser", feld="a_gp", art="monat")]
            l.append(rechnung(*p, titel="Kosten", voraus_art="" if eigen else art))
        if "zaehler" in teile:
            l.append(b("zaehler", "Zählerstände", 12, 1, ("gas_m3" if art == "gas" and not eigen else w,), umrechnung=art == "gas"))
        if "verlauf" in teile:
            l.append(b("saeulen", "Verbrauch im Vergleich zum Vorjahr", 12, 2, (w,), **VORJAHR))
        if "tabelle" in teile:
            l.append(b("tabelle", "Alle Werte", 12, 2, (w,)))
        return {"strom": "Mein Strom", "gas": "Mein Gas", "wasser": "Mein Wasser"}[art], l, None
    if art == "wagen":
        w = wert if wert and wert != en.sp.e["quellen"].get("pkw") else "pkw_kwh"
        preis = a.get("preis") if a.get("preis") in ("p_ap", "s_eff", "pauschale") else "p_ap"
        l = [angaben(("Fahrzeug", "{kennzeichen}"), ("Ladepunkt", "{ladepunkt}"), ("Zeitraum", "{von} bis {bis}"), ("Preisgrundlage", {"p_ap": "tatsächlicher Stromtarif", "s_eff": "Stromtarif mit anteiligem Grundpreis", "pauschale": "Strompreispauschale nach BMF-Schreiben vom 11.11.2025"}[preis])),
             b("zaehler", "Zählerstand", 12, 1, (w,)), rechnung(pos("Ladestrom laut Zähler", w, preis), titel="Erstattung", ergebnis="Erstattungsbetrag"), b("tabelle", "Ladestrom im Zeitraum", 12, 2, (w,)), b("fotos", "Zählerfotos", 12, 2)]
        from texte import _L
        t = {n: x for _, n, x, _ in _L}
        zusatz = {"pauschale": "\n\n" + t["Strompreispauschale"], "s_eff": "\n\n" + t["Preis aus dem Stromvertrag"]}.get(preis, "")
        return "Ladestrom Firmenwagen", l, brief(an, "Stromkosten Firmenwagen {kennzeichen}, {zeitraum}", t["Anschreiben an den Arbeitgeber"] + zusatz + "\n\n" + t["Erklärung mit Unterschrift"])
    if art == "mieter":
        s = a.get("schluessel") if a.get("schluessel") in ("flaeche", "personen", "einheiten", "anteile", "gleich") else "flaeche"
        kat = [x for x in dict.fromkeys(y["kategorie"] for y in ks.l if not y["stelle"] or ks.stelle(y["stelle"])["art"] == "gebaeude")]
        p = [pos(k, i, vert="personen" if k == "Müllabfuhr" and all(x["personen"] for x in gd.d["parteien"]) else s) for i, (k, g, _) in ks.werte().items() if g == "Nach Kostenart" and k in kat]
        if not p:
            p = [pos(k, preis=0, art="fest", vert=s) for k in ("Grundsteuer", "Gebäudeversicherung", "Müllabfuhr", "Allgemeinstrom", "Schornsteinfeger", "Gartenpflege")]
        l = [angaben(("Wohnung", "{wohnung}"), ("Mieter", "{empfaenger}"), ("Abrechnungszeitraum", "{von} bis {bis}"), ("Wohnfläche", "{flaeche} m²")), rechnung(*p, titel="Betriebskosten", voraus_art="partei"), text("Belege können nach Absprache eingesehen werden. Einwendungen sind bis zum Ablauf des zwölften Monats nach Zugang möglich (§ 556 Absatz 3 BGB).")]
        from texte import _L
        t = {n: x for g, n, x, _ in _L if g == "Nebenkosten für Mieter"}
        return "Nebenkosten Mieter", l, brief("", "Betriebskostenabrechnung {zeitraum}, {wohnung}", t["Anschreiben"])
    if art == "klima":
        if not kl.raeume:
            raise Falsch("Wähl zuerst mindestens einen Raum aus.")
        fe = [x for x in kl.raeume if x["feuchte"]][:8]
        lu = [r for r in kl.raeume if r["fenster"]][:8]
        gut = lambda l, k: [{"id": x[k], "farbe": i, "name": x["name"]} for i, x in enumerate(l, 1)]
        l = [b("klima", "Räume im Überblick", 12, 2)]
        if fe:
            l.append({**b("linie", "Luftfeuchte", 12, 2), "werte": gut(fe, "feuchte")})
        if lu:
            l.append({**b("saeulen", "Wie oft gelüftet", 6, 2), "werte": [{"id": f"klima:n_{r['id']}", "farbe": i, "name": r["name"]} for i, r in enumerate(lu, 1)]})
            l.append({**b("saeulen", "Fenster offen in Minuten", 6, 2), "werte": [{"id": f"klima:m_{r['id']}", "farbe": i, "name": r["name"]} for i, r in enumerate(lu, 1)], "gestapelt": False})
        return "Lüften und Raumklima", l, None
    if art == "maschine":
        s = ks.stelle(str(a.get("stelle") or ""))
        i, je = f"kosten:s_{s['id']}", [k for k in ks.werte() if k.startswith(f"kosten:s_{s['id']}_") or k == f"kosten:e_{s['id']}"]
        n = lambda k: ks.werte()[k][0].split(", ", 1)[1]
        l = [b("kennzahl", "Kosten", 6 if s["laufzeit"] else 12, 1, (i,))]
        if s["laufzeit"]:
            l.append(formel(f("Kosten je Betriebsstunde", i, "geteilt", s["laufzeit"], 1, "€/h", 2), titel="Je Stunde", breite=6))
        if je:
            l += [{**b("saeulen", "Kosten im Verlauf", 8, 2), "werte": [{"id": k, "farbe": x % 8 + 1, "name": n(k)} for x, k in enumerate(je[:8])]}, {**b("kreis", "Wofür", 4, 2), "werte": [{"id": k, "farbe": x % 8 + 1, "name": n(k)} for x, k in enumerate(je[:8])]}]
        z = [x for x in (s["strom"], s["laufzeit"]) if x]
        if z:
            l.append(b("zaehler", "Zählerstände", 12, 1, tuple(z)))
        return s["name"], l, None
    if art == "zaehler":
        if not wert:
            raise Falsch("Wähl zuerst einen Zähler aus.")
        m = en.meta.get(wert) or {}
        l = [b("zaehler", "Zählerstände", 12, 1, (wert,))]
        if m.get("einheit") == "kWh" and "kosten" in teile:
            l.append(rechnung(pos("Verbrauch", wert, "s_ap"), titel="Kosten"))
        return str(a.get("name") or m.get("name") or "Mein Zähler"), [*l, b("saeulen", "Verbrauch", 12, 2, (wert,), **VORJAHR), b("tabelle", "Alle Werte", 12, 2, (wert,))], None
    raise Falsch("Diese Auswertung gibt es nicht.")
