"""Vorlagen: mitgelieferte Abrechnungen, eigene Vorlagen, Austausch als Datei."""
import json
import re
import secrets

from daten import DATEN
from abrechnung import ist_id
from entwurf import SEITEN, Entwuerfe
from analyse import ARTEN
from daten import AKKU, HEIZ, OFEN, PV
from zaehler import Falsch, slug

# Platzhalter für Geräte, die nicht jeder hat: Kennung -> (Name, Einheit, Art)
PLATZ = {
    "platz:wp_strom": ("Strom der Wärmepumpe", "kWh", "summe"), "platz:wp_waerme": ("Wärmemenge der Wärmepumpe", "kWh", "summe"),
    "platz:ht_strom": ("Heizstrom Hochtarif (HT)", "kWh", "summe"), "platz:nt_strom": ("Heizstrom Niedertarif (NT)", "kWh", "summe"),
    "platz:liter": ("Getankter Kraftstoff", "L", "summe"), "platz:zwischenzaehler": ("Zwischenzähler der Wohnung", "kWh", "summe"), "platz:pv": ("Ertrag der Solaranlage", "kWh", "summe"),
    "platz:zwischenwasser": ("Wasserzähler der Wohnung", "m³", "summe"),
}


AUS_QUELLE = {"platz:wp_strom": "wp_strom", "platz:wp_waerme": "wp_waerme"}


def w(*l):
    return [{"id": x if ":" in x or "." in x else f"app:{x}", "farbe": i} for i, x in enumerate(l, 1)]


def b(typ, titel="", breite=12, hoehe=2, werte=(), **k):
    return {"typ": typ, "titel": titel, "breite": breite, "hoehe": hoehe, "werte": w(*werte), **k}


def angaben(*l, titel="", breite=12):
    return b("angaben", titel, breite, 1, zeilen=[{"name": n, "text": t} for n, t in l])


def pos(name, wert="", feld="", preis=None, art="menge", **k):
    return {"name": name, "wert": f"app:{wert}" if wert and ":" not in wert and "." not in wert else wert, "feld": feld, "preis": preis, "art": art, **k}


def rechnung(*l, titel="Abrechnung", **k):
    return b("rechnung", titel, 12, 2, zeilen=list(l), **k)


def f(name, a, op, c, faktor=1, einheit="", stellen=1, hinweis=""):
    v = lambda x: x if ":" in str(x) or not re.fullmatch(r"[a-z_0-9]*[a-z][a-z_0-9]*", str(x)) else f"app:{x}"
    return {"name": name, "a": v(a), "op": op, "b": v(c), "faktor": faktor, "einheit": einheit, "stellen": stellen, "hinweis": hinweis}


def formel(*l, titel="Auf einen Blick", breite=12):
    return b("formel", titel, breite, 1, zeilen=list(l))


def a(art, titel=None, breite=12):
    return b("analyse", ARTEN[art][0] if titel is None else titel, breite, 2, art=art)


text = lambda t, **k: b("text", k.pop("titel", ""), k.pop("breite", 12), 1, text=t, **k)
unterschrift = lambda *l: b("unterschrift", "", 12, 1, text="\n".join(l))
HINWEIS = "Erstellt aus den Messwerten von Home Assistant. Diese Aufstellung dient der eigenen Kontrolle und ersetzt keine Rechnung des Versorgers."
VORJAHR = {"vergleich": True}


def seiten(*l, kopf="brief", betreff="", brief="{anrede}\n\nhier ist die Aufstellung für den Zeitraum {von} bis {bis}.", **k):
    if kopf == "brief":  # Briefkopf als Baustein, damit er auf der Seite zu sehen und zu ändern ist
        (n, x), *rest = l
        l, kopf = [(n, [b("briefkopf", "", 12, 2, text=betreff, form="a"), text(brief), *x]), *rest], "ohne"
    return {"kopf": kopf, "betreff": betreff, "blaetter": [{"name": n, "bausteine": x} for n, x in l], **k}


