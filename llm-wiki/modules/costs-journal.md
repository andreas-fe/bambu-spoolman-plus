# Kosten, Journal, Historie und Diagnose

[INDEX](../INDEX.md) · [Architektur](../ARCHITECTURE.md) · [Projektstand](../PROJECT_STATE.md)

Stand: 2026-11-18, Codeabgleich des uncommitteten Arbeitsbaums.

[print_costs](../../bridge/print_costs.py) friert Rollenpreise/Bezugsmenge und Stromtarif auftragsbezogen ein. Stromenergie wird aus Leistungsmessungen geschätzt; Messlücken und unbekannte Preise müssen sichtbar bleiben. Ein fehlender Preis ist kein kostenloser Druck. [inventory_service](../../bridge/inventory_service.py) verbindet interne Verbrauchsbuchung und Preis-Snapshot.

[historical_costs.backfill_history](../../bridge/historical_costs.py) erzeugt separate Referenzschätzungen; Vorschau ist Default, `apply=True` schreibt ausdrücklich. Annahmen sind keine historischen Messungen und verursachen keinen zusätzlichen Materialabzug.

[Bridge](../../bridge/bridge.py), `Store.list_deductions`, `journal_page` und `/api/journal`: Journal vereinigt Buchungen, Korrekturen und passende abgeschlossene Aufträge mit Nachladen. `/api/print-costs` liefert Kosten. Dateihistorie wird über Speicherintegration bereitgestellt; Diagnose/Live-Log erscheint auch in [PWA app.js](../../bridge/pwa/app.js). Diagnoseausgaben vor Weitergabe auf private Werte prüfen.

Prüfanker: [Kosten](../../tests/test_print_costs.py), [Historische Schätzungen](../../tests/test_historical_costs.py), [Journal-/Bridge-Tests](../../tests/test_bridge.py). Vollständiger realer Kostenzyklus hier nicht bestätigt. Siehe [Filament](filament.md), [Tapo](tapo.md).
