# Architektur und Datenquellen

Stand: 16. November 2026. Bedienabläufe und Screenshots stehen in der [Bedienungsanleitung](user-guide.md), Sicherung und Migration in [Plus-Betrieb](plus-operations.md).

## 3MF-Druckvorprüfung

[Die lokale Vorprüfung](preflight.md) verwendet über `bridge/storage_actions.py` vollständig untersuchte Plattenmetadaten aus dem Cache und einen lesenden AMS-/Bestandssnapshot. Die separate Startprüfung mit Fingerabdruck und Einmalfreigabe erfolgt über `prepare_start`.

## Komponenten und Verbindungen

| Verbindung | Aufgabe |
|---|---|
| Drucker → Bridge, MQTT/TLS 8883 | Statusdeltas, Fortschritt, Restzeit, AMS-Schächte, aktive/angeforderte Schachtlage und Befehlsantworten |
| Bridge → Drucker, MQTT/TLS 8883 | Vollstatus anfordern, Licht schalten, geprüfte AMS-Metadaten setzen |
| Bridge → Drucker, FTPS 990 und passive Ports | Geslicte 3MF-Datei in den Arbeitsspeicher laden |
| Browser ↔ Bridge, HTTP 7913 | Ansichten, Live-Status und bestätigte Formulare |
| Bridge ↔ SQLite | Aufträge, Buchungspläne, Inventar, Bewegungen, Einstellungen und Sitzungsdaten |
| Bridge ↔ bestehendes Spoolman, optional HTTP REST | Externe Bestandsabfrage und Verbrauchsbuchung ausschließlich im Spoolman-Backend |
| Browser → Bridge → Kamera | Bedarfsgesteuerter unterstützter A1/P1-LAN-Stream |
| Bridge → Tapo-Hilfsprozess → P110 | Schalten und Messwerte; Isolation der nativen Gerätebibliothek |
| Bridge → SpoolmanDB | Öffentliche Produktvorlagen, serverseitig zwischengespeichert |

Der lokale Druckerzugriff benötigt private Zugangsdaten. Die Drucker-TLS-Verbindungen sind verschlüsselt; selbst signierte Zertifikate werden im implementierten Client nicht gegen eine vertrauenswürdige Zertifikatskette validiert. Der Betrieb setzt ein vertrauenswürdiges lokales Netz voraus. Für AMS-Schreiben sind auf der getesteten Firmware LAN-only und Entwicklermodus erforderlich.

## Module

| Modul | Verantwortung |
|---|---|
| `bridge.py` | MQTT-Ereignisse, Aufträge, Planung, Buchungsworker, Webrouten und Vorschauprüfung |
| `printer_telemetry.py` | Deltaerhaltung, Aktualität, Licht- und AMS-Bestätigung einschließlich Ablehnungen |
| `ams_control.py`, `ams_selection.py`, `pressure_advance.py` | Schachtschutz, bekannte Profile, Material-/Farbvergleich, Änderungsfingerabdruck |
| `ams_ui.py`, `device_visuals.py`, `ui.py` | Geprüfter Rollenablauf, eigene SVG-Gerätegrafiken und gemeinsame Oberfläche |
| `inventory_db.py`, `inventory_service.py` | Additives Schema, atomare Bestandsbewegungen und referenzgeschütztes Entfernen |
| `inventory_api.py`, `inventory_ui.py` | Produkt-/Rollenpflege, Korrekturen und verständliche Darstellung |
| `inventory_exchange.py`, `migrate_inventory.py` | Native Exporte/Wiederherstellung und kontrollierter Spoolman-Import |
| `materials.py`, `filament_catalog.py` | Gemeinsame Materialfamilien und optionale Katalogvorlagen |
| `devices.py`, `tapo_worker.py` | Kamera, Licht und isolierte Steckdosenaktionen |
| `auto_power.py` | Auftragsbezogene Abschaltung mit Wartezeit und mehrfacher Prüfung |

## Zwei getrennte Zuordnungsstufen

1. **AMS-Schacht → physische Bestandsrolle:** Welche konkrete Rolle liegt im Schacht? Die App-Rollenübernahme ist der normale Weg. Farbe und Familie allein identifizieren keine Rolle.
2. **Slicer-Filamentposition → AMS-Schacht:** Welches Filament des Druckauftrags verwendet welchen Schacht? Quellen sind ausdrückliche Benutzerbestätigung, Drucker-Mapping oder der exakte Farb-/Materialfamilienvergleich als Fallback.

