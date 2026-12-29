// Texte der geführten Touren. Auch werkzeug/doku.mjs liest sie, daher ohne Zugriff auf den Browser.
// geh: Seite, auf: Stelle, die hervorgehoben wird (die erste sichtbare zählt)
export const touren = (T) => Object.fromEntries(Object.entries({
  rundgang: ['Rundgang', 'Was wo steht, in einer Minute', [
    ['uebersicht', '.side, .adock', 'Das Menü folgt dem Ablauf: auswerten, erfassen, berichten, einstellen.'],
    ['uebersicht', '.zeit', 'Hier wählst du Monat, Jahr oder einen freien Zeitraum. Die Pfeile blättern.'],
    ['uebersicht', '.facts', 'Die wichtigsten Zahlen, mit dem Vergleich zum Vorjahr.'],
    ['uebersicht', 'main svg[role=img]', 'Tipp eine Säule an, um Einzelheiten zu sehen. Ein Tipp auf die Legende blendet eine Reihe aus.'],
    ['uebersicht', '.neuaus, .kopf [data-k=neu]', 'Über „Neue Auswertung“ führt dich ein Assistent zum fertigen Bericht.'],
    ['uebersicht', '.kopf [data-k=hilfe]', 'Das Fragezeichen gibt es auf jeder Seite. Es hilft genau dort weiter, wo du gerade bist.']]],
  zaehler: ['Zähler ablesen', 'Zähler ohne Sensor anlegen und ablesen', [
    ['zaehler', '#zaktion', 'Hier legst du einen Zähler an. Vorlagen füllen Einheit und Art für dich aus.'],
    ['zaehler', '.zkarte, main .panel', 'Jeder Zähler hat eine Karte. „Ablesen“ öffnet die Eingabe, auf Wunsch mit Foto.'],
    ['zaehler', '.zkarte, main .panel', 'Ab der zweiten Ablesung siehst du den Verbrauch. Home Assistant bekommt den Zähler als Gerät mit eigener Statistik.']]],
  kosten: ['Kosten eintragen', 'Rechnungen und laufende Kosten erfassen', [
    ['kosten', '#zaktion', 'Trag hier ein, was keinen Zähler hat, zum Beispiel Versicherung oder Müllabfuhr.'],
    ['kosten', 'main .panel', 'Wiederkehrende Kosten zählen gleichmäßig je Tag. So passen sie zu jedem Zeitraum.'],
    ['kosten', 'main', 'Mit Kostenstellen ordnest du Kosten einer Maschine, einem Fahrzeug oder einem Raum zu.']]],
  bericht: ['Der erste Bericht', 'Mit dem Assistenten zur fertigen Abrechnung', [
    ['neu', 'main', 'Wähl aus, was du auswerten willst. Der Assistent fragt danach nur das Nötigste ab.'],
    ['berichte', 'main .panel', 'Fertige Standardberichte erstellst du hier, als PDF, Excel oder beides.'],
    ['vorlagen', 'main', 'Vorlagen für typische Abrechnungen liegen hier. Eigene kannst du speichern und weitergeben.'],
    ['entwerfen', 'main', 'Hier stehen deine eigenen Berichte. Tipp auf einen, um ihn im Designer zu ändern.']]],
  einrichten: ['Einrichten', 'Messgeräte, Preise und Grunddaten', [
    ['quellen', 'main', 'Ordne zuerst die Messgeräte zu. Der Verbrauch der letzten 30 Tage hilft beim Prüfen.'],
    ['preise', 'main', 'Trag dann die Preise aus deiner letzten Rechnung ein. Neue Preise kannst du mit Stichtag vormerken.'],
    ['grunddaten', 'main', 'Absender, Kontakte und Wohnungen brauchst du nur einmal einzutragen. Anschreiben und Verteilung nutzen sie.'],
    ['automatik', 'main', 'Zum Schluss kannst du Berichte am Monatsanfang von selbst erstellen lassen.'],
    ['einrichtung', 'main', 'Hier siehst du, was noch fehlt. Du änderst, was du auswertest, und stellst die Sprache ein.']]],
}).map(([k, [name, info, l]]) => [k, { name: T(name), info: T(info), schritte: l.map(([geh, auf, text]) => ({ geh, auf, text: T(text) })) }]));
