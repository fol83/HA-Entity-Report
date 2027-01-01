# HA Entity Report

Deutsch, [English](#english)

**Entitäten, Energie, Zähler und Nebenkosten in Home Assistant auswerten, als PDF und Excel.** Die App liest die Messwerte, die Home Assistant ohnehin sammelt. Alles bleibt auf deinem eigenen Server.

> **Privates Hobbyprojekt (Vibecoding):** Der größte Teil dieser App stammt von einer KI. Es gibt keine Firma dahinter, keinen Kundendienst und keine Gewähr. [Was das für dich heißt](#hinweise)

<p>
<img src="docs/zuhause.webp" alt="Mein Zuhause mit Kosten je Monat" width="400">
<img src="docs/verteilung.webp" alt="Verteilung des Stroms im Haus" width="400">
<img src="docs/uebersicht.webp" alt="Übersicht der Kosten" width="400">
<img src="docs/entitaeten.webp" alt="Alle Entitäten mit Suche und Filtern" width="400">
<img src="docs/neue-auswertung.webp" alt="Assistent für eine neue Auswertung" width="400">
<img src="docs/anschreiben.webp" alt="Anschreiben mit Briefkopf im Designer" width="400">
<img src="docs/raumklima.webp" alt="Raumklima je Raum" width="400">
<img src="docs/klima.webp" alt="Geschätzter COP für Klimaanlage und Warmwasser" width="400">
<img src="docs/modernisieren.webp" alt="Modernisierungsrechner mit Vergleich der Maßnahmen" width="400">
<img src="docs/solarertrag.webp" alt="Solarertrag je Monat" width="400">
</p>

Alle Bilder zeigen erfundene Daten.

## Was sie kann

| Bereich | Was sie macht |
|---|---|
| Mein Zuhause | Fragen zu Haus, Heizung, Solaranlage, Speicher und Auto, daraus Zähler, Berichte, Entitäten und ein Dashboard |
| Änderungen bestätigen | was nicht mehr passt, wird erst nach Zustimmung gelöscht und lässt sich zurückholen |
| Verteilung im Haus | Flussbild für Strom, Wasser und Gas, ohne doppelt zu zählen |
| Auswerten | Strom, Gas, Wasser und Ladestrom des Firmenwagens, mit Vorjahr, Hochrechnung und Abschlag |
| Solaranlage | Eigenverbrauch, Autarkiegrad, Amortisation, Speicher und wann Strom übrig ist |
| Modernisieren | lohnen sich Wärmepumpe, Solaranlage oder Speicher? Mit Restwert, Kredit und Wartung nach VDI 2067, vorsichtig bis günstig gerechnet |
| Versprechen-Check | misst nach dem Umbau, ob die versprochene Ersparnis wirklich eintritt, bei gleichem Wetter, zu gleichen Preisen und mit Spanne |
| Solarertrag | aus Wetterdaten für den Standort, eine Adresse oder die eigene Wetterstation |
| Klima und Wärmepumpen | geschätzter COP für Split-Klimaanlagen, Brauchwasser- und Heizungs-Wärmepumpen, mit Wärme, Kosten und Spanne. Ein Leitfaden hilft, auch wenn nur Energielabel oder Typenschild da sind. Auf Wunsch je Gerät als Entitäten, mit Heiz- und Kühlgradtagen |
| Heizung | Gas, Öl, Pellets, Fernwärme, Wärmepumpe und Elektroöfen im Vergleich |
| Raumklima | wie oft gelüftet wird, Luftfeuchte und geschätztes Schimmelrisiko je Raum |
| Zähler ohne Sensor | 27 Vorlagen, Stand eintippen oder per Foto lesen, ohne Internet |
| Kosten | von Hand erfassen, auch je Maschine und Betriebsstunde |
| Abrechnen | Kosten nach Fläche, Personen oder Einheiten auf Wohnungen verteilen |
| Entitäten | alle Entitäten suchen, filtern und in Berichte ziehen, Bereiche und Labels prüfen, Batterien, Ausfälle und Laufzeiten |
| Zählerauswertung | alle Zähler nebeneinander, mit Vorjahr, Verlauf und Erinnerung ans Ablesen |
| Berichtsautomatik | je Bericht einstellen, wann er kommt und für welchen Zeitraum |
| Berichtsarchiv | fertige PDF- und Excel-Dateien direkt in der App durchblättern |
| Dashboard | Berichte und dein gezeichnetes Haus als Karte in Home Assistant, mit der [HA Entity Report Card](https://github.com/fol83/HA-Entity-Report-Card) |
| Berichte | per Ziehen selbst entwerfen, auch mit ganzen Geräten und eigenen Formeln, 45 Vorlagen, Anschreiben nach DIN 5008 |
| PDF und Excel | zu jedem Bericht ein passendes Layout als Vorschlag, frei änderbar, Hoch- oder Querformat je Seite |

## Installieren

Du brauchst Home Assistant OS oder eine überwachte Installation. Für Zähler ohne Sensor kommt die MQTT-Integration dazu.

1. In Home Assistant den App-Store öffnen (früher Add-on-Store), oben rechts im Menü „Repositories“ wählen und die Adresse dieses Projekts eintragen.
2. „HA Entity Report“ installieren und starten. Beim ersten Mal dauert das einige Minuten, weil die App auf deinem Gerät gebaut wird.
3. Die App öffnen und auswählen, was du auswerten willst. Danach zeigt sie nur, was du dafür brauchst.

## Handbuch

Das [Handbuch](docs/handbuch.md) erklärt alles von der ersten Einrichtung bis zur fertigen Abrechnung. Es steht auch in der App unter „Einstellungen, Hilfe“, dort mit Suche und zum Drucken. Das Fragezeichen oben rechts öffnet auf jeder Seite das passende Kapitel oder startet eine Tour.

Oberfläche, Berichte und Handbuch gibt es auf **Deutsch und Englisch**. Die Sprache der Berichte lässt sich getrennt einstellen, auch für einen einzelnen Bericht. Die Änderungen stehen in [CHANGELOG.md](ha_entity_report/CHANGELOG.md).

<a name="hinweise"></a>
## Was du wissen solltest

- **Privates Hobbyprojekt:** Dahinter steht keine Firma. Es gibt keinen Kundendienst und keine zugesagten Updates.
- **Von KI geschrieben:** Der größte Teil des Codes, der Texte und der Übersetzungen stammt von einer KI. Die App wird getestet, aber niemand Unabhängiges hat ihre Sicherheit geprüft.
- **Ohne Gewähr:** Du nutzt die App auf eigene Verantwortung, soweit das Gesetz nichts anderes vorschreibt. Verbindlich sind die geeichten Zähler und die Rechnung deines Versorgers.
- **Keine Beratung:** Abrechnungen und Textbausteine sind Hilfen. Prüfe sie, bevor du sie verschickst. Sie ersetzen keine Steuer- oder Rechtsberatung.
- **Kostenlos:** Die App hat keine Werbung und meldet nichts an den Entwickler.

## Datenschutz

Du betreibst die App selbst. Sie ist nur nach Anmeldung in Home Assistant erreichbar und nur für Administratoren. Andere Benutzer sehen höchstens die Berichte, die du für das Dashboard freigibst. Messwerte, Berichte und Fotos bleiben auf deinem Gerät. Nur wenn du für Zählerfotos einen KI-Dienst aus Home Assistant auswählst, geht das Foto an diesen Dienst. Suchst du im Solarertragsrechner eine Adresse, geht sie an OpenStreetMap. Lädst du dort oder im Versprechen-Check Wetterdaten, erfährt Open-Meteo den auf etwa einen Kilometer gerundeten Standort.

Einstellungen liegen im Datenordner der App, Berichte und Zählerfotos unter `/media/auswertungen`. Beides kann persönliche Angaben enthalten. Lade es nicht in Fehlermeldungen hoch. Rechnest du für Mieter ab, bist du für deren Daten verantwortlich.

## Mitmachen

- **Text oder Übersetzung verbessern:** Die Hilfe liegt in `ha_entity_report/app/static/hilfe`, die Wörterbücher in `ha_entity_report/app/sprachen`. Der deutsche Text ist dabei der Schlüssel. Nach Änderungen an Hilfe oder Touren erzeugt `node werkzeug/doku.mjs` die Dateien in `docs` neu.
- **Neue Sprache:** eine Datei `sprachen/xx.json`, eine Datei `hilfe/xx.md` und ein Eintrag in `SPRACHEN` in `sprache.py`. Ohne eigene Hilfe zeigt die App die englische.
- **Fehler und Ideen:** gern als Issue, Sicherheitslücken bitte [vertraulich](SECURITY.md). Bitte ohne Zählernummern, Adressen und Abrechnungen.

## Lizenzen

HA Entity Report steht unter der [GNU AGPL-3.0](LICENSE). Du darfst die App nutzen, weitergeben und verändern. Wer eine veränderte Fassung über ein Netz anbietet, muss deren Nutzern den Quellcode geben.

Bausteine anderer behalten ihre eigenen Lizenzen. Sie werden erst beim Bauen der App auf deinem Gerät geladen:

| Baustein | Wofür | Lizenz |
|---|---|---|
| aiohttp | Webserver | Apache-2.0 und MIT |
| ReportLab | PDF-Berichte | BSD-3-Clause |
| XlsxWriter | Excel-Berichte | BSD-2-Clause |
| pypdfium2 mit PDFium | Vorschau der Seiten | BSD-3-Clause und Apache-2.0 |
| RapidOCR, ONNX Runtime | Zählerstand vom Foto lesen | Apache-2.0 und MIT |
| Wetterdaten von [Open-Meteo.com](https://open-meteo.com/), Adressen von [OpenStreetMap](https://www.openstreetmap.org/copyright) | Solarertrag und Versprechen-Check, nur auf Knopfdruck | CC BY 4.0 und ODbL |
| Liberation Fonts | Schrift in PDF-Berichten | SIL OFL 1.1 |
| Python, tzdata | Laufzeit und Zeitzonen | PSF-2.0 und Apache-2.0 |

Die vollständige Liste mit Lizenztexten steht in [DRITTE.txt](DRITTE.txt) und in der App unter „Einstellungen, Hilfe“, Kapitel „Lizenzen“.

Genannte Marken wie Home Assistant oder Excel gehören ihren Inhabern, es besteht keine Verbindung.

<a name="english"></a>
## English

**Evaluate entities, energy, meters and utility costs in Home Assistant, as PDF and Excel.** The app reads the measurements Home Assistant collects anyway. Everything stays on your own server.

> **Private hobby project (vibe coding):** most of this app was written by an AI. There is no company behind it, no support and no warranty.

- My home: questions about house, heating, solar system, battery and car become meters, reports, entities and a dashboard. Leftovers are only deleted after you confirm
- Distribution at home: flow chart for electricity, water and gas without counting twice
- Report automation: when and for which period, for each report
- Electricity, gas, water and charging with last year, projection and instalments
- Solar system and heating: self-sufficiency, payback, battery, heat pump, oil, gas and electric heaters compared
- Upgrades: do a heat pump, solar system or battery pay off? With residual value, loan and maintenance, from cautious to favourable
- Solar yield: from weather data for your location, an address or your own weather station
- AC and heat pumps: estimated COP for split air conditioners, hot water and space heating heat pumps, with a guide that also works with just an energy label or type plate. Optionally as entities per unit, including degree days
- Indoor climate: how often you air the rooms, humidity and estimated mould risk
- Meters without a sensor: type in the reading or take a photo, without internet
- Entities: search and filter everything in Home Assistant, drag it into reports, check areas and labels, batteries, outages and running times
- Meter analysis: all meters side by side, with last year, trend and reading reminder
- Report archive: browse finished PDF and Excel files right in the app
- Dashboard: show reports and your drawn house as a card with the [HA Entity Report Card](https://github.com/fol83/HA-Entity-Report-Card)
- Split costs between flats by area, people or units
- Design your own reports by dragging in values or whole devices, with formulas, 45 templates and cover letter
- PDF and Excel: a suggested layout for every report, fully editable, portrait or landscape per page

**Install:** open the app store in Home Assistant (formerly the add-on store), choose “Repositories” in the menu at the top right and enter the address of this project. Install “HA Entity Report” and start it. The first time takes a few minutes because the app is built on your device.

**Manual:** [docs/manual.md](docs/manual.md), also in the app under “Settings, Help”. The app follows the language of Home Assistant; you can change it under “Settings, Setup”.

### What you should know

- **Private hobby project:** There is no company behind it, no customer service and no promised updates.
- **Written by AI:** Most of the code, texts and translations were produced by an AI. The app is tested, but nobody independent has reviewed its security.
- **No warranty:** You use the app at your own risk, unless the law says otherwise. The calibrated meters and your supplier’s bill are what counts.
- **No advice:** Tax and tenancy texts follow German rules and are not advice. Check every statement before you send it.
- **Free of charge:** The app has no ads and reports nothing to the developer.
- **Privacy:** Readings, reports and photos stay on your device. Only when you trigger it does something go online: a meter photo to the AI service you chose, an address search to OpenStreetMap, or your location rounded to about one kilometre to Open-Meteo.

### Licences

HA Entity Report is licensed under the [GNU AGPL-3.0](LICENSE). Third-party components are listed in [DRITTE.txt](DRITTE.txt). Trademarks such as Home Assistant or Excel belong to their owners, there is no affiliation. Please report security issues [privately](SECURITY.md).
