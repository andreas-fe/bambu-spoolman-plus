# Desktop-GUI

[INDEX](../INDEX.md) · [Architektur](../ARCHITECTURE.md) · [Projektstand](../PROJECT_STATE.md)

Stand: 2026-11-18, Codeabgleich des uncommitteten Arbeitsbaums.

„Desktop“ bezeichnet hier die browserbasierte Flask-Oberfläche unter `/`, keine in dieser Runde nachgewiesene native Desktopanwendung. [Bridge](../../bridge/bridge.py) liefert Dashboard und Einstellungen; [ui](../../bridge/ui.py) die gemeinsame Gestaltung/Navigation.

Fachoberflächen: [inventory_ui](../../bridge/inventory_ui.py), [ams_ui](../../bridge/ams_ui.py), [storage_ui](../../bridge/storage_ui.py) und [devices](../../bridge/devices.py). Desktop und [PWA](pwa.md) verwenden dieselben Schutz- und Buchungspfade; mobile Speicherpräferenzen werden separat behandelt ([storage_mobile](../../bridge/storage_mobile.py)).

Dashboard, Journal, Kosten und Live-Log sind in der Bridge integriert. Projektentscheidung: beide Oberflächen parallel erhalten. Das separate historische Tapo-GUI unter `integrations/tapo/` ist kein Beleg für eine native Hauptanwendung.

2026-11-30 lokal in Chromium geprüft. Lange Druckdateinamen brechen im Dateifeld des Statusrasters um. [Desktop-Statusvorlage](../../bridge/bridge.py), [Stil für `#subtask`](../../bridge/ui.py).

Produktiv seit 2026-11-30. Das Desktop-Dashboard lieferte die CSS-Regel zusammen mit dem aktuellen Dateinamen aus. [Projektstand](../PROJECT_STATE.md#2026-11-30--lange-dateinamen-im-dashboard).

Prüfanker: [Bridge-Tests](../../tests/test_bridge.py); Bedienbeispiele in [user-guide](../../docs/user-guide.md). Keine neue visuelle Browserprüfung in dieser Dokumentationsrunde.

## Spulenwechsel · lokal geprüft 2026-11-29

Gemeinsame Farbchip-Combobox mit Suche und sichtbarer anderer Schachtbelegung; aktuelle Druckerwerte und Bestandsbindung bleiben getrennt. Neue Rollen benötigen bewusste Flussprofilwahl. Quellen, Sicherheitsregeln und Grenzen stehen im [AMS-Modul](ams.md#lokale-ux-optimierung--2026-11-29). 297 Python-Tests und synthetische Desktop-/Mobile-Chromium-Prüfung bestanden; kein Deployment oder echter Gerätewechsel. Mobile Bildschirmtastatur und Screenreader bleiben manuell zu prüfen.

Produktiv seit 2026-11-29: `bambu-spoolman-plus:spool-ux-20261129` gesund, vollständiger lokaler Quellstand verifiziert, Desktop/PWA und Auswahl-Assets erfolgreich ausgeliefert, Bestandsdaten unverändert. MQTT nach Neustart verbunden, Drucker `IDLE`; kein echter AMS-Schreibtest. [Deploymentnachweis](../operations.md#bereitstellung-der-spulenwechsel-ux).

Gemerkte Flusskalibrierung (2026-11-29): Nach einmal bestätigter Übertragung wird die Profilwahl für dasselbe Filamentprodukt, denselben Drucker und dieselbe Düse vorausgewählt; manuell änderbar. Speicherung erst nach Erfolg, Standard löscht sie. [Regeln und Quellen](ams.md#gemerkte-flusskalibrierung--2026-11-29). 300 Python-Tests und synthetische Desktop-/Mobile-Browserprüfung bestanden.

Flussprofil-Erinnerung produktiv (2026-11-29): `bambu-spoolman-plus:profile-memory-20261129` gesund, vollständiger Quellvergleich und unveränderte Bestandsdaten bestätigt. MQTT verbunden, `IDLE`; Integration und Profilzuordnungsroute lesend geprüft. Kein produktiver Lern-/AMS-Schreibtest. [Betrieb](../operations.md#bereitstellung-der-flussprofil-erinnerung).
