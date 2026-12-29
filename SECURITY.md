# Sicherheit

**Bitte melde Sicherheitslücken nicht als öffentliches Issue.** Nutze stattdessen auf GitHub im Reiter „Security“ den Knopf „Report a vulnerability“.

Beschreibe kurz, was passiert und wie man es nachstellt. HA Entity Report ist ein Freizeitprojekt, eine feste Antwortzeit kann ich nicht zusagen. Unterstützt wird nur die neueste Version.

Der größte Teil des Codes stammt von einer KI. Er wird getestet, aber niemand Unabhängiges hat ihn auf Sicherheit geprüft. Hinweise sind deshalb besonders willkommen.

## Was die App schützt

- Sie ist nur nach Anmeldung in Home Assistant erreichbar. Bei jedem Aufruf prüft sie, ob der Benutzer Administrator ist. Einen eigenen Port öffnet sie nicht.
- Andere Benutzer können nur Berichte ansehen, die du für das Dashboard freigibst, ohne Briefköpfe und Zählerfotos. Ändern können sie nichts.
- Sie braucht keine Sonderrechte auf dem Gerät und läuft im geschützten Modus.
- Messwerte, Berichte und Fotos bleiben auf deinem Gerät. Nur wenn du für Zählerfotos einen KI-Dienst aus Home Assistant auswählst, geht das Foto an diesen Dienst.

## Was du selbst tun musst

- Home Assistant aktuell halten und Administratorkonten gut schützen
- Bedenken: Zeigt ein freigegebener Bericht eine Standardseite, können diese Benutzer auch die Kosten und Verbräuche anderer Zeiträume und Bereiche lesen.
- Bedenken: Berichte und Zählerfotos liegen im Medienordner. Wer dort Zugriff hat, kann sie sehen.
- Berichte, Zählernummern und Adressen nie in Fehlermeldungen hochladen

---

*English: Please report vulnerabilities privately through the “Security” tab, not as a public issue. This is a spare-time project; only the latest version is supported. Most of the code was written by an AI and has not been independently audited.*