Ein T0/T1 oder Filamentindex ist kein verbindlicher physischer AMS-Slot. Die beim Start gewählte Zuordnung kann von der Reihenfolge im Slicer abweichen. Die externe Spule wird ausdrücklich zugeordnet.

## AMS-Schreibtransaktion

```mermaid
flowchart TD
    Select["Rolle und Schacht wählen"] --> Preview["Vorschau: Material, Farbe, Rolle, bekanntes Profil"]
    Preview --> Confirm["Explizit bestätigen; zeitlich begrenztes Sitzungstoken"]
    Confirm --> Check["Fingerabdruck, alter Bestand und Schachtschutz erneut prüfen"]
    Check --> Same{"Druckerangaben passen bereits?"}
    Same -->|Ja| Bind["Nur diesen Schacht im Bestand binden"]
    Same -->|Nein| Send["Einmaliger MQTT-Befehl mit QoS 0 und begrenzter Sequenz"]
    Send --> Reply{"Material/Farbe und Drucksteuerung akzeptiert und neu bestätigt?"}
    Reply -->|Ja| Bind
    Reply -->|Nein oder unklar| Stop["Fehler anzeigen; keine automatische Wiederholung"]
```

Die Vorschau ist an Sitzung, Aktion, aktuelle Rolle, vorherige Bindung und relevante Schachtdaten gebunden und gilt 120 Sekunden. Einmalkennungen und gemeinsamer Schreiblock schützen gegen Wiederholung und parallele Überschreibung. Profile und Temperaturen werden aus frischen bekannten Druckerangaben derselben Familie übernommen, nicht erfunden.

Während RUNNING/PAUSE sind aktiver und angeforderter Schacht geschützt. Unbekannte oder veraltete Zustände sperren den Schreibweg. Andere eindeutig inaktive Schächte bleiben verfügbar. Ein relevanter Rollenwechsel setzt einen dauerhaften Prüfvermerk für den Auftrag. Erst eine ausdrückliche Zuordnungsprüfung hebt ihn auf; ursprüngliche Mengenmessungen werden dadurch nicht vorgetäuscht.

## Verbrauchsverarbeitung

Der MQTT-Callback erfasst Status und legt Worker-Aufträge an; er führt keine Downloads oder Bestandsbuchungen aus. Der Hintergrundworker lädt 3MF-Metadaten der ausgewählten Platte, speichert Bestandssnapshots und sammelt beobachtete Schächte. Während RUNNING erfolgt keine Abbuchung.

Nach normalem Ende werden Slicer-Grammwerte verwendet; bei Abbruch werden sie mit dem letzten Fortschritt multipliziert. Fehlende Metadaten oder Zuordnungen halten den gesamten Auftrag offen. Der Plan wird vor dem ersten Buchungsversuch eingefroren. Eine Wiederholung verteilt Mengen nicht neu und bucht bestätigte Positionen nicht erneut.

Die Planung verwendet Hundertstelgramm. Passende AMS-Rollen werden anhand Zuordnung, beobachteter Verwendung und gespeichertem Bestand eingeplant. Rechnerische Aufteilung auf mehrere Rollen oder passende Reserven wird als Schätzung gekennzeichnet. Reserven außerhalb des Druckers erfordern weiterhin exakten gepflegten Materialtyp und Farbwert; eine breite AMS-Familie macht keine Druckparameter austauschbar. Fehlender Bestand wird nicht durch erfundene physische Wechsel erklärt.

### Optionaler Flusszuschlag

Die globale Option wird bei der Erkennung eines neuen Druckauftrags in `settings` unter einem auftragsbezogenen Schlüssel festgeschrieben. Alte Aufträge ohne diesen Wert erhalten keinen rückwirkenden Zuschlag. Je positiver geplanter Slicer-Filamentposition kommen 200 Hundertstelgramm hinzu, bevor die Menge auf Rollen aufgeteilt wird. Der Zuschlag ist nicht pro Reservespule und nicht pro Farbwechsel. Separate gleichfarbige Slicer-Positionen bleiben getrennt.

Bei Abbruch ist nur der Grundverbrauch fortschrittsanteilig; der Zuschlag bleibt pro positiver Position volle 2 g. Bei null positivem Grundverbrauch entfällt er. Die Erklärung steht im Schätzungshinweis des Journals. Die Option ist standardmäßig aus und startet keine Kalibrierung. Frische Stage-8-Meldungen werden dauerhaft pro aktivem Auftrag gespeichert; ein separat eingefrorener Modus beschränkt den Zuschlag bei Bedarf auf diesen positiven Nachweis. `flow_cali` ist als Startparameter dokumentiert; daraus folgt keine bestätigte Statusbeobachtung bei einem fremd gestarteten Druck.

