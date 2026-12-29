"""Textbausteine zum Einfügen in Berichte und Briefe. Stand der Angaben zum Ladestrom: BMF-Schreiben vom 11.11.2025."""
BMF = "BMF-Schreiben vom 11.11.2025, IV C 5 - S 2334/00087/014/013"
# (Gruppe, Name, Text, Hinweis für den Nutzer)
_L = [
    ("Laden am Wohnort", "Anschreiben an den Arbeitgeber", "{anrede}\n\nanbei erhalten Sie die Abrechnung der Stromkosten für das Laden des Firmenwagens {kennzeichen} an meinem Wohnort im Zeitraum {von} bis {bis}.\n\nIch bitte um Erstattung von {betrag} als steuerfreien Auslagenersatz nach § 3 Nummer 50 EStG.",
     f"Gilt für betriebliche Fahrzeuge, die du auch privat nutzen darfst. Grundlage: {BMF}, Rn. 26."),
    ("Laden am Wohnort", "Messung über eigenen Zähler", "Die Strommenge wurde mit einem gesonderten Stromzähler gemessen. Er erfasst ausschließlich das Laden des Firmenwagens {kennzeichen} am Ladepunkt {ladepunkt}. Die Zählerstände zu Beginn und am Ende des Zeitraums stehen in der Abrechnung.",
     "Nur verwenden, wenn über diesen Zähler wirklich nichts anderes läuft. Grundlage: Rn. 27. Ein MID-Zähler ist steuerlich nicht vorgeschrieben."),
    ("Laden am Wohnort", "Messung durch Wallbox oder Fahrzeug", "Die Strommenge stammt aus den Ladedaten der Wallbox beziehungsweise des Fahrzeugs {kennzeichen}. Die unveränderten Ladedaten liegen dieser Abrechnung bei.",
     "Leg den Original-Export oder Screenshots bei. Eigenbelege und änderbare Excel-Listen reichen nach Auskunft des Bayerischen Landesamts für Steuern nicht."),
    ("Laden am Wohnort", "Preis aus dem Stromvertrag", "Angesetzt ist der Strompreis aus meinem Vertrag mit dem Stromanbieter einschließlich des anteiligen Grundpreises. Die Preismitteilung des Anbieters liegt bei. Diese Berechnung wende ich für das gesamte Kalenderjahr {jahr} an.",
     "Den Preis belegst du mit Vertrag oder Rechnung, ein Eigenbeleg reicht nicht. Als Preis der Position passt „Stromtarif mit anteiligem Grundpreis“. Grundlage: Rn. 28."),
    ("Laden am Wohnort", "Strompreispauschale", "Angesetzt ist die Strompreispauschale. Für {jahr} sind das {pauschale} je Kilowattstunde. Damit sind alle Stromkosten für das Laden zu Hause abgegolten. Die Pauschale wende ich einheitlich für das gesamte Kalenderjahr {jahr} an.",
     "Als Preis der Position passt „Strompreispauschale“. Du wählst sie immer für ein ganzes Kalenderjahr und für alle Firmenwagen. Grundlage: Rn. 30, gültig für 2026 bis 2030."),
    ("Laden am Wohnort", "Solaranlage im Haus", "Die Ladestation wird auch mit Strom aus meiner Photovoltaikanlage gespeist. Angesetzt ist für die gesamte Strommenge der Tarif meines Stromanbieters einschließlich des anteiligen Grundpreises.", "Grundlage: Rn. 29."),
    ("Laden am Wohnort", "Dynamischer Stromtarif", "Ich beziehe Strom zu einem dynamischen Tarif. Angesetzt sind die durchschnittlichen Stromkosten je Kilowattstunde im jeweiligen Monat einschließlich des anteiligen Grundpreises.", "Grundlage: Rn. 28."),
    ("Laden am Wohnort", "Öffentliche Ladesäulen", "Zusätzlich sind Kosten für das Laden an öffentlichen Ladesäulen entstanden. Die Belege der Anbieter liegen bei.", "Grundlage: Rn. 31. Trag die Beträge als eigene Position ein."),
    ("Laden am Wohnort", "Erklärung mit Unterschrift", "Ich versichere, dass die Angaben vollständig und richtig sind, dass ich die Stromkosten selbst getragen habe und dass sie mir nicht von anderer Seite erstattet wurden.", "Darunter gehört ein Baustein „Grußformel“ oder „Unterschrift“."),
    ("Laden am Wohnort", "Nachweise in der Anlage", "Als Nachweis der geladenen Strommenge sind Fotos des Zählers zu Beginn und am Ende des Zeitraums sowie die unveränderten Ladedaten beigefügt.", "Fotos kommen mit dem Baustein „Zählerfotos“ in den Bericht."),
    ("Nebenkosten für Mieter", "Anschreiben", "{anrede}\n\nanbei erhalten Sie die Abrechnung der Betriebskosten für die Wohnung {wohnung} im Zeitraum {von} bis {bis}. Nach Abzug Ihrer Vorauszahlungen ergibt sich: {ergebnis} {betrag}.\n\nDie Aufstellung mit den Gesamtkosten, dem Verteilerschlüssel und Ihrem Anteil finden Sie auf den folgenden Seiten.",
     "Die Abrechnung muss dem Mieter spätestens zwölf Monate nach Ende des Zeitraums zugehen (§ 556 Absatz 3 BGB)."),
    ("Nebenkosten für Mieter", "Nachzahlung", "Bitte überweisen Sie den Betrag von {betrag} innerhalb von 30 Tagen nach Zugang dieser Abrechnung auf das Konto {iban} bei {bank}, Verwendungszweck {nummer}.", "IBAN und Bank stammen aus den Grunddaten."),
    ("Nebenkosten für Mieter", "Guthaben", "Das Guthaben von {betrag} überweisen wir Ihnen innerhalb von 30 Tagen auf Ihr bekanntes Konto.", ""),
    ("Nebenkosten für Mieter", "Belege und Einwendungen", "Die Belege können Sie nach Absprache einsehen. Einwendungen gegen die Abrechnung teilen Sie uns bitte spätestens bis zum Ablauf des zwölften Monats nach Zugang mit (§ 556 Absatz 3 BGB).", ""),
    ("Nebenkosten für Mieter", "Vorauszahlung anpassen", "Aufgrund dieser Abrechnung passen wir die monatliche Vorauszahlung ab dem ____ auf ____ € an (§ 560 Absatz 4 BGB).", "Datum und Betrag trägst du selbst ein."),
    ("Nebenkosten für Mieter", "Haushaltsnahe Dienstleistungen", "In Ihrem Anteil sind Arbeitskosten enthalten, die Sie in der Steuererklärung nach § 35a EStG angeben können: haushaltsnahe Dienstleistungen ____ €, Handwerkerleistungen ____ €.", "Zum Beispiel Hausmeister, Gartenpflege, Schornsteinfeger. Es zählen nur Arbeitskosten, kein Material."),
    ("Nebenkosten für Mieter", "Heizkosten", "Die Kosten für Heizung und Warmwasser sind nach der Heizkostenverordnung zu mindestens 50 und höchstens 70 Prozent nach dem gemessenen Verbrauch und im Übrigen nach der Wohnfläche verteilt.", "Nur verwenden, wenn du tatsächlich so verteilt hast."),
    ("Betrieb", "Betriebskosten einer Maschine", "Die Aufstellung enthält die im Zeitraum {von} bis {bis} erfassten Kosten: Energie laut Zähler sowie Wartung, Reparatur und Verbrauchsmaterial laut Belegen.", ""),
    ("Betrieb", "Betrieblicher Stromanteil", "Der betriebliche Stromverbrauch wird mit einem eigenen Zwischenzähler gemessen und zum Preis des Stromvertrags bewertet. Die Zählerstände sind in der Abrechnung aufgeführt.", "Nur verwenden, wenn ein eigener Zähler vorhanden ist. Klär die Behandlung mit deinem Steuerberater."),
    ("Betrieb", "Weiterberechnung", "{anrede}\n\nfür den Zeitraum {von} bis {bis} berechnen wir Ihnen die nachfolgend aufgeführten Verbräuche und Kosten in Höhe von {betrag}.", "Für eine Rechnung mit Umsatzsteuer brauchst du weitere Pflichtangaben, zum Beispiel Steuernummer und fortlaufende Nummer."),
    ("Allgemein", "Zählerstände mitteilen", "{anrede}\n\nhiermit teile ich Ihnen die Zählerstände zum {messbis} mit. Die Zählernummern und Stände finden Sie in der Anlage. Bitte bestätigen Sie mir den Eingang.", ""),
    ("Allgemein", "Abschlag senken", "{anrede}\n\nmein Verbrauch im Zeitraum {von} bis {bis} liegt unter Ihrer Schätzung, die Messwerte finden Sie in der Anlage. Ich bitte Sie, den monatlichen Abschlag auf ____ € zu senken.", ""),
    ("Allgemein", "Herkunft der Werte", "Die Werte stammen aus den Messgeräten im Haus und wurden mit Home Assistant aufgezeichnet. Die Aufstellung ersetzt keine Rechnung des Versorgers.", ""),
    ("Allgemein", "Vorläufige Werte", "Der Zeitraum ist noch nicht abgeschlossen. Die Aufstellung enthält Werte bis zum {messbis}.", ""),
]


def liste(eigene):
    return [*[{"gruppe": "Eigene Texte", "id": x["id"], "name": x["name"], "text": x["text"], "hinweis": "", "eigen": True} for x in eigene], *[{"gruppe": g, "id": f"t{i}", "name": n, "text": t, "hinweis": hi, "eigen": False} for i, (g, n, t, hi) in enumerate(_L)]]
