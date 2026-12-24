# Speicherbrowser, NAS-Archiv und Vorschauen

Stand: 1. Dezember 2026. Die Screenshots vom 30. November zeigen die Anwendung mit einem simulierten Drucker, einer künstlichen Druckdatei und beispielhaften NAS-Werten. Auf Desktop öffnest du **Druckerspeicher**, in der PWA **Mehr → Druckerspeicher**. [Ausführliche Archivbedienung](nas-archive.md) · [Verarbeitungsdiagramme](flows/processing.md#vorschau-von-druckerdateien-und-nas-archiven)

![Desktop-Speicherbrowser mit Speicherplatzangaben, Quellen-Reitern und zwischengespeichertem G-Code-PNG](assets/current/storage-browser-desktop.png)

## Dateien finden und Speicherplatz einschätzen

1. **Drucker** zeigt das gewählte Verzeichnis. **NAS-Archiv** zeigt die archivierten Druckdateien. **Beide** führt bekannte Zuordnungen in einer Zeile mit beiden Quellen-Tags zusammen.
2. Suche nach Dateinamen und sortiere nach Name, Größe oder Datum. Die Option **Druckcache-Dateien anzeigen** blendet den Druckerordner `/cache` in die gemeinsame Ansicht ein. Die Auswahl eines Druckerverzeichnisses und die Ansicht als Liste oder Kacheln sind davon getrennt.
3. **Speicherorte abgleichen** liest die Druckerverzeichnisse. Die Tags beziehen sich auf bekannte Quellpfade und passende Dateiangaben. Ein Abgleich ist eine Momentaufnahme. Ein fehlgeschlagenes Verzeichnis bleibt unbestätigt. Für die Bestätigung eines Kopier- oder Wiederherstellungsauftrags vergleicht der Dienst zusätzlich SHA-256.

| Anzeige | Was der Wert bedeutet |
|---|---|
| Druckdateien | Summe der gefundenen `.gcode`- und `.3mf`-Dateien aus den abgefragten Druckerverzeichnissen. Bei ausgeblendetem Druckcache können dessen Dateien weiter in die Summe einfließen. |
| Nennkapazität | Auf der microSD aufgedruckte Größe in dezimalen GB. Unter **Einstellungen → Druckerspeicher** änderbar. Vorgabe für den A1 sind 32 GB. |
| Rechnerisch bis zu … frei | Nennkapazität abzüglich der gefundenen Druckdateien. Weitere Dateien und die Formatierung verringern den tatsächlich verfügbaren Platz gegebenenfalls. Der A1 beantwortete die geprüften FTPS-Kapazitätsabfragen mit Fehler 502. |
| NAS-Archivvolume | Belegung, verfügbarer und gesamter Speicher des Dateisystems, auf dem das Archiv liegt. Andere Daten auf demselben Volume zählen zur Volume-Belegung. Die registrierten Archivdateien stehen zusätzlich als eigene Summe darunter. |

![Einstellung für die microSD-Nennkapazität mit 32 GB als Vorgabe](assets/current/storage-card-settings.png)

## Originaldateien herunterladen

- **3D-Modelle und Druckdateien:** Tippe oder klicke in der Dateizeile auf **Herunterladen**. Der Browser speichert die vorhandene `.3mf` (einschließlich `.gcode.3mf`) oder `.gcode` mit ihrem Dateinamen.
- **Timelapse:** Wähle unter **Timelapse auf dem Drucker** ein freigegebenes Videoverzeichnis und **Videos lesen**. Neben der Aufnahme findest du **Herunterladen** für die ursprüngliche `.mp4` oder `.avi`.

Der Drucker muss für direkte Downloads im bestätigten Leerlauf sein. Der Browser lädt die Dateien über die App von der Speicherkarte, auch ohne NAS-Archiv. Archivierte Dateien können weiterhin bei ausgeschaltetem Drucker heruntergeladen werden.

## Timelapse abspielen

Wähle bei einer Aufnahme unter **Timelapse auf dem Drucker** oder **Archivierte Timelapse-Videos** die Aktion **Abspielen …**. Das Fenster bietet Wiedergabe, Pause und eine Zeitleiste. **Herunterladen** im Fenster speichert die Originaldatei.

Bei Videos von der Speicherkarte puffert der Player im bestätigten Leerlauf. MP4 liefert bereits gelesene Bereiche sofort; liegen die Metadaten am Dateiende, muss der Player darauf warten. AVI wandelt die Bridge beim Lesen in abspielbare MP4-Abschnitte um. Sobald die AVI-Vorschau fertig ist, lädt **Zeitsprünge aktivieren** dieselbe Vorschau mit vollständiger Zeitleiste an der aktuellen Position. Ist frühes AVI-Streaming im Browser nicht möglich, versucht der Player nach der Aufbereitung automatisch diese Variante. Fertige Vorschauen sind auch bei inzwischen ausgeschaltetem Drucker verfügbar. Für Videos aus dem NAS-Archiv bleibt der bestehende Ablauf unverändert. Das Schließen des Fensters gibt die temporäre Vorschau frei.

## Vorschaubilder und 3D-Druckwege

| Dateityp | Bildvorschau | Interaktive Ansicht |
|---|---|---|
| `.3mf` und `.gcode.3mf` | Eingebettetes Bild aus dem 3MF-Archiv. Der Leser sucht im begrenzten ZIP-Anfang nach einem passenden Bild. | Für geslicte Dateien mit lesbaren Druckwegen je Modellplatte. |
| Reines `.gcode` | PNG aus dem ersten Bild des WebGL-Druckweg-Betrachters. Die Bahnen verwenden dieselben Breiten, Schichthöhen und dieselbe Beleuchtung wie im interaktiven Bild. Fehlende Maße werden angenähert. | Über **Druckweg-Vorschau & 3D … → 3D-Druckwegvorschau laden**. Material, Druckerprofil und Druckfreigabe erfordern die vorgesehenen Daten und Prüfungen einer geslicten 3MF. |

![Gerenderte Werkzeugschale aus synthetischem G-Code im lokalen 3D-Betrachter](assets/current/storage-gcode-3d.png)

- **Automatisch laden:** Die Option ist anfangs aus. Aktiviere **Fehlende Bilder im sichtbaren Bereich automatisch laden**. Die Einstellung ist im Bereich **Vorschau- & Cache-Einstellungen** zu finden, sofern die Ansicht ihn einklappt. Sichtbare Dateien kommen einzeln an die Reihe. Ein fertiges Bild aktualisiert nur seine Zeile. Suche, Filter und Auswahl bleiben bedienbar.
- **Manuelle Aktion:** Aktualisieren, Details öffnen, Archivieren, Umbenennen oder Löschen haben Vorrang. Die laufende automatische Vorschau wird abgebrochen und gibt ihren Dateizugriff frei. Nach Abschluss der Aktion oder nach dem Schließen des Dialogs kann die Warteschlange wieder weiterlaufen. Die Drucker-Zugriffssperre schützt konkurrierende Dateizugriffe.
- **Nach dem Neuladen:** Das vorhandene Bild kommt aus dem gemeinsamen serverseitigen Cache. Das gilt auch beim Wechsel zwischen Desktop und PWA. Eine fehlende G-Code-Vorschau benötigt zur erstmaligen Erzeugung WebGL. Die PWA kann das fertig gespeicherte PNG anschließend wie ein gewöhnliches Bild anzeigen.

![PWA-Speicherbrowser mit Quellen-Tags und demselben serverseitig gespeicherten G-Code-Bild](assets/current/storage-browser-pwa.png)

## Aufbewahrung und Bereinigung

Der Schlüssel berücksichtigt Druckeridentität, Pfad, Größe, Änderungsangabe und Rendererversion. Bei Archivdateien enthält die Änderungsangabe den SHA-256-Wert. Wenn sich die erfasste Dateiidentität ändert, gilt das Bild als neu zu erzeugen. Ein Druckerersatz, den der Server unter exakt denselben Dateiangaben meldet, kann ein manuelles Leeren des Caches erfordern.

Bilder haben kein Ablaufdatum. Bei erfolgreichem Abgleich läuft der nächste Bereinigungslauf nach rund 24 Stunden. Ist eine Quelle nicht verfügbar oder der Drucker nicht im bestätigten Leerlauf, prüft der Dienst später erneut. Nach einem vollständig gelesenen Verzeichnis entfernt die Bereinigung Cache-Einträge für fehlende Dateien aus diesem Verzeichnis. Entsprechend gleicht sie das verfügbare NAS-Archiv mit dessen Index ab. Historische Einträge ohne zuordenbaren Pfad werden bei einem späteren Cache-Treffer der Quelle zugeordnet. Bis dahin bleiben sie erhalten.

**App-Vorschaudaten leeren …** leert nach Bestätigung den Bild- und 3D-Vorschaucache. Weitere technische Grenzen wie das Größenlimit pro Bild und der getrennte Geometriecache stehen im [Verarbeitungsfluss](flows/processing.md#tägliche-bereinigung-der-bildvorschau).

## Archivieren, wiederherstellen und löschen

- **Kopieren:** Die App liest die Druckerdatei, prüft Größe und SHA-256 und veröffentlicht die bestätigte Kopie im NAS-Archiv. Bei identischem Inhalt wird der vorhandene Archiveintrag wiederverwendet.
- **Verschieben:** Beginnt mit demselben Kopiervorgang. Erst nach der bestätigten Kopie wird das Entfernen der Originaldatei separat zur Bestätigung angeboten.
- **Wiederherstellen:** Wähle den Archiveintrag und das Ziel. Voreingestellt ist **Hauptverzeichnis**. Alternativ kannst du Druckcache oder Modellordner wählen. Die App überträgt zunächst unter einem temporären Namen, verifiziert den Inhalt und veröffentlicht die Datei unter einem eindeutigen Namen. Ein späterer Druckstart verwendet die vorhandene Druckvorprüfung.
- **Löschen:** Wähle Dateien und anschließend den gewünschten Speicherort. Der Bestätigungsdialog nennt die konkreten Dateien und den betroffenen Ort. [Stapel, Teilfehler und Löschen im Detail](nas-archive.md#stapel-teilfehler-und-löschen)

## Fehlersuche

| Beobachtung | Prüfung |
|---|---|
| Bild fehlt nach dem Neuladen | War die erste Erzeugung abgeschlossen, passt die erfasste Dateiidentität, wurde der App-Cache geleert? Bei G-Code gibt die Oberfläche einen Fehler aus, falls das PNG nicht dauerhaft gespeichert werden konnte. |
| Vorschau wartet oder bricht ab | Prüfe Leerlauf, laufende Archivaufträge und die Druckerverbindung. Bei einer manuellen Dateiaktion kann die automatische Vorschau neu eingeplant werden. |
| NAS-Datei sichtbar, Druckerstatus unbestätigt | Der Archivbestand ist weiter lokal verfügbar. Starte einen neuen Speicherortabgleich, sobald der Drucker erreichbar ist. |
| Freier Platz auf dem Drucker weicht ab | Prüfe die aufgedruckte microSD-Größe und berücksichtige Dateien außerhalb des Abgleichs und Dateisystem-Overhead. |

[Technische Quellen](architecture.md#speicherbrowser-und-hintergrundvorschau) · [Prüf- und Betriebsstand](../DEPLOYMENT.md) · [Herkunft der Screenshots](assets/current/README.md)
