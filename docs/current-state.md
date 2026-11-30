# Aktueller Funktions- und Betriebsstand

**Aktuelle Erweiterung:** [Speicherbrowser und NAS-Archiv](storage-browser.md) mit dauerhaftem Bildcache und Vorrang manueller Aktionen sind als `preview-priority-20261130` produktiv. Beim Release bestanden lokal 360 Tests.

Stand: **30. November 2026**. Diese Übersicht beschreibt den veröffentlichten Quellstand und die getrennt davon geprüfte Referenzinstallation. Historische Prüfberichte bleiben als solche gekennzeichnet. Individuelle Geräteadressen, Zugangsdaten und Bestandsdaten sind nicht Teil des Repositories.

## Zusammenfassung

Die Anwendung läuft lokal als Docker-Bridge mit Desktop-Weboberfläche und eigenständiger mobiler PWA unter `/pwa/`. Auf dem Referenz-NAS wurde `bambu-spoolman-plus:preview-priority-20261130` (Quellstand `549019b`) als gesund bestätigt. Der vollständige Bridge-Quellstand wurde beim Deployment per SHA-256 bestätigt. Der Drucker war bei der Abschlussprüfung per MQTT verbunden und `IDLE`. Das ist ein Nachweis zum Prüfzeitpunkt, keine dauerhafte Livezustandsanzeige.

Die letzte Erweiterung korrigiert Inhaltsduplikate und Löschbedienung mit expliziter Ortswahl, ergänzt Quellen-Tags in allen Ansichten, versteckt den Druckcache standardmäßig und visualisiert reine G-Code-Dateien mit erzeugtem PNG und interaktiven Druckwegen. Der manuelle Spulenwechsel mit gemerkten Flusskalibrierungen bleibt erhalten. Die vorherige ChatGPT-/MCP-Anbindung ist zurückgebaut. Tunnel-Client und MCP-Adapter sind beendet, frühere Assistenzrouten fehlen. RFID/QR, Firmwaremodifikationen und zusätzliche Hardware gehören nicht zum Funktionsumfang.

## Funktionen und technische Quellen

| Bereich | Aktuelles Verhalten | Technische Quelle |
|---|---|---|
| Spulenwechsel | Suchbare Auswahl mit tatsächlichen Farbchips, Material, Bezeichnung, Hersteller und gerundetem Restgewicht; letzte erfolgreiche Rollen zuerst, ohne Duplikate | [Gemeinsame Komponente](../bridge/pwa/spool-picker.js), [Stile](../bridge/pwa/spool-picker.css) |
| Bestand und Drucker | Gemeldete Material-/Farb-/Profil-/K-Werte getrennt von physischer Bestandsbindung und neuer Auswahl | [Desktop](../bridge/ams_ui.py), [PWA](../bridge/pwa/app.js) |
| Doppelbelegung | Andere Belegungen sichtbar gesperrt; erneute Serverprüfung vor Freigabe und bei der Transaktion | [Bridge](../bridge/bridge.py): `ams_review`, `ams_assign_one` |
| Gemerkte Flusskalibrierung | Nach Erfolg pro Filamentprodukt, Drucker und Düse merken; manuelle Änderung möglich, Standard löscht Erinnerung | [Memory](../bridge/calibration_memory.py), [Auswahlprüfung](../bridge/pressure_advance.py) |
| AMS-Übertragung | Vorprüfung, zeitlich begrenzte gebundene Vorschau, getrennte neue Bestätigungen für Metadaten und Kalibrierung; erst danach Bestandsbindung | [AMS-Kommandos](../bridge/ams_control.py), [Telemetrie](../bridge/printer_telemetry.py), [Fingerabdruck](../bridge/ams_selection.py) |
| Internes Inventar | Produkte, physische Rollen, Hersteller/Lagerorte, Wiegekorrektur, Archivierung, idempotente Verbrauchsbuchung, Export/Restore | [Datenbank](../bridge/inventory_db.py), [Service](../bridge/inventory_service.py), [Austausch](../bridge/inventory_exchange.py) |
| 3MF und Druckerspeicher | Plattenbezogene Filamentbedarfe, lokale Vorprüfung, gespeicherte Vorschauen, interaktive 3D-Druckwege und geschützter Start-/Löschablauf | [Vorprüfung](preflight.md), [Speicher](../bridge/printer_storage.py), [Startprüfung](../bridge/print_start.py) |
| MQTT/FTPS | Bestehende deltafeste Telemetrie und optimierte, begrenzte Datei-/Vorschauverarbeitung erhalten | [Datenquellen](architecture.md), [Performance](performance.md) |
| Lokale Tapo-/Lichtsteuerung | Vorhandene Bestätigungs-/Leerlaufprüfungen; keine Abschaltung ohne sichere Voraussetzungen | [Geräte](../bridge/devices.py), [Tapo-Worker](../bridge/tapo_worker.py), [Abschaltautomatik](../bridge/auto_power.py) |
| Kosten und Journal | Eingefrorene Rollen-/Strompreise, gemessene Abdeckung und getrennte Schätzungen; keine Nachbuchung durch Ansicht | [Kosten](../bridge/print_costs.py), [Historische Referenzen](../bridge/historical_costs.py) |
| Mobile PWA | Gemeinsame APIs und Daten, eigene mobile Navigation/Anzeigepräferenzen, keine Offline-Befehlswarteschlange | [PWA](pwa.md), [Registrierung](../bridge/pwa.py), [Service Worker](../bridge/pwa/sw.js) |