## Buchung nach Backend

### Internes Inventar

SQLite-Transaktionen aktualisieren Restbestand, `consumption_entries`, `inventory_movements` und den bisherigen Buchungsstatus zusammen. Eindeutige Operations- und Quellkennungen verhindern Doppelbuchungen. Bekannter unzureichender Bestand führt zu einer Ablehnung. Der Offline-Umschaltmarker schützt historische Aufträge vor erneuter Belastung. Es gibt keinen automatischen Rückfall auf Spoolman.

Neue Restbestände aus Verbrauch und Korrekturen werden auf zwei Nachkommastellen gerundet. Die Darstellung der AMS-Auswahl verwendet eine Nachkommastelle. Historische Buchungen werden nicht nachträglich gerundet oder neu geschrieben.

### Externes Spoolman

Die REST-Verbrauchs-API bietet hier keine anwendungsseitige Idempotenzkennung. Sichere Fehler vor einer Buchung können erneut geprüft werden; unklare Ergebnisse nach möglichem Schreiben werden UNKNOWN und nicht automatisch wiederholt. Der Plan bleibt erhalten. Die eingebauten Inventar-Editoren sind in dieser Betriebsart nicht schreibend aktiviert.

## Gemeinsames Journal und Historie

Die Anzeige vereinigt Verbrauchspositionen mit manuellen `inventory_movements` vom Typ adjustment. Das erzeugt keine zusätzlichen Verbrauchspositionen und keine doppelte Bewegung. Korrekturen zeigen Vorher/Nachher, Grund und gegebenenfalls Gesamt-/Leerspulengewicht. Datum und Uhrzeit werden gemeinsam dargestellt.

Archivieren erhält aktive Referenzen. „Aus Inventar entfernen“ setzt bei archivierten Rollen einen Entfernungszeitpunkt; die Rolle verschwindet aus operativen Ansichten, historische IDs und Buchungen bleiben bestehen. Aktuelle Schachtbindungen und offene Aufträge verhindern das Entfernen. Andere Rollen desselben Produkts sind unabhängig.

## Geräte und automatische Abschaltung

Lichtaktionen erfordern eine neue passende `lights_report`-Meldung. Erfolgreicher MQTT-Versand allein reicht nicht. Lichtstatus bestimmt nicht, ob ein Druck aktiv ist.

Manuelles Ausschalten setzt verbundenen Drucker und explizites IDLE/FINISH mit höchstens 30 Sekunden alten Daten voraus. Veraltete Daten werden neu angefordert; der Tapo-Prozess prüft unmittelbar vor dem Schalten erneut.

Die automatische Abschaltung ist eine zusätzliche, standardmäßig deaktivierte pro-Auftrag-Option. Sie wartet auf normales Ende, erfolgreich erledigte Buchung und mindestens 120/180 Sekunden Verzögerung. Eine neue Statusanforderung und eine finale Prüfung desselben Auftrags und der weiterhin aktivierten Option gehen dem Schalten voraus. Neuer Druck, Abbruch, unklarer Ausgang oder Neustart während des Schaltversuchs verhindern Wiederholungen. Sie kontrolliert keine Temperatur.

## Sicherungen und Prüfbarkeit

SQLite-Backup-API für eine konsistente laufende Kopie verwenden; laufende Hauptdatei nicht ohne WAL-/SHM-Beachtung kopieren. Vollbackup umfasst zusätzlich private Konfiguration, kompletten Quellstand, Containerdefinition und vorheriges Image. Testimport und Migration erfolgen nur mit separater Kopie und gestopptem produktivem Schreiber.

Native JSON-Exporte erhalten Inventarhistorie und relevante Auftragsprüfvermerke, aktivieren aber keine automatische Abschaltung beim Restore. Vollständige SQLite-Sicherungen enthalten auch Laufzeitzustände. Vor Freigabe nach Wiederherstellung offene Aufträge, Betriebsmodus und Abschaltoption prüfen.

[Hardwarestand und Tests](../DEPLOYMENT.md) · [Kommunikationsdiagramm](flows/communication.md) · [Verarbeitungsdiagramm](flows/processing.md).


## Dynamische Drucksteuerung

`extrusion_cali_get` liefert die gespeicherten Profile zur gemeldeten Düse. Die App erfindet weder Index noch K-Wert. `extrusion_cali_sel` wählt einen vorhandenen Index im exakten Filamentvorlagen-/Düsenkontext; Index -1 bezeichnet keine gespeicherte Profilauswahl. Für einen anderen bekannten Vorlagenkontext werden ausschließlich aktuelle bereits vom Drucker bekannte Material-/Temperaturangaben verwendet. Gespeicherte Profilauswahlen werden vor Vorschau und Übertragung frisch gelesen; Name, K-Wert, Index und Kontext sind Bestandteil des Vorschau-Fingerabdrucks.

