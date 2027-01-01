## Noch nicht veröffentlicht
- Versprechen-Check unter Modernisieren: Prognose merken, nach dem Umbau die echte Ersparnis messen, bei gleichem Wetter, zu gleichen Preisen und mit Spanne
- Auch für Versprechen aus Angeboten, zum Beispiel „15 % weniger Heizenergie“
- Messwerte von vorher bleiben gesichert, auch wenn der alte Zähler ausgebaut wird
- Neue Vorlage „Versprechen-Check“ für PDF und Excel
- Promise check: save the forecast, then measure the real savings after the work

## 1.24.1
- Entitäten je Gerät gibt es erst, wenn Strom- und Außentemperatursensor gewählt sind

## 1.24.0
- Klimaanlagen und Wärmepumpen je Gerät als Entitäten in Home Assistant: COP oder EER, gelieferte Wärme und Kälte, Stromkosten, stündlich aktualisiert, mit Bereich und Label
- Heiz- und Kühlgradtage je Gerät, dazu Strom, Wärme oder Kälte und Kosten je Gradtag, auf der Seite, im Bericht und als Entität
- „Mein Zuhause“ kennt Heizgradtage, Heizenergie und Heizkosten je Heizgradtag als Entitäten
- Entfernt werden Entitäten nur nach Rückfrage
- COP, degree days and costs per air conditioner or heat pump as entities in Home Assistant

## 1.23.0
- „Mein Zuhause“ gibt es jetzt für die HA Entity Report Card: das gezeichnete Haus mit Kosten, Verbrauch, Ring und Balkendiagrammen auf dem Dashboard
- Jeder Teil lässt sich einzeln zeigen, zum Beispiel nur das Haus oder nur die Balken
- „Mein Zuhause“ zeigt bei einem Monat die Kosten Tag für Tag statt nur einen Balken
- “My home” is available in the HA Entity Report Card, with your drawn house and charts

## 1.22.1
- Handbuch, README und App-Beschreibung aktualisiert: Klima und Wärmepumpen mit Leitfaden, Modernisieren, Solarertrag
- Neue Bilder in Deutsch und Englisch
- Drei neue Antworten unter „Probleme lösen“ zum COP

## 1.22.0
- Leitfaden für Klimaanlagen und Wärmepumpen: Die App fragt, welche Unterlagen da sind, und füllt die Herstellerangaben aus
- Geht mit Datenblatt, Leistungstabelle, Energielabel, Typenschild, nur der Energieklasse oder ganz ohne Unterlagen
- Split-Klimaanlagen lassen sich jetzt auch nur mit Nennwerten rechnen
- Der Bericht nennt, wenn mit Annahmen statt mit Gerätewerten gerechnet wurde
- Guide that fills in the manufacturer data from whatever documents you have

## 1.21.0
- COP jetzt auch für Brauchwasser-Wärmepumpen und Heizungs-Wärmepumpen, geschätzt aus Luft- und Wassertemperatur, Stromaufnahme und Datenblatt
- Leistungstabelle der Hofman Energy AI-290-06-230V ist hinterlegt, andere Geräte über eigene Prüfpunkte wie A7/W55
- Kurzes Aufheizen und Heizstab werden berücksichtigt, neue Kennzahl „COP beim Warmwasser“
- Die Seite „Klimaanlagen“ heißt jetzt „Klima und Wärmepumpen“
- COP estimates for hot water and space heating heat pumps, from built-in performance table or your own test points

## 1.20.1
- Sensorauswahl für Klimaanlagen schlägt keine Wechselrichter mehr vor
- Sensor suggestions for air conditioners no longer include inverters

## 1.20.0
- Neue Seite „Klimaanlagen“: geschätzter COP und EER für Split-Geräte, Stunde für Stunde aus Außentemperatur, Raumtemperatur, Stromaufnahme und Datenblatt (EN 14825, EN 14511)
- Bis zu zwölf Geräte, auch mit mehreren Innengeräten. Wärme, Kälte, Kosten und Preis je kWh Wärme, mit Spanne statt Scheingenauigkeit
- „Mein Zuhause“ fragt nach Split-Klimaanlagen, dazu zwei Kennzahlen als Entitäten
- Neue Vorlage „Klimaanlagen: COP und Kosten“ als PDF und Excel
- New page for split air conditioners with estimated COP and EER from temperatures, power and data sheet