def _fertig():
    strom_z = b("zaehler", "Zählerstände", 12, 1, ("strom_kwh", "einsp_kwh"))
    strom_r = rechnung(pos("Arbeitspreis", "strom_kwh", "s_ap"), pos("Grundpreis", feld="s_gp", art="monat"), voraus_art="strom", mwst=19)
    gas_r = rechnung(pos("Arbeitspreis Gas", "gas_kwh", "g_ap"), pos("Grundpreis", feld="g_gp", art="monat"), voraus_art="gas", mwst=19)
    gas_z = b("zaehler", "Zählerstand und Umrechnung", 12, 1, ("gas_m3",), umrechnung=True)
    wasser_r = rechnung(pos("Frischwasser", "wasser_m3", "w_ap"), pos("Grundpreis Frischwasser", feld="w_gp", art="monat"), pos("Schmutzwasser", "wasser_m3", "a_ap"), pos("Abzug Gartenwasser", "garten_m3", "a_ap", minus=True), pos("Grundpreis Abwasser", feld="a_gp", art="monat"),
                        pos("Niederschlagswasser, versiegelte Fläche", preis=0, menge=0, einheit="m²"), voraus_art="wasser")
    laden = rechnung(pos("Ladestrom laut Zähler", "pkw_kwh", "p_ap"), titel="Erstattung", ergebnis="Erstattungsbetrag")
    lade_angaben = angaben(("Fahrzeug", "{kennzeichen}"), ("Ladepunkt", "{ladepunkt}"), ("Zeitraum", "{von} bis {bis}"), ("Preisgrundlage", "tatsächlicher Stromtarif"))
    lade_text = text("{bestaetigung}\nDie Preisgrundlage gilt einheitlich für das ganze Kalenderjahr und alle betrieblichen Fahrzeuge. Als Nachweis liegen die unveränderten Ladedaten bei, zum Beispiel Zählerfoto, Wallbox-Protokoll oder Auswertung des Fahrzeugs.", titel="Erklärung")
    lade_monate = b("tabelle", "Ladestrom im Zeitraum", 12, 2, ("pkw_kwh", "erst_eur"))
    wp = ("platz:wp_strom", "platz:wp_waerme")
    kosten = b("saeulen", "Kosten im Verlauf", 12, 2, ("strom_eur", "gas_eur", "wasser_eur"), **VORJAHR)
    neben = rechnung(pos("Strom Gemeinschaftsflächen", preis=0, art="fest", teil=1, ganz=1, schluessel="Wohneinheiten"), pos("Heizung und Warmwasser (laut Heizkostenabrechnung)", preis=0, art="fest"), pos("Wasser", preis=0, art="fest", teil=1, ganz=1, schluessel="Personen"),
                     pos("Abwasser", preis=0, art="fest", teil=1, ganz=1, schluessel="Personen"), pos("Grundsteuer", preis=0, art="fest", teil=80, ganz=160, schluessel="m²"), pos("Gebäudeversicherung", preis=0, art="fest", teil=80, ganz=160, schluessel="m²"), pos("Müllabfuhr", preis=0, art="fest", teil=1, ganz=1, schluessel="Personen"),
                     pos("Schornsteinfeger", preis=0, art="fest", teil=1, ganz=2, schluessel="Wohneinheiten"), pos("Abzug CO₂-Kostenanteil des Vermieters", preis=0, art="fest", minus=True), titel="Betriebskosten", voraus_art="monat", voraus=0)
    # (Kennung, Gruppe, Name, Beschreibung, Zeitraum, Bausteine, PDF)
    return [
        ("strom", "Abrechnungen", "Stromabrechnung", "Zählerstände, Arbeits- und Grundpreis, Abschläge, Vergleich zum Vorjahr.", "jahr",
         [strom_z, strom_r, b("saeulen", "Verbrauch im Vergleich zum Vorjahr", 12, 2, ("strom_kwh",), **VORJAHR)],
         seiten(("Abrechnung", [angaben(("Verbrauchsstelle", ""), ("Vertragsnummer", ""), ("Marktlokation (MaLo-ID)", ""), ("Zeitraum", "{von} bis {bis}")), strom_z, strom_r]), ("Verbrauch", [b("saeulen", "Verbrauch im Vergleich zum Vorjahr", 12, 2, ("strom_kwh",), **VORJAHR), b("tabelle", "Verbrauch und Kosten", 12, 2, ("strom_kwh", "haus_kwh", "pkw_kwh", "strom_eur")), text(HINWEIS)]), betreff="Stromabrechnung {zeitraum}")),
        ("gas", "Abrechnungen", "Gasabrechnung", "Zählerstand, Umrechnung mit Brennwert und Zustandszahl, Kosten, Abschläge, CO₂-Ausstoß.", "jahr",
         [gas_z, gas_r, formel(f("Preis je kWh mit Grundpreis", "gas_eur", "geteilt", "gas_kwh", 100, "ct"), f("CO₂-Ausstoß", "gas_kwh", "mal", "0.1814", 1, "kg", 0, "0,1814 kg je kWh Brennwert"))],
         seiten(("Abrechnung", [angaben(("Verbrauchsstelle", ""), ("Vertragsnummer", ""), ("Marktlokation (MaLo-ID)", ""), ("Zeitraum", "{von} bis {bis}")), gas_z, gas_r]), ("Verbrauch", [b("saeulen", "Verbrauch im Vergleich zum Vorjahr", 12, 2, ("gas_kwh",), **VORJAHR), formel(f("Preis je kWh mit Grundpreis", "gas_eur", "geteilt", "gas_kwh", 100, "ct"), f("CO₂-Ausstoß", "gas_kwh", "mal", "0.1814", 1, "kg", 0, "0,1814 kg je kWh Brennwert")), b("tabelle", "Verbrauch und Kosten", 12, 2, ("gas_m3", "gas_kwh", "hgt", "gas_eur")), text(HINWEIS)]), betreff="Gasabrechnung {zeitraum}")),
        ("wasser", "Abrechnungen", "Wasser und Abwasser", "Frischwasser, Schmutzwasser, Abzug für Gartenwasser und Niederschlagswasser.", "jahr",
         [b("zaehler", "Zählerstände", 12, 1, ("wasser_m3", "garten_m3")), wasser_r],
         seiten(("Abrechnung", [angaben(("Grundstück", ""), ("Kassenzeichen", ""), ("Zeitraum", "{von} bis {bis}")), b("zaehler", "Zählerstände", 12, 1, ("wasser_m3", "garten_m3")), wasser_r, b("saeulen", "Verbrauch im Vergleich zum Vorjahr", 12, 1, ("wasser_m3",), **VORJAHR), text(HINWEIS)]), betreff="Wasser und Abwasser {zeitraum}")),
        ("nebenkosten", "Abrechnungen", "Nebenkostenabrechnung für Mieter", "Gesamtkosten, Verteilerschlüssel, Anteil und Vorauszahlungen. Beträge trägst du aus deinen Belegen ein.", "jahr",
         [neben],
         seiten(("Abrechnung", [angaben(("Wohnung", ""), ("Mieter", ""), ("Abrechnungszeitraum", "{von} bis {bis}"), ("Wohnfläche", "")), neben, text("Bitte überweise eine Nachzahlung innerhalb von 30 Tagen. Ein Guthaben zahlen wir aus. Die Belege kannst du nach Absprache einsehen."), unterschrift("Ort, Datum", "Unterschrift Vermieter")]), betreff="Betriebskostenabrechnung {zeitraum}")),
        ("zwischenzaehler", "Abrechnungen", "Strom und Wasser für Einliegerwohnung", "Verbrauch über Zwischenzähler, zum gleichen Preis wie im Haus, mit Vorauszahlung.", "jahr",
         [b("zaehler", "Zwischenzähler", 12, 1, ("platz:zwischenzaehler", "platz:zwischenwasser")), rechnung(pos("Strom", "platz:zwischenzaehler", "s_ap"), pos("Frischwasser", "platz:zwischenwasser", "w_ap"), pos("Abwasser", "platz:zwischenwasser", "a_ap"), voraus_art="monat", voraus=0)],
         seiten(("Abrechnung", [angaben(("Wohnung", ""), ("Zeitraum", "{von} bis {bis}")), b("zaehler", "Zwischenzähler", 12, 1, ("platz:zwischenzaehler", "platz:zwischenwasser")), rechnung(pos("Strom", "platz:zwischenzaehler", "s_ap"), pos("Frischwasser", "platz:zwischenwasser", "w_ap"), pos("Abwasser", "platz:zwischenwasser", "a_ap"), voraus_art="monat", voraus=0), b("fotos", "Zählerfotos", 12, 2), unterschrift("Ort, Datum", "Unterschrift")]), betreff="Abrechnung Strom und Wasser {zeitraum}")),
        ("elektro", "Firmenwagen", "Ladestrom Elektro-Firmenwagen", "Für den Arbeitgeber: Zählerstände, geladene kWh, Erstattung, Erklärung, Fotonachweis, Unterschrift.", "monat",
         [b("zaehler", "Zählerstand", 12, 1, ("pkw_kwh",)), laden, formel(f("Verbrauch zu Hause geladen", "pkw_kwh", "geteilt", "km", 100, "kWh/100 km", 1, "ohne Laden unterwegs"), f("Kosten", "erst_eur", "geteilt", "km", 100, "€/100 km", 2))],
         seiten(("Abrechnung", [lade_angaben, b("zaehler", "Zählerstand", 12, 1, ("pkw_kwh",)), laden, lade_text, unterschrift("Ort, Datum", "Unterschrift")]), ("Einzelnachweis", [lade_monate, b("fotos", "Zählerfotos", 12, 2)]), betreff="Ladestrom Firmenwagen {zeitraum}")),
        ("hybrid", "Firmenwagen", "Hybrid-Firmenwagen", "Ladestrom wie beim Elektroauto, dazu Kraftstoff, Kilometer und Verbrauch je 100 km.", "monat",
         [b("zaehler", "Zählerstand", 12, 1, ("pkw_kwh", "km")), laden, formel(f("Strom", "pkw_kwh", "geteilt", "km", 100, "kWh/100 km"), f("Kraftstoff", "platz:liter", "geteilt", "km", 100, "L/100 km"), f("Stromkosten", "erst_eur", "geteilt", "km", 100, "€/100 km", 2)), b("saeulen", "Gefahrene Kilometer", 6, 2, ("km",)), b("saeulen", "Ladestrom", 6, 2, ("pkw_kwh",))],
         seiten(("Abrechnung", [lade_angaben, b("zaehler", "Zählerstände", 12, 1, ("pkw_kwh", "km")), laden, formel(f("Strom", "pkw_kwh", "geteilt", "km", 100, "kWh/100 km"), f("Kraftstoff", "platz:liter", "geteilt", "km", 100, "L/100 km"), f("Stromkosten", "erst_eur", "geteilt", "km", 100, "€/100 km", 2)), lade_text, unterschrift("Ort, Datum", "Unterschrift")]), ("Einzelnachweis", [b("tabelle", "Ladestrom und Kilometer", 12, 2, ("pkw_kwh", "erst_eur", "km")), b("fotos", "Zählerfotos", 12, 2)]), betreff="Ladestrom Hybrid-Firmenwagen {zeitraum}")),
        ("waermepumpe", "Heizen", "Heizstrom-Abrechnung Wärmepumpe", "Heizstrom mit eigenem Tarif, Rabatt beim Netzentgelt, Arbeitszahl und Vergleich mit Gas.", "jahr",
         [b("zaehler", "Zählerstände", 12, 1, wp), rechnung(pos("Heizstrom", wp[0], "s_ap"), pos("Grundpreis Heizstromzähler", preis=0, art="monat"), pos("Netzentgelt-Rabatt nach § 14a (Modul 1)", preis=0, art="fest", minus=True), voraus_art="monat", voraus=0, mwst=19),
          formel(f("Arbeitszahl", wp[1], "geteilt", wp[0], 1, "", 2, "Wärme je kWh Strom, über ein Jahr die Jahresarbeitszahl"), f("Gleiche Wärme mit Gas", wp[1], "mal", "0.12", 1, "€", 0, "bei 12 ct je kWh Wärme, Preis anpassen"), f("CO₂ durch Heizstrom", wp[0], "mal", "0.35", 1, "kg", 0, "Faktor deines Stromanbieters eintragen")), b("saeulen", "Strom und Wärme", 12, 2, wp, gestapelt=False)],
         seiten(("Abrechnung", [angaben(("Verbrauchsstelle", ""), ("Vertrag Heizstrom", ""), ("Zeitraum", "{von} bis {bis}")), b("zaehler", "Zählerstände", 12, 1, wp), rechnung(pos("Heizstrom", wp[0], "s_ap"), pos("Grundpreis Heizstromzähler", preis=0, art="monat"), pos("Netzentgelt-Rabatt nach § 14a (Modul 1)", preis=0, art="fest", minus=True), voraus_art="monat", voraus=0, mwst=19), formel(f("Arbeitszahl", wp[1], "geteilt", wp[0], 1, "", 2, "Wärme je kWh Strom"), titel="Effizienz"), b("saeulen", "Strom und Wärme", 12, 1, wp, gestapelt=False), text(HINWEIS)]), betreff="Heizstrom Wärmepumpe {zeitraum}")),
        ("heizstrom", "Heizen", "Heizstrom mit zwei Tarifen", "Hoch- und Niedertarif für Nachtspeicher oder Wärmepumpe mit Doppeltarifzähler.", "jahr",
         [b("zaehler", "Zählerstände", 12, 1, ("platz:ht_strom", "platz:nt_strom")), rechnung(pos("Hochtarif (HT)", "platz:ht_strom", preis=0.30), pos("Niedertarif (NT)", "platz:nt_strom", preis=0.24), pos("Grundpreis", preis=0, art="monat"), voraus_art="monat", voraus=0, mwst=19), b("saeulen", "Verbrauch nach Tarif", 12, 2, ("platz:ht_strom", "platz:nt_strom"))], None),
        # ---------- Solaranlage ----------
        ("solar", "Solaranlage", "Solaranlage auf einen Blick", "Ertrag, Eigenverbrauch, Autarkiegrad und Nutzen in Euro.", "jahr",
         [a("solar", ""), b("saeulen", "Wohin der Solarstrom geht", 12, 1, ("eigen_kwh", "einsp_kwh"), **VORJAHR), b("linie", "Autarkiegrad", 6, 2, ("autarkie",), **VORJAHR), b("linie", "Nutzen aufsummiert", 6, 2, ("solar_eur",), summiert=True, gefuellt=True), b("tabelle", "Alle Werte", 12, 2, ("pv_kwh", "eigen_kwh", "einsp_kwh", "autarkie", "solar_eur"))], None),
        ("solar_amort", "Solaranlage", "Amortisation der Solaranlage", "Was schon verdient ist und wann die Anlage bezahlt ist.", "jahr",
         [a("amortisation"), b("saeulen", "Nutzen je Monat", 12, 2, ("eigen_eur", "einsp_eur"), **VORJAHR), b("linie", "Nutzen aufsummiert", 12, 2, ("solar_eur",), summiert=True, gefuellt=True)], None),
        ("solar_speicher", "Solaranlage", "Speicher-Bericht", "Wirkungsgrad, Vollzyklen, Verluste und was der Speicher einbringt.", "jahr",
         [a("speicher"), b("saeulen", "Geladen und entladen", 12, 2, ("akku_ein", "akku_aus"), gestapelt=False), b("linie", "Wirkungsgrad", 6, 2, ("akku_eta",)), b("linie", "Autarkiegrad", 6, 2, ("autarkie",), **VORJAHR), b("tabelle", "Alle Werte", 12, 2, ("akku_ein", "akku_aus", "akku_eta", "autarkie"))], None),
        ("klimaanlage", "Auswerten", "Klima und Wärmepumpen: COP und Kosten", "Geschätzte Leistungszahl aus Temperaturen, Stromaufnahme und Datenblatt, mit Wärme, Kälte und Kosten je Gerät.", "jahr",
         [a("split", ""), a("split_temp"), a("split_monat")],
         seiten(("Überblick", [a("split", "")]), ("Im Einzelnen", [a("split_temp"), a("split_monat")]), kopf="bericht", betreff="Klima und Wärmepumpen: COP und Kosten", akzent=1)),
        ("modernisierung", "Modernisieren", "Modernisierung: Was sich lohnt", "Heizung, Solaranlage und Speicher mit Kredit, Wartung und Restwert über 20 Jahre.", "jahr",
         [a("modern", ""), a("modern_plan"), a("modern_speicher"), a("sonnenertrag")],
         seiten(("Vergleich", [a("modern", "")]), ("Finanzplan", [a("modern_plan")]), ("Solaranlage", [a("modern_speicher"), a("sonnenertrag")]), kopf="bericht", betreff="Was sich zu modernisieren lohnt", akzent=3)),
        ("versprechen", "Modernisieren", "Versprechen-Check", "Was eine Modernisierung wirklich spart, verglichen mit der Prognose, bei gleichem Wetter und mit Spanne.", "jahr",
         [a("versprechen", "")], seiten(("Ergebnis", [a("versprechen", "")]), kopf="bericht", betreff="Versprechen-Check", akzent=3)),
        ("solar_check", "Solaranlage", "Lohnt sich ein Speicher?", "Rechnet mit deinen Stundenwerten durch, was Speicher von 1 bis 15 kWh gebracht hätten.", "jahr",
         [a("speichercheck"), a("tagesprofil", "Wann Strom übrig ist"), text("Der Vergleich nutzt deine echten Stundenwerte. Preise für Speicher holst du dir als Angebot und vergleichst sie mit der letzten Spalte.")], None),
        ("solar_profil", "Solaranlage", "Verbraucher in die Sonne legen", "Zu welcher Stunde Solarstrom übrig ist und welche Geräte viel verbrauchen.", "monat",
         [a("tagesprofil", "Der typische Tag"), b("fest", "", 12, 2, teil="verbraucher", seite="strom"), b("saeulen", "Eingespeist und zugekauft", 12, 1, ("einsp_kwh", "strom_kwh"), gestapelt=False)], None),
        # ---------- Strom, Wasser, Heizung ----------
        ("grundlast", "Strom und Wasser", "Grundlast und Dauerläufer", "Was rund um die Uhr läuft, was das kostet und welche Geräte am meisten brauchen.", "monat",
         [a("grundlast"), b("fest", "", 12, 2, teil="verbraucher", seite="strom"), b("saeulen", "Stromverbrauch", 12, 2, ("strom_kwh",), **VORJAHR)], None),
        ("stromfresser", "Strom und Wasser", "Stromfresser und Standby", "Welches Gerät was kostet, was dauernd läuft und was mehr geworden ist.", "monat",
         [a("stromfresser", ""), b("fest", "", 12, 2, teil="verbraucher", seite="strom"), b("saeulen", "Stromverbrauch", 12, 1, ("strom_kwh",), **VORJAHR)],
         seiten(("Überblick", [a("stromfresser", "")]), ("Diagramme", [b("fest", "", 12, 3, teil="verbraucher", seite="strom"), a("grundlast"), b("saeulen", "Stromverbrauch", 12, 2, ("strom_kwh",), **VORJAHR)]), kopf="bericht", betreff="Stromfresser {zeitraum}", akzent=4)),
        ("sensorcheck", "Auswerten", "Sensor-Check", "Lücken, Sprünge, Stillstand und schwache Batterien. Zeigt, wie weit du deinen Zahlen trauen kannst.", "monat",
         [a("sensorcheck", ""), b("zaehler", "Zählerstände", 12, 1, ("strom_kwh", "einsp_kwh", "gas_m3", "wasser_m3"))],
         seiten(("Prüfbericht", [a("sensorcheck", ""), b("zaehler", "Zählerstände", 12, 1, ("strom_kwh", "einsp_kwh", "gas_m3", "wasser_m3"))]), kopf="bericht", betreff="Sensor-Check {zeitraum}", akzent=3)),
        # ---------- Entitäten ----------
        ("ent_inventur", "Entitäten", "Home-Assistant-Inventur", "Geräte und Entitäten je Bereich, dazu die häufigsten Arten und Integrationen.", "monat", [a("ent_inventur", "")], None),
        ("ent_ordnung", "Entitäten", "Ordnung in Home Assistant", "Geräte ohne Bereich oder Label, leere Bereiche, doppelte Namen und verwaiste Entitäten.", "monat", [a("ent_ordnung", "")], None),
        ("ent_ausfall", "Entitäten", "Nicht erreichbare Geräte", "Was gerade ausgefallen ist, wo es steht und seit wann.", "monat", [a("ent_ausfall", "")], None),
        ("ent_batterie", "Entitäten", "Batterie-Bericht", "Stand aller Batterien, Verlust im Monat und wie lange sie noch reichen.", "monat", [a("ent_batterie", "")], None),
        ("ent_laufzeit", "Entitäten", "Laufzeiten von Licht und Schaltern", "Wie lange Lampen und Geräte an waren und wie oft geschaltet wurde.", "monat", [a("ent_laufzeit", "")], None),
        ("wassercheck", "Strom und Wasser", "Wasser-Check", "Verbrauch je Person, Vergleich mit dem Durchschnitt, Hinweis auf undichte Stellen.", "monat",
         [a("wasser"), b("saeulen", "Verbrauch", 12, 2, ("wasser_m3",), **VORJAHR), b("kreis", "Wofür du bezahlst", 6, 2, ("fw_eur", "aw_eur")), b("saeulen", "Gartenwasser", 6, 2, ("garten_m3",), **VORJAHR)], None),
        ("heizung", "Heizen", "Heizungsbericht", "Alle Heizungen im Haus: Kosten, Preis je kWh Wärme, Verbrauch je m² und Vergleich bei gleichem Wetter.", "jahr",
         [a("heizung", ""), b("saeulen", "Heizkosten", 12, 2, ("gas_eur", "wp_eur", "ofen_eur", "oel_eur", "flu_eur", "pel_eur", "fern_eur"), **VORJAHR), b("saeulen", "Wärme", 6, 2, ("gas_kwh", "wp_waerme", "ofen_kwh", "oel_l", "flu_l", "pel_kg", "fern_kwh")), b("saeulen", "Heizgradtage", 6, 2, ("hgt",), **VORJAHR)], None),
        ("gaswetter", "Heizen", "Gasheizung im Wettervergleich", "Zeigt, ob du sparsamer heizt oder nur der Winter milder war.", "jahr",
         [a("heizung", ""), b("linie", "Gas je Heizgradtag", 6, 2, ("kwh_hgt",), **VORJAHR), b("saeulen", "Heizgradtage", 6, 2, ("hgt",), **VORJAHR), b("saeulen", "Gasverbrauch", 12, 2, ("gas_kwh",), **VORJAHR), b("tabelle", "Alle Werte", 12, 2, ("gas_m3", "gas_kwh", "hgt", "kwh_hgt", "gas_eur"))], None),
        ("wpcheck", "Heizen", "Wärmepumpe: Effizienz", "Arbeitszahl im Jahresverlauf, Preis der Wärme und Vergleich mit Gas.", "jahr",
         [a("waermepumpe", ""), b("linie", "Arbeitszahl", 6, 2, ("jaz",), **VORJAHR), b("saeulen", "Strom und Wärme", 6, 2, ("wp_kwh", "wp_waerme"), gestapelt=False), b("saeulen", "Kosten", 12, 1, ("wp_eur",), **VORJAHR), b("tabelle", "Alle Werte", 12, 2, ("wp_kwh", "wp_waerme", "jaz", "hgt", "wp_eur"))], None),
        ("ofencheck", "Heizen", "Elektroöfen im Blick", "Verbrauch und Kosten je Ofen, Anteil am Strom und Vergleich mit einer Wärmepumpe.", "jahr",
         [a("ofen", ""), b("saeulen", "Strom fürs Heizen", 12, 2, ("ofen_kwh",), **VORJAHR), b("saeulen", "Kosten", 6, 2, ("ofen_eur",), **VORJAHR), b("saeulen", "Heizgradtage", 6, 2, ("hgt",), **VORJAHR)], None),
        ("vorrat", "Heizen", "Brennstoff: Vorrat und Reichweite", "Verbrauch, Kosten und wie lange der Vorrat noch reicht.", "jahr",
         [a("vorrat", ""), b("saeulen", "Heizöl", 6, 2, ("oel_l",), **VORJAHR), b("saeulen", "Flüssiggas", 6, 2, ("flu_l",), **VORJAHR), b("saeulen", "Pellets", 6, 2, ("pel_kg",), **VORJAHR), b("saeulen", "Kosten", 12, 2, ("oel_eur", "flu_eur", "pel_eur"), **VORJAHR)], None),
        # ---------- Auto und Vermietung ----------
        ("wagencheck", "Firmenwagen", "Auto: Verbrauch und Ladezeiten", "kWh und Kosten je 100 km, wann geladen wird und wie viel Sonne im Akku steckt.", "jahr",
         [a("wagen", ""), b("saeulen", "Ladestrom", 6, 2, ("pkw_kwh",), **VORJAHR), b("saeulen", "Gefahrene Kilometer", 6, 2, ("km",), **VORJAHR), b("tabelle", "Alle Werte", 12, 2, ("pkw_kwh", "erst_eur", "km"))], None),
        ("autospeicher", "Firmenwagen", "Auto als Speicher", "Was das Auto lädt, was es ins Haus zurückgibt und was im Akku fürs Fahren bleibt.", "jahr",
         [b("kennzahl", "Auf einen Blick", 12, 1, ("auto_ein", "auto_aus", "pkw_kwh")), b("saeulen", "Geladen und zurückgegeben", 12, 2, ("auto_ein", "auto_aus"), gestapelt=False), formel(f("Zurückgegeben", "auto_aus", "geteilt", "auto_ein", 100, "%", 0, "Anteil am geladenen Strom"), f("Ersparter Netzstrom", "auto_aus", "mal", "0.35", 1, "€", 0, "bei 35 ct je kWh, Preis anpassen"), titel="Was es bringt"), b("linie", "Autarkiegrad", 6, 2, ("autarkie",), **VORJAHR), b("tabelle", "Alle Werte", 6, 2, ("auto_ein", "auto_aus", "pkw_kwh"))], None),
        ("mietspiegel", "Vermietung", "Betriebskosten-Spiegel für Vermieter", "Kosten je m² und Monat, Vergleich zum Vorjahr, Vorauszahlungen und Frist.", "jahr",
         [a("miete", ""), b("saeulen", "Kosten im Verlauf", 12, 2, ("kosten:alle",), **VORJAHR)], None),
        ("gross", "Auswerten", "Großer Energiebericht", "Erklärt, warum sich die Kosten geändert haben, vergleicht die Jahre und prüft Abschläge und Messwerte.", "jahr",
         [a("kurz"), a("ursachen"), b("saeulen", "Kosten im Verlauf", 12, 2, ("strom_eur", "gas_eur", "wasser_eur"), **VORJAHR), a("jahre"), a("kennwerte"), a("ausblick"), a("verteilung"), a("temperatur"), a("datenlage")], None),
        ("tarifcheck", "Auswerten", "Tarif-Check Strom", "Was hättest du mit einem anderen Tarif bezahlt? Preise des Angebots eintragen und vergleichen.", "jahr",
         [text("Dein Verbrauch, zwei Tarife", gross=True), rechnung(pos("Arbeitspreis", "strom_kwh", "s_ap"), pos("Grundpreis", feld="s_gp", art="monat"), titel="Dein Tarif", ergebnis="Kosten bisher"), rechnung(pos("Arbeitspreis", "strom_kwh", preis=0.28), pos("Grundpreis", preis=12, art="monat"), pos("Bonus", preis=0, art="fest", minus=True), titel="Angebot", ergebnis="Kosten mit Angebot")], None),
        ("abschlag", "Auswerten", "Abschlags-Check", "Zeigt für Strom, Gas und Wasser, ob deine Abschläge reichen.", "jahr",
         [strom_r | {"titel": "Strom"}, gas_r | {"titel": "Gas"}, rechnung(pos("Frischwasser", "wasser_m3", "w_ap"), pos("Schmutzwasser", "wasser_m3", "a_ap"), pos("Abzug Gartenwasser", "garten_m3", "a_ap", minus=True), pos("Grundpreis Frischwasser", feld="w_gp", art="monat"), pos("Grundpreis Abwasser", feld="a_gp", art="monat"), titel="Wasser", voraus_art="wasser")], None),
        ("steckbrief", "Auswerten", "Energie-Steckbrief", "Eine Seite für das ganze Haus: Kosten, CO₂, Verbrauch je m² und je Person.", "jahr",
         [b("kennzahl", "Kosten", 12, 1, ("summe_eur", "strom_eur", "gas_eur", "wasser_eur"), **VORJAHR), kosten, formel(f("Heizen je m²", "gas_kwh", "geteilt", "150", 1, "kWh/m²", 0, "Wohnfläche 150 m² anpassen"), f("Strom je Person", "haus_kwh", "geteilt", "4", 1, "kWh", 0, "4 Personen anpassen"), f("Wasser je Person", "wasser_m3", "geteilt", "4", 1, "m³", 1), f("CO₂ durch Gas", "gas_kwh", "mal", "0.1814", 1, "kg", 0), titel="Zum Vergleichen"), b("kreis", "Wofür du bezahlst", 6, 2, ("strom_eur", "gas_eur", "wasser_eur")), b("rang", "Teuerste Bereiche", 6, 2, ("strom_eur", "gas_eur", "fw_eur", "aw_eur"))], None),
        ("uebergabe", "Protokolle", "Zählerprotokoll für Auszug oder Wechsel", "Alle Zählerstände mit Fotos und zwei Unterschriften, für Umzug oder Anbieterwechsel.", "monat",
         [b("zaehler", "Zählerstände", 12, 1, ("strom_kwh", "einsp_kwh", "gas_m3", "wasser_m3"))],
         seiten(("Protokoll", [angaben(("Objekt", ""), ("Anlass", "Übergabe"), ("Stand vom", "{messbis}")), b("zaehler", "Zählerstände", 12, 1, ("strom_kwh", "einsp_kwh", "gas_m3", "wasser_m3")), b("fotos", "Zählerfotos", 12, 2), unterschrift("Ort, Datum", "Unterschrift übergebend", "Unterschrift übernehmend")]), betreff="Zählerprotokoll")),
    ]