Nach bestätigtem `ams_filament_setting` wird der Schachtschutz erneut geprüft, bevor `extrusion_cali_sel` gesendet wird. Die App verlangt dessen Befehlsantwort und einen neuen Schachtbericht mit passendem `cali_idx`, bei gespeichertem Profil auch passendem K-Wert. Alte passende Werte genügen nicht. Ein Teilergebnis verändert möglicherweise Drucker-Metadaten, wird aber nicht als vollständiger Erfolg oder als neue Bestandsbindung ausgegeben. Es wird kein Rücksetz-/Wiederholungsbefehl automatisch geraten.

### Vorschaubilder und Darstellung

Der FTPS-Vorschauleser verarbeitet ZIP-Lokalheader sequenziell, einschließlich Datenbeschreibungen für zunächst unbekannte Größen und ZIP64. Nach einem durch CRC und Größenangaben bestätigten PNG-/JPEG-Bild werden Daten- und Steuerverbindung geschlossen. So bleiben nachfolgende große G-Code-Einträge unübertragen; REST ist nicht erforderlich. Pro Versuch sind gelesener Archivanfang, entpackte Bytes, Bildgröße und Laufzeit begrenzt. Geänderte Dateiangaben verlangen weiter eine neue Auswahl. Das Ergebnis gelangt in den getrennten persistenten Bildcache. Inventar und Buchungsjournal werden nicht verändert.

Das gemeinsame Seitengerüst bietet einen hellen und einen dunklen Variablensatz. Die Präferenz wird ausschließlich im Browser gespeichert und vor dem ersten Seitenaufbau angewendet. Der Wechsel verändert nur die Darstellung, nicht Materialfarben, Druckerzustand oder Servereinstellungen.

### Geprüfter Druckstart und Metadaten

Ein einzelner Hintergrundleser lädt das gewählte begrenzte Druckarchiv in eine temporäre Datei, prüft Konfigurationen, reale Plattennummern und Filamentpositionen und verwirft das Archiv anschließend. Ein separater begrenzter Metadatencache speichert nur die ausgewerteten Daten und kleinen Plattenbilder. Die Startprüfung verknüpft Dateiauswahl, Druckplatte, Optionen, Düse und aktuelle AMS-/Bestandsbindungen über einen Fingerabdruck und ein einmaliges serverseitiges Token. Unmittelbar vor project_file werden Datei und Zustand erneut geprüft. AMS-Schreibsperre und persistenter Kurzzeitmarker verhindern parallele beziehungsweise wiederholte unklare Starts. Ein frischer passender Druckerstatus bestätigt den Beginn; reine Veröffentlichung des MQTT-Befehls genügt nicht.

Nach einer passenden positiven project_file-Rückmeldung werden die geprüfte Druckplatte, Grammwerte und bestätigte Zuordnung noch vor dem ersten Auftragsworker gespeichert. Dadurch ist für einen aus der App gestarteten Auftrag kein zweiter Archivdownload während des Druckbeginns nötig. Ohne passende Rückbestätigung bleiben die bisherigen sicheren Metadaten-/Zuordnungswege erhalten.

### Lokale Einstellungen, frühe Metadaten und Dateinamen

Private Gerätewerte werden außerhalb des Inventars in einer atomar geschriebenen 0600-Datei gespeichert. Die GUI benötigt dafür keine zusätzliche Anmeldung; bestehender optionaler Webschutz und CSRF-Prüfung gelten weiter. Eine Leerlauf-/Zugriffssperre schützt die Konfigurationsänderung. Der Dienst übernimmt sie bei einem kontrollierten Neustart; neue Druckstarts sind während einer ausstehenden Übernahme gesperrt. Infrastruktur- und Backendwerte sind nicht Teil dieser GUI-Konfiguration.

Ein begrenzter paralleler Archivleser kann bereits vor dem G-Code anhand geprüfter Projekt-/Platteneinträge einen vorläufigen Vorschlag liefern. Diese Daten entsperren keinen Start und werden nicht als Buchungsgrundlage übernommen. Die vollständige `slice_info.config` bleibt maßgeblich; eine fehlende Vorab-Erkennung lässt den bisherigen geprüften Vollimport unverändert weiterlaufen.

