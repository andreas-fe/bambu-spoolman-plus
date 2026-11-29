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
