# HA Entity Report

*English below.*

Das ganze Handbuch steht in der App unter **Einstellungen, Hilfe**, mit Suche, Bildern und Touren. Das Fragezeichen oben rechts öffnet auf jeder Seite das passende Kapitel.

**So geht es los**

1. App starten und über die Seitenleiste öffnen.
2. Wähl aus, was du auswerten willst. Daraus entsteht dein Plan für die Einrichtung. Halte die letzte Rechnung für die Preise bereit.
3. Unter „Einstellungen, Einrichtung“ siehst du, was noch fehlt, und stellst die Sprache ein.

**Das kann die App**

- **Auswerten:** Strom, Gas, Wasser, Heizung, Solaranlage, Firmenwagen und Raumklima, mit Vorjahr und Hochrechnung
- **Mein Zuhause:** Fragen zu Haus, Heizung, Solaranlage, Klimaanlage und Auto, daraus Zähler, Berichte, Entitäten und Dashboard
- **Klima und Wärmepumpen:** geschätzter COP aus Temperaturen, Stromaufnahme und Herstellerangaben, mit Leitfaden zum Ausfüllen
- **Modernisieren und Solarertrag:** was sich lohnt und was das Dach bringt, vorsichtig gerechnet
- **Verteilung im Haus:** welcher Zähler hinter welchem sitzt, ohne doppelt zu zählen
- **Berichte:** selbst entwerfen oder aus 46 Vorlagen, mit passendem PDF und Excel
- **Berichtsautomatik:** je Bericht einstellen, wann er kommt und für welchen Zeitraum
- **Zähler ohne Sensor:** Stand eintippen oder fotografieren

**Technische Einzelheiten**

- Verbrauch kommt aus der Langzeitstatistik von Home Assistant. Ein Sensor braucht dafür eine Zustandsklasse.
- Zähler ohne Sensor werden MQTT-Geräte mit Bereich und dem Label „Zähler“, dazu entsteht eine Statistik `auswertungen:…` für das Energie-Dashboard.
- Preise speichert die App selbst. Gibt es Helfer wie `input_number.nk_strom_grundpreis` oder `input_number.strompreis_aktuell`, benutzt und ändert sie stattdessen diese.
- Fotos liest die App selbst, auf Wunsch über einen KI-Dienst aus Home Assistant (`ai_task`).
- Berichte und Fotos liegen unter `/media/auswertungen`.
- Die Kennzahlen von „Mein Zuhause“ entstehen nur, wenn du sie einschaltest. Sie kommen als MQTT-Gerät mit dem Label „Mein Zuhause“.
- Abgeschlossene Monate der Einzelzähler merkt sich die App im Datenordner, damit lange Zeiträume schnell laden.
- Der COP wird je Stunde aus der Langzeitstatistik geschätzt. Temperatur- und Stromsensor brauchen deshalb eine Zustandsklasse.
- Ins Internet geht nur etwas, wenn du es auslöst: Adresssuche an OpenStreetMap, Wetterdaten von Open-Meteo, Zählerfotos an einen gewählten KI-Dienst.

---

The full manual is in the app under **Settings, Help**, with search, pictures and tours. The question mark at the top right opens the matching chapter on every page.

**Getting started**

1. Start the app and open it from the sidebar.
2. Choose what you want to analyse. This becomes your setup plan. Have your last bill ready for the prices.
3. “Settings, Setup” shows what is still missing and lets you choose the language.

**What the app can do**

- **Analyse:** electricity, gas, water, heating, solar system, company car and indoor climate, with last year and forecast
- **My home:** questions about house, heating, solar system, air conditioner and car become meters, reports, entities and a dashboard
- **AC and heat pumps:** estimated COP from temperatures, power consumption and manufacturer data, with a guide for filling in
- **Upgrades and solar yield:** what pays off and what the roof delivers, calculated cautiously
- **Distribution at home:** which meter sits behind which, without counting twice
- **Reports:** design your own or use one of 46 templates, with matching PDF and Excel
- **Report automation:** set for each report when it is created and for which period
- **Meters without a sensor:** type in the reading or take a photo

**Technical details**

- Consumption comes from the long-term statistics of Home Assistant. A sensor needs a state class for that.
- Meters without a sensor become MQTT devices with an area and the label “Zähler”, plus a statistic `auswertungen:…` for the energy dashboard.
- The app stores prices itself. If helpers such as `input_number.nk_strom_grundpreis` or `input_number.strompreis_aktuell` exist, it uses and changes those instead.
- The app reads photos itself, or through an AI service from Home Assistant (`ai_task`) if you choose one.
- Reports and photos are stored in `/media/auswertungen`.
- The key figures of “My home” are only created if you switch them on. They appear as an MQTT device with the label “Mein Zuhause”.
- The app keeps completed months of individual meters in its data folder so that long periods load quickly.
- The COP is estimated per hour from the long-term statistics. Temperature and power sensors therefore need a state class.
- Something goes online only when you trigger it: address search to OpenStreetMap, weather data from Open-Meteo, meter photos to an AI service you chose.
