# Architektur

[INDEX](INDEX.md) · [Projektstand](PROJECT_STATE.md) · [Betrieb](operations.md)

Die [Bridge](../bridge/bridge.py) orchestriert Flask, MQTT, Auftragsstatus, Buchungsworker und Modulregistrierung. [Dockerfile](../bridge/Dockerfile) startet `python -m bridge.bridge`; [Compose](../docker-compose.yml) veröffentlicht standardmäßig Port 7913 und persistiert das Datenverzeichnis.

| Weg | Verantwortliche Quellen | Bedeutung |
|---|---|---|
| Browser → Flask | [ui](../bridge/ui.py), [PWA](../bridge/pwa.py), [Bridge](../bridge/bridge.py) | Desktop und Mobilansicht teilen Backend/Sitzung; POST-Schutz in `before_request` |
| Drucker ↔ Bridge | [Bridge](../bridge/bridge.py), [Telemetrie](../bridge/printer_telemetry.py) | MQTT-Statusdeltas und bestätigte Steueraktionen |
| Druckerspeicher → Metadaten/Vorschau | [printer_storage](../bridge/printer_storage.py), [archive_preview](../bridge/archive_preview.py), [model_preview](../bridge/model_preview.py), [print_start](../bridge/print_start.py) | FTPS, gewählte Platte, getrennte Vorschau und Startprüfung |
| Auftrag → Bestand | [Bridge](../bridge/bridge.py), [inventory_service](../bridge/inventory_service.py) | Plan/Worker; intern atomare Buchung, optional extern Spoolman |
| Geräte → Kamera/Tapo | [devices](../bridge/devices.py), [tapo_worker](../bridge/tapo_worker.py) | Bedarfstream und isolierter Geräteprozess |
| Auftrag → Kosten/Push | [print_costs](../bridge/print_costs.py), [push_notifications](../bridge/push_notifications.py) | separate Messung beziehungsweise Abschlussbenachrichtigung |

Persistenz: `Store` in der Bridge verwaltet Aufträge/Buchungsstatus; [inventory_db](../bridge/inventory_db.py) ergänzt das Inventarschema. [runtime_config](../bridge/runtime_config.py) speichert Geräte-Overrides separat. Vorschau-, Modell- und Archivcaches sind keine Bestandsquelle; siehe [printer](modules/printer.md). Private Konfiguration und Push-Schlüssel gehören nicht ins Wiki.

Verbrauch wird nach Auftragsende verarbeitet, nicht während RUNNING abgezogen. Interne Idempotenz/Transaktionen stehen in `InventoryService.apply_ledger_deduction`; externe unklare Schreibausgänge bleiben UNKNOWN statt blindem Retry. Zwei Zuordnungen auseinanderhalten: physischer Schacht → Rolle und Slicerposition → Schacht; siehe [AMS](modules/ams.md).

## NAS-Archiv und gemeinsame Betriebsfreigabe

[nas_archive](../bridge/nas_archive.py) verwaltet Dateibytes, Archivindex und persistente Hintergrundjobs getrennt vom Inventar. Registrierung in `printer_storage.register_storage`; gemeinsame [Oberfläche](../bridge/nas_archive_ui.py) für Desktop und `/pwa/storage`. [operation_gate](../bridge/operation_gate.py) verhindert Überlappung eigener Datei-/Lichtoperationen und Steckdosenbefehle, zusätzlich zur bestehenden FTPS-Sperre. [idle_power](../bridge/idle_power.py) verlangt positive aktuelle Gerätebelege und nutzt den isolierten Tapo-Prozess. [auto_light](../bridge/auto_light.py) verwendet die bestehende bestätigte Lichtfunktion mit manueller Priorität. [printer_insights](../bridge/printer_insights.py) ist reine Interpretation, keine zweite Verbindung.

Separater Archiv-Bind-Mount mit eigenem SQLite-Index und zufällig benannten Originaldateien, kein Inventarschemawechsel. Kein Druckstart durch Restore und keine Originalentfernung durch bloßes Kopieren. Details und Einschränkungen: [Archivbeschreibung](../docs/nas-archive.md). Produktiv als `nas-archive-20261129`; Offline-Blocker nach bestätigtem Einschalten/Leerlauf aufgehoben, bisherige Daten/Netze/Ports erhalten.

Gemeinsamer Speicherbrowser: [storage_browser_ui](../bridge/storage_browser_ui.py) ergänzt Desktop/PWA mit Quellenreitern und wiederverwendeten Detail-/Modellrouten. Signierte virtuelle Archivpfade werden nur durch den lokalen Archivleser aufgelöst; Druckstart/Löschen/Umbenennen am Drucker akzeptieren diese nicht. [nas_archive](../bridge/nas_archive.py) führt Stapeljobs unter derselben FileLock aus; `printer_copies` ergänzt ausschließlich den separaten Archivindex.