QNAME = {"strom": "Netzbezug", "einspeisung": "Einspeisung", "pv": "Solaranlage", "pkw": "Ladestrom", "wasser": "Wasserzähler", "gas": "Gaszähler", "wp_strom": "Strom der Wärmepumpe", "wp_waerme": "Wärme der Wärmepumpe", "akku1_aus": "Speicher", "ofen1": "Elektroheizung", "oel": "Heizöl", "km": "Kilometerstand", "temperatur": "Außentemperatur"}
_AKKU, _HEIZQ = tuple(f"{x}_aus" for x in AKKU), ("gas", "wp_strom", *OFEN, "oel", "fluessig", "pellets", "fern")
_STROM, _EINSP, _GAS, _WASSER, _PKW, _ALLE = ("strom",), ("einspeisung",), ("gas",), ("wasser",), ("pkw",), ("strom", "gas", "wasser")
# Vorlage -> (Themen, gebrauchte Messgeräte: aus jeder Gruppe reicht eines)
PASST = {
    "seite-uebersicht": (_ALLE, [_ALLE]), "seite-strom": (["strom"], [_STROM]), "seite-gas": (["gas"], [_GAS]), "seite-wasser": (["wasser"], [_WASSER]), "seite-pkw": (["pkw"], [_PKW]), "seite-pv": (["pv"], [PV]), "seite-heizung": (list(HEIZ), [_HEIZQ]),
    "strom": (["strom"], [_STROM]), "gas": (["gas"], [_GAS]), "wasser": (["wasser"], [_WASSER]), "nebenkosten": (["mieter"], []), "zwischenzaehler": (["mieter", "betrieb"], []), "elektro": (["pkw"], [_PKW]), "hybrid": (["pkw"], [_PKW, ("km",)]), "waermepumpe": (["wp"], [("wp_strom",)]), "heizstrom": (["wp", "ofen"], []),
    "solar": (["pv"], [PV, _EINSP]), "solar_amort": (["pv"], [PV, _EINSP]), "solar_speicher": (["akku"], [_AKKU]), "solar_check": (["pv"], [_STROM, _EINSP]), "solar_profil": (["pv"], [_STROM, _EINSP]), "grundlast": (["strom", "pv"], [_STROM]), "stromfresser": (["strom", "pv", "betrieb"], []), "sensorcheck": ([], []), "modernisierung": ([], []), "versprechen": ([], []), "klimaanlage": (["split"], []), **{f"ent_{x}": ([], []) for x in ("inventur", "ordnung", "ausfall", "batterie", "laufzeit")}, "wassercheck": (["wasser"], [_WASSER]),
    "heizung": (list(HEIZ), [_HEIZQ]), "gaswetter": (["gas"], [_GAS, ("temperatur", "temperatur2")]), "wpcheck": (["wp"], [("wp_strom",)]), "ofencheck": (["ofen"], [OFEN]), "vorrat": (["oel", "fluessig", "pellets"], [("oel", "fluessig", "pellets")]), "wagencheck": (["pkw"], [_PKW]), "mietspiegel": (["mieter"], []), "autospeicher": (["pkw"], [_PKW, ("auto_aus",)]),
    "gross": (_ALLE, [_ALLE]), "tarifcheck": (["strom"], [_STROM]), "abschlag": (_ALLE, [_ALLE]), "steckbrief": (_ALLE, [_ALLE]), "uebergabe": (["mieter", "zaehler", "strom", "gas", "wasser"], []),
}


