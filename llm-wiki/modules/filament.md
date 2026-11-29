# Filamente und Bestand

[INDEX](../INDEX.md) · [Architektur](../ARCHITECTURE.md) · [Projektstand](../PROJECT_STATE.md)

Stand: 2026-11-18, Codeabgleich des uncommitteten Arbeitsbaums.

[inventory_db](../../bridge/inventory_db.py) definiert Migrationen für Hersteller, Produkte, physische Spulen, Lagerorte und Bewegungen. [inventory_service](../../bridge/inventory_service.py) ist der Schreibpfad für Verbrauch und Korrekturen: `apply_ledger_deduction`, `set_remaining_stock`, `weigh_stock`. Eindeutige Operationskennungen und Transaktionen schützen vor Doppelbuchungen.

[inventory_api](../../bridge/inventory_api.py) und [inventory_ui](../../bridge/inventory_ui.py) bilden die Verwaltung ab. Mobile Restgewichtsangaben sind absolute Nettokorrekturen, keine Änderung des Leerspulengewichts. Bestandsbindung ist nicht automatisch ein Schreiben der Druckerwerte; siehe [AMS](ams.md).

[materials](../../bridge/materials.py) normalisiert Materialfamilien; [filament_catalog](../../bridge/filament_catalog.py) liefert optionale Vorlagen. [inventory_exchange](../../bridge/inventory_exchange.py) exportiert/restauriert native Daten; [migrate_inventory](../../bridge/migrate_inventory.py) übernimmt Spoolman-Daten kontrolliert. Native Verwaltung hängt am internen Backend.

Prüfanker: [Service](../../tests/test_inventory_service.py), [DB](../../tests/test_inventory_db.py), [Workflows](../../tests/test_inventory_workflows.py). Betriebsrestore siehe [operations](../operations.md).
