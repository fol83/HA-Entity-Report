# HA Entity Report

*English below.*

Das ganze Handbuch steht in der App unter **Einstellungen, Hilfe**, mit Suche, Bildern und Touren. Das Fragezeichen oben rechts öffnet auf jeder Seite das passende Kapitel.

**So geht es los**

1. App starten und über die Seitenleiste öffnen.
2. Wähl aus, was du auswerten willst. Daraus entsteht dein Plan für die Einrichtung. Halte die letzte Rechnung für die Preise bereit.
3. Unter „Einstellungen, Einrichtung“ siehst du, was noch fehlt, und stellst die Sprache ein.

**Technische Einzelheiten**

- Verbrauch kommt aus der Langzeitstatistik von Home Assistant. Ein Sensor braucht dafür eine Zustandsklasse.
- Zähler ohne Sensor werden MQTT-Geräte mit Bereich und dem Label „Zähler“, dazu entsteht eine Statistik `auswertungen:…` für das Energie-Dashboard.
- Preise speichert die App selbst. Gibt es Helfer wie `input_number.nk_strom_grundpreis` oder `input_number.strompreis_aktuell`, benutzt und ändert sie stattdessen diese.
- Fotos liest die App selbst, auf Wunsch über einen KI-Dienst aus Home Assistant (`ai_task`).
- Berichte und Fotos liegen unter `/media/auswertungen`.

---

The full manual is in the app under **Settings, Help**, with search, pictures and tours. The question mark at the top right opens the matching chapter on every page.

**Getting started**

1. Start the app and open it from the sidebar.
2. Choose what you want to analyse. This becomes your setup plan. Have your last bill ready for the prices.
3. “Settings, Setup” shows what is still missing and lets you choose the language.

**Technical details**

- Consumption comes from the long-term statistics of Home Assistant. A sensor needs a state class for that.
- Meters without a sensor become MQTT devices with an area and the label “Zähler”, plus a statistic `auswertungen:…` for the energy dashboard.
- The app stores prices itself. If helpers such as `input_number.nk_strom_grundpreis` or `input_number.strompreis_aktuell` exist, it uses and changes those instead.
- The app reads photos itself, or through an AI service from Home Assistant (`ai_task`) if you choose one.
- Reports and photos are stored in `/media/auswertungen`.