def passe_an(f, p, sp):
    """Fertige Vorlage an die Angaben aus „Mein Zuhause“ anpassen: Fläche, Personen, Hoch- und Niedertarif"""
    P = sp.P(sp.heute())
    for x in alle_bausteine(f):
        l = []
        for z in x.get("zeilen", []):
            if x["typ"] == "formel":
                if z["name"] == "Heizen je m²":
                    z.update({"a": "app:heiz_kwh", **({"b": f"{p['flaeche']:g}", "hinweis": ""} if p["flaeche"] else {})})
                if z["name"] in ("Strom je Person", "Wasser je Person") and p["personen"]:
                    z.update({"b": f"{p['personen']:g}", "hinweis": ""})
                if z["name"] == "Ersparter Netzstrom" and P["s_ap"]:
                    z.update({"b": f"{P['s_ap']:g}", "hinweis": "zum heutigen Arbeitspreis"})
            if x["typ"] == "rechnung" and p["strom"]["tarif"] == "htnt" and z.get("wert") == "app:strom_kwh" and z.get("feld") == "s_ap":
                l += [{**z, "name": "Arbeitspreis Hochtarif", "wert": "app:ht_kwh"}, {**z, "name": "Arbeitspreis Niedertarif", "wert": "app:nt_kwh", "feld": "s_nt"}]
            else:
                l.append(z)
        if "zeilen" in x:
            x["zeilen"] = l