Umbenennen nutzt RNFR/RNTO innerhalb des bisherigen Speicherbereichs, mit erneuter Datei-/Leerlaufprüfung, Kollisionsprüfung und Kontrolle des Ergebnisses. Metadaten und Bilder werden dem neuen Dateifingerabdruck zugeordnet; eine separate Aliasliste verbindet historische Namen. Buchungs- und Inventardaten werden nicht umgeschrieben. Der alte interne Verbindungsstatus und seine periodischen, sonst ungenutzten Bestandsabfragen entfallen.


## Kosten-Snapshots und Auftragsenergie

Inventarschema 5 ergänzt `spools.price_weight_g`, drei Preissnapshot-Spalten in `consumption_entries` sowie `job_costs`. Die Preisübernahme erfolgt innerhalb derselben Transaktion wie Bestandsänderung, Bewegung und Verbrauchseintrag. Der idempotente Wiederholungspfad ändert den Snapshot nicht. Preise werden als Centbetrag, Kostenberechnungen mit Decimal und Ausgabe auf Cent geführt; unbekannte und fremdwährungsbasierte Werte ergeben keine behaupteten Eurokosten.

`print_costs.py` hält je Auftrag einen eingefrorenen Stromtarif, Beginn/Ende, kumulierte Energie, abgedeckte Dauer und den letzten Messpunkt. Der separate Messdienst verwendet denselben Tapo-Lesezugriff und dieselbe Sperre wie die Oberfläche; kein Netzwerkzugriff aus einer Inventartransaktion oder dem MQTT-Callback. Die Messung integriert frische, aufeinanderfolgende Leistungswerte mit begrenzten Abständen. Unterbrechungen löschen die Interpolationskontinuität. Geschlossene Messungen nehmen keine späteren Werte an. Kostenfehler werden von der Verbrauchsverarbeitung isoliert. Native Exporte enthalten die Snapshots und Messstände; Konfigurationsgeheimnisse bleiben ausgeschlossen.

Inventarschema 6 ergänzt `job_cost_estimates` für ausdrücklich beauftragte historische Referenzrechnungen. `historical_costs.backfill_history` arbeitet standardmäßig als Vorschau und schreibt bei explizitem `apply=True` ausschließlich diese Tabelle unter einer Schreibtransaktion. Quelle, Ersatzannahmen, Preis-/Energieergebnis und Erstellungszeit werden je Auftrag gespeichert; bestehende Verbrauchs- und Mess-Snapshots bleiben unverändert. Vollständig bewertete Aufträge, laufende Aufträge und Simulationen werden übersprungen. Die Präsentation bevorzugt vollständige Originalkosten und kennzeichnet eine alternativ verfügbare Rückrechnung ausdrücklich.


## Lokale 3D-Druckwegvorschau

`model_preview.py` liest begrenzt den G-Code der ausdrücklich gewählten Modellplatte und führt keine Befehle aus. Parser-Version 3 interpoliert IJK-/R-Bögen und filtert semantisch markierte Start-/Reinigungspfade, ohne den Maschinenzustand zurückzusetzen. Zusammenhängende Pfade gleicher Eigenschaften werden in begrenzten 2.048-Punkt-Blöcken mit Douglas-Peucker vereinfacht (maximal 0,035 mm zusätzliche Abweichung); getrennte Extrusionen, Eigenschaftenwechsel und Ecken bleiben erhalten. Geometriegrenzen führen zum Abbruch statt zum Auslassen von Konturen. Float32-Positionen, RGB-Farben, Breiten/Höhen und Rollen werden kompakt als Base64 übertragen. Grenzen: 1.250.000 Segmente, 192 MiB G-Code, fünf Millionen Zeilen, 180 Sekunden Aufbereitung, 64 MiB JSON. Kompatible Ergebnisse des Formats 3 werden weiterverwendet; die erweiterten Grenzen erzwingen keine Invalidierung bereits korrekter alter Vorschauen. Der komprimierte Geometriecache hält jetzt bis zu 50 Modelle / 128 MiB / 30 Tage.

`model_renderer.py` liefert einen gemeinsamen lokalen WebGL-Renderer für Vorschau und Druckdialog: instanzierte Extrusionskörper mit richtungsabhängiger Beleuchtung (achteckig, bei mehr als 300.000 Segmenten rechteckiger Querschnitt zur Entlastung der GPU), Linienfallback ohne ANGLE_instanced_arrays, feste Ansichten, Schichtregler und Vollbild. GPU-Ressourcen und Eventlistener werden beim Schließen freigegeben; Zeichnen wird pro Animationsframe gebündelt. `model_ui.py` verwaltet getrennte abbrechbare Dialogkontexte mit Generationsschutz gegen verspätete Antworten. Weder React, Three.js noch externe Dienste/CDNs sind erforderlich.