## Beispiel: PETG Metal Gold mit gespeichertem Profil

1. Das konkrete Filamentprodukt und die physische Rolle im Bestand erfassen; gleiche Produkte können mehrere Rollen haben.
2. Den belegten AMS-Schacht und die tatsächlich eingelegte Rolle auswählen.
3. Ein vorhandenes kompatibles Drucker-Flussprofil manuell wählen, Vorschau prüfen und erfolgreich übertragen.
4. Erst nach bestätigtem Material-/Kalibrierungsrücklesen und erfolgreicher Bestandsbindung wird diese Wahl gespeichert.
5. Beim nächsten Wechsel auf dasselbe Produkt wird die passende Erinnerung vorausgewählt. Die bestehende Hauptaktion aktiviert sie beim bestätigten Spulenwechsel.

Dies gilt ebenso für andere unterstützte Filamente mit kompatibler Druckerkalibrierung. Die Zuordnung wird **nicht** aus Farbname oder Hersteller geraten. Andere Farben/Produkte und andere Düsendurchmesser werden separat angelernt. Ohne Produkt-ID gilt die Erinnerung konservativ nur für die konkrete Spule. Manuelles Ersetzen bleibt möglich; Vorschau, Abbruch, Teilerfolg und reine Bestandsbindung lernen nichts. Geänderte/fehlende Profile oder Produktdaten verlangen erneute Prüfung.

