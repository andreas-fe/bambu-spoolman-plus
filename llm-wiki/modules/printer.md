# Drucker und Speicher

[INDEX](../INDEX.md) · [Architektur](../ARCHITECTURE.md) · [Projektstand](../PROJECT_STATE.md)

Stand: 2026-11-18, Codeabgleich des uncommitteten Arbeitsbaums.

[Bridge](../../bridge/bridge.py): MQTT-Verarbeitung, Auftragsplanung und Worker. [PrinterTelemetry](../../bridge/printer_telemetry.py) bewahrt Statusdeltas und prüft Aktualität sowie Bestätigungen. Fehlender Status ist kein bestätigter Leerlauf.

Zuordnungs- und Buchungskorrektur, lokal geprüft am 24.12.2026: Eine Tray-ID ohne Material-/Farbwerte bedeutet keine bestätigte Entnahme. `tray_exist_bits` ist die explizite Belegungsquelle. Für den Job-Snapshot werden spätere vollständige Daten nur bei passender Belegungsinformation ergänzt. Wenn eine AMS-Farbe keinem gespeicherten Slotbestand zugeordnet ist, kann `plan_consumption` eine einzelne aktive Bestandsrolle mit exakt passendem Material/Farbcode verwenden. Doppelte Treffer, bekannte Nullbestände und bereits anderswo gebundene Rollen werden nicht automatisch gewählt. Ein SQLite-`locked`/`busy` beim ergänzenden AMS-Fingerabdruck wird protokolliert, ohne die restliche MQTT-Nachricht und insbesondere `FINISH` abzubrechen. Die Übersicht zur manuellen Auftragszuordnung zeigt nur offene `UNMAPPED`-Positionen. Für diese Fälle lässt sich jede aktive Bestandsspule direkt jobbezogen wählen, unabhängig von der aktuellen AMS-Belegung. Es wird keine globale AMS-Zuordnung geändert. 380 lokale Tests bestanden. Noch nicht auf Hardware verifiziert.

[printer_storage](../../bridge/printer_storage.py) kapselt FTPS und Zugriffssperren; [storage_ui](../../bridge/storage_ui.py) liefert die Speicheroberfläche. [archive_preview](../../bridge/archive_preview.py), [storage_metadata](../../bridge/storage_metadata.py) und [metadata_draft](../../bridge/metadata_draft.py) unterscheiden vorläufige Daten und vollständig geprüfte Platteninformationen. [print_start.prepare_start](../../bridge/print_start.py) prüft die Startauswahl; Vorschaubild oder 3D-Cache ersetzt keine Startfreigabe.

[preview_cache](../../bridge/preview_cache.py), [archive_cache](../../bridge/archive_cache.py) und [model_preview](../../bridge/model_preview.py) haben unterschiedliche Aufgaben. [model_renderer](../../bridge/model_renderer.py) rendert Druckbahnen; keine CAD-Geometrie. Aktueller Bildfix ist im [Anwendungs-Changelog](../../CHANGELOG.md) berichtet.

Seit 2026-11-25 im lokalen Arbeitsbaum und auf dem NAS bereitgestellt: [Vorprüfung](../../bridge/preflight.py) für geslicte Platten mit bekanntem Material, Farbe und Restbestand. [Speicheraktionen](../../bridge/storage_actions.py) verwenden vollständig geprüfte, gecachte Dateimetadaten für Desktop und PWA. Sie liefert eine Simulation vor der getrennten Startfreigabe.

Prüfanker: [Telemetrietests](../../tests/test_printer_telemetry.py), [Speichertests](../../tests/test_printer_storage.py), [Druckstarttests](../../tests/test_print_start.py), [Archivtests](../../tests/test_archive_preview.py). Hardwarestand nicht in dieser Runde bestätigt. Siehe [AMS](ams.md).