## 1.19.0
- Modernisierungsrechner: Lohnen sich Wärmepumpe, Solaranlage, Speicher oder eine andere Einstellung der Heizung? Gerechnet nach VDI 2067 über 20 Jahre, mit Alter und Restwert der Heizung, Förderung, Kredit, Wartung, Reparaturen und Ersatz
- Drei Rechnungen von vorsichtig bis günstig. „Lohnt sich“ steht nur da, wenn es auch vorsichtig aufgeht
- Haushaltsstrom und Heizstrom getrennt, Stunde für Stunde aus deinen Messwerten, mit passender Größe für Anlage und Speicher
- Solarertragsrechner für mehrere Dachflächen: übliche Werte, Wetterdaten für Standort oder Adresse, eigene Wetterstation
- Neue Vorlage „Modernisierung: Was sich lohnt“ mit Finanzplan als PDF und Excel
- Upgrade calculator for heat pump, solar and battery with residual value, loan and maintenance, solar yield calculator with weather data or your own weather station

## 1.18.0
- Mehrere Batteriespeicher: bis zu sechs, jeder mit eigenem Namen, eigener Bauart und Kapazität. Der Speicher-Bericht zeigt jeden für sich
- Plausibilitätsprüfung bei Zählerständen: Die App fragt nach, wenn ein Stand unwahrscheinlich ist, und schlägt bei vergessenem Komma oder vertauschten Ziffern den richtigen vor
- Entitäten, Geräte und Verläufe, die nicht von der App stammen, sind jetzt durch eine feste Sperre vor dem Löschen geschützt
- Ein eigenes Dashboard unter der Adresse „mein-zuhause“ wird nicht mehr überschrieben
- „Das fehlt noch“ führt direkt zur Auswahl der Messwerte
- Several batteries, plausibility check for readings, hard protection for entities the app did not create

## 1.17.2
- „Mein Zuhause“ richtet jetzt alles ein: Aus deinen Angaben folgen die nötigen Messwerte, Zähler, Berichte und Entitäten, mit Vorschlägen für passende Sensoren
- Füllstand für Öl, Flüssiggas, Pellets und Holz wird gleich mit angelegt, auch mit Sensor im Tank. Neu: Flüssiggas mit Tank als Heizung
- Solaranlage im Detail: mehrere Dachflächen, Überschuss, Volleinspeisung, beides oder Nulleinspeisung, bis zu drei Wechselrichter, drei Bauarten für Speicher, Speicher am Balkonkraftwerk
- E-Auto: privat oder Firmenwagen, Plug-in-Hybrid, Auto als Speicher für das Haus
- Hoch- und Niedertarif mit zwei Zählwerken, Zentralheizung mit Heizkostenverteilern
- Neue Seite „Änderungen bestätigen“: Passt etwas nicht mehr zu deinen Angaben, wird es erst nach deiner Bestätigung gelöscht. Alte Angaben lassen sich zurückholen
- 14 neue Kennzahlen als Entitäten, zum Beispiel Füllstand, Reichweite, Arbeitszahl und Ladekosten
- My home now sets up meters, sensors, reports and entities from your details, with tank levels, detailed solar, battery and car setups, and a page to confirm or undo changes

## 1.16.3
- Handbuch und Beschreibung ergänzt: alle Funktionen im Überblick, neue Hilfen bei Problemen, Speicherorte
- Manual and description updated

## 1.16.2
- Mein Zuhause: Fragen zu Eigentum oder Miete, Gebäude, Heizung, Strom, Solaranlage, Wasser und laufenden Kosten. Daraus entstehen eine persönliche Übersicht mit gezeichnetem Haus, passende Berichte, Kennzahlen als Entitäten und auf Wunsch ein eigenes Dashboard
- Verteilung im Haus: Flussbild für Strom, Wasser und Gas. Du legst per Ziehen fest, welcher Zähler hinter welchem sitzt, nichts zählt mehr doppelt
- Berichtsautomatik je Bericht: wie oft, wann und für welchen Zeitraum. Alle Pläne stehen auf einer Seite und lassen sich dort ändern
- PDF und Excel sind im Designer nie mehr leer: Die App schlägt zu jedem Bericht ein passendes Layout vor
- Hoch- und Querformat je PDF-Seite, auch bei Briefen. Das Blatt im Designer ist maßstäblich
- Briefkopf im Designer genau nach DIN 5008, mit Musteradressen, bis eigene eingetragen sind
- Ganze Geräte in den Designer ziehen: Die App fragt nach dem Wert und nimmt beim nächsten Gerät von selbst den gleichen
- „Entitäten zuordnen“: Jede Zeile lässt sich ziehen, auch Schalter und Kontakte
- Lange Zeiträume mit vielen Zählern laden viel schneller: Abgeschlossene Monate merkt sich die App
- Behoben: Excel-Export von Standardauswertungen brach ab, wenn eine Solaranlage ausgewählt war
- My home with personal overview, distribution at home without double counting, schedule per report, suggested PDF and Excel layouts, landscape per page, dragging whole devices