`/storage/model` verwendet den abbrechbaren Hintergrundleser mit eigenem Platten-/Cachekontext; sein Ergebnis kann keine Druckstart-Metadaten ersetzen. Nach vollständig geprüftem Transfer wird die Dateisystemsperre vor der CPU-Aufbereitung freigegeben. Abbruchprüfungen laufen auch während des Parsens; nur vollständige Ergebnisse gelangen in `storage_models`. Dieser Cache ist separat zeit-, anzahl- und größenbegrenzt, komprimiert und nicht Teil des nativen Inventarexports. Die Originaldatei wird nicht dauerhaft im App-Cache gehalten. Datenbank- und Inventarschema bleiben Version 6.

Abgeschlossene Hintergrundjobs halten keine großen Geometrieobjekte im Speicher. Der Fortschrittsabruf lädt das Ergebnis aus dem begrenzten komprimierten Cache; wurde dieser inzwischen geleert, fordert eine verständliche Meldung zum erneuten Laden auf.

### Wiederverwendung des Archivtransfers und Leerlaufprüfung

`archive_cache.py` hält ausschließlich vollständig übertragene, auf Größe/Dateiidentität und auswertbare Metadaten geprüfte Archive in einem privaten temporären Verzeichnis (Dateien 0600, Verzeichnis 0700). Schlüssel stammen aus dem Drucker-/Pfad-/Größen-/Datums-Kontext. Höchstens zwei Einträge / zusammen 128 MiB; feste TTL 300 Sekunden ab Ablage, timerbasierte Löschung auch ohne Folgeanfrage, LRU-Verdrängung bei Kapazitätsdruck. Ein bereits offener Leser darf seine lokale Kopie nach Verdrängung fertig lesen. Laufende Übertragung/Kopiervorgang kann zusätzlich eine temporäre Arbeitsdatei beanspruchen. Abbruch und Generationenprüfung verhindern das Wiederauffüllen nach expliziter Leerung. Abgebrochene oder unvollständig übertragene Dateien werden nicht abgelegt; Platzfehler beim optionalen Ablegen lassen die eigentliche Prüfung weiterlaufen.

Dateidetails und ausgewählte 3D-Platten nutzen diese lokale Kopie gemeinsam. Die Geometrie-/Metadatenprüfungen erfolgen weiterhin mit ihren eigenen Grenzen; bei einem direkten Modellaufruf werden die tatsächlich mitgeprüften Metadaten ebenfalls zwischengespeichert. Lokale Aufbereitung braucht keinen erneuten Zugriff auf den Drucker. Die Dateiprüfung unmittelbar vor einem echten Druckstart bleibt erhalten. Das Leeren der App-Vorschaudaten storniert laufende Hintergrundprüfungen und löscht die temporären Archive zusätzlich zum Bild-/Geometriecache.

Netzwerktransfers behalten die laufende Leerlaufprüfung. `storage_read_state` unterscheidet bekannte Aktivität und getrennte MQTT-Verbindung von fehlender frischer Bestätigung. Neue Transfers brauchen weiterhin die strenge frische Bestätigung. Für die Fortsetzung eines begonnenen Lesevorgangs bewertet `transfer_state` vorhandenes explizites IDLE/FINISH mit einer eigenen Obergrenze von 90 Sekunden, bestehender MQTT-Verbindung und ohne aktiven Datenbankauftrag. Damit wird die Abschaltfrist nicht auf einen langen Lesevorgang übertragen. Aktivität/Offline werden vor einer neuen Statusanfrage abgefangen. Jenseits des Lesefensters wird einmal erneut abgefragt; ohne Bestätigung endet der Transfer. Diese Wiederholung betrifft Dateilesevorgänge, nicht die Regeln für Tapo oder Druckstart. Der Browser zeigt den Wartezustand getrennt von Download und Geometrieaufbereitung.

Große Modell-JSON-Antworten (über 256 KiB) werden nur bei ausgehandeltem `Accept-Encoding: gzip` mit Stufe 1 komprimiert; `Vary: Accept-Encoding` und Ablehnung per `q=0` bleiben korrekt. Auch der persistente Geometriecache nutzt schnelle Kompression. Base64 wird im Browser ohne großes Zwischenarray decodiert; nach GPU-Upload halten Zeichenroutinen nur die Segmentzahl statt des gesamten Modellobjekts fest.

### Plattenbezogene Bildauswahl

