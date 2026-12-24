# NAS-Druckarchiv, Diagnose und Geräteautomatiken

Stand: 30. November 2026. Der jüngste dokumentierte Produktivstand ist `bambu-spoolman-plus:preview-priority-20261130` aus `549019b`. Die A1-Rückübertragung wurde im früheren Stand `restore-ftps-20261130` am Gerät verifiziert. [Speicherbrowser mit Screenshots](storage-browser.md) · [Dateitransfer als Flussdiagramm](flows/processing.md#kopieren-verschieben-und-wiederherstellen) · [Prüf- und Betriebsstand](../DEPLOYMENT.md).

## Bestehende Speicherverwaltung erweitern

Desktop `/storage` und mobile PWA `/pwa/storage` behalten Dateifilter, Sortierung, Bild-/3D-Vorschau, Druckplattenwahl, Filamentvorprüfung, Druckstart und Umbenennen. Das NAS-Archiv ergänzt dieselbe Ansicht, dieselben Sitzungs-/CSRF-Regeln und denselben FTPS-Client mit gemeinsamer Zugriffssperre. Es ist kein Ersatz für den Druckerspeicher und kein Spulen-/Inventararchiv.

### Gemeinsame Ansicht und Speicherortvergleich

Die Reiter **Drucker**, **NAS-Archiv** und **Beide** verwenden dieselbe Liste/Kachelansicht, Suche und Sortierung. In „Beide“ werden zusammengehörige Einträge anhand des bekannten Quellabgleichs zusammengeführt. Die Tags **Drucker** und **NAS-Archiv** erscheinen auch in den jeweiligen Einzelansichten; unbestätigter Druckerbestand wird ausdrücklich bezeichnet. Druckerzeilen sind blau und Archivzeilen grün hinterlegt; Quellenbeschriftung und Randmarkierung bleiben unabhängig von der Farbe verständlich. Archivdatum ersetzt dort die Druckerzeitangabe. Ursprünglicher Gerätepfad und zuletzt bestätigter Originalstatus bleiben sichtbar.

NAS-3MF nutzen denselben Vorschau-, Platten-, Metadaten- und interaktiven 3D-Leser. Sie werden lokal aus dem Archiv geprüft, auch bei ausgeschaltetem Drucker; kein FTPS-Download nötig. Dieselben Größen-/Modellgrenzen wie beim Druckerspeicher gelten. Ein direkter Druckstart aus dem NAS ist gesperrt: erst zurückübertragen und anschließend die vorhandene aktuelle Druck-/AMS-/Materialvorprüfung verwenden. Die Historie bleibt namensbasiert und beweist keine Identität gleichnamiger Dateien.

**Speicherorte abgleichen** liest die erlaubten Druckerverzeichnisse. „Auch im Archiv/auf Drucker“ bedeutet: gespeicherter Pfad, Name, Größe und Druckerzeitangabe passen; es erfolgt dabei **kein neuer Inhalts-/Hashvergleich**. Abweichende Versionen sind als ungeprüft markiert. Fehlgeschlagene/fehlende Verzeichnisse und Offline bleiben unbekannt. „Nur Archiv an bekannten Speicherorten“ schließt umbenannte oder extern verschobene Kopien nicht aus. Zeitpunkt sichtbar; Dateiaktionen invalidieren den Abgleich. Wiederhergestellte eindeutige Namen werden zusätzlich im Archivindex `printer_copies` gespeichert. Bereits vorhandene Archive funktionieren ohne Rückmigration weiter.

### Kopieren und Verschieben

1. Im Druckerspeicher das passende Verzeichnis öffnen und 1 bis 50 Dateien auswählen.
2. **Auswahl ins Archiv kopieren** erhält das Druckeroriginal. **Auswahl ins Archiv verschieben** führt zunächst dieselbe gesicherte Kopie aus.
3. Die Mengenbestätigung lesen. Den Hintergrundauftrag mit Dateizähler, Phase und gesamtem Bytefortschritt verfolgen. Schließen der Seite beendet keinen Serverauftrag. Nach erneutem Öffnen wird ein noch laufender Job wieder angezeigt.
4. Erst nach vollständigem Download, bestätigter Größe, erneutem Quellvergleich, vollständigem zweitem Quell-Hash und lokalem SHA-256-Vergleich wird die Datei atomar als fertiges Archiv veröffentlicht.
5. Zum Verschieben anschließend das Entfernen aller verifiziert archivierten Originale mit einer zweiten Mengenbestätigung ausdrücklich bestätigen. Alternativ im Reiter NAS-Archiv die gewünschten Einträge markieren und **Druckeroriginale der Archivauswahl entfernen** wählen. Archivhash, Originalhash, Quelle, Leerlauf und Auftragsabhängigkeiten werden erneut geprüft. Eine Kopie allein löst nie eine Löschung aus.

Quellgröße, Name, Verzeichnis und Druckerzeitangabe gehören zur signierten Auswahl. Identische Dateiinhalte werden nach vollständiger Größen-/SHA-256-Prüfung wiederverwendet, auch bei anderem Namen oder Ursprungsort. Unterschiedliche Inhalte gleichen Namens bleiben getrennte Versionen mit internen zufälligen IDs. Die ursprüngliche Bezeichnung bleibt in den Metadaten und im Downloadnamen erhalten. Das Archiv zeigt als Originalstatus den letzten bestätigten Vorgang, keine erfundene aktuelle Existenzprüfung.

### Wiederherstellen

Eine oder mehrere Druckdateien im Archiv markieren, Mengenbestätigung lesen, Ziel `/cache`, `/model` oder `/` bewusst festlegen und bestätigen. Zur Vermeidung von Kollisionen erhält sie einen neuen Namen mit `-archiv-<zufällige-ID>`; `.gcode.3mf` bleibt als vollständige Endung erhalten. Bestehende Druckerdateien bleiben erhalten. Ein temporärer `.part`-Upload wird vollständig zurückgelesen und auf SHA-256 geprüft, anschließend umbenannt und nochmals anhand der Liste, Größe und vollständigen Prüfsumme bestätigt. Erst dann ist der Auftrag erfolgreich und die normale Druckerliste wird neu geladen.

Eine wiederhergestellte `.gcode.3mf` ist bereits geslict. Trotzdem aktuelle AMS-Belegung, Material, Düse und Druckerprofil über die vorhandene Vorprüfung prüfen. Wiederherstellung löst keinen Druck und keine AMS-Änderung aus. Reine `.gcode`-Dateien können übertragen werden und bieten eine erzeugte Druckweg-Bild-/3D-Vorschau, jedoch keine geprüften 3MF-Platten-/Materialdaten.

Der FTP-Server bietet keine portable atomare „Umbenennen, aber niemals ersetzen“-Operation gegenüber anderen externen Clients. Die App serialisiert ihre eigenen Operationen, prüft Kollisionen und verwendet deshalb neue nicht vorhersagbare Namen statt des Originalnamens. Während eines Transfers keine konkurrierenden Uploads, Umbenennungen oder Löschungen über andere Programme durchführen. Die App kann fremde Clients und physische Bedienung nicht sperren.

### Stapel, Teilfehler und Löschen

Ein Stapel hält die gemeinsame Datei-/Stromsperre bis zum Ende, auch zwischen Dateien. Alle Quellen/Auftragsabhängigkeiten werden vor Beginn geprüft, jede einzelne Operation prüft unmittelbar erneut. Verarbeitung erfolgt nacheinander, nicht parallel. Bei Fehler/Abbruch stoppt der Rest; bestätigte Dateien bleiben erhalten, Anzahl und Fehler werden gezeigt. Keine automatische Wiederholung und kein Gesamtrollback bereits bestätigter Dateien. Verschieben bleibt immer Kopierphase plus getrennt bestätigte Entfernenphase. Ein Abbruch löst niemals selbst eine Löschung aus.

Die gemeinsame **Auswahl löschen** öffnet direkt einen Dialog mit Speicherortwahl **Vom Drucker** oder **Aus dem NAS-Archiv**, Namensliste, Anzahl und endgültiger Bestätigung. Nur der gewählte Ort wird gelöscht, der andere bleibt erhalten. Druckerdateien (1–50) verwenden unverändert die Leerlauf-/Auftrags-/Quellidentitätsprüfung; NAS-Dateien werden in dauerhaften Jobs ohne Druckerverbindung entfernt. Eine temporäre `.deleting`-Datei ermöglicht sichere Erkennung/Wiederherstellung eines abgebrochenen lokalen Löschvorgangs beim Neustart. Gemischte Auswahlen werden für die gewählte Quelle eindeutig aufgelistet; niemals stillschweigend beide Orte löschen. Umbenennen bleibt bewusst eine Einzeldateiaktion. Timelapse-Dateien besitzen ebenfalls Checkboxen mit gemeinsamem Kopieren/Verschieben.

### Timelapse

Vorhandene `.avi` und `.mp4` lassen sich archivieren oder über **Herunterladen** direkt im Browser speichern. Direkte Downloads sind im bestätigten Leerlauf auch ohne NAS-Archiv möglich. Der Browser speichert das Originalformat. Smooth Timelapse und Prime Tower bleiben Einstellungen in Bambu Studio. [Bedienung in Desktop und PWA](storage-browser.md#originaldateien-herunterladen)

**Abspielen …** öffnet den gemeinsamen Player. Druckeraufnahmen bis 1 GiB werden unter der bestehenden FTPS-Sperre gelesen. MP4 liefert bereits gepufferte HTTP-Bytebereiche; noch fehlende Bereiche warten auf FTPS. AVI wandelt FFmpeg bereits während des Lesens in einen fortlaufenden H.264-MP4-Stream um. Nach dem Transfer stellt die Bridge ohne erneute Kodierung eine per HTTP-Range nutzbare Version bereit. Archiv-AVI wird weiterhin vor der Umwandlung vollständig geprüft; Archiv-MP4 nutzt die bestehende, hashgeprüfte Wiedergaberoute. Der Browser gibt die Vorschau beim Schließen frei. Fertige Vorschauen laufen spätestens nach 30 Minuten ab. [Player bedienen](storage-browser.md#timelapse-abspielen)

Videopfade werden über `NAS_ARCHIVE_VIDEO_FOLDERS` erst nach tatsächlicher lesender Prüfung des konkreten Geräts freigegeben. Beispiel `/timelapse` ist **kein Nachweis**, dass dieser Pfad auf jedem A1 existiert. Ohne verifizierten Pfad bleibt die Videoliste gesperrt. Am Referenz-A1 wurden `/timelapse` und `/recorder` lesend gefunden. Für diese Funktion ist ausschließlich `/timelapse` freigegeben; aktuell waren dort keine passenden Aufnahmen vorhanden. Ein tatsächlicher Video-Transfer war deshalb kein Teil der Produktivprüfung.

Archivierte Videos können heruntergeladen werden; MP4 wird mit geeignetem MIME-Typ und HTTP-Range-Unterstützung für Browserwiedergabe angeboten. Wiedergabe hängt zusätzlich vom enthaltenen Codec/Browser ab. AVI wird im Original heruntergeladen. Videos werden nicht zurück auf den Drucker übertragen.

## Persistenz und Konfiguration

| Name | Bedeutung |
|---|---|
| `BRIDGE_ARCHIVE_DIR` | Bewusst vorbereitetes persistentes Verzeichnis auf dem Docker-Host; Compose bindet es getrennt von den bisherigen Daten nach `/app/archive` ein |
| `NAS_ARCHIVE_DIR` | Containerpfad des separaten Archivmounts; Compose setzt `/app/archive` |
| `NAS_ARCHIVE_VIDEO_FOLDERS` | Kommagetrennte, tatsächlich geprüfte einzelne Verzeichnisse; ohne Freigabe leer |
| `settings.idle_power_config` | Gewünschte Inaktivitätsabschaltung, aktiviert und 30 Minuten; wählbar 15/30/60 |
| `settings.auto_light_enabled` | Bewusst wählbare Lichtautomatik, standardmäßig aus |
| `settings.idle_power_attempt_latch` | Neustartfeste Sperre eines begonnenen, nicht sicher abgeschlossenen Leerlauf-Schaltversuchs |

Hostpfade ausschließlich privat konfigurieren. Die Anwendung akzeptiert kein fehlendes Verzeichnis, keinen fehlenden separaten Mount und keinen schreibgeschützten oder symbolisch umgeleiteten Archivpfad. Es werden keine freien Speicherwerte geraten.

Im Archiv liegen `archive.sqlite3` mit Metadaten/Jobs und `<ID>.data` mit den Originalbytes. `.partial`-Dateien sind niemals fertige Archivdateien. Metadaten und Dateien gemeinsam sichern; der Inventarexport ersetzt dieses Backup nicht. Persistenz ist unabhängig vom Containerimage und der Inventardatenbankmigration. Dateirechte des tatsächlichen Containerbenutzers am Mount prüfen. Keine Hostpfade per API veröffentlichen.

### Fehler, Abbruch und Neustart

Transfers verwenden 64-KiB-Blöcke und gedrosselte Fortschrittsaktualisierung. Größenänderung, abweichende Prüfsumme, fehlender Speicher, Offline/Aktivität oder verweigerter FTPS-Upload führen zu Fehler und keiner automatischen Löschung/Wiederholung. Abbruch wird beim nächsten Datenblock beziehungsweise der nächsten Sicherheitsprüfung wirksam; Netzwerk-Timeouts können die Reaktion verzögern.

Ein Prozessneustart markiert laufende Jobs als **unterbrochen**. Keine automatische Fortsetzung und kein automatisches Entfernen von Originalen. Bereits verifizierte Archive bleiben erhalten; nicht veröffentlichte NAS-Teildateien bleiben unsichtbar. Ein temporärer Uploadname wird im Job gespeichert. Nach Verbindungsfehler oder Absturz kann eine einzigartige `.part`-Datei auf dem Drucker verbleiben; ihre Bereinigung ist dann nicht sicher bestätigt und muss bewusst geprüft werden. Ein Fehler nach dem endgültigen Umbenennen kann ebenfalls eine bereits vorhandene vollständige Zieldatei hinterlassen: normale Dateiliste prüfen, nicht blind wiederholen.

Fehlerhafte/schreibgeschützte Mounts werden angezeigt. Falls auch das Persistieren eines Fehlerzustands scheitert, bleibt der aktuelle Fehler im Prozess sichtbar; beim Neustart gilt der letzte unvollständige Job als unterbrochen. Inventar, Aufträge, Kosten, Profil-Erinnerungen und Buchungsjournal werden durch Archivjobs nicht verändert.

## Diagnose und Druckphasen

HMS und `print_error` werden deltafest getrennt behandelt. Explizit leere HMS-Liste und `print_error=0` löschen nur den jeweiligen Teil. Bekannte Modulkennungen und Schweregrade stammen aus den Bambu-Studio-Feldern; unbekannte Ursachen werden nicht erfunden. Der Diagnose-Link enthält ausschließlich validierten Hexcode und verweist auf Bambu. Es wird keine zusätzliche Fehlerhistorientabelle mit jedem MQTT-Report beschrieben.

Korrektur gegenüber Draft #3: HMS-Modul 0x07 ist AMS, 0x08 Druckkopf; der Schweregrad kommt aus dem oberen Teil von **code**, nicht aus der Modulnummer in **attr**. Quellen: [DevHMS.cpp](https://github.com/bambulab/BambuStudio/blob/master/src/slic3r/GUI/DeviceCore/DevHMS.cpp), [DevHMS.h](https://github.com/bambulab/BambuStudio/blob/master/src/slic3r/GUI/DeviceCore/DevHMS.h). Druckphasen basieren auf `stg_cur`, mit neutraler unbekannter Phase und Zurücksetzen bei neuem Auftrag; Fortschritt und Restzeit bleiben erhalten. [Offizielle Phasenbezeichnungen](https://github.com/bambulab/BambuStudio/blob/master/src/slic3r/GUI/DeviceManager.cpp).

MQTT-Diagnose zeigt Verbindung, letzten gültigen Statusreport, Alter und Reconnects. Ein neuer Verbindungsaufbau verwirft alte Frischebelege; bloße Befehlsantworten bestätigen keinen aktuellen vollständigen Gerätezustand. Es bleibt genau die bestehende permanente MQTT-Verbindung mit bestehendem Heartbeat/Full-Status-Weg. Kamera nutzt den bestehenden LAN-Stream, liest tatsächliche MJPEG-Frames, erkennt EOF/Timeout und versucht höchstens fünf Wiederverbindungen mit 1/2/4/8/15 Sekunden Backoff. Erst 30 Sekunden kontinuierliche Bilder setzen die Fehlerzählung zurück. Manuelles Schließen, Seitenwechsel/Ausblenden stoppen Reader, Timer und weitere Versuche auf Desktop und PWA.

## Licht und Inaktivitätsabschaltung

Lichtautomatik: Bei erkanntem Druckbeginn einschalten, nach bestätigtem Druckende verzögert ausschalten. Manuelle Bedienung hat im laufenden Zyklus Vorrang. Automatik und manuelle Befehle nutzen dieselbe serialisierte Befehls-/Bestätigungsfunktion. Kein Erfolg allein durch MQTT-Versand; unklare/veraltete Zustände lösen keine automatische Lichtänderung aus. Option in Desktop-Einstellungen und PWA. Keine neue MQTT-Verbindung.

**Nutzerentscheidung:** Leerlaufabschaltung aktiviert, 30 Minuten, wählbar 15/30/60. Voraussetzung ist kontinuierlich bestätigter Geräte-Leerlauf bei `IDLE` oder `FINISH`, ohne aktiven Druck oder parallel aktivierte auftragsbezogene Automatik. Frische MQTT-Meldungen derselben Verbindung müssen null Heizsollwerte, inaktives AMS/RFID und eine ruhige Druckphase bestätigen. Eine ausstehende manuelle Filamentzuordnung bleibt im Journal und blockiert die Leerlaufabschaltung nicht. Andere ungeklärte Druckjobs und laufende Drucker-Dateizugriffe sperren sie weiterhin.

Druckstart, PREPARE/RUNNING/PAUSE, Aufheizen, Kalibrierung, AMS-Aktivität, relevante gemeldete Zustandswechsel und Dateioperationen setzen zurück oder sperren. PWA-Seitenaufrufe sind keine Geräteaktivität. Dateioperationen, Archivierung, Wiederherstellung und Licht-/Steckdosenaktionen nutzen eine gemeinsame Prozesssperre. Nach Transferende beginnt eine neue beobachtete Leerlaufzeit. Alle Abschaltwege berücksichtigen diese Sperre, auch bei geschlossener PWA. Der isolierte Tapo-Prozess prüft unmittelbar vor `off` den Elternprozess erneut; das kurzlebige Leerlauftoken wird als Header übertragen, nicht in URLs protokolliert.

Nach Neustart wird keine zuvor verstrichene Leerlaufzeit angerechnet. Ein unbestätigter Abschaltversuch bleibt auch nach Neustart gesperrt; Zustand prüfen und die Automatik bewusst erneut speichern. Die bestehende auftragsbezogene Abschaltung bleibt getrennt und wird nicht parallel ausgelöst. Es gibt **keinen** Zwang, reale Bett-/Düsentemperaturen auf Raumtemperatur abzukühlen; aktive oder unbekannte Heizsollwerte sperren dagegen.

Grenze: Nicht über MQTT gemeldete manuelle Bewegungen/Bedienhandlungen können nicht zuverlässig erkannt werden. Fehlende positive Belege werden deshalb nicht als Inaktivität interpretiert. Auf einem Gerät, das die erforderlichen Felder nicht zuverlässig meldet, muss die Abschaltung gesperrt bleiben; die Schutzlogik wird dafür nicht gelockert.

## Verifikation und Betriebsfreigabe

337 Python-Tests lokal unter Python 3.14.10; Syntaxprüfung der Python-Module und PWA-/Kamera-/Spulensuche-JavaScripts erfolgreich. Im isolierten Python-3.11-NAS-Testimage: 335 bestanden, zwei Node-Tests mangels Node übersprungen; beide Node-Prüfungen lokal erfolgreich. Synthetische FTPS-/MQTT-/Tapo-Komponenten, keine produktiven Datenmounts in der Testsuite. 32-MiB-Video mit weniger als 4 MiB gemessenem Python-Allokationspeak; verifizierte Kopie/Wiederherstellung, Abbruch, Manipulation, Konflikte, fehlender Speicher, Pfad-/Symlinkschutz, Header-/CSRF-Schutz und Neustart geprüft. Desktop-/Mobile-Browserprüfungen erfolgreich. Separates NAS-Testarchiv über Containerneustart inklusive Hash/Metadaten bestätigt.

Produktiv `bambu-spoolman-plus:nas-archive-20261129`, vollständiger Code aus `c292a34` per SHA-256 verglichen. Bisheriger Datenmount, drei Netze, Ports, interner Inventarmodus und Echtbetrieb erhalten; genau ein separater Archivmount ergänzt. Alle privaten Sicherungen einschließlich Altimage, finaler konsistenter Datensicherung, zweiter Kopie und Testrestore geprüft. Kein Schemawechsel und kein Rollback erforderlich.

Nach dem Einschalten durch den Betreiber wurden reale frische Werte IDLE, Null-Heizsollwerte und inaktiver AMS-/RFID-/Phasenzustand rein lesend verifiziert. Der dafür begrenzte Diagnoseclient wurde beendet; dauerhaft nutzt nur die bestehende Bridge-MQTT-Verbindung den Drucker. Produktiv: Health, Desktop/PWA, Inventar, Geräte-/Speicherseiten, Archiv-/Videoliste, Einstellungen und Assets erfolgreich. Ein echtes JPEG-Kamerabild empfangen und Stream geschlossen, ohne Speicherung/Lichtaktion.

Die aktivierte 30-Minuten-Abschaltung wurde als Countdown beobachtet, nicht durch ein echtes Off getestet. Lichtautomatik bleibt standardmäßig aus und bewusst wählbar. Gegenüber finalem Backup sind Bestand, Bindungen, Profil-Erinnerungen, Journal, Kosten und bisherige Einstellungen unverändert; nur die ausdrücklich gewünschten Idle-Konfigurations-/Latch-Einträge kamen hinzu. Tunnel/MCP bleibt beendet. Kein realer Druck-, AMS-, Licht-, Tapo-, Upload- oder Originaldatei-Löschtest.

Noch notwendige manuelle Funktionsnachweise bei Bedarf: reale FTPS-Rückübertragung einer ausdrücklich geeigneten Testdatei, Video-Kopie bei vorhandener Aufnahme, kompletter Licht-/Leerlaufabschaltzyklus und reale Smartphone-Bildschirmtastatur/Screenreader. Sie ersetzen nicht die bestandenen synthetischen Prüfungen und wurden nicht durch automatische Testbefehle erzwungen.

Rollback: bisherigen Quellstand, Image und private Compose-/Umgebungskonfiguration wieder einsetzen. Aktuelle Inventardaten und neue Archivdateien nicht überschreiben oder löschen. Archivverzeichnis inklusive Index erhalten, auch wenn das alte Image es nicht darstellt. Vorhandene Backups sind geschützt und kein Bestandteil des Git-Repositories.

## Erweiterungsprüfung 2026-11-29 · Mehrfachauswahl und gemeinsame Ansicht

Lokal 345 isolierte Python-Tests bestanden; neue Fälle prüfen Stapelkopie/Move/Remove/Restore, Gesamtauswahlprüfung, Teilfehler, Abbruch, Interlock, mehrere Versionen desselben Ursprungs, Mehrfachlöschen sowie lokale NAS-Metadaten/Vorschau/3D ohne FTPS. Synthetische Chromium-Prüfung auf 1440×1000 und 390×844 bestätigt Mehrfachkopie/-wiederherstellung/-löschung, zweistufiges Mehrfachverschieben, Quellenreiter/-farben/-abgleich, lokale 3D-/Bildansicht, Videos und keinen horizontalen Überlauf. Keine produktive Datei für diese Tests gelöscht oder übertragen. Produktiv als `nas-browser-20261129` gesund bestätigt; vollständiger Quellstand per SHA-256, unveränderte native Bestandsdaten und alle erhaltenen Archivbytes verifiziert. NAS Python 3.11: 343 bestanden, zwei Node-Tests dort übersprungen und lokal bestanden. Bestehende NAS-3MF lokal auf Metadaten/Platten geprüft, Speicherortabgleich lesend erfolgreich; keine produktive Dateiübertragung/-löschung.

## Korrekturen 2026-11-30 · Identität, Löschdialog und G-Code

Wiederholte Kopien desselben Inhalts erzeugen keine weitere Archivdatei. Der vorhandene Archivhash wird vor Wiederverwendung vollständig gegen die gespeicherten Bytes geprüft; eine beschädigte Kopie führt zum Fehler. Alle neuen Quellorte werden zugeordnet. Beim Verschieben bleibt die Löschfreigabe an die tatsächlich gewählten signierten Quellpfade gebunden – nicht nur an die wiederverwendete Archiv-ID.

Schon vorhandene doppelte Kopien werden in der Liste als ein Modell zusammengefasst und bleiben zunächst erhalten. **Doppelte Archivkopien bereinigen** verlangt eine ausdrückliche Bestätigung, prüft alle Inhalte vollständig, übernimmt bekannte Quellorte und erhält genau eine Kopie. Bei abweichendem Hash keine Bereinigung. Keine automatische Entfernung alter Nutzerdateien beim Update.

**Druckcache-Dateien anzeigen** ist beim Öffnen aus. Die explizite Wahl des Ordners Druckcache schaltet dessen Anzeige ein. Archivdateien bleiben sichtbar, auch wenn sie ursprünglich aus dem Cache stammen. Vorschau-/Cache-Einstellungen sind auf Desktop und PWA zunächst eingeklappt.

Reine `.gcode` erhalten einen begrenzten, asynchronen **Druckweg-Vorschau & 3D**-Leser. Die vorhandene 3MF-Geometrieauswertung wird ohne Ausführen von Befehlen wiederverwendet. Desktop und PWA erzeugen das PNG direkt aus dem ersten Bild des 3D-Betrachters. Kamera, Beleuchtung, Tiefentest und Werkzeugbahnen verwenden denselben WebGL-Code. Nach dem ersten Rendern speichert die App das PNG im gemeinsamen serverseitigen Vorschaubild-Cache. Desktop und PWA laden das gespeicherte Bild nach dem Neuladen. Der Cache verwendet die Dateiidentität, für NAS-Archive einschließlich Prüfsumme, sowie dieselbe Aufbewahrung wie für 3MF-Bilder. Bilder laufen nicht altersbedingt ab. Die tägliche Bereinigung entfernt nur Bilder, deren Datei in einer erfolgreich gelesenen Quelle fehlt. Der Befehl zum Leeren des App-Vorschaucaches entfernt auch G-Code-PNGs. Fehlende Angaben zu Bahnbreite oder Schichthöhe bleiben angenähert. Die interaktive Ansicht behält die bestehenden Kontur-/Segment-/Zeitgrenzen. Material/Farbe/Profil sind unbekannt, Linienbreiten angenähert. Keine Druckfreigabe oder vollständige Materialprüfung aus diesen Daten. Dateien ohne darstellbare Extrusion oder mit unzulässigen Koordinaten/Einheiten werden abgelehnt. Grenze 128 MiB, temporäre Dateien statt vollständiger RAM-Kopie; lokale NAS-G-Code-Dateien benötigen keine Druckerverbindung.

Quellen: [Inhaltsidentität und Löschjobs](../bridge/nas_archive.py), [gemeinsame Tags/Dialog](../bridge/storage_browser_ui.py), [G-Code-Vorschau](../bridge/gcode_preview.py). Prüf-/Deploymentstand im aktuellen Projektstand; frühere Prüfzahlen bleiben historisch.

Produktivprüfung dieser Korrektur: 354 isolierte Tests lokal, NAS Python 3.11 352 bestanden/2 Node-Tests lokal erfolgreich. Desktop/PWA mit Cachefilter, Deduplizierung, Move-Quellbindung, sofortigem Orts-Löschdialog/Fehlerbehandlung und mobilem G-Code-PNG/3D geprüft. Hauptcontainer gesund; alle nativen Daten/Einstellungen und vorhandenen Archivdatensätze/Bytes unverändert, vollständige Quellen per SHA bestätigt. Keine produktive Lösch-/Upload-Aktion. Bisherige Abschalt-Fehlversuchssperre bewusst erhalten; Details im Betriebsnachweis.

2026-11-30: Wiederherstellungsziel standardmäßig **Hauptverzeichnis (`/`)**, gemeinsam für Einzel-/Mehrfachauswahl auf Desktop/PWA und bei fehlendem API-Ziel. Druckcache und Modelle bleiben bewusst wählbar. Kein automatischer Transfer.

Restore-Korrektur bestätigt (2026-11-30): Hauptverzeichnis `/` als Standardziel. Nach beendetem Upload neue FTPS-Verbindung für vollständiges Rücklesen und Veröffentlichung. Ein unklarer FTPS-/TLS-Abschluss wird ausschließlich dann durch Lesen aufgelöst, wenn alle Bytes an den Socket übergeben wurden; kein erneuter STOR. Frühere Fehler bleiben Fehler. Ohne vollständige Größen-/SHA-Prüfung keine Umbenennung/Erfolgsmeldung. Diagnosen nennen Phase, Fehlerklasse und bereinigten FTPS-/TLS-Code statt Zugangsdaten. Fehlgeschlagene Root-Restores mit altem Code sind historisch nachgewiesen; der neue A1-Adapter hat die konkret betroffene Nutzerdatei mit 668.978 Bytes vollständig geprüft wiederhergestellt.

Automatische Vorschauen berücksichtigen auch reine G-Code-Dateien. Die asynchrone Erzeugung erfolgt nacheinander, ohne Dialogöffnung. Abschalten der Automatik oder Seitenwechsel fordert den Abbruch der laufenden Aufbereitung an; keine permanente Zusatzverbindung.

A1-Uploadadapter: verschlüsselte Daten werden in begrenzten Blöcken gesendet, der Datenkanal anschließend ohne wartendes TLS-`unwrap()` geschlossen, danach die finale FTP-Antwort mit eigenem Flush-Zeitlimit gelesen. Datenstillstand maximal 120 Sekunden pro blockierendem Socketaufruf, Abschlussantwort maximal 60 Sekunden; Abbruch kann bis zum Sockettimeout verzögert sein. Nach vollständigem Senden bleibt immer die neue vollständige Rücklese-/SHA-Prüfung maßgeblich. Keine wiederholte STOR-Anfrage bei unklarer Bestätigung. Hintergrund: [A1-Uploadpfad im Bambuddy-Quellcode](https://github.com/maziggy/bambuddy/blob/main/backend/app/services/bambu_ftp.py#L1098), anschließend an unserer Referenzhardware mit vollständigem Rücklesen/SHA erfolgreich geprüft.

Aktueller Prüfstand: 359 Tests lokal, NAS Python 3.11 357 bestanden/2 Node-Tests lokal erfolgreich. Root-Standard, automatische G-Code-PNG-Erzeugung und gefüllte Bahnquerschnitte auf Desktop/PWA geprüft. Tatsächlicher geschützter Restore 1/1 vollständig bestätigt; keine Überschreibung, kein Druckstart, Archiv-/Inventaroriginale erhalten. [Betriebsnachweis](../llm-wiki/operations.md#root-restore-und-g-code-vorschauen-produktiv).

Die Speicherübersicht in Desktop und PWA zeigt am Drucker die Summe der gefundenen Druckdateien in Hauptverzeichnis, Cache und Modellordner. Fehlende Verzeichnisse werden als Teilabgleich ausgewiesen. Der A1 liefert auf dem geprüften lokalen FTPS-Weg keine Kapazitätswerte (FEAT, SITE HELP, SITE DF und STAT / antworteten mit 502). Unter **Einstellungen → Druckerspeicher** lässt sich die auf der microSD aufgedruckte Nennkapazität in dezimalen GB einstellen. Vorgabe für den A1 sind 32 GB. Die Speicheransicht zeigt rechnerisch bis zu Nennkapazität abzüglich der gefundenen Druckdateien. Weitere Dateien und Dateisystem-Overhead können den tatsächlichen freien Platz verringern. Beim NAS zeigt die Übersicht Belegung, verfügbaren Platz und Gesamtgröße des Archivvolumes einschließlich anderer Daten auf dem Volume. Die Größe der registrierten Archivdateien wird separat ausgewiesen.