## 1.15.1
- Zählerauswertung: Zähler ohne Ablesung stehen nur noch als Hinweis oben, nicht mehr als leere Kachel
- Meter analysis: meters without a reading appear only as a reminder, no longer as an empty tile

## 1.15.0
- Aufgeräumtes Menü: klare Gruppen zum Zuklappen, passende Zeichen vor Auswertungen und Berichten, Einstellungen gebündelt
- „Entitäten“ heißt jetzt „Entitäten zuordnen“, „Automatik“ heißt „Berichtsautomatik“, „Dashboard“ heißt „Entity Report Card“
- Berichtsarchiv mit Vorschau für PDF und Excel
- Zählerauswertung: alle Zähler nebeneinander, mit Vorjahr, Verlauf und Erinnerung ans Ablesen
- Auswertungen und Berichte oben neben dem Stift löschen, mit „Rückgängig“
- Schnellsuche mit Strg + K für Seiten, Berichte und Entitäten
- „Kurz gesagt“ fasst Auswertungen in Worten zusammen
- Tidier menu with icons, report archive with preview, meter analysis, delete with undo, quick search (Ctrl + K), analyses summed up in words

## 1.14.0
- Entitäten in Berichte einfügen: Berichte und Messgeräte stehen links neben der Liste, ziehen oder mit dem Plus direkt einfügen, am Handy auch mit dem Finger
- Suche im Designer und bei den Messgeräten jetzt mit Filter nach Bereich, Label und Integration
- In den Editoren steht neben jeder Entität ihr aktueller Wert
- Neuer Rechner: Formeln aus Entitäten, Zahlen und Klammern, mit Punkt vor Strich und sofortigem Ergebnis
- Berichte einfacher löschen: Papierkorb oben im Bericht, mehrere auf einmal in den Listen
- Add entities to reports by dragging or with the plus, filters by area, label and integration in the designer, current values next to entities, a real calculator with brackets, easier deleting of reports

## 1.13.0
- Sichern und umziehen: alles, was du in der App angelegt hast, als eine Datei herunterladen und in einer anderen Installation wieder einspielen
- Back up and move: download everything you have created in the app as one file and restore it in another installation

## 1.12.0
- Berichte auf dem Dashboard: Ansicht für die neue Karte „HA Entity Report Card“
- Berichte lassen sich für Benutzer ohne Administratorrechte freigeben, nur zum Ansehen
- Sicherheit: Die App prüft jetzt bei jedem Aufruf selbst, ob der Benutzer Administrator ist
- Reports on the dashboard through the new card, release reports for non-admin users, the app now checks administrator rights itself

## 1.11.0
- Neue Seite „Entitäten“: alles in Home Assistant suchen und nach Bereich, Label, Art und Integration filtern, mit Verlauf und Liste als PDF und Excel
- Neue Berichte: Inventur, Ordnung (fehlende Bereiche und Labels), nicht erreichbare Geräte, Batterien, Laufzeiten
- Aus einer Entität wird mit einem Tipp ein Bericht
- Hinweise zu Haftung, Datenschutz, Marken und Lizenzen vervollständigt, Lizenztexte in der Hilfe
- New “Entities” page with search, filters, history and export; reports on inventory, tidiness, outages, batteries and running times; full licence notes

## 1.10.0
- Berichte frei zusammenstellen: Kapitel wählen, ordnen, 5 Layouts für PDF und 3 für Excel, mit Vorschau
- Neu: Stromfresser und Standby, Sensor-Check
- Korrigierter Sensor: gleicht die Abweichung eines Sensors nach deinen Ablesungen aus
- Beim Zuordnen schlägt die App passende Entitäten vor und sagt, warum
- Behoben: Zählerfotos erscheinen wieder in PDF-Berichten
- Combine reports from chapters, power guzzlers, sensor check, corrected sensor, matching entities

## 1.9.0
- Zählerfotos liegen als Nachweis geordnet in den Medien: je Zähler und Jahr, mit Datum, Uhrzeit und Stand im Namen
- Heizöl, Flüssiggas und Pellets: Lieferungen mit Menge und Preis, die App rechnet den Mischpreis aus und nutzt ihn für die Heizkosten
- Meter photos sorted by meter and year, deliveries with average price for oil, LPG and pellets