class Vorlagen:
    def __init__(self, en):
        self.en = en
        self.fertig = []
        for k, (n, feste, l) in SEITEN.items():
            self.fertig.append(self._baue(f"seite-{k}", "Standardberichte", n, f"Aufbau der Standardseite {n}.", "jahr", [x | ({"seite": k} if x["typ"] == "fest" else {}) for x in l], None))
        for x in _fertig():
            self.fertig.append(self._baue(*x))
        try:
            self.l = [self.pruefe(v) for v in json.loads((DATEN / "vorlagen.json").read_text("utf-8"))]
        except (OSError, ValueError):
            self.l = []

    def _baue(self, i, gruppe, name, was, zeit, bausteine, pdf):
        r = Entwuerfe.pruefe({"name": name, "bausteine": bausteine, "pdf": pdf})
        return {"id": f"fertig-{i}", "gruppe": gruppe, "name": name, "was": was, "zeit": zeit, "bausteine": r["bausteine"], "excel": None, "pdf": r["pdf"], "plaetze": {}}

    @staticmethod
    def pruefe(v):
        r = Entwuerfe.pruefe(v)
        t = lambda x, n: str(x or "")[:n]
        pl = {t(k, 200): {"name": t(x.get("name"), 120), "einheit": t(x.get("einheit"), 20), "art": "mittel" if x.get("art") == "mittel" else "summe"} for k, x in list((v.get("plaetze") or {}).items())[:200] if isinstance(x, dict)}
        return {"id": re.sub(r"\W", "", t(v.get("id"), 20)) or secrets.token_hex(4), "gruppe": "Eigene Vorlagen", "name": r["name"], "was": t(v.get("was"), 200), "zeit": "monat" if v.get("zeit") == "monat" else "jahr", "bausteine": r["bausteine"], "excel": r["excel"], "pdf": r["pdf"], "plaetze": pl}

    def sichere(self):
        neu = DATEN / "vorlagen.neu"
        DATEN.mkdir(parents=True, exist_ok=True)
        neu.write_text(json.dumps(self.l, ensure_ascii=False, indent=1), "utf-8")
        neu.replace(DATEN / "vorlagen.json")

    def hole(self, i):
        v = next((x for x in [*self.fertig, *self.l] if x["id"] == i), None)
        if not v:
            raise Falsch("Diese Vorlage gibt es nicht mehr.")
        return v

    def passung(self, i):
        """Zu welchen Themen eine Vorlage gehört und welche Messgeräte dafür noch fehlen"""
        themen, braucht = PASST.get(i.removeprefix("fertig-"), ([], []))
        q = self.en.sp.quellen()
        return {"themen": list(themen), "fehlt": [QNAME.get(g[0], g[0]) for g in braucht if not any(q.get(x) for x in g) and not (g == _EINSP and self.en.sp.e["optionen"]["null"])]}

    def liste(self):
        kurz = lambda v: {k: v[k] for k in ("id", "gruppe", "name", "was", "zeit")} | {"teile": ["bericht", "excel", "pdf"] if v["bausteine"] else ["excel"] * bool(v["excel"]) + ["pdf"] * bool(v["pdf"]), "typen": list(dict.fromkeys(x["typ"] for x in v["bausteine"]))[:6], **self.passung(v["id"])}
        return [kurz(v) for v in [*self.l, *self.fertig]]

    @staticmethod
    def kennungen(v):
        """Alle Werte einer Vorlage, die von einem Gerät stammen"""
        l = []
        for x in alle_bausteine(v):
            for y in x["werte"]:
                l.append((y["id"], y["name"]))
            for z in x.get("zeilen", []):
                for k in ("wert", "a", "b"):
                    if ist_id(z.get(k)):
                        l.append((z[k], z["name"]))
                l += [(i, "") for i in z.get("terme") or [] if ist_id(i)]
        aus = {}
        for i, n in l:
            if i[:4] != "app:" and not aus.get(i):
                aus[i] = n
        return aus

    async def plaetze(self, v):
        """[{id, name, einheit, art, da}] für die Zuordnung beim Anwenden"""
        await self.en.sp.lade()
        await self.en.lade_meta()
        aus = []
        for i, n in self.kennungen(v).items():
            m, p = self.en.meta.get(i), v["plaetze"].get(i) or (dict(zip(("name", "einheit", "art"), PLATZ[i])) if i in PLATZ else {})
            fn = (self.en.sp.S.get(i, {}).get("attributes") or {}).get("friendly_name")
            aus.append({"id": i, "name": p.get("name") or n or fn or i, "einheit": m["einheit"] if m else p.get("einheit", ""), "art": m["art"] if m else p.get("art", "summe"), "da": bool(m), "vorschlag": self.en.sp.quellen().get(AUS_QUELLE.get(i, ""), "")})
        return aus

    async def speichere(self, b):
        v = self.pruefe({**b, "id": ""})
        if any(x["name"].lower() == v["name"].lower() for x in self.l):
            raise Falsch("Eine Vorlage mit diesem Namen gibt es schon.")
        v["plaetze"] = {p["id"]: {k: p[k] for k in ("name", "einheit", "art")} for p in await self.plaetze(v)}
        self.l.append(v)
        self.sichere()
        return v

    def loesche(self, i):
        if i.startswith("fertig-"):
            raise Falsch("Mitgelieferte Vorlagen lassen sich nicht löschen.")
        self.hole(i)
        self.l = [x for x in self.l if x["id"] != i]
        self.sichere()

    @staticmethod
    def ersetze(v, zu):
        """Kopie mit ausgetauschten Werten"""
        v, neu = json.loads(json.dumps(v)), {}
        for x in alle_bausteine(v):
            for y in x["werte"]:
                y["id"] = zu.get(y["id"]) or y["id"]
            for z in x.get("zeilen", []):
                for k in ("wert", "a", "b"):
                    if z.get(k):
                        z[k] = zu.get(z[k]) or z[k]
                if z.get("terme"):
                    z["terme"] = [zu.get(i) or i for i in z["terme"]]
            neu[x["id"]] = secrets.token_hex(4)
            x["id"] = neu[x["id"]]
        for x in alle_bausteine(v):  # Verknüpfung zwischen Bericht und Layouts erhalten
            x["quelle"] = neu.get(x.get("quelle"), "")
        return v

    async def datei(self, i, privat):
        """Zum Weitergeben: Geräte werden zu Platzhaltern, persönliche Angaben fallen auf Wunsch weg"""
        v = json.loads(json.dumps(self.hole(i)))
        pl = await self.plaetze(v)
        zu = {p["id"]: p["id"] if p["id"].startswith("platz:") else f"platz:{slug(p['name'])[:50] or 'wert'}_{n}" for n, p in enumerate(pl, 1)}
        v = self.ersetze(v, zu)
        v["plaetze"] = {zu[p["id"]]: {k: p[k] for k in ("name", "einheit", "art")} for p in pl}
        if not privat:
            if v["pdf"]:
                v["pdf"].update(absender="", empfaenger="", logo="")
            for x in alle_bausteine(v):
                for z in x.get("zeilen", []) if x["typ"] == "angaben" else []:
                    z["text"] = z["text"] if "{" in z["text"] else ""
                if "an" in x:
                    x["an"] = ""
                for y in x["werte"]:
                    y["nummer"] = ""
        return {"format": "auswertungen-vorlage", "version": 1, **{k: v[k] for k in ("name", "was", "zeit", "bausteine", "excel", "pdf", "plaetze")}}

    def lies(self, d):
        if not isinstance(d, dict) or d.get("format") != "auswertungen-vorlage":
            raise Falsch("Das ist keine Vorlage dieser App.")
        try:
            v = self.pruefe({**d, "id": ""})
        except (TypeError, AttributeError, ValueError, KeyError) as e:
            if isinstance(e, Falsch):
                raise
            raise Falsch("Die Vorlage ist beschädigt und lässt sich nicht lesen.") from e
        n, k = v["name"], 2
        while any(x["name"].lower() == v["name"].lower() for x in self.l):
            v["name"], k = f"{n[:54]} ({k})", k + 1
        self.l.append(v)
        self.sichere()
        return v


def alle_bausteine(v):
    return [*v["bausteine"], *[x for t in ("excel", "pdf") if v.get(t) for bl in v[t]["blaetter"] for x in bl["bausteine"]]]