Gespeichert wird eine Zuordnung zu einer realen **Flusskalibrierung**, kein vollständiges Bambu-Studio-Slicerprofil. Der aktuelle Material-/Temperaturkontext bleibt Voraussetzung. Die App erfindet weder K-Werte noch Temperaturen oder Profilkennungen und startet keine Kalibrierung. [Vollständige Anleitung](user-guide.md#einmal-gewähltes-flussprofil-merken).

## Aktuelle Verifikation

| Prüfung | Ergebnis und Reichweite |
|---|---|
| Python-Suite | **360 Tests lokal bestanden**, Python 3.14.10, temporäre Datenbanken und simulierte Geräte |
| Neue Speicherlogik | Persistenz, Produkt-/Drucker-/Düsenabgrenzung, geänderte/gelöschte Profile, fehlgeschlagenes Rücklesen ohne Lernen, manuelles Ersetzen, Standard-Löschung getestet |
| Hintergrundvorschau | Synthetischer Browserlauf mit offener automatischer Vorschauanfrage prüfte Suche, Auswahl und Vorrang beim Aktualisieren. Die neuen Screenshots belegen im separaten Chromium-Lauf die Wiederverwendung des bereits gespeicherten G-Code-PNGs in der PWA. |
| Browser | Chromium bei 1440×1000 und 390×844: Suche, Farbvarianten, Tastatur/Enter/Escape, andere Belegung, automatische Profilvorauswahl, manuelle Übersteuerung und kein horizontaler Überlauf |
| Isolierter NAS-Kandidat | Migration, verlustfreier nativer Testrestore, Integrität/Referenzen, Desktop/PWA, lokale signierte 3MF-Vorprüfung und synthetischer Positivfall bestanden |
| Produktive Lesekontrollen | Health, Desktop/PWA, neue Auswahl-/Profilintegration, Inventar, Speicherseiten, unveränderte native Daten; verbundener Drucker in IDLE |
| Rückbauprüfung | Keine laufenden Tunnel-/Adapterprozesse oder MCP-Adaptercontainer; beide MCP-Variablen nicht aktiv, frühere Assistenzrouten 404 |

Die aktuelle Suite wurde zusätzlich im isolierten Python-3.11-NAS-Testimage ausgeführt: **358 bestanden, zwei Node-Tests mangels Node übersprungen**; beide lokal bestanden. Ältere Berichte über 270 NAS-Tests sind historische Prüfstände. Browserbreite ersetzt keinen echten Smartphone-Test: Bildschirmtastatur, Screenreader sowie ein neuer echter AMS-Wechsel mit gemerktem Profil bleiben offen. Die neue Memory-Funktion wurde beim Deployment nicht durch einen produktiven Schreibtest angelernt. MQTT-Status ist lesend bestätigt; FTPS-Verzeichnisse und Speicherortvergleich sind lesend bestätigt; Der frühere [bestätigte Root-Restore](../DEPLOYMENT.md#vorheriger-produktivstand-root-restore-und-g-code-vorschauen) und die Release-Tests sind separat dokumentiert.

## Betrieb, Sicherung und Rückweg

Der vollständige lokale Ordner `bridge/` ist die Buildquelle. Das historische SSH-Deployment kopiert nur einen Teil der Module und darf für diesen Stand nicht unverändert verwendet werden. Bestehende Compose-Konfiguration, Datenmount, Netze, Inventarmodus und Schutzmechanismen müssen erhalten bleiben.

Vor Umschaltung Daten, Quellen, private Konfiguration und bisheriges Image sichern; konsistente SQLite-Kopien, Prüfsummen, zweite Sicherungskopie und separaten verlustfreien Testrestore prüfen. Unmittelbar vor Stop frischen Leerlauf, offene Aufträge und Abschaltautomatik prüfen. Nach Wechsel Health, Backend, Daten und Geräteverbindung getrennt validieren. Bei Fehlern das bisherige Image und die Konfiguration wieder einsetzen, ohne inzwischen entstandene Daten durch ein altes Backup zu überschreiben.

Die Memory-Zuordnung nutzt vorhandene nicht geheime `settings`-Einträge und ist in nativem Export/Restore enthalten; kein Schemawechsel war nötig. Ein Zurückwechseln darf diese aktuellen Daten nicht pauschal entfernen. Details: [Betriebsanleitung](plus-operations.md), [Deploymentnachweise](../DEPLOYMENT.md), [Projekt-Wiki](../llm-wiki/operations.md).

## Entwicklung und Dokumentationspflege

Der Projekt-Einstieg ist [AGENTS.md](../AGENTS.md), danach [Wiki-Index](../llm-wiki/INDEX.md) und [Projektstand](../llm-wiki/PROJECT_STATE.md). Quellcode ist technische Quelle. Nach Änderungen die betroffenen Module, Prüfgrenzen, Entscheidungen und Changelogs aktualisieren. Keine produktiven Datenpfade in Tests verwenden und keine Hardwareaktionen aus Dokumentationsarbeit ableiten.

Lokale Prüfung: `python -m pytest -q`. Für reproduzierbare synthetische Browserprüfungen siehe [Entwicklungsanleitung](../llm-wiki/development.md#lokale-browserprüfung-spulenwechsel). Die Screenshots der neuen Suche enthalten ausschließlich synthetische Daten; [Herkunft](assets/current/README.md). Veröffentlichung dieses Stands löst kein erneutes NAS-Deployment und keine Geräteaktion aus.
