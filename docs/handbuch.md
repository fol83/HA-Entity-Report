# HA Entity Report: Handbuch

Version 1.24.1. Dieses Handbuch steht auch in der App unter „Einstellungen, Hilfe“, dort mit Suche, geführten Touren und zum Drucken.

- **Loslegen**
  - [Was HA Entity Report macht](#ueberblick)
  - [Alle Funktionen auf einen Blick](#funktionen)
  - [Erste Einrichtung](#einrichtung)
  - [So entsteht ein Bericht, in Bildern](#rundgang)
  - [Nur sehen, was du brauchst](#auswahl)
  - [Checkliste fürs Jahr](#checkliste)
- **Schritt für Schritt erklärt**
  - [Rundgang](#tour-rundgang)
  - [Zähler ablesen](#tour-zaehler)
  - [Kosten eintragen](#tour-kosten)
  - [Der erste Bericht](#tour-bericht)
  - [Einrichten](#tour-einrichten)
- **Auswerten**
  - [Mein Zuhause](#zuhause)
  - [Aufbau von Solaranlage, Speicher und Auto](#aufbau)
  - [Änderungen bestätigen](#aenderungen)
  - [Strom, Gas und Wasser](#auswerten)
  - [Solaranlage und Speicher](#solar)
  - [Modernisieren: Was lohnt sich?](#modern)
  - [Versprechen-Check: Hält die Ersparnis?](#versprechen)
  - [Klima und Wärmepumpen: COP schätzen](#split)
  - [Solarertrag berechnen](#sonne)
  - [Heizung](#heizung)
  - [Firmenwagen](#firmenwagen)
  - [Raumklima](#raumklima)
  - [Entitäten](#entitaeten)
- **Erfassen**
  - [Zähler ohne Sensor](#zaehler)
  - [Verteilung im Haus](#topologie)
  - [Zählerauswertung](#zaehlerwerte)
  - [Stand per Foto ablesen](#fotos)
  - [Heizöl, Flüssiggas und Pellets](#vorrat)
  - [Kosten eintragen](#kosten)
  - [Maschinen und Betrieb](#maschinen)
- **Berichte**
  - [Berichte erstellen](#erstellen)
  - [Berichtsarchiv](#archiv)
  - [Berichte auf dem Dashboard](#dashboard)
  - [Eigene Berichte entwerfen](#designer)
  - [Der Baustein Rechnung](#rechnung)
  - [Der Rechner](#rechner)
  - [Anschreiben mit Briefkopf](#brief)
  - [Textbausteine und Platzhalter](#texte)
  - [Excel gestalten](#excel)
  - [Vorlagen](#vorlagen)
  - [Bericht frei zusammenstellen](#baukasten)
  - [Stromfresser und Sensor-Check](#geraete)
  - [Nebenkosten auf Wohnungen verteilen](#mieter)
  - [Ladestrom beim Arbeitgeber abrechnen](#arbeitgeber)
- **Einstellungen**
  - [Grunddaten](#grunddaten)
  - [Messgeräte](#messgeraete)
  - [Preise](#preise)
  - [Berichte von selbst](#automatik)
  - [Sprache](#sprache)
- **Daten und Sicherheit**
  - [Wo liegen die Daten?](#daten)
  - [Wer darf was?](#zugriff)
  - [Sichern und aktualisieren](#sicherung)
  - [Wenn etwas hakt](#probleme)
- **Über dieses Projekt**
  - [Was du wissen solltest](#hinweise)
  - [Datenschutz](#datenschutz)
  - [Lizenzen](#lizenzen)

## Loslegen

<a name="ueberblick"></a>
### Was HA Entity Report macht

Die App wertet aus, was Home Assistant ohnehin misst: Strom, Gas, Wasser, Ladestrom, Temperatur und Luftfeuchte. Dazu kommen Zähler, die du von Hand abliest, und Kosten, die du einträgst. Am Ende steht ein Bericht als PDF oder Excel, auf Wunsch mit Anschreiben.

Das Menü von oben nach unten:

| Bereich | Das findest du dort |
|---|---|
| Suchen | springt zu jeder Seite, jedem Bericht und jeder Entität, auch mit Strg + K |
| Neue Auswertung | der Assistent führt dich zum fertigen Bericht |
| Entitäten zuordnen | alle Entitäten suchen, prüfen und in Berichte oder auf Messgeräte ziehen |
| Auswertungen | Mein Zuhause, Übersicht, Strom, Solaranlage, Heizung, Gas, Wasser, Firmenwagen, Raumklima, Klima und Wärmepumpen, Kosten, Modernisieren, Solarertrag |
| Meine Berichte | deine eigenen Berichte, mit passendem Zeichen |
| Meine Zähler | Zählerauswertung, Verteilung im Haus und Zähler ablesen |
| Berichte | erstellen, Berichtsarchiv, Berichtsautomatik, Entity Report Card |
| Einstellungen | Einrichtung, Grunddaten, Messgeräte, Preise |
| Hilfe | dieses Handbuch mit Suche, Bildern und Touren |

Ein Klick auf eine Überschrift im Menü klappt die Gruppe zu.

Das Fragezeichen oben rechts hilft dir auf jeder Seite weiter: Es zeigt dir die Stellen in einer kurzen Tour oder öffnet das passende Kapitel hier im Handbuch.

<a name="funktionen"></a>
### Alle Funktionen auf einen Blick

**Auswerten**

| Funktion | Was sie macht |
|---|---|
| Mein Zuhause | was Wohnen im Monat kostet, mit Übersicht, Entitäten und Dashboard passend zu deinem Haus |
| Änderungen bestätigen | löscht nichts ohne deine Zustimmung und holt alte Angaben zurück |
| Verteilung im Haus | welcher Zähler hinter welchem sitzt, ohne doppelt zu zählen |
| Kosten und Verbrauch | Strom, Gas, Wasser und Abwasser je Tag, Monat oder Jahr |
| Vergleich mit dem Vorjahr | nur über Tage, für die es in beiden Jahren Werte gibt |
| Hochrechnung | erwartete Kosten bis zum Ende des Zeitraums, mit Nachzahlung oder Guthaben |
| Solaranlage | Eigenverbrauch, Autarkiegrad, Amortisation, Speicher, freier Solarstrom je Stunde |
| Heizung | Gas, Öl, Pellets, Fernwärme, Wärmepumpe und Elektroöfen im Vergleich |
| Modernisieren | ob sich Wärmepumpe, Solaranlage oder Speicher lohnen, mit Restwert, Kredit und Wartung |
| Versprechen-Check | misst nach dem Umbau, ob die versprochene Ersparnis eintritt, bei gleichem Wetter und mit Spanne |
| Solarertrag | erwarteter Ertrag je Dachfläche, aus Wetterdaten oder deiner Wetterstation |
| Klima und Wärmepumpen | geschätzter COP für Split-Klimaanlagen, Brauchwasser- und Heizungs-Wärmepumpen, mit Leitfaden für die Herstellerangaben |
| Witterungsbereinigt | Verbrauch bei gleichem Wetter, je Heizgradtag |
| Stromfresser | Kosten und Dauerlast je Gerät, was mehr geworden ist |
| Sensor-Check | Lücken, Sprünge, Stillstand, schwache Batterien |
| Grundlast | was rund um die Uhr läuft und was es kostet |
| Wer verbraucht was? | Einzelmessungen aus dem Energie-Dashboard, nach Gerät oder Bereich |
| Raumklima | wie oft gelüftet wird, Luftfeuchte und geschätztes Schimmelrisiko |
| Zählerauswertung | alle Zähler nebeneinander, mit Vorjahr, Verlauf und Erinnerung ans Ablesen |
| Kurz gesagt | die wichtigsten Änderungen in zwei, drei Sätzen |

**Erfassen**

| Funktion | Was sie macht |
|---|---|
| Zähler ohne Sensor | 27 Vorlagen, vom Wärmezähler bis zu Betriebsstunden |
| Fotoerkennung | liest den Stand vom Foto, auf Wunsch ganz ohne Internet |
| Vorräte | Verbrauch aus sinkendem Tankstand oder Pelletvorrat |
| Kontrollablesung | zeigt, wie genau ein Sensor misst |
| Kosten | einmalig oder wiederkehrend, auch je Maschine und Betriebsstunde |
| Korrigierter Sensor | gleicht die Abweichung eines Sensors anhand deiner Ablesungen aus |

**Entitäten**

| Funktion | Was sie macht |
|---|---|
| Suchen und filtern | nach Bereich, Label, Integration und Art, mit aktuellem Wert und Verlauf |
| Zuordnen | jede Entität in einen Bericht oder auf ein Messgerät ziehen |
| Aufräumen | findet, was nicht erreichbar, verwaist, ohne Bereich oder ohne Label ist |
| Batterien und Laufzeiten | wie lange Batterien reichen und wie lange Geräte an waren |

**Berichte**

| Funktion | Was sie macht |
|---|---|
| Assistent | führt in wenigen Schritten zum fertigen Bericht |
| Designer | Diagramme, Tabellen und Rechnungen auf die Fläche ziehen, auch ganze Geräte |
| Rechner | mit Entitäten rechnen, mit Klammern und Punkt vor Strich |
| Layout-Vorschlag | zu jedem Bericht ein passendes PDF und Excel, Hoch- oder Querformat je Seite |
| Anschreiben | Briefkopf nach DIN 5008, Textbausteine, Grußformel, Unterschrift |
| Verteilung | Kosten nach Fläche, Personen, Einheiten oder Anteilen auf Wohnungen |
| Excel | eigene Blätter mit echten Diagrammen und Summenformeln |
| Baukasten | Berichte aus Kapiteln zusammenstellen, 5 Layouts für PDF und 3 für Excel |
| Vorlagen | 46 fertige Auswertungen und Abrechnungen, eigene speichern und weitergeben |
| Berichtsautomatik | je Bericht einstellen, wann er kommt und für welchen Zeitraum |
| Berichtsarchiv | fertige Dateien in der App durchblättern, herunterladen und löschen |
| Entity Report Card | Berichte als Karte auf dem Dashboard, einzeln für andere Benutzer freigeben |
| Sprachen | Oberfläche und Berichte auf Deutsch und Englisch, getrennt einstellbar |

<a name="einrichtung"></a>
### Erste Einrichtung

Beim ersten Öffnen wählst du aus, was dich interessiert. Daraus entsteht dein Plan mit einem Schritt je Punkt. Beim Strom geht es zum Beispiel so weiter:

1. **Zähler wählen:** Misst dein Zähler schon in Home Assistant, tippst du ihn an. Sonst wählst du „Ich lese selbst ab“.
2. **Preis eintragen:** Arbeitspreis und Grundpreis stehen auf deiner letzten Rechnung. Trag sie mit Mehrwertsteuer ein.
3. **Bericht ansehen:** Wähl aus, was hinein soll. Danach steht der Bericht im Menü unter „Meine Berichte“.

Du kannst jederzeit abbrechen. Über „Neue Auswertung“ geht es weiter, dort gibt es auch Solaranlage, Heizung, Wasser, Firmenwagen, Mieterabrechnung, Raumklima und Maschinen. Unter **Einstellungen, Einrichtung** siehst du, was noch fehlt.

<a name="rundgang"></a>
### So entsteht ein Bericht, in Bildern

**1. Übersicht ansehen.** Oben wählst du Monat, Jahr oder einen freien Zeitraum.

<a href="../ha_entity_report/app/static/hilfe/bilder/de/uebersicht.webp"><img src="../ha_entity_report/app/static/hilfe/bilder/de/uebersicht.webp" alt="Übersicht der Kosten" width="640"></a>

**2. Neue Auswertung starten.** Der Assistent fragt nur das Nötigste ab.

<a href="../ha_entity_report/app/static/hilfe/bilder/de/assistent.webp"><img src="../ha_entity_report/app/static/hilfe/bilder/de/assistent.webp" alt="Auswahl im Assistenten" width="640"></a>

**3. Im Designer anpassen.** Zieh Werte deiner Geräte auf die Bausteine. Jede Änderung wird von selbst gespeichert.

<a href="../ha_entity_report/app/static/hilfe/bilder/de/designer.webp"><img src="../ha_entity_report/app/static/hilfe/bilder/de/designer.webp" alt="Designer mit Rechnung" width="640"></a>

**4. Anschreiben und Seitenansicht.** Im Schritt „PDF“ siehst du die echten Seiten.

<a href="../ha_entity_report/app/static/hilfe/bilder/de/anschreiben.webp"><img src="../ha_entity_report/app/static/hilfe/bilder/de/anschreiben.webp" alt="Seitenansicht mit Briefkopf" width="640"></a>

**5. Exportieren.** Auf der Seite des Berichts tippst du auf „Export“ und wählst PDF, Excel oder beides.

<a name="auswahl"></a>
### Nur sehen, was du brauchst

Beim ersten Start fragt dich die App, was du auswerten willst. Bei Heizung und Solaranlage fragt sie kurz nach: Womit heizt du, und hast du einen Speicher? Danach richtet sich, was du siehst:

- **Menü:** Ohne Gas gibt es keine Seite für Gas, ohne Mieter keine Wohnungen. Zähler ablesen kannst du immer.
- **Berichte:** Zu jedem Thema schlägt die App Berichte vor, für die deine Messwerte reichen.
- **Einrichtung:** Für jeden gewählten Punkt steht ein Schritt in deinem Plan.
- **Assistent und Vorlagen:** Passendes steht vorn, alles andere hinter „Weitere Auswertungen“ und „Alle Vorlagen anzeigen“.
- **PDF und Excel** lassen Spalten weg, die du nicht brauchst.

<a href="../ha_entity_report/app/static/hilfe/bilder/de/auswahl.webp"><img src="../ha_entity_report/app/static/hilfe/bilder/de/auswahl.webp" alt="Auswahl beim ersten Start" width="640"></a>

Unter **Einstellungen, Einrichtung** änderst du die Auswahl jederzeit. Abgewähltes wird nur ausgeblendet, deine Daten bleiben erhalten.

**Einzelne Auswertung löschen:** Der Papierkorb oben neben dem Stift nimmt eine Auswertung aus dem Menü. Am Handy steckt er hinter den drei Punkten oben. Die Messwerte bleiben erhalten. Zurück holst du sie direkt danach mit „Rückgängig“ oder später unter „Einstellungen, Einrichtung“.

<a name="checkliste"></a>
### Checkliste fürs Jahr

**Jeden Monat**

- Zähler ohne Sensor ablesen, am besten mit Foto
- Rechnungen unter „Kosten“ eintragen
- Ladestrom an den Arbeitgeber schicken, den Bericht dazu erstellt auf Wunsch die Berichtsautomatik

**Zum Jahreswechsel**

- alle Zähler am 31. Dezember ablesen und den Nachweis unter „Bericht erstellen, Zählerstände“ ablegen
- neue Preise unter „Preise“ vormerken
- für den Firmenwagen festlegen, ob im neuen Jahr Tarif oder Pauschale gilt
- Abrechnung für Mieter erstellen, sie muss spätestens zwölf Monate nach Ende des Zeitraums ankommen

## Schritt für Schritt erklärt

<a name="tour-rundgang"></a>
### Rundgang

1. Links steht alles, was du brauchst: Auswertungen, deine Berichte, Zähler und das Archiv. Ganz unten sind die Einstellungen.
2. Hier wählst du Monat, Jahr oder einen freien Zeitraum. Die Pfeile blättern.
3. Die wichtigsten Zahlen, mit dem Vergleich zum Vorjahr.
4. Tipp eine Säule an, um Einzelheiten zu sehen. Ein Tipp auf die Legende blendet eine Reihe aus.
5. Über „Neue Auswertung“ führt dich ein Assistent zum fertigen Bericht.
6. Das Fragezeichen gibt es auf jeder Seite. Es hilft genau dort weiter, wo du gerade bist.

<a name="tour-zaehler"></a>
### Zähler ablesen

1. Hier legst du einen Zähler an. Vorlagen füllen Einheit und Art für dich aus.
2. Jeder Zähler hat eine Karte. „Ablesen“ öffnet die Eingabe, auf Wunsch mit Foto.
3. Ab der zweiten Ablesung siehst du den Verbrauch. Home Assistant bekommt den Zähler als Gerät mit eigener Statistik.

<a name="tour-kosten"></a>
### Kosten eintragen

1. Trag hier ein, was keinen Zähler hat, zum Beispiel Versicherung oder Müllabfuhr.
2. Wiederkehrende Kosten zählen gleichmäßig je Tag. So passen sie zu jedem Zeitraum.
3. Mit Kostenstellen ordnest du Kosten einer Maschine, einem Fahrzeug oder einem Raum zu.

<a name="tour-bericht"></a>
### Der erste Bericht

1. Wähl aus, was du auswerten willst. Der Assistent fragt danach nur das Nötigste ab.
2. Drei Wege zum eigenen Bericht: aus einer Vorlage, aus Kapiteln oder frei entworfen.
3. Vorlagen für typische Abrechnungen liegen hier. Eigene kannst du speichern und weitergeben.
4. Jede fertige Datei landet im Berichtsarchiv. Hier blätterst du sie durch, ohne sie herunterzuladen.

<a name="tour-einrichten"></a>
### Einrichten

1. Ordne zuerst die Messgeräte zu. Der Verbrauch der letzten 30 Tage hilft beim Prüfen.
2. Trag dann die Preise aus deiner letzten Rechnung ein. Neue Preise kannst du mit Stichtag vormerken.
3. Absender, Kontakte und Wohnungen brauchst du nur einmal einzutragen. Anschreiben und Verteilung nutzen sie.
4. Zum Schluss kannst du Berichte von selbst erstellen lassen, wann und für welchen Zeitraum du willst.
5. Hier siehst du, was noch fehlt. Du änderst, was du auswertest, und stellst die Sprache ein.

## Auswerten

<a name="zuhause"></a>
### Mein Zuhause

Unter **Auswertungen, Mein Zuhause** beantwortest du ein paar Fragen zu Gebäude, Heizung, Strom, Solaranlage, Speicher, Auto, Klimaanlage, Wasser und laufenden Kosten. Danach zeigt die App, welche Messwerte sie dafür braucht, und richtet auf Knopfdruck alles ein.

<a href="../ha_entity_report/app/static/hilfe/bilder/de/zuhause.webp"><img src="../ha_entity_report/app/static/hilfe/bilder/de/zuhause.webp" alt="Mein Zuhause mit allen Wohnkosten" width="640"></a>

**Womit misst du das?** Zu jedem Wert schlägt die App einen passenden Sensor vor. Misst nichts, legt sie einen Zähler zum Ablesen an, mit Bereich und Label. Du kannst jeden Wert ändern oder auf später verschieben.

| Deine Angabe | Das richtet die App ein |
|---|---|
| Öl, Flüssiggas, Pellets | Vorrat mit Füllstand, Verbrauch, Mischpreis und Reichweite |
| Kamin | Holzvorrat in Raummetern, Preis je kWh Wärme |
| Wärmepumpe | Strom und Wärme, Arbeitszahl, auf Wunsch mit eigenem Tarif |
| Zentralheizung | Heizkostenverteiler oder Wärmezähler, dazu Warmwasser |
| Solaranlage | Ertrag je Wechselrichter und Einspeisung |
| Ein oder mehrere Speicher | geladen und entladen je Speicher, bis zu sechs |
| E-Auto | Ladestrom, Kilometer, beim Firmenwagen auch die Erstattung |
| Auto als Speicher | Strom, der aus dem Auto zurückkommt |
| Klimaanlage oder Brauchwasser-Wärmepumpe | geschätzter COP mit deinen Sensoren und den Herstellerangaben, dazu ein Bericht |
| Hoch- und Niedertarif | beide Zählwerke mit eigenem Preis |

Dazu kommen passende Berichte und auf Wunsch Kennzahlen als Entitäten, zum Beispiel Wohnkosten je Monat, Füllstand, Arbeitszahl oder Autarkiegrad. „Dashboard anlegen“ baut daraus ein eigenes Dashboard in Home Assistant. Für Zähler und Kennzahlen muss die MQTT-Integration laufen.

**Das zeigt die Übersicht**

- **Wohnkosten:** Energie, Wasser und feste Kosten zusammen, je Monat, je m² und je Person
- **Heizwärme:** dein Verbrauch je m², eingeordnet nach den Klassen des Energieausweises
- **Solaranlage:** gemessener Ertrag im Vergleich zum üblichen, geschätzt aus Leistung, Ausrichtung, Neigung und Standort
- **Termine:** zum Beispiel Schornsteinfeger und Vertragsende
- **Das fehlt noch:** Messwerte, die noch keinen Sensor oder keine Ablesung haben

<a name="aufbau"></a>
### Aufbau von Solaranlage, Speicher und Auto

Wie die App Eigenverbrauch und Autarkie rechnet, hängt davon ab, was deine Geräte messen.

| Aufbau | Was du auswählst |
|---|---|
| Module nach Osten und Westen | je Richtung eine Dachfläche |
| Zwei Wechselrichter mit eigenem Wert | 2 einzeln gemessene Wechselrichter |
| Alles geht ins Netz | Volleinspeisung, ein Zähler genügt |
| Eine Anlage voll, eine mit Überschuss | „Beides“, mit zwei Zählern für die Einspeisung |
| Der Wechselrichter regelt herunter | Nulleinspeisung, ohne Zähler für die Einspeisung |
| Speicher nachgerüstet, eigenes Gerät | eigener Wechselrichter |
| Speicher und Module an einem Gerät | Hybrid-Wechselrichter |
| Speicher am Balkonkraftwerk | „Mit eigenem Speicher“ beim Balkonkraftwerk |
| Mehrere Speicher | „Weiterer Speicher“, jeder mit eigener Bauart und Kapazität |

**Mehrere Speicher:** Die Bauarten dürfen gemischt sein, zum Beispiel einer am Hybrid-Wechselrichter und einer nachgerüstet. Jeder behält seine Sensoren, auch wenn ein anderer dazukommt oder wegfällt. Batteriemodule, die gemeinsam gemessen werden, sind ein Speicher.

**Was zeigt der Ertragswert?** Steigt er auch, während der Speicher lädt, zählt er alles, was die Module liefern. Zeigt er nachts beim Entladen etwas an, zählt er nur, was im Haus ankommt.

**Gibt das Auto Strom zurück,** braucht die App dafür einen eigenen Zähler. Als Ladestrom zählt dann nur, was im Auto geblieben ist, auch bei der Erstattung.

Strom aus einem Blockheizkraftwerk oder einer Windanlage rechnet die App bisher nicht getrennt ab.

<a name="aenderungen"></a>
### Änderungen bestätigen

Ändern sich deine Angaben, zum Beispiel von Öl auf Wärmepumpe, passt manches nicht mehr. Die App löscht dann nichts von selbst. Was übrig ist, steht unter **Einstellungen, Änderungen bestätigen**. Solange dort etwas wartet, erscheint der Punkt auch oben im Menü.

<a href="../ha_entity_report/app/static/hilfe/bilder/de/aenderungen.webp"><img src="../ha_entity_report/app/static/hilfe/bilder/de/aenderungen.webp" alt="Änderungen bestätigen" width="640"></a>

- **Haken gesetzt:** wird gelöscht, sobald du bestätigst.
- **Haken weg:** bleibt, und die App fragt nicht mehr danach.
- **Alte Angaben zurückholen:** nimmt die ganze Änderung zurück. Was dafür neu angelegt wurde, verschwindet wieder.

Zähler mit Ablesungen sind nie vorausgewählt.

**Deine Entitäten sind sicher:** Was schon in Home Assistant war, löscht die App nie, weder Entitäten noch Geräte noch deren Verlauf. Passt ein solcher Sensor nicht mehr, löst sie nur die Zuordnung in der App. Löschen kann sie allein, was sie selbst angelegt hat.

**Nur getestet?** „Angaben löschen“ auf der Seite „Mein Zuhause“ setzt alles zurück. Danach bestätigst du hier, was verschwinden soll.

<a name="auswerten"></a>
### Strom, Gas und Wasser

- **Zeitraum:** oben Monat, Jahr oder frei. Die Pfeile blättern.
- **Säule antippen:** zeigt Einzelheiten. „Tage ansehen“ öffnet den Monat.
- **Legende antippen:** blendet eine Reihe aus und wieder ein.
- **Je Monat oder Aufsummiert:** Aufsummiert siehst du früh, ob ein Jahr teurer wird.
- **Stift oben (am Handy hinter den drei Punkten):** Damit baust du die Seite im Designer um. „Original wiederherstellen“ setzt sie zurück.

Der Vergleich mit dem Vorjahr beginnt erst an dem Tag, ab dem es in beiden Jahren Messwerte gibt. Das Datum steht dann dabei.

**Heizgradtage:** je Tag 20 °C minus Tagesmittel, sobald das Tagesmittel unter 15 °C liegt. Sinkt der Verbrauch je Heizgradtag, hast du bei gleichem Wetter sparsamer geheizt.

<a name="solar"></a>
### Solaranlage und Speicher

Die App braucht drei Zähler: Erzeugung, Einspeisung und Netzbezug. Hast du einen Speicher, kommen Laden und Entladen dazu.

<a href="../ha_entity_report/app/static/hilfe/bilder/de/solar.webp"><img src="../ha_entity_report/app/static/hilfe/bilder/de/solar.webp" alt="Seite der Solaranlage" width="640"></a>

| Wert | Bedeutung |
|---|---|
| Autarkiegrad | Anteil deines Verbrauchs, der nicht aus dem Netz kam |
| Eigenverbrauchsquote | Anteil des Solarstroms, den du selbst genutzt hast |
| Nutzen | gesparter Netzstrom plus Einspeisevergütung |
| Wirkungsgrad Speicher | entladene je geladene Energie |
| Vollzyklen | entladene Energie geteilt durch die Kapazität |

**Diese Berichte gibt es dazu**

- **Solaranlage auf einen Blick:** Ertrag, Eigenverbrauch und Nutzen im Jahr.
- **Amortisation:** was verdient ist und wann die Anlage bezahlt ist. Fehlende Monate vor Beginn der Messung schätzt die App und sagt es dazu.
- **Speicher-Bericht:** Wirkungsgrad, Vollzyklen, Verluste und Nutzen. Bei mehreren Speichern auch jeder für sich.
- **Lohnt sich ein Speicher?** Rechnet mit deinen Stundenwerten durch, was Speicher von 1 bis 15 kWh gebracht hätten.
- **Verbraucher in die Sonne legen:** zu welcher Stunde Strom übrig ist und was viel verbraucht.

**Speicher direkt an den Modulen:** Bei manchen Speichern für Balkonkraftwerke misst der Solarzähler erst hinter dem Speicher. Schalte dann „hängt direkt an den Modulen“ ein, sonst zählt die App den Strom doppelt.

Steuern, Zinsen und künftige Strompreise sind nicht enthalten. Die Ergebnisse sind Schätzungen, keine Zusage.

<a name="modern"></a>
### Modernisieren: Was lohnt sich?

Unter **Auswertungen, Modernisieren** siehst du, ob sich eine andere Heizung, eine Solaranlage oder ein Speicher bei dir rechnet. Verbrauch und Preise kommen aus deinen Messwerten. Nötig ist nur noch das Baujahr der Heizung.

<a href="../ha_entity_report/app/static/hilfe/bilder/de/modern.webp"><img src="../ha_entity_report/app/static/hilfe/bilder/de/modern.webp" alt="Modernisierungsrechner" width="640"></a>

**So wird gerechnet:** wie bei Energieberatern nach der Richtlinie VDI 2067, über 20 Jahre. Enthalten sind Anschaffung, Zuschuss, Kredit mit Zins und Tilgung, Energie, Wartung, Reparaturen, der Ersatz von Wechselrichter und Speicher sowie der Restwert am Ende.

**Verglichen wird mit „Weiter wie bisher“.** Auch dort ist eine neue Heizung fällig, sobald die alte am Ende ist. Deshalb zählt das Alter: Eine junge Heizung zu ersetzen kostet dich ihren Restwert, eine alte nicht.

| Urteil | Bedeutung |
|---|---|
| Lohnt sich | auch bei vorsichtigen Annahmen ein Vorteil |
| Lohnt sich wahrscheinlich | im erwarteten Fall ein Vorteil, vorsichtig gerechnet ein kleinerer Verlust |
| Unsicher | bei schlechtem Verlauf verlierst du mehr, als du sonst gewinnst |
| Nur, wenn es gut läuft | ein Vorteil nur bei günstigen Annahmen |
| Lohnt sich nicht | in jedem Fall teurer |

- **Haushaltsstrom und Heizstrom** stehen getrennt da. Solarstrom ist im Winter knapp, wenn die Wärmepumpe läuft.
- **Bei Paketen** siehst du, was Wärmepumpe und Solaranlage jeweils allein bringen. So fällt auf, wenn eins das andere mitträgt.
- **Speichergröße:** Die Tabelle zeigt für jede Größe, was sie zusätzlich bringt.
- **Angebote:** Voreingestellt sind Durchschnittspreise. Trag Preise, Arbeitszahl und Zins aus deinen Angeboten ein, dann wird es genauer.
- **Als Bericht speichern:** legt Vergleich und Finanzplan als PDF und Excel an.

Alle Annahmen mit Quellen stehen unten auf der Seite unter „So rechnet die App“. Förderung und Gesetze gelten für Deutschland und ändern sich oft. Das Ergebnis ist eine Schätzung und ersetzt keine Energieberatung.

<a name="versprechen"></a>
### Versprechen-Check: Hält die Ersparnis?

Der Modernisierungsrechner sagt eine Ersparnis voraus. Der Versprechen-Check misst nach dem Umbau, ob sie wirklich eintritt. Du findest ihn unter **Auswertungen, Modernisieren**.

1. **Vor dem Umbau:** Öffne die Maßnahme und tippe auf **Versprechen merken**. Die App speichert die Prognose und bis zu einem Jahr deiner Messwerte. So geht nichts verloren, wenn der alte Zähler ausgebaut wird.
2. **Nach dem Umbau:** Trag bei **Umbau fertig?** das Datum ein. Ordne neue Zähler zu, zum Beispiel den Stromzähler der Wärmepumpe.
3. **Abwarten:** Bei der Heizung gibt es nach etwa drei bis vier kalten Wochen ein Urteil, bei einer Solaranlage nach rund drei Monaten. Ein ganzes Jahr ist am genauesten.

**Eigenes Versprechen:** Hier trägst du ein, was im Angebot steht, zum Beispiel „15 % weniger Heizenergie“. Das geht auch nachträglich, solange Home Assistant Messwerte von vorher hat.

| Urteil | Bedeutung |
|---|---|
| Übertroffen | sicher mehr gespart als im günstigen Fall versprochen |
| Gehalten | auch am unteren Ende der Messung ist das Versprechen erfüllt |
| Wahrscheinlich gehalten | gemessen ist das Versprechen erfüllt, die Messung ist aber noch ungenau |
| Nicht eindeutig | es wurde weniger gespart, oder die Messung ist zu ungenau, um es sicher zu sagen |
| Nicht gehalten | sicher weniger gespart als vorsichtig versprochen |

**So wird gerechnet**

- **Gleiches Wetter:** Aus der Zeit vor dem Umbau lernt die App, wie viel Energie dein Haus je Heizgradtag braucht. Damit rechnet sie aus, was die alte Heizung im Wetter danach verbraucht hätte.
- **Gleiche Preise:** Versprechen und Messung nutzen die Preise des jeweiligen Tages. Halte auch den Preis der alten Heizung aktuell.
- **Arbeitszahl:** An kalten Tagen braucht eine Wärmepumpe mehr Strom je Wärme. Das Versprechen berücksichtigt das.
- **Spanne:** In neun von zehn Fällen liegt die wahre Ersparnis darin. Je länger die App misst, desto enger wird sie.
- **Gehalten** heißt: höchstens 10 % unter dem erwarteten Wert oder mindestens so viel wie im vorsichtigen Fall.
- **Nur Energiekosten:** Anschaffung, Kredit und Wartung stehen im Modernisierungsrechner.

**Außentemperatur:** Hat dein Sensor Lücken, lädt **Wetterdaten laden** die Tageswerte für deinen Standort von Open-Meteo. Das passiert nur auf Knopfdruck, der Standort ist auf etwa einen Kilometer gerundet.

**Gut zu wissen:** Lies Zähler ohne Sensor am Tag des Umbaus ab, sonst vermischen sich vorher und nachher. Zwei Maßnahmen zur selben Zeit lassen sich nicht sauber trennen. Auch wer anders heizt oder mehr Personen im Haus hat, verändert das Ergebnis. Es ist eine Schätzung und kein Gutachten.

<a name="split"></a>
### Klima und Wärmepumpen: COP schätzen

Für jede Split-Klimaanlage und jede Wärmepumpe für Wasser schätzt die App, wie viel Wärme oder Kälte aus einer Kilowattstunde Strom wird. Beim Heizen heißt das COP, beim Kühlen EER.

<a href="../ha_entity_report/app/static/hilfe/bilder/de/split.webp"><img src="../ha_entity_report/app/static/hilfe/bilder/de/split.webp" alt="Klimaanlagen" width="640"></a>

**Das brauchst du**

- einen Sensor für die Stromaufnahme, in Watt oder kWh, der nur die Klimaanlage misst
- die Außentemperatur, am besten im Schatten und nicht am Außengerät
- die Raumtemperatur. Ohne Sensor nimmt die App 20 °C beim Heizen und 25 °C beim Kühlen an
- die Herstellerangaben

**Leitfaden: Welche Unterlagen hast du?**

<a href="../ha_entity_report/app/static/hilfe/bilder/de/leitfaden.webp"><img src="../ha_entity_report/app/static/hilfe/bilder/de/leitfaden.webp" alt="Leitfaden für die Herstellerangaben" width="640"></a>

Beim Anlegen fragt die App danach und füllt die Felder aus. Bei einem vorhandenen Gerät öffnest du das über „Hilfe beim Ausfüllen“. Je weiter oben in der Liste, desto genauer:

1. **Ausführliches Datenblatt oder Leistungstabelle:** mehrere Werte für verschiedene Temperaturen.
2. **Energielabel oder kurzes Datenblatt:** bei Klimaanlagen SEER, SCOP und kW. Nimm beim Heizen die Spalte „Mittel“. Bei Wärmepumpen für Wasser die Effizienz in Prozent.
3. **Typenschild oder Shopseite:** Leistung in kW und Stromaufnahme in Watt. Nimm die Nennwerte, nicht die Höchstwerte.
4. **Nur die Energieklasse** (Klimaanlagen): Die App nimmt den schlechtesten Wert, der für die Klasse noch reicht.
5. **Gar nichts davon:** Bei Klimaanlagen gilt der gesetzliche Mindestwert, bei Wärmepumpen eine vorsichtige Annahme.

Woher die Werte stammen, steht später auch im Bericht. Findest du das Datenblatt noch, trag die Werte einfach nach.

**Herstellerangaben finden**

SCOP und SEER stehen auf dem Energielabel. Genauer wird es mit dem Produktdatenblatt nach Verordnung (EU) 206/2012. Dort stehen je vier Werte: COPd und Pdh bei −7, 2, 7 und 12 °C, EERd und Pdc bei 35, 30, 25 und 20 °C. Der Nennpunkt nach EN 14511 bei 7 °C ist freiwillig.

**So wird gerechnet**

1. Aus jedem Punkt im Datenblatt folgt, wie nah das Gerät dem physikalisch Möglichen kommt.
2. Dieser Anteil wird für jede Stunde auf deine Temperaturen umgerechnet.
3. Läuft das Gerät stärker als am Punkt im Datenblatt oder taktet es, sinkt der Wert.
4. Zum Schluss gehen 10 % für die Praxis ab. Den Abschlag änderst du unter „Feineinstellung“.

**Gradtage**

Heizgradtage zeigen, wie kalt es war: je Tag 20 °C minus Tagesmittel, sobald es unter 15 °C liegt. Kühlgradtage sind das Tagesmittel minus 20 °C an wärmeren Tagen. Gezählt werden nur Tage, an denen auch der Strom des Geräts gemessen wurde. Daraus folgen Strom, Wärme oder Kälte und Kosten je Gradtag. Sinkt der Strom je Gradtag, arbeitet das Gerät bei gleichem Wetter sparsamer. Unter 30 Heizgradtagen oder 10 Kühlgradtagen gibt es keinen Wert.

**Als Entitäten in Home Assistant**

Schalte das beim Gerät unten ein. In Home Assistant erscheint dann ein eigenes Gerät mit bis zu 24 Entitäten:

- COP oder EER für die letzte Stunde, heute, den Monat und das Jahr, mit der Spanne als Attribut
- gelieferte Wärme, Kälte oder Warmwasser und Stromkosten im Jahr
- Heiz- und Kühlgradtage, dazu Strom, Wärme oder Kälte und Kosten je Gradtag

Den Bereich übernimmt die App vom Raumfühler, bei Wärmepumpen vom Stromsensor, und setzt das Label „Klima und Wärmepumpen“. Die Werte kommen kurz nach jeder vollen Stunde. Läuft das Gerät nicht, steht beim COP der letzten Stunde „Unbekannt“. Nötig ist die MQTT-Integration. Beim Ausschalten fragt die App, bevor sie die Entitäten entfernt.

**Wie genau ist das?**

Es ist eine Schätzung, denn die Wärme misst niemand. Verschmutzte Filter oder zu wenig Kältemittel erkennt sie nicht. Deshalb steht immer eine Spanne dabei: Das obere Ende ist das Datenblatt, das untere zieht weitere 15 Prozentpunkte ab.

Hängen mehrere Innengeräte an einem Außengerät, leg eine Klimaanlage an und wähl mehrere Raumsensoren. Zwei Außengeräte an einem Zähler lassen sich nicht trennen.

**Brauchwasser-Wärmepumpe**
Wähl beim Anlegen „Wärmepumpe für Wasser“. Statt der Raumtemperatur zählt dann die Wassertemperatur.

- **Strom:** am besten ein Sensor in Watt. Ein Zähler in kWh geht auch, dann nimmt die App beim Warmwasser volle Leistung an.
- **Wassertemperatur:** Fühler im Speicher oder am Vorlauf. Beim Speicher rechnet die App 5 °C dazu.
- **Luft:** die Luft, die das Gerät ansaugt. Das kann auch der Keller sein.
- **Herstellerangaben:** Für die Hofman Energy AI-290-06-230V ist die ganze Tabelle hinterlegt. Bei anderen Geräten trägst du Prüfpunkte ein, zum Beispiel A7/W55 mit COP und Leistung.

Braucht das Gerät deutlich mehr Strom, als die Tabelle vorsieht, zählt der Rest als Heizstab. Der macht aus einer Kilowattstunde Strom genau eine Kilowattstunde Wärme.

Gezählt wird die Wärme, die ins Wasser geht. Was der Speicher beim Stehen verliert, ist nicht abgezogen. Hast du einen Wärmezähler, nimm lieber den: Dann misst die App die Arbeitszahl, statt sie zu schätzen.

<a name="sonne"></a>
### Solarertrag berechnen

Unter **Auswertungen, Solarertrag** trägst du je Dachfläche Leistung, Richtung und Neigung ein. Die App zeigt den Ertrag je Monat, die Spanne zwischen schwachen und guten Jahren und eine Tafel mit allen Richtungen.

<a href="../ha_entity_report/app/static/hilfe/bilder/de/sonne.webp"><img src="../ha_entity_report/app/static/hilfe/bilder/de/sonne.webp" alt="Solarertragsrechner" width="640"></a>

| Woher die Sonne kommt | Das passiert |
|---|---|
| Übliche Werte | sofort da, ohne Internet, für deine Region geschätzt |
| Wetterdaten für einen Ort | Stundenwerte der letzten fünf Jahre für deinen Standort oder eine Adresse |
| Eigene Wetterstation | misst dein Sensor Sonnenstrahlung (W/m²) oder Helligkeit draußen (Lux), rechnet die App damit |

**Misst die Station zu wenig?** Steht sie zeitweise im Schatten, sagt die App das und übernimmt nur den Verlauf. Liegt dein Dach genauso im Schatten, schaltest du „Messwerte unverändert übernehmen“ ein.

„Lohnt sich das?“ gibt die Flächen an den Modernisierungsrechner weiter.

<a name="heizung"></a>
### Heizung

Wähl aus, womit du heizt. Mehreres zusammen geht auch, die App rechnet alles in Kilowattstunden Wärme um und vergleicht den Preis.

| Heizung | Das brauchst du |
|---|---|
| Gas | Gaszähler |
| Heizöl, Pellets | Tankstand oder Vorrat, von Hand abgelesen oder per Sensor |
| Fernwärme | Wärmezähler |
| Wärmepumpe | Stromzähler, für die Arbeitszahl auch ein Wärmezähler |
| Elektroöfen | je Ofen ein Stromzähler, zum Beispiel eine Messsteckdose |

**Bei gleichem Wetter:** Mit einem Sensor für die Außentemperatur sagt die App, ob du sparsamer geheizt hast oder nur der Winter milder war.

**Arbeitszahl:** Wärme je Kilowattstunde Strom. Dazu steht im Bericht, ab welcher Arbeitszahl die Wärmepumpe günstiger ist als Gas.

**Vorrat:** Bei Öl und Pellets schätzt die App, wie lange der Vorrat reicht und wann du bestellen solltest.

Strom fürs Heizen steckt auch in deinen Stromkosten. Zähl beide deshalb nicht zusammen.

<a name="firmenwagen"></a>
### Firmenwagen

Die Seite zeigt Ladestrom, Erstattung und gefahrene Kilometer. „Abrechnung als PDF“ erstellt den Nachweis für den Arbeitgeber mit Zählerständen, Ladepunkt und Feld für die Unterschrift. Kennzeichen und Ladepunkt trägst du unter **Einstellungen, Preise** ein.

Wie du einen eigenen Brief dazu machst, steht unter „Ladestrom beim Arbeitgeber abrechnen“.

<a name="raumklima"></a>
### Raumklima

Je Raum wählst du Fensterkontakte, Luftfeuchte und Temperatur. Die App schlägt dir passende Sensoren aus den Bereichen in Home Assistant vor.

<a href="../ha_entity_report/app/static/hilfe/bilder/de/raumklima.webp"><img src="../ha_entity_report/app/static/hilfe/bilder/de/raumklima.webp" alt="Raumklima je Raum" width="640"></a>

- **Fenster werden ab der Auswahl mitgezählt.** Home Assistant hebt diesen Verlauf nur wenige Tage auf, die App merkt sich jeden Tag dauerhaft.
- **Empfohlen sind 40 bis 60 Prozent Luftfeuchte** (Umweltbundesamt).
- **Kalte Wandstellen** werden aus Innenluft und Außentemperatur geschätzt, mit einem Temperaturfaktor von 0,7. Eine Messung ersetzt das nicht.
- **Zimmertüren besser nicht mitzählen,** sonst sieht es aus, als stünde das Fenster den halben Tag offen.
- Ob ein Fenster gekippt oder ganz offen ist, erkennt ein einfacher Kontakt nicht.

<a name="entitaeten"></a>
### Entitäten

Unter „Entitäten zuordnen“ steht alles, was Home Assistant kennt, mit Bereich, Gerät, Labels und Integration. Abgeschaltete Entitäten fehlen.

- **Suchen und filtern:** nach Name, Bereich, Label, Integration und Art
- **Auffälliges zuerst:** nicht erreichbar, verwaist, ohne Bereich, ohne Label oder Batterie schwach
- **Verlauf:** Tipp eine Entität an. Zahlen erscheinen als Diagramm, Schalter und Kontakte mit Dauer und Anzahl der Wechsel.
- **Eigener Bericht:** Aus einer Entität mit Langzeitstatistik wird mit einem Tipp ein Bericht mit Diagramm und Tabelle.
- **Einfügen und zuordnen:** Am PC stehen links deine Berichte und Messgeräte. Zieh eine Entität auf einen Bericht, auf ein einzelnes Diagramm darin oder auf einen Messgeräte-Platz. Klappst du einen Bericht auf, fügt das Plus neben einer Entität sie dort direkt ein. Am Handy tippst du auf das Plus oder hältst die Zeile kurz gedrückt und ziehst sie.
- **Für Berichte nutzbar:** In Berichte passt alles, was Home Assistant in der Langzeitstatistik führt. Die Liste zeigt am Anfang nur diese Entitäten. Ziehst du eine andere, bietet die App die passenden Werte desselben Geräts an.
- **Liste ausgeben:** Die gefilterte Liste gibt es als PDF und Excel, zum Beispiel als Bestandsliste fürs Haus.

<a href="../ha_entity_report/app/static/hilfe/bilder/de/entitaeten.webp"><img src="../ha_entity_report/app/static/hilfe/bilder/de/entitaeten.webp" alt="Alle Entitäten mit Suche und Filtern" width="640"></a>

Dazu gibt es fünf fertige Kapitel für deine Berichte:

| Kapitel | Was es zeigt |
|---|---|
| Inventur | Geräte und Entitäten je Bereich |
| Ordnung | Geräte ohne Bereich oder Label, leere Bereiche, doppelte Namen, verwaiste Entitäten |
| Nicht erreichbar | welche Geräte gerade ausgefallen sind und seit wann |
| Batterien | Stand, Verlust im Monat und wie lange sie etwa noch reichen |
| Laufzeiten | wie lange Lampen und Schalter an waren und wie oft geschaltet wurde |

Laufzeiten gehen nur so weit zurück, wie Home Assistant den Verlauf aufhebt. Üblich sind zehn Tage. Nach einem Neustart zählt „seit wann“ ab dem Neustart.

## Erfassen

<a name="zaehler"></a>
### Zähler ohne Sensor

Unter **Meine Zähler, Zähler ablesen** legst du an, was Home Assistant nicht selbst misst.

1. „Neuer Zähler“ antippen und eine Vorlage wählen, zum Beispiel Gartenwasser, Wärme oder Betriebsstunden.
2. Name, Bereich und Zählernummer eintragen.
3. Den ersten Stand eintragen. Ab der zweiten Ablesung gibt es einen Verbrauch.

<a href="../ha_entity_report/app/static/hilfe/bilder/de/zaehler.webp"><img src="../ha_entity_report/app/static/hilfe/bilder/de/zaehler.webp" alt="Vorlagen für Zähler" width="640"></a>

Der Zähler erscheint in Home Assistant als Gerät mit Bereich und Label. Seine Statistik kannst du auch im Energie-Dashboard auswählen. Dafür muss die MQTT-Integration laufen.

**Zähler gewechselt?** Schalte beim Ablesen „Zähler wurde gewechselt“ ein. Oben steht dann der letzte Stand des alten Zählers, darunter der Anfangsstand des neuen.

**Passt der Stand?** Vor dem Speichern vergleicht die App ihn mit deinen bisherigen Ablesungen. Wirkt er unwahrscheinlich, fragt sie nach und schlägt oft den richtigen vor. Stimmt er doch, speicherst du ihn mit „Stimmt so, speichern“. Geprüft wird auf:

- viel mehr oder viel weniger Verbrauch als sonst
- vergessenes Komma und vertauschte Ziffern
- unveränderten Stand über eine Woche, obwohl sonst verbraucht wird
- mehr im Tank, als hineinpasst
- große Abweichung vom Vergleichssensor

Auffällige ältere Ablesungen sind in der Liste rot markiert. Ist der Stand kleiner als der vorige, speichert die App nur nach „Zähler wurde gewechselt“.

**Kontrollablesung:** Wähl beim Zähler einen Sensor zum Vergleich. Ab der zweiten Ablesung siehst du, wie stark er abweicht.

**Korrigierter Sensor:** Schalte ihn beim Zähler ein, wenn ein Sensor abweicht. Die App legt dann in Home Assistant einen zweiten Sensor an. Er zählt mit dem Original weiter, gleicht die gemessene Abweichung aus und stimmt nach jeder Ablesung wieder. Das Original bleibt unverändert. Im Energie-Dashboard kannst du den korrigierten Sensor auswählen.

<a name="topologie"></a>
### Verteilung im Haus

Manche Sensoren sitzen hinter anderen: Die Steckdose am Kühlschrank hängt am Stromkreis Küche, und der hängt am Hauptzähler. Zählt man alle zusammen, ist der Kühlschrank doppelt drin. Unter **Meine Zähler, Verteilung im Haus** legst du fest, welcher Zähler hinter welchem sitzt.

<a href="../ha_entity_report/app/static/hilfe/bilder/de/topologie.webp"><img src="../ha_entity_report/app/static/hilfe/bilder/de/topologie.webp" alt="Verteilung im Haus" width="640"></a>

- **Ausgangspunkt** sind die Einzelgeräte aus dem Energie-Dashboard von Home Assistant, auch mit ihrer Zuordnung zu übergeordneten Geräten.
- **Zuordnen:** Zieh einen Zähler auf den, hinter dem er sitzt. Am Handy hältst du ihn kurz gedrückt oder tippst auf das Listenzeichen.
- **Vorschläge:** Passen Name oder Bereich zu einem Stromkreis, schlägt die App die Zuordnung vor. Sie prüft vorher, ob die Messwerte dazu passen.
- **Verteilung:** Für eine Unterverteilung ohne eigenen Zähler legst du eine Verteilung an. Sie fasst alles dahinter zusammen.
- **Nicht einzeln gemessen** ist der Rest, den kein nachgelagerter Zähler erfasst.

Die Seite gibt es für Strom, Wasser und Gas. Die Zuordnung gilt auch für „Wer verbraucht was?“ und den Stromfresser-Bericht. Am Energie-Dashboard selbst ändert die App nichts.

<a name="zaehlerwerte"></a>
### Zählerauswertung

Unter **Meine Zähler, Zählerauswertung** stehen alle Zähler nebeneinander: die von Hand abgelesenen und die zugeordneten Messgeräte. Jede Karte zeigt den Verbrauch im gewählten Jahr, den Vergleich zum Vorjahr und die Monate als Säulen.

Darunter folgen der Verlauf je Monat oder Jahr und eine Tabelle mit Durchschnitt und höchstem Monat. Verglichen werden nur Monate, für die es in beiden Jahren Werte gibt. Liegt eine Ablesung über einen Monat zurück, erinnert dich die Seite daran.

<a name="fotos"></a>
### Stand per Foto ablesen

Tipp auf „Ablesen“ und dann auf „Foto“. Die App liest den Stand und trägt ihn ein. Gespeichert wird erst, wenn du ihn bestätigst.

- Geh nah heran und vermeide Spiegelungen.
- Trag die Zahl der Nachkommastellen ein, am Zähler sind sie meist rot.
- Ein älteres Bild aus der Mediathek bringt seinen Zeitpunkt mit.

**Als Nachweis:** Bestätigte Fotos liegen in Home Assistant unter Medien, auswertungen, Zaehlerfotos. Jeder Zähler hat dort einen Ordner und darin einen je Jahr. Datum, Uhrzeit und Stand stehen im Dateinamen, zum Beispiel `Gas_Keller/2026/2026-12-29_13-05_1234-567_m3.jpg`. Löschst du eine Ablesung oder den Zähler, sind auch die Fotos weg.

Von Haus aus liest die App das Foto selbst, ohne Internet. Unter „Fotoerkennung“ kannst du stattdessen einen KI-Dienst aus Home Assistant wählen. Dann geht das Foto dorthin, und es können Kosten entstehen.

<a name="vorrat"></a>
### Heizöl, Flüssiggas und Pellets

Hier trägst du ein, was noch da ist. Der Verbrauch ist die Abnahme zwischen zwei Ablesungen.

**Sensor im Tank?** Wähl ihn beim Zähler als Füllstandsensor. Die App trägt den Stand dann selbst ein und erkennt, wenn aufgefüllt wurde. Misst er Prozent, trag noch die Tankgröße ein. Den Preis der Lieferung ergänzt du von Hand.

Nach dem Tanken schaltest du „Wurde aufgefüllt“ ein und trägst ein:

- **Stand vor dem Auffüllen:** so viel war noch im Tank.
- **Menge:** Den Stand danach rechnet die App aus. Zeigt der Tank etwas anderes an, änderst du ihn.
- **Preis:** je 100 Liter, bei Pellets je Tonne. Oder du trägst den Rechnungsbetrag ein.

**Mischpreis:** Der Rest zählt zum alten Preis, die neue Menge zum neuen. Beispiel: 500 L zu 90 € und 3.000 L zu 110 € je 100 L ergeben 107,14 €. Mit dem Mischpreis rechnet die App ab dem Tag nach dem Tanken deine Heizkosten. Er geht dem Preis unter Einstellungen vor.

Bei der ersten Ablesung kannst du eintragen, wann du zuletzt getankt hast und was es gekostet hat. Damit der Tank in den Heizkosten zählt, tippst du beim Zähler auf „In die Auswertung übernehmen“.

<a name="kosten"></a>
### Kosten eintragen

Unter **Kosten** steht alles, was keinen Zähler hat: Grundsteuer, Versicherung, Müllabfuhr, Wartung.

<a href="../ha_entity_report/app/static/hilfe/bilder/de/kosten.webp"><img src="../ha_entity_report/app/static/hilfe/bilder/de/kosten.webp" alt="Erfasste Kosten" width="640"></a>

| Eintrag | So zählt er |
|---|---|
| Einmalig | an dem Tag, den du einträgst |
| Einmalig mit Enddatum | gleichmäßig auf den Zeitraum verteilt |
| Jeden Monat, jedes Quartal, jedes Jahr | gleichmäßig auf die Tage, bis zum Enddatum |

Alle Werte findest du im Designer unter „Erfasste Kosten“. Von dort ziehst du sie in Diagramme und Rechnungen.

<a name="maschinen"></a>
### Maschinen und Betrieb

Leg für jede Maschine, jedes Fahrzeug oder jeden Raum eine Kostenstelle an. Ordnest du einen Stromzähler zu, zählt der Strom mit dem Arbeitspreis zu den Kosten. Mit einem Zähler für Betriebsstunden siehst du auch die Kosten je Stunde.

Das Diagrammzeichen neben der Kostenstelle erstellt daraus einen Bericht.

## Berichte

<a name="erstellen"></a>
### Berichte erstellen

Unter **Bericht erstellen** gibt es drei Wege: aus einer Vorlage, aus Kapiteln oder frei entworfen. Darunter stehen deine Berichte zum Öffnen, Ändern und Löschen.

**Schnell exportieren** gibt eine fertige Auswertung als PDF oder Excel aus. Du wählst nur Bereiche, Zeitraum und Format. „Zählerstände“ erstellt einen Nachweis aller Stände an einem Tag.

**Ausführlich mit Detailseiten** ist eingeschaltet. Der Bericht erklärt dann auch, was hinter den Zahlen steckt:

| Kapitel | Inhalt |
|---|---|
| Das Wichtigste in Kürze | die Ergebnisse in wenigen Sätzen |
| Warum hat sich etwas geändert? | wie viel der Änderung an Preisen, Wetter und Verbrauch liegt |
| Jahre im Vergleich | derselbe Zeitraum in bis zu sechs Jahren |
| Kennwerte | Kosten je Tag, Person und m², Preis mit Grundpreis, CO₂ |
| Ausblick und Abschlag | Kosten im nächsten Jahr zu heutigen Preisen und ob der Abschlag reicht |
| Wochentage und auffällige Tage | für Strom und Wasser, dazu Grundlast, Stromfresser, Solaranlage und Wasser-Check |
| Gasverbrauch nach Außentemperatur | Tage mit ähnlichem Wetter, dieses Jahr und im Vorjahr |
| Messwerte | welche Tage fehlen |

Was sich mit deinen Messwerten nicht rechnen lässt, fehlt im Bericht. Das Wetter und CO₂ sind geschätzt. Die Seite für den Arbeitgeber bleibt unverändert, und ein Bericht nur für den Firmenwagen bekommt keine Detailseiten.

Schaltest du die Detailseiten aus, entsteht der kurze Bericht. In der Berichtsautomatik stellst du das für jeden Plan einzeln ein. Die Kapitel gibt es auch im Designer als Auswertung und zusammen in der Vorlage „Großer Energiebericht“.

<a name="archiv"></a>
### Berichtsarchiv

Jede fertige Datei steht im **Berichtsarchiv**, die neueste oben. Tipp eine an, dann blätterst du sie direkt durch: PDF Seite für Seite, Excel als Tabelle. Diagramme in Excel siehst du erst nach dem Öffnen der Datei.

Von hier lädst du Dateien herunter, teilst oder löschst sie. Mit „Auswählen“ löschst du mehrere auf einmal. Die Dateien liegen im Ordner `/media/auswertungen`.

<a name="dashboard"></a>
### Berichte auf dem Dashboard

Mit der Karte „HA Entity Report Card“ zeigst du jeden Bericht direkt auf einem Dashboard in Home Assistant. Sie ist ein eigenes Projekt: https://github.com/fol83/HA-Entity-Report-Card

1. Installiere die Karte einmalig, die Anleitung steht beim Projekt.
2. Öffne dein Dashboard, tippe auf „Bearbeiten“ und füge die Karte „HA Entity Report“ hinzu.
3. Wähl Bericht und Zeitraum. Auf Wunsch zeigt die Karte nur einzelne Teile oder lässt den Zeitraum umschalten.

**Das Haus aufs Dashboard:** Wähl als Bericht „Mein Zuhause“. Die Karte zeigt dein gezeichnetes Haus mit Kosten im Monat, Verbrauch, Ring und Balkendiagrammen, im dunklen Design bei Nacht. Unter „Nur diese Teile zeigen“ nimmst du zum Beispiel nur das Haus oder nur die Balken. Bei einem Monat stehen die Balken Tag für Tag. Der Bericht erscheint, sobald du die Fragen unter „Mein Zuhause“ beantwortet hast.

<a href="../ha_entity_report/app/static/hilfe/bilder/de/hauskarte.webp"><img src="../ha_entity_report/app/static/hilfe/bilder/de/hauskarte.webp" alt="Mein Zuhause als Karte auf dem Dashboard" width="640"></a>

Die Karte übernimmt Farben und Schrift deines Designs und lädt die Werte alle 15 Minuten neu.

**Wer sieht was?** Administratoren sehen alle Berichte. Für andere Benutzer gibst du sie unter „Berichte, Entity Report Card“ einzeln frei. Sie können nur ansehen, nichts ändern. Briefköpfe und Zählerfotos bleiben für sie verborgen. Gibst du „Mein Zuhause“ frei, sehen sie auch deine Wohnkosten.

<a name="designer"></a>
### Eigene Berichte entwerfen

Links stehen Bausteine und die Werte deiner Geräte, in der Mitte die Fläche, rechts die Einstellungen.

1. Einen Baustein auf die Fläche ziehen, zum Beispiel „Säulen“.
2. Ein Gerät oder einen einzelnen Wert auf die Fläche ziehen. Am Handy hältst du dafür kurz gedrückt, antippen geht auch.
3. Den Baustein antippen und rechts einstellen.

**Ganze Geräte ziehen:** Hat ein Gerät mehrere Werte, fragt die App, welchen du brauchst. Ziehst du danach ein weiteres Gerät in dasselbe Diagramm, nimmt sie von selbst den passenden Wert.

In der Geräteliste steht neben jeder Entität ihr aktueller Wert. Über „Filter“ grenzt du sie nach Bereich, Label und Integration ein.

Jede Änderung wird von selbst gespeichert. Oben stehen Rückgängig und Wiederholen.

Der Designer hat drei Schritte: **Bericht**, **PDF** und **Excel**. Für PDF und Excel schlägt die App immer ein passendes Layout vor. Es folgt deinem Bericht, bis du selbst etwas daran änderst. „Zurück zum Vorschlag“ stellt es wieder her.

**Hoch- oder Querformat** stellst du für jede PDF-Seite einzeln ein oder mit einem Tipp für alle.

Was du im Bericht änderst, kommt auch in PDF und Excel an. Was du dort selbst angepasst hast, bleibt stehen. „An den Bericht angleichen“ holt den Stand aus dem Bericht zurück.

| Taste | Wirkung |
|---|---|
| Strg + Z | rückgängig |
| Entf | Baustein löschen |
| Alt + Pfeil | Baustein verschieben |

**Löschen:** Der Papierkorb steht oben im geöffneten Bericht und in der Liste unter „Bericht erstellen“. Mit „Auswählen“ löschst du dort mehrere auf einmal. Direkt danach kannst du es rückgängig machen. Bereits erstellte Dateien bleiben im Berichtsarchiv.

**Zeichen im Menü:** Die App wählt es nach Name und Inhalt aus. Rechts unter „Zeichen im Menü“ nimmst du ein anderes.

<a name="rechnung"></a>
### Der Baustein Rechnung

Eine Rechnung besteht aus Positionen. Jede hat eine Menge und einen Preis:

- **Menge mal Preis:** Die Menge kommt aus einem Messwert oder ist fest.
- **Preis je Monat:** für Grundpreise, angefangene Monate zählen anteilig.
- **Fester Betrag** und **Prozent der Summe:** für Bonus, Rabatt oder Zuschlag.

Kommt der Preis aus „Einstellungen, Preise“ und ändert er sich im Zeitraum, entstehen zwei Zeilen. Vorauszahlungen zieht die App ab und nennt Nachzahlung oder Guthaben.

<a name="rechner"></a>
### Der Rechner

Mit dem Baustein „Rechner“ rechnest du mit deinen Entitäten, zum Beispiel `(Netzbezug − Ladestrom) × 0,32`.

1. Baustein auf die Fläche ziehen und rechts „Neue Berechnung“ wählen.
2. Entitäten aus der Liste in das Formelfeld ziehen oder antippen. Zwischen zwei Werten setzt die App von selbst ein Plus.
3. Zahlen, Rechenzeichen und Klammern über die Tasten oder die Tastatur eingeben.

Es gilt Punkt vor Strich, Klammern gehen vor. Das Ergebnis für den gewählten Zeitraum steht sofort darunter. Teile der Formel verschiebst du durch Ziehen, aus dem Feld gezogen sind sie weg.

Zähler gehen mit ihrem Verbrauch im Zeitraum ein, Messwerte wie Temperatur oder Leistung mit dem Mittelwert.

<a name="brief"></a>
### Anschreiben mit Briefkopf

Im Schritt „PDF“ setzt „Anschreiben voranstellen“ eine erste Seite vor den Bericht: Briefkopf, Text und Grußformel.

- Bis du eigene Adressen einträgst, stehen dort **Musteradressen**. Die App weist dich beim Export darauf hin.
- **Absender** stammt aus den Grunddaten, den **Empfänger** wählst du aus deinen Kontakten.
- Der Briefkopf folgt den Maßen der **DIN 5008**. Form B lässt oben mehr Platz, Form A mehr Platz für Text. Beide passen in Fensterumschläge.
- Links stehen Falzmarken und eine Lochmarke. Druck in Originalgröße, ohne „An Seite anpassen“.
- **Unterschrift:** In den Grunddaten kannst du sie zeichnen und in der Grußformel einschalten. Ob das genügt, entscheidet der Empfänger.

<a name="texte"></a>
### Textbausteine und Platzhalter

Im Baustein „Text“ fügt „Textbaustein einfügen“ einen fertigen Text ein. Eigene Texte speicherst du dort ebenfalls.

Wörter in geschweiften Klammern füllt die App aus, zum Beispiel `{zeitraum}`, `{empfaenger}` oder `{betrag}`. Die ganze Liste steht unter dem Textfeld.

**Verwende nur Sätze, die auf deinen Fall zutreffen.** Die Texte sind keine Steuer- oder Rechtsberatung.

<a name="excel"></a>
### Excel gestalten

Die App schlägt Blätter mit Übersicht, Einzelwerten und Vergleich vor. Du kannst alles ändern, Blätter ergänzen und Bausteine darauf ziehen. Nur in Excel gibt es Trendlinien, Datenbalken, Farbverläufe, Filter und Minidiagramme.

Diagramme und Summen sind echt. Du kannst also in Excel weiterrechnen.

<a name="vorlagen"></a>
### Vorlagen

Unter **Bericht erstellen, Aus einer Vorlage** findest du fertige Abrechnungen, zum Beispiel für Strom, Gas, Wasser, Mieter, Elektro- und Hybrid-Firmenwagen oder Wärmepumpe. Dazu kommen Berichte je Thema, etwa Amortisation, Speicher-Check, Heizungsbericht, Grundlast, Modernisierung oder Klima und Wärmepumpen. Reichen deine Messwerte für eine Vorlage nicht, steht sie unter „Dafür fehlt noch etwas“ mit dem Grund. Fehlt nur ein Gerät, wählst du es beim Anlegen aus.

Eigene Vorlagen speicherst du im Designer. Als Datei weitergegeben enthalten sie nur Platzhalter statt deiner Geräte, persönliche Angaben fehlen, solange du sie nicht ausdrücklich einschließt.

<a name="baukasten"></a>
### Bericht frei zusammenstellen

Unter **Bericht erstellen, Aus Kapiteln** baust du aus fertigen Kapiteln deinen eigenen Bericht.

1. Eine fertige Mischung antippen, zum Beispiel „Spar-Check“, oder die Kapitel einzeln wählen.
2. Die Reihenfolge mit den Pfeilen ändern.
3. Den Aufbau wählen, getrennt für PDF und Excel. Die Vorschau zeigt sofort das Ergebnis.
4. Namen eintragen und anlegen. Danach steht der Bericht im Menü.

| PDF | Excel |
|---|---|
| Kapitel für Kapitel | Ein Blatt je Kapitel |
| Fortlaufend | Alles auf einem Blatt |
| Kurzfassung | Nur Zahlen |
| Querformat | |
| Mit Anschreiben | |

Im Designer kannst du danach jeden Baustein ändern. Höchstens 60 Bausteine passen in einen Bericht.

<a name="geraete"></a>
### Stromfresser und Sensor-Check

**Stromfresser und Standby** zeigt je Gerät Verbrauch, Kosten und Dauerlast. Dauerlast ist, was ein Gerät auch in seinen ruhigsten Stunden zieht. Am besten klappt das, wenn deine Geräte im Energie-Dashboard unter „Einzelne Geräte“ stehen.

**Sensor-Check** prüft die Sensoren, mit denen die App rechnet: fehlende Tage, Sprünge, Stillstand, rückwärts zählende Werte und schwache Batterien. „Handeln“ heißt, dass deine Berichte dadurch falsch sein können.

<a name="mieter"></a>
### Nebenkosten auf Wohnungen verteilen

1. Unter **Einstellungen, Grunddaten, Haus und Wohnungen** alle Wohnungen eintragen, auch leere und selbst bewohnte. Dazu Wohnfläche, Personen und Vorauszahlung.
2. Unter **Kosten** die umlagefähigen Kosten des Jahres eintragen.
3. **Neue Auswertung, Nebenkosten für Mieter** starten und den Schlüssel wählen.
4. Beim Export „Alle, je eine Datei“ wählen. So entsteht für jede Wohnung eine Abrechnung.

Maßgeblich ist der Schlüssel aus dem Mietvertrag. Einzelne Positionen kannst du anders verteilen, zum Beispiel Müll nach Personen. Heizung und Warmwasser rechnest du nach der Heizkostenverordnung getrennt ab. Ein- und Auszüge mitten im Jahr rechnet die App nicht anteilig.

<a name="arbeitgeber"></a>
### Ladestrom beim Arbeitgeber abrechnen

Für Firmenwagen, die du auch privat nutzen darfst, kann der Arbeitgeber den Strom steuerfrei erstatten. Grundlage ist das Schreiben des Bundesfinanzministeriums vom 11.11.2025.

- **Eigener Zähler:** Die Menge muss ein gesonderter Zähler messen, zum Beispiel in der Wallbox oder im Fahrzeug.
- **Preis:** entweder dein Stromtarif mit anteiligem Grundpreis oder die Strompreispauschale, 2026 sind das 34 Cent je kWh.
- **Wahlrecht:** Die Wahl gilt für ein ganzes Kalenderjahr und für alle Firmenwagen.
- **Nachweis:** unveränderte Ladedaten, zum Beispiel Zählerfotos, Wallbox-Protokoll oder Auswertung des Fahrzeugs. Eine selbst erstellte Aufstellung allein reicht nicht.

**Neue Auswertung, Firmenwagen laden** baut Bericht und Anschreiben. Sprich vorher mit deinem Arbeitgeber ab, was er braucht.

## Einstellungen

<a name="grunddaten"></a>
### Grunddaten

Absender, Kontakte und Wohnungen trägst du einmal ein. Briefkopf, Texte und Verteilung greifen darauf zu. Änderst du etwas, gilt es ab sofort in allen Berichten.

<a name="messgeraete"></a>
### Messgeräte

Mit diesen Sensoren rechnen die Standardseiten. Am PC ziehst du ein Gerät auf den passenden Platz, am Handy tippst du den Platz an. Darunter steht der Verbrauch der letzten 30 Tage zur Kontrolle.

**Vorschläge:** Was dein Energie-Dashboard schon kennt, bietet die App von selbst an. Weitere Geräte sucht sie über den Namen. Prüfe die Vorschläge, bevor du sie übernimmst.

Überall, wo du ein Gerät auswählst, steht oben „Passt wahrscheinlich“. Darunter siehst du, warum: etwa weil es im Energie-Dashboard steht oder der Name passt. Die App warnt auch, wenn ein Wert nur je Tag zählt, gerade nicht erreichbar oder schon vergeben ist.

**Gartenwasser** zieht die App beim Abwasser ab. Das gilt nur, wenn dein Entsorger den Abzugszähler anerkennt.

<a name="preise"></a>
### Preise

- **Aktuelle Preise** gelten für alle Tage, zu denen nichts anderes hinterlegt ist.
- **Preisänderung vormerken:** Der neue Preis gilt ab dem Stichtag von selbst.
- **Frühere Preise:** Ohne sie rechnet die App auch alte Monate mit dem heutigen Preis.
- **Abschlag:** Damit siehst du, ob eine Nachzahlung droht.
- **Solaranlage:** Kosten, Förderung, Leistung und Einspeisevergütung, für die Amortisation.
- **Heizung:** Preise für Heizöl, Pellets, Fernwärme und einen eigenen Wärmepumpentarif.

Gibt es in Home Assistant passende Helfer, benutzt die App diese. Sonst speichert sie die Preise selbst.

<a name="automatik"></a>
### Berichte von selbst

Jeder Bericht kann einen eigenen Zeitplan haben. Tipp dafür oben auf die Uhr, am Handy zuerst auf die drei Punkte. Das geht in Auswertungen genauso wie in eigenen Berichten.

<a href="../ha_entity_report/app/static/hilfe/bilder/de/automatik.webp"><img src="../ha_entity_report/app/static/hilfe/bilder/de/automatik.webp" alt="Berichtsautomatik" width="640"></a>

- **Wie oft:** täglich, wöchentlich, monatlich, je Quartal, je Halbjahr oder jährlich, mit Tag und Uhrzeit
- **Welcher Zeitraum:** zum Beispiel der letzte volle Monat, das laufende Jahr oder die letzten 12 Monate
- **Format:** PDF, Excel oder beides, bei Nebenkosten auch für jede Wohnung eine eigene Datei

Unter **Berichte, Berichtsautomatik** stehen alle Pläne mit dem nächsten Termin. Dort änderst du sie, schaltest sie aus oder erstellst den Bericht sofort. Verpasst die App einen Termin, weil Home Assistant aus war, holt sie ihn nach. Auf Wunsch meldet sich Home Assistant, sobald ein Bericht fertig ist.

<a name="sprache"></a>
### Sprache

Die App folgt der Sprache von Home Assistant. Unter **Einstellungen, Einrichtung** stellst du sie fest ein, dazu getrennt die Sprache der Berichte. Im Designer kannst du die Sprache auch für einen einzelnen Bericht wählen, zum Beispiel für einen englischsprachigen Mieter.

## Daten und Sicherheit

<a name="daten"></a>
### Wo liegen die Daten?

| Was | Wo |
|---|---|
| Einstellungen, Grunddaten, Kosten, Entwürfe, Zeitpläne, Angaben zu Haus und Verteilung | im Datenordner der App |
| Fertige Berichte | `/media/auswertungen` |
| Zählerfotos | `/media/auswertungen/Zaehlerfotos` |
| Messwerte | in der Langzeitstatistik von Home Assistant |
| Verbrauch der Einzelzähler in abgeschlossenen Monaten | als Kopie im Datenordner, damit lange Zeiträume schnell laden |

Von selbst schickt die App nichts ins Internet. Ausnahmen gibt es nur, wenn du sie anstößt: ein KI-Dienst für die Fotoerkennung, die Suche nach einer Adresse und das Laden von Wetterdaten im Solarertragsrechner.

<a name="zugriff"></a>
### Wer darf was?

Die App ist nur nach Anmeldung in Home Assistant erreichbar und nur für Administratoren. Andere Benutzer sehen höchstens die Berichte, die du für das Dashboard freigibst. Einen eigenen Zugang von außen hat sie nicht.

<a name="sicherung"></a>
### Sichern und aktualisieren

Eine Sicherung von Home Assistant enthält die Daten der App, wenn du sie dabei auswählst. Nimm den Ordner „Medien“ dazu, dort liegen Berichte und Fotos.

Unter **Einstellungen, Einrichtung** lädst du außerdem alles, was du in der App angelegt hast, als eine Datei herunter und spielst es woanders wieder ein. So ziehst du in eine andere Installation um. Fotos und fertige Berichte sind nicht in der Datei, sie liegen im Medienordner. Laufen beim Umzug kurz beide Apps, trag in dieser Zeit keine Zählerstände ein. Die Datei enthält persönliche Angaben, gib sie nicht weiter.

Lies vor einem Update das Änderungsprotokoll und leg eine Sicherung an.

<a name="probleme"></a>
### Wenn etwas hakt

| Problem | Das hilft |
|---|---|
| Keine Messwerte | Unter „Messgeräte“ prüfen, ob der richtige Sensor gewählt ist. Er braucht eine Langzeitstatistik. |
| Ein Gerät fehlt in der Auswahl | Der Sensor braucht in Home Assistant eine Zustandsklasse, sonst entsteht keine Statistik. |
| Zähler lässt sich nicht anlegen | Die MQTT-Integration muss laufen. |
| Kosten sind null | Unter „Preise“ fehlt der Arbeitspreis. |
| Vergleich mit dem Vorjahr fehlt | Im Vorjahr gab es noch keine Messwerte. |
| Eine Seite lädt beim ersten Mal lange | Home Assistant rechnet die Messwerte erst zusammen. Danach geht es schnell, auch nach einem Neustart. |
| In der Verteilung wird etwas doppelt gezählt | Zieh den Zähler auf den, hinter dem er sitzt. |
| Eine Entität passt in keinen Bericht | Sie hat keine Langzeitstatistik. Die App bietet dir andere Werte desselben Geräts an. |
| Auf dem Brief stehen Musteradressen | Unter „Grunddaten“ den Absender eintragen und im Briefkopf den Empfänger wählen. |
| Kennzahlen von „Mein Zuhause“ fehlen | Die MQTT-Integration muss laufen. |
| „Klima und Wärmepumpen“ fehlt im Menü | Unter „Einstellungen, Einrichtung“ das Thema auswählen oder unter „Mein Zuhause“ ein Gerät angeben. |
| Der COP wirkt zu niedrig oder zu hoch | Prüf, ob der Stromsensor nur dieses Gerät misst und die Luft- und Wassertemperatur stimmen. Welche Angaben ungenau sind, steht gelb beim Gerät. |
| Ein Gerät zeigt keinen COP | Es fehlen Außentemperatur, Stromwerte oder Herstellerangaben. „Hilfe beim Ausfüllen“ führt dich durch. |
| Raumklima zeigt kein Lüften | Es muss erst ein ganzer Tag nach der Auswahl vergangen sein. |

Hilft das nicht, sieh in das Protokoll der App.

## Über dieses Projekt

<a name="hinweise"></a>
### Was du wissen solltest

- **Privates Hobbyprojekt:** Dahinter steht keine Firma. Es gibt keinen Kundendienst und keine zugesagten Updates.
- **Von KI geschrieben:** Der größte Teil des Codes, der Texte und der Übersetzungen stammt von einer KI. Die App wird getestet, aber niemand Unabhängiges hat ihre Sicherheit geprüft.
- **Ohne Gewähr:** Du nutzt die App auf eigene Verantwortung, soweit das Gesetz nichts anderes vorschreibt. Verbindlich sind die geeichten Zähler und die Rechnung deines Versorgers.
- **Keine Beratung:** Prüfe jede Abrechnung, bevor du sie verschickst. Steuer- und Mietrecht ändern sich. Frag im Zweifel Steuerberater, Finanzamt oder Mieterverein.
- **Kostenlos:** Die App hat keine Werbung und meldet nichts an den Entwickler.

<a name="datenschutz"></a>
### Datenschutz

Du betreibst die App selbst. Messwerte, Berichte und Fotos bleiben auf deinem Gerät. Nur wenn du für Zählerfotos einen KI-Dienst aus Home Assistant auswählst, geht das Foto an diesen Dienst. Suchst du im Solarertragsrechner eine Adresse, geht sie an OpenStreetMap. Lädst du dort oder im Versprechen-Check Wetterdaten, erfährt Open-Meteo den auf etwa einen Kilometer gerundeten Standort.

Berichte und Zählerfotos liegen im Medienordner und können persönliche Angaben enthalten. Rechnest du für Mieter ab, bist du für deren Daten verantwortlich.

<a name="lizenzen"></a>
### Lizenzen

HA Entity Report ist freie Software unter der GNU AGPL-3.0. Du darfst sie benutzen, verändern und weitergeben. Bietest du eine veränderte Fassung über ein Netz an, musst du deren Nutzern den Quellcode geben.

| Baustein | Wofür | Lizenz |
|---|---|---|
| aiohttp | Webserver | Apache-2.0 und MIT |
| ReportLab | PDF-Berichte | BSD-3-Clause |
| XlsxWriter | Excel-Berichte | BSD-2-Clause |
| pypdfium2 mit PDFium | Vorschau der Seiten | BSD-3-Clause und Apache-2.0 |
| Wetterdaten von Open-Meteo.com, Adressen von OpenStreetMap | Solarertrag, Versprechen-Check | CC BY 4.0 und ODbL |
| RapidOCR, ONNX Runtime | Zählerstand vom Foto lesen | Apache-2.0 und MIT |
| Liberation Fonts | Schrift in PDF-Berichten | SIL OFL 1.1 |

Genannte Marken wie Home Assistant oder Excel gehören ihren Inhabern. Es besteht keine Verbindung zu ihnen.