Deploymentprüfung 2026-11-25: 301 lokale Tests, isolierter NAS-Kandidat mit verlustfreiem Testrestore, produktive HTTP-Routen und MCP-Schutzprüfungen erfolgreich. Native Daten unverändert. Keine Hardwareaktion oder neue visuelle Browserprüfung. KI-Schaltfreigabe mangels Web-Anmeldung gesperrt; bestehender HTTPS-Zugang nicht erreichbar. Details: [Betrieb](../operations.md#bereitstellung-des-mcp-stands).


Produktiver Rückbau 2026-11-28: vollständiger lokaler Bridge-Stand als `bambu-spoolman-plus:local-only-20261128` auf NAS bereitgestellt und per SHA-256 bestätigt. Gemeinsame lokale 3MF-Vorprüfung, Desktop/PWA, MQTT-/FTPS-Optimierungen und lokale Tapo-Steuerung erhalten; Assistenzrouten fehlen. Hauptcontainer gesund, Tunnel-Client und MCP-Adapter beendet, aktive MCP-Variablen entfernt. 295 lokale Tests erneut bestanden, isolierter NAS-Testrestore und künstlicher Vorprüfungs-Cachefall erfolgreich; produktive Seiten und native Daten geprüft. Drucker offline: echte MQTT-/FTPS-Verbindung nicht bestätigt, keine Geräteaktionen. [Aktueller Betriebsnachweis](../operations.md#rückbau-der-chatgpt-anbindung).

## OctoPrint-Quellvergleich · Draft 2026-11-29

Neues eigenständiges Lesemodul [printer_insights](../../bridge/printer_insights.py): `STAGE_NAMES` für bereits erfassten `stg_cur`, vorsichtige HMS-Kodierung und Link zur Bambu-Diagnose (keine ungeprüften Fehlerursachen behaupten), `MQTTDiagnostics` mit Verbindung/Report/Reconnect. [PrinterTelemetry](../../bridge/printer_telemetry.py) ergänzt Temperaturwerte und deltafeste Fehler/Phasen. [Bridge](../../bridge/bridge.py) stellt die Informationen über `/api/status` bereit. Vergleichscode: OctoPrint-BambuConnector / BambuBoard mit BPM, aber keine AGPL-Codeübernahme, kein OctoPrint-Backend. Entwurf ungetestet am A1, nicht deployt.

## Produktive Erweiterung vom 29. November 2026

HMS aus `printer_insights` korrekt nach Modul/Schweregrad interpretiert (Bambu-Studio-Quelle); Phasen und MQTT-Diagnose deltafest. Reconnect verwirft Frischebelege, reine Befehlsantworten bestätigen keinen Leerlauf. Druckphase 0 ist Drucken, unbekannte Werte neutral. Keine neue permanente MQTT-Verbindung.

337 lokale Python-Tests und synthetische Browserprüfungen; NAS-Testimage separat geprüft. `bambu-spoolman-plus:nas-archive-20261129` produktiv gesund, A1 frisch IDLE/verbunden, Archivmount und Videoliste geprüft. Inaktivität aktiviert/30 Minuten, Lichtautomatik aus/konfigurierbar. Ein echtes Kamerabild lesend bestätigt; keine Geräte-Schreibtests. [Betrieb und genaue Grenzen](../../docs/nas-archive.md).

2026-11-29, Erweiterung produktiv als `nas-browser-20261129` geprüft: gemeinsame Quellenreiter und farblich/textlich getrennte Drucker-/NAS-Zeilen, dieselben lokalen NAS-Details/Bilder/3D, bestätigte Stapelaktionen 1–50. Metadaten-Speicherortvergleich ist kein frischer Hashnachweis; unbekannte Druckerbestände bleiben unbekannt. [Bedienung und Prüfungen](../../docs/nas-archive.md), [gemeinsame Oberfläche](../../bridge/storage_browser_ui.py), [Stapeltest](../../tests/test_nas_archive.py). 345 lokale Tests, NAS 343 bestanden/2 Node-Tests lokal bestätigt; Produktivleseprüfung im Projektstand.

2026-11-30, produktiv als `storage-fix-20261130` aus Code `7c22587` bestätigt: Inhaltsdeduplizierung und explizite Altduplikat-Bereinigung, gemeinsame Speicherort-Tags, direkt modaler Löschdialog für Drucker oder NAS, ausgeblendeter Druckcache mit Schalter und reine G-Code-Druckweg-/PNG-Vorschau. Keine produktiven Löschtests. Quellen und Grenzen im [Archivleitfaden](../../docs/nas-archive.md), 354 Tests lokal, NAS 352 bestanden/2 Node-Tests lokal erfolgreich; tatsächliche rein lesende Betriebsprüfung im PROJECT_STATE.

2026-11-30 produktiv bestätigt: `restore-ftps-20261130`, Code `233b855`. Standard-Restoreziel Hauptverzeichnis, A1-TLS-Uploadabschluss und frische Vollverifikation; echte Wiederherstellung der betroffenen Nutzerdatei 1/1 mit 668.978 Bytes erfolgreich, kein Druck/Überschreiben. G-Code-PNG mit gefüllten Bahnbreiten/-höhen, automatische G-Code-Erzeugung und Abbruch. 359 lokale Tests, NAS 357 bestanden/2 Node-Tests lokal erfolgreich; Desktop/PWA geprüft. Native Daten und Archivoriginale erhalten, ein bestätigter Rootort ergänzt.
