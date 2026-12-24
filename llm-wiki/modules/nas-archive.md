# NAS-Archiv und Druckerspeicher

[INDEX](../INDEX.md) · [Betrieb](../operations.md) · [Ausführliche Anleitung](../../docs/nas-archive.md)

Stand 2026-11-30. Bereitgestellt als `bambu-spoolman-plus:preview-priority-20261130` aus `549019b`. [Bedienung mit Screenshots](../../docs/storage-browser.md) · [Verarbeitungsdiagramme](../../docs/flows/processing.md#vorschau-von-druckerdateien-und-nas-archiven) · [Produktivnachweis](../PROJECT_STATE.md#2026-11-30--automatische-vorschau-ohne-seitensperre).

Quellen: [nas_archive.py](../../bridge/nas_archive.py) (`Archive`, `register_archive`), [nas_archive_ui.py](../../bridge/nas_archive_ui.py), [printer_storage](../../bridge/printer_storage.py), [operation_gate](../../bridge/operation_gate.py). Bestehender FTPS-Client, Zugriffssperre und signierte Quellauswahl werden wiederverwendet. Druck-/Bestands-/Kosten-/Profil-Erinnerungen bleiben getrennt.

Archivroot muss als eigener schreibbarer Bind-Mount vorliegen (`NAS_ARCHIVE_DIR`). Privater Hostpfad über `BRIDGE_ARCHIVE_DIR`; keine tatsächlichen Hostpfade dokumentieren. Archivindex `archive.sqlite3` und `<ID>.data` gemeinsam sichern. Keine fertigen Dateien aus `.partial` ableiten. Neustart markiert aktive Jobs als unterbrochen, ohne Fortsetzung/Löschung. Mögliche `.part`-Uploads anhand des gespeicherten Jobnamens bewusst prüfen.

API: `GET /api/storage/archive`, `POST /storage/archive/start`, `GET /api/storage/archive/job/<ID>`, `POST /storage/archive/cancel/<ID>`, `GET /storage/archive/download/<ID>`, `GET /api/storage/videos`. Schreiben nutzt vorhandene CSRF-/Sitzungsprüfung. Nur freigegebene Videoverzeichnisse, Druckquellen/-ziele `/`, `/cache`, `/model`; kein Upload fremder Browserdateien und kein automatischer Druckstart. Move erzeugt zuerst eine bestätigte Kopie; Entfernen verlangt einen weiteren bestätigten Job mit erneuter Hash-/Zustandsprüfung.

Transferjobs halten dieselbe FileLock über ihre gesamte Laufzeit; manuelle und beide automatischen Abschaltungen reservieren exklusiv die Gegenseite. Auch der Tapo-Hilfsprozess prüft unmittelbar vor Off den Elternprozess. Archivende setzt die Geräte-Leerlaufzählung zurück. Diese Sperre koordiniert eigene Prozesse, keine externen Studio-/FTP-Clients; zufällige Restore-Namen reduzieren deren Kollisionsrisiko. Keinen atomaren No-replace-FTP-Befehl behaupten.

## Direktdownloads vom Drucker · 2026-12-01

`GET /storage/download?file=…` akzeptiert eine signierte, höchstens 15 Minuten alte Dateiauswahl. `storage_download` prüft Quellpfad, erneute Listung, Leerlauf und Auftragsschutz und hält die gemeinsame FileLock bis zum Ende oder Abbruch des Streams. `download_chunks` hält den letzten Block zurück, bis Dateigröße und FTPS-Abschluss bestätigt sind. Der native Browserdownload übernimmt den Originalnamen auch bei Umlauten. Die Desktop-/PWA-Dateiliste zeigt den Link für `.3mf` und `.gcode`, der Timelapse-Bereich für `.avi` und `.mp4` in den konfigurierten Videoverzeichnissen. Beide Druckerlisten funktionieren für Downloads auch ohne Archivmount. [Downloadroute](../../bridge/printer_storage.py) · [Dateiliste](../../bridge/storage_browser_ui.py) · [Timelapse-Liste](../../bridge/nas_archive_ui.py) · [Bedienung](../../docs/storage-browser.md#originaldateien-herunterladen)

Archivdownloads nutzen weiterhin `GET /storage/archive/download/<ID>` mit Größen-/SHA-256-Prüfung. Das Dateihandle wird auch bei ungültigen Bereichsanfragen freigegeben. Archivierte MP4-Dateien lassen sich weiterhin per HTTP-Range ansehen. [Archivroute](../../bridge/nas_archive.py) · [Isolationstests](../../tests/test_printer_storage.py) · [Archivtests](../../tests/test_nas_archive.py)

### Timelapse-Player

`register_timelapse_player` startet über eine CSRF-geschützte POST-Route bis zu zwei temporäre Vorschauen. Druckerquellen verwenden denselben signierten, gesperrten FTPS-Leseweg wie der Direktdownload. `GrowingVideo` bedient MP4-Bytebereiche aus dem wachsenden Puffer; bei AVI konvertiert FFmpeg während des FTPS-Transfers in fragmentiertes H.264-MP4. Nach Abschluss verpackt `encode_local` den AVI-Stream ohne erneute Kodierung als separates, per HTTP-Range nutzbares MP4. Archiv-AVI behält die vollständige Größen- und SHA-256-Prüfung vor der Konvertierung; Archiv-MP4 bleibt unverändert. Der Dialog gibt beim Schließen die Vorschau frei; fertige Vorschauen verfallen nach 30 Minuten. [Player-API](../../bridge/timelapse_player.py) · [Gemeinsamer Dialog](../../bridge/nas_archive_ui.py) · [Containerabhängigkeit](../../bridge/Dockerfile) · [Bedienung](../../docs/storage-browser.md#timelapse-abspielen)

Am 01.12.2026 lokal geprüft: [pausierter synthetischer FTPS-Transfer](../../tests/test_printer_storage.py) liefert bei MP4 bereits HTTP 206 und bei AVI bereits MP4-Fragmente. Der isolierte NAS-Kandidat bestätigt frühe AVI-Fragmente und HTTP 206 nach Abschluss. [Produktiv bereitgestellt](../../DEPLOYMENT.md#aktueller-produktivstand--progressives-timelapse-streaming); Browser-Wiedergabe, Proxy und Hardwaretransfer sind für die Streaming-Änderung nicht live verifiziert.

Tests: [NAS-Archiv](../../tests/test_nas_archive.py), [Bridge-Schutz](../../tests/test_bridge.py), [Diagnose/Automatiken](../../tests/test_printer_insights.py), [Kamera-Reader](../../tests/test_camera_reconnect.py), [Browser](../../tests/ui/operations.cjs). Synthetischer 32-MiB-Videotransfer mit Python-Allokationspeak unter 4 MiB; kein realer NAS-/Drucker-Dateilöschtest. `/timelapse` wurde am Referenz-A1 lesend verifiziert und freigegeben; keine passende Aufnahme vorhanden. Die 3MF-Rückübertragung wurde später am Referenzgerät geprüft. Ein realer Video-Transfer bleibt offen.

2026-11-29, Erweiterung produktiv als `nas-browser-20261129` geprüft: gemeinsame Quellenreiter und farblich/textlich getrennte Drucker-/NAS-Zeilen, dieselben lokalen NAS-Details/Bilder/3D, bestätigte Stapelaktionen 1–50. Metadaten-Speicherortvergleich ist kein frischer Hashnachweis; unbekannte Druckerbestände bleiben unbekannt. [Bedienung und Prüfungen](../../docs/nas-archive.md), [gemeinsame Oberfläche](../../bridge/storage_browser_ui.py), [Stapeltest](../../tests/test_nas_archive.py). 345 lokale Tests, NAS 343 bestanden/2 Node-Tests lokal bestätigt; Produktivleseprüfung im Projektstand.

2026-11-30, produktiv als `storage-fix-20261130` aus Code `7c22587` bestätigt: Inhaltsdeduplizierung und explizite Altduplikat-Bereinigung, gemeinsame Speicherort-Tags, direkt modaler Löschdialog für Drucker oder NAS, ausgeblendeter Druckcache mit Schalter und reine G-Code-Druckweg-/PNG-Vorschau. Keine produktiven Löschtests. Quellen und Grenzen im [Archivleitfaden](../../docs/nas-archive.md), 354 Tests lokal, NAS 352 bestanden/2 Node-Tests lokal erfolgreich; tatsächliche rein lesende Betriebsprüfung im PROJECT_STATE.

2026-11-30: Wiederherstellungsziel standardmäßig **Hauptverzeichnis (`/`)**, gemeinsam für Einzel-/Mehrfachauswahl auf Desktop/PWA und bei fehlendem API-Ziel. Druckcache und Modelle bleiben bewusst wählbar. Kein automatischer Transfer.

Restore-Nachbesserung in Prüfung: neue Kontroll-/Datenverbindung für vollständige Uploadverifikation, eng begrenzte TLS-EOF-Auflösung ohne erneutes Senden und bereinigte konkrete Fehlerdiagnosen. G-Code-PNG mit gefüllten Breiten-/Höhenkörpern und eigenem Cacheversionswechsel. 357 Tests lokal bestanden; realer neuer Restore noch zu bestätigen.

2026-11-30: G-Code auch in automatische Vorschauen aufgenommen, Erzeugung seriell und abbrechbar; synthetischer Browsertest erwartet PNG vor dem ersten manuellen Detailaufruf.

2026-11-30 produktiv bestätigt: `restore-ftps-20261130`, Code `233b855`. Standard-Restoreziel Hauptverzeichnis, A1-TLS-Uploadabschluss und frische Vollverifikation; echte Wiederherstellung der betroffenen Nutzerdatei 1/1 mit 668.978 Bytes erfolgreich, kein Druck/Überschreiben. G-Code-PNG mit gefüllten Bahnbreiten/-höhen, automatische G-Code-Erzeugung und Abbruch. 359 lokale Tests, NAS 357 bestanden/2 Node-Tests lokal erfolgreich; Desktop/PWA geprüft. Native Daten und Archivoriginale erhalten, ein bestätigter Rootort ergänzt.

2026-11-30: Das G-Code-PNG wird mit dem [gemeinsamen WebGL-Renderer](../../bridge/model_renderer.py) aus dem ersten 3D-Bild erstellt. Desktop und PWA geprüft, inklusive pixelgleichem Vergleich am Desktop. 358 lokale Python-Tests bestanden.

Die Speicherübersicht in Desktop und PWA zeigt am Drucker die Summe der gefundenen Druckdateien in Hauptverzeichnis, Cache und Modellordner. Fehlende Verzeichnisse werden als Teilabgleich ausgewiesen. Der A1 liefert auf dem geprüften lokalen FTPS-Weg keine Kapazitätswerte (FEAT, SITE HELP, SITE DF und STAT / antworteten mit 502). Die eingetragene microSD-Nennkapazität (Vorgabe 32 GB) abzüglich der gefundenen Druckdateien ergibt eine ausdrücklich rechnerische Obergrenze. Weitere Dateien und die Formatierung sind im Wert nicht enthalten. Die Einstellung liegt unter **Einstellungen → Druckerspeicher**. Beim NAS zeigt die Übersicht Belegung, verfügbaren Platz und Gesamtgröße des Archivvolumes einschließlich anderer Daten auf dem Volume. Die Größe der registrierten Archivdateien wird separat ausgewiesen.

- G-Code-PNGs bleiben im gemeinsamen Vorschaucache über das Neuladen hinaus verfügbar. Desktop und PWA verwenden dieselben Cache-Einträge.

- Vorschaubild-Cache ohne Zeit- oder LRU-Verdrängung. Zyklische Bereinigung nur nach bestätigtem Dateibestand pro Quelle.

- Automatische Vorschaubilder blockieren Suche, Auswahl und Filter nicht mehr. Manuelle Speicheraktionen erhalten Vorrang vor der Vorschauwarteschlange.