## 1.8.0
- Eigene Rubrik „Manuelle Ablesungen“: jeder Zähler steht einzeln im Menü, dazu „Neuer Zähler“
- „Kosten“ ist ein eigener Menüpunkt
- Separate menu section for manual readings, listing every meter

## 1.7.1
- Behoben: Zähler ohne Sensor lassen sich wieder anlegen und ändern
- „Erfassen, Zähler“ steht immer im Menü, unabhängig von der Auswahl
- Was du im Assistenten einrichtest, erscheint danach von selbst im Menü
- Der Assistent schlägt Zählerstände vor Tageswerten vor und fragt bei der Solaranlage nach dem Speicher

## 1.7.0
- Solaranlage: Eigenverbrauch, Autarkiegrad, Amortisation, Speicher, freier Solarstrom je Stunde und die Frage, ob sich ein Speicher lohnt
- Heizung: Gas, Heizöl, Pellets, Fernwärme, Wärmepumpe und Elektroöfen im Vergleich, auf Wunsch bei gleichem Wetter
- Weitere Berichte: Grundlast, Wasser-Check, Verbrauch des Autos, Betriebskosten-Spiegel, Vorrat und Reichweite
- 27 fertige Vorlagen. Angeboten wird, wofür deine Messwerte reichen, sonst steht dabei, was fehlt
- Messgeräte werden aus dem Energie-Dashboard vorgeschlagen
- Solar system and heating pages, topic-specific reports, suggestions from the energy dashboard

## 1.6.0
- Deutsch und Englisch: Oberfläche, PDF, Excel und mitgelieferte Texte. Die Sprache der Berichte ist getrennt wählbar, auch je Bericht
- Beim ersten Start fragt die App, was du auswerten willst. Menü, Einrichtung, Vorlagen und Berichte zeigen danach nur, was dazu passt
- Die App startet jetzt auch ohne zugeordnete Messgeräte
- Hilfe in der App: Handbuch mit Suche und Bildern, geführte Touren, Fragezeichen auf jeder Seite
- Versionsnummer im Menü, in der Hilfe und unter Einrichtung
- English and German: interface, PDF, Excel and built-in texts, plus a manual with tours

## 1.5.1
- Neue Auswertung: Der Assistent führt Schritt für Schritt zum fertigen Bericht, zum Einstieg mit dem Stromzähler
- Menü nach Ablauf geordnet: Auswerten, Erfassen, Berichte, Einstellungen
- Grunddaten: Absender, Kontakte, Haus und Wohnungen einmal erfassen
- Anschreiben als erste Seite, Briefkopf nach DIN 5008, Grußformel, Unterschrift
- Textbausteine, zum Beispiel zum Laden am Wohnort und für Nebenkosten
- Kosten auf Wohnungen verteilen, nach Fläche, Personen, Einheiten oder Anteilen
- Kosten von Hand erfassen, auch je Maschine und Betriebsstunde
- Vorlagen für 27 Zählerarten, auch für Tankstand und Pelletvorrat
- Raumklima: Lüften, Luftfeuchte und Schimmelrisiko je Raum
- Der Designer speichert jede Änderung von selbst und übernimmt sie in PDF und Excel

## 1.4.0
- PDF selbst gestalten: Seiten, Briefkopf, Logo, Hoch- oder Querformat, mit echter Seitenansicht
- Vorlagen: 14 fertige Abrechnungen und Auswertungen, eigene speichern, weitergeben und einlesen
- Neue Bausteine: Rechnung, Zählerstände, Angaben, Rechenwert, Zählerfotos, Unterschrift

## 1.3.0
- Excel-Datei zu jedem Bericht selbst gestalten: Blätter, Diagramme, Tabellen und Hervorhebungen
- Standardberichte im Designer anpassen und eigene Werte in die Diagramme ziehen
- Messgeräte per Ziehen zuordnen, mit Verbrauch der letzten 30 Tage zur Kontrolle

## 1.2.0
- Berichte selbst entwerfen: Bausteine und Werte deiner Geräte auf die Fläche ziehen
- Eigene Berichte stehen im Menü unter einer Hauptrubrik, mit Export als PDF und Excel
- Gartenwasser wird beim Abwasser abgezogen
- Kontrollablesung: Zähler mit einem Sensor vergleichen

## 1.1.0
- Zähler ohne Sensor: Ablesung von Hand oder per Foto, als Geräte und Statistik in Home Assistant
- Zählerwechsel, Fotos als Nachweis

## 1.0.0
- Erste Version