`archive_preview.streamed_thumbnail` sammelt geprüfte Plattenbilder aus dem begrenzten ZIP-Anfang und stoppt vor dem ersten G-Code-Eintrag. Erst dessen Index bestimmt das passende Bild; eine generische Projektübersicht oder eine andere ungeslicte Platte darf es nicht ersetzen. Größere Plattenbilder werden bevorzugt, kleine dienen als Rückfall. Archive ohne G-Code behalten einen eindeutigen Bildfallback. `inspect_archive` ordnet neu geprüfte ausführbare Platten entsprechend ihrer G-Code-Reihenfolge im Archiv, damit Standardbild und Standard-3D-Platte zusammenpassen.

Nur die Bildidentität erhält `thumbnail_version=2`. Die allgemeine Metadaten-/Geometrieidentität bleibt unverändert. `matching_cached_image` kann das erste tatsächlich geprüfte Plattenbild aus vorhandenen Metadaten in den neuen Bildcache übernehmen, auch ohne neue Druckerübertragung. Versionierte Thumbnail-URLs verhindern die Wiederverwendung alter Browserbilder. Bildermigration und vorbereitete Testbilder betreffen ausschließlich den löschbaren Vorschau-Cache.

Die gemeinsame WebGL-Beleuchtung hebt dunkle Farben zur Formkontrolle an; ein Hinweis macht die Abweichung von exakten Filamentfarben sichtbar. Die Standardkamera blickt stärker von oben. Beide Dialoge verwenden denselben Fußleistenstil für „Schließen“, ohne Abbruch- oder Druckstartlogik zu verändern.

## Gemerkte Flusskalibrierung und visuelle Auswahl

Desktop (`ams_ui.py`) und PWA (`pwa/app.js`) verwenden dieselbe Combobox in `pwa/spool-picker.js` und gemeinsame bestehende AMS-Endpunkte. Browserlokal bleibt ausschließlich die Reihenfolge zuletzt erfolgreich verwendeter Rollen. Der Server verhindert versehentliche Doppelbindungen sowohl vor Freigabe als auch atomar während der Bestandsbindung.

`calibration_memory.py` speichert bestätigte Profilzuordnungen in vorhandenen nicht geheimen `settings`-Einträgen. Kontext ist die konkrete Produkt-ID, der Drucker und die Düse, bei fehlender Produkt-ID nur die physische Spule. Produkt-Signatur und Snapshot des Profils einschließlich Index, Filamentvorlage, Name, Düse und K-Wert werden vor automatischer Vorauswahl geprüft. `GET /api/ams/profile-choice` aktiviert nichts und kann veraltete Listen bei bestehender Verbindung lesend aktualisieren.

Der schreibende Ablauf bleibt Material-/Farbtransfer, neue Bestätigung, Kalibrierungsauswahl, neue Bestätigung und anschließend atomare Bestandsbindung inklusive Lernen. Fehlgeschlagene/abgebrochene Transfers und reine Bestandszuordnung lernen nichts. Manuelle Wahl ersetzt die Erinnerung nach Erfolg; Standard löscht sie. Kein Schemawechsel, keine neue Hardware und keine vollständige Slicerprofilsynchronisierung. Export/Restore und Betriebsbackup erfassen die vorhandenen Settings. [Funktions-/Prüfstand](current-state.md).

## Persistentes NAS-Archiv und Geräteautomatiken

`nas_archive.py` trennt Dateiliste/Metadaten, Transfer-/Verifikationsphasen, Restore und persistente Jobs von der Inventardatenbank. `nas_archive_ui.py` erweitert die bestehenden Desktop-/PWA-Speicheransichten. Eigenes Bind-Mount, Index und Originalbytes überleben Imagewechsel; Previewcache ist weiterhin löschbare Zwischenablage und kein Archiv. Streaming mit 64-KiB-Blöcken, zweite Quellhash-Prüfung, lokale SHA-Prüfung, atomare Veröffentlichung; Originallöschung nur als zusätzlicher Job. Restore verwendet neue Namen und vollständiges Rücklesen, ohne Druckstart.

