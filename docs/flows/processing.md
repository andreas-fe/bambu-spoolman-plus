# Verarbeitungsflow

```mermaid
flowchart TD
    Start["Druckstart erkennen"] --> Snapshot["Rollen, AMS, Bestand und Optionen festhalten"]
    Snapshot --> Track["3MF-Metadaten laden; Fortschritt und Slots verfolgen"]
    Track --> End{"Druckende"}
    End -->|"Normal"| Full["Slicer-Mengen"]
    End -->|"Abbruch"| Estimate["Mengen mal Fortschritt; Schätzung"]
    Full --> Check{"Metadaten und Zuordnung geklärt?"}
    Estimate --> Check
    Check -->|"Nein"| Wait["Auftrag wartet; nichts teilweise abbuchen"]
    Wait --> Check
    Check -->|"Ja"| Extra["Optional einmalig 2 g je positiver Filamentposition"]
    Extra --> Plan["Rollenaufteilung und Buchungsplan einfrieren"]
    Plan --> Mode{"Simulation?"}
    Mode -->|"Ja"| Dry["DRY_RUN; später nicht nachbuchen"]
    Mode -->|"Nein"| Backend{"Bestandssystem"}
    Backend -->|"Intern"| Atomic["Bestand, Bewegung und Journal atomar/idempotent"]
    Backend -->|"Spoolman"| API["REST-Buchung; unklare Antworten sperren"]
    Atomic --> Done["Bestätigt abgeschlossen"]
    API --> Done
    Done --> Off{"Abschaltung für diesen Auftrag aktiviert?"}
    Off -->|"Ja"| Delay["Normaler Abschluss, Verzögerung, neuer Leerlauf und finale Prüfung"]
    Delay --> Switch["Tapo einmalig ausschalten"]
```

Offene Prüfungen, neuer Druck und Abbruch verhindern die automatische Abschaltung. Das Diagramm fasst den Erfolgsweg zusammen; externe UNKNOWN-/RETRY-Zustände erläutert die [Architektur](../architecture.md). [Zur Übersicht](../../README.md).

## Vorschau von Druckerdateien und NAS-Archiven

```mermaid
flowchart TD
    List["Dateiliste mit signierter Auswahl lesen"] --> Has{"Passendes Bild im NAS-Cache?"}
    Has -->|"Ja"| Show["PNG oder eingebettetes Bild laden und Zeile anzeigen"]
    Has -->|"Nein"| Trigger{"Wie wird die Vorschau geöffnet?"}
    Trigger -->|"Automatisch"| Queue["Warteschlange startet im Leerlauf einen sichtbaren Eintrag"]
    Trigger -->|"Manuell"| Source
    Queue --> Source{"Dateiquelle"}
    Source -->|"Drucker"| FTP["Leerlauf prüfen und gemeinsamen FTPS-Dateizugriff reservieren"]
    Source -->|"NAS-Archiv"| Local["Archivdatei lokal lesen, Dateigröße und Prüfsumme prüfen"]
    FTP --> Kind{"Dateiformat"}
    Local --> Kind
    Kind -->|"3MF"| Embedded["Bild im begrenzten ZIP-Anfang suchen"]
    Kind -->|"G-Code"| Paths["Druckwege in einem Hintergrundauftrag aufbereiten"]
    Paths --> Render["Erstes Bild des WebGL-3D-Betrachters als PNG exportieren"]
    Embedded --> Save["Bild unter Dateiidentität im serverseitigen Cache ablegen"]
    Render --> Save
    Save --> Show

    Manual["Manuelle Dateiaktion"] --> Pause["Neue automatische Vorschauen pausieren"]
    Pause --> Cancel["Laufenden automatischen Abruf abbrechen und Freigabe abwarten"]
    Cancel --> Action["Manuelle Aktion mit den üblichen Dateiprüfungen ausführen"]
    Action --> Resume["Sichtbare fehlende Bilder später wieder einplanen"]
    Resume --> Queue
```

Die manuelle Aktion hat in derselben Oberfläche Vorrang. Die serverseitige Dateisperre schützt weiterhin auch Zugriffe aus anderen Sitzungen. Abbrüche betreffen automatische Vorschau-Aufträge in der eigenen Ansicht. Die ZIP-Schnellvorschau liest höchstens 8 MiB vom Archivanfang. Der serverseitige Bildcache akzeptiert Bilder bis 2 MiB. Für browserseitig gerenderte G-Code-PNGs ist der Upload auf 1 MiB Bilddaten begrenzt. Metadaten, temporäre Archivdownloads und 3D-Geometrien nutzen getrennte Caches mit eigenen Grenzen.

## Tägliche Bereinigung der Bildvorschau

```mermaid
flowchart TD
    Tick["Bereinigungslauf startet"] --> Scopes["Bekannte Cache-Quellen ermitteln"]
    Scopes --> Lock{"Gemeinsame Dateisperre frei?"}
    Lock -->|"Ja"| Which{"Druckerverzeichnis oder NAS-Archiv?"}
    Lock -->|"Nein"| Keep
    Which -->|"Drucker"| Idle{"Verbunden und bestätigter Leerlauf?"}
    Idle -->|"Ja"| List["Verzeichnis vollständig über FTPS lesen"]
    Idle -->|"Nein"| Keep["Bilder dieses Bereichs behalten und später erneut prüfen"]
    Which -->|"Archiv"| Archive["Verfügbaren Archivindex lesen"]
    List --> Valid{"Bestand erfolgreich bestätigt?"}
    Archive --> Valid
    Valid -->|"Nein"| Keep
    Valid -->|"Ja"| Missing{"Zugehörige Datei vorhanden?"}
    Missing -->|"Ja"| Retain["Bild behalten, unabhängig vom Alter"]
    Missing -->|"Nein"| Remove["Verwaistes Vorschaubild und Cache-Zuordnung löschen"]
```

Der Dienst gleicht Hauptverzeichnis, Druckcache, Modellordner und Archiv getrennt ab. Fehler in einer Quelle sind kein Löschsignal. Nach erfolgreichem Lauf wartet der Dienst rund 24 Stunden. Bei nicht bestätigtem Zugriff versucht er es nach rund fünf Minuten erneut. [Bedienung und Cache-Identität](../storage-browser.md#aufbewahrung-und-bereinigung)

## Kopieren, Verschieben und Wiederherstellen

```mermaid
flowchart LR
    Copy["Kopieren oder Verschieben bestätigt"] --> Read["Original über FTPS lesen"]
    Read --> Verify["Größe und SHA-256 des Originals und der NAS-Kopie prüfen"]
    Verify --> Store["Archivkopie veröffentlichen oder identischen Inhalt wiederverwenden"]
    Store --> Move{"Verschieben gewählt?"}
    Move -->|"Ja"| Confirm["Originalentfernung separat bestätigen und Quelle erneut prüfen"]
    Confirm --> Delete["Bestätigtes Druckeroriginal entfernen"]
    Move -->|"Nein"| Keep["Original behalten"]

    Restore["Wiederherstellung bestätigt"] --> Upload["Temporäre Datei übertragen"]
    Upload --> Check["Vollständig zurücklesen und SHA-256 vergleichen"]
    Check --> Publish["Unter eindeutigem Namen veröffentlichen"]
    Publish --> Final["Veröffentlichte Datei erneut lesen und den Zielort speichern"]
```

Fehler oder Abbruch stoppen die verbleibenden Schritte. Bereits bestätigte Teilergebnisse eines Stapels bleiben erhalten. [Archivierung und Wiederherstellung im Detail](../nas-archive.md)