`operation_gate.py` koordiniert eigene Datei-/Lichtoperationen mit allen Steckdosen-Schaltpfaden. `idle_power.py` verwendet monotone, nach Neustart neu beginnende Zeit und positive aktuelle Gerätebelege derselben MQTT-Verbindung; API-Aufrufe zählen nicht als Geräteaktivität. Fehlerlatch in vorhandenen Settings verhindert Wiederholungen unklarer Versuche auch nach Neustart. `auto_light.py` nutzt bestätigte serialisierte Lichtbefehle mit manueller Priorität. `printer_insights.py` interpretiert HMS/Phasen, keine neue MQTT-Verbindung; Kamera liest tatsächliche MJPEG-Frames und reconnectet begrenzt. Vollständige Regeln und technische Grenzen: [Archiv/Automatik](nas-archive.md). Als `nas-archive-20261129` produktiv, nach tatsächlicher Leerlauf-/FTPS-Freigabe; ursprüngliche Datenmounts/Netze/Ports erhalten und Archivmount ergänzt.

## Gemeinsame Drucker-/Archivansicht und Mehrfachauswahl

Die Speicherverwaltung bietet Drucker/NAS-Archiv/Beide mit gemeinsamer Suche, Liste/Kacheln, lokalen NAS-Details/Vorschaubild/3D und expliziten Quellenfarben/-texten. 1–50 markierte Dateien gemeinsam kopieren, zweistufig verschieben oder aus dem Archiv zurückübertragen; Mengenbestätigung und Teilergebnisse beachten. Der gemeinsame Löschdialog fragt ausdrücklich nach Drucker oder NAS-Archiv; nur der gewählte Speicherort wird gelöscht. Speicherortvergleich beruht auf Pfad/Name/Größe/Zeit, nicht auf erneutem Hash; Offline bleibt unbekannt. [Vollständige Bedienung, Architektur und Grenzen](nas-archive.md).

## Archividentität und reine G-Code-Vorschau · 30. November 2026

Identische Bytes werden im NAS-Archiv wiederverwendet. Vorhandene doppelte Kopien können nach Bestätigung/Hashprüfung auf eine Kopie reduziert werden. Drucker-/NAS-Tags erscheinen in jeder Ansicht, unbekannte Speicherorte bleiben gekennzeichnet. Druckcache-Dateien sind standardmäßig ausgeblendet und bewusst zuschaltbar. Reine G-Code-Dateien erhalten eine erzeugte PNG-Druckwegansicht und den vorhandenen interaktiven 3D-Betrachter; keine Befehlsausführung, keine gesicherten Material-/Profilangaben und kein Druckstart daraus. Der direkte Löschdialog zeigt Ziel, Namen, Anzahl und Fehler statt unbegrenztem Warten. [Details und Grenzen](nas-archive.md).

Wiederherstellung verwendet standardmäßig das Hauptverzeichnis. G-Code wird auch automatisch als Vorschau aufbereitet; erzeugte PNGs nutzen gefüllte Bahnkörper mit Breite und Schichthöhe entsprechend der 3D-Darstellung (unbekannte Maße angenähert). A1-Uploadabschluss und Vollverifikation sowie erfolgreiche reale Rückübertragung siehe [Archivleitfaden](nas-archive.md).

## Speicherbrowser und Hintergrundvorschau

Desktop und [/pwa/storage](pwa.md) teilen sich die [Quellenansicht](../bridge/storage_browser_ui.py) und die [Speicheraktionen](../bridge/storage_actions.py). Dateilisten, Cachetreffer und Vorschauaufträge sind getrennt. Die Hintergrundwarteschlange verarbeitet sichtbare Zeilen einzeln. Manuelle Aktionen pausieren die Warteschlange und warten nach einem Abbruch auf die Freigabe des aktiven automatischen Dateizugriffs. Der gemeinsame Zugriffsschutz gilt auch für Archivjobs und andere Sitzungen.

Die [Dateirouten und Quellprüfung](../bridge/printer_storage.py) berücksichtigen signierte Dateiauswahl und frischen Leerlauf vor einem Druckertransfer. Die [3MF-Schnellvorschau](../bridge/archive_preview.py) sucht das eingebettete Bild im begrenzten ZIP-Anfang. Bei G-Code verwendet der [WebGL-Renderer](../bridge/model_renderer.py) dieselben Druckwege und Bahnkörper für den interaktiven Betrachter und das exportierte PNG. Der [persistente Bildcache](../bridge/preview_cache.py) trennt Rendererversion und Dateiidentität je Quelle vom zeitlich begrenzten Geometriecache.

Der [Bereinigungsdienst](../bridge/bridge.py) ermittelt in der Regel täglich den vollständigen Bestand pro Quelle und lässt nicht bestätigte Bereiche unverändert. Der [Archivindex](../bridge/nas_archive.py) und die Archivdateien bleiben von der Bildcache-Bereinigung unabhängig. [Ablaufdiagramme](flows/processing.md#vorschau-von-druckerdateien-und-nas-archiven) · [Bedienung mit Screenshots](storage-browser.md)
