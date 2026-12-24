# Tapo und Abschaltautomatik

[INDEX](../INDEX.md) · [Architektur](../ARCHITECTURE.md) · [Projektstand](../PROJECT_STATE.md)

Stand: 2026-11-18, Codeabgleich des uncommitteten Arbeitsbaums.

[devices.TapoSwitch](../../bridge/devices.py) ruft den isolierten [tapo_worker](../../bridge/tapo_worker.py) auf. Der Worker prüft vor dem Ausschalten erneut den Druckerzustand; `safe_to_power_off` benötigt bestätigte aktuelle sichere Telemetrie. Messwerte werden separat normalisiert, fehlende Werte nicht als null erfunden.

[auto_power.AutoPowerOff](../../bridge/auto_power.py): standardmäßig aus, auf Auftrag bezogen, normales Ende plus erledigte Buchung, mindestens 120 Sekunden Wartezeit; erlaubte Konfiguration 120/180 Sekunden. Abbruch, neuer Auftrag, fehlende Verbindung oder unklarer Schaltversuch verhindern einen blinden Wiederholungsversuch. Keine temperaturbasierte Abkühlprüfung. Bridge-Integration setzt internes Inventar und Echtbetrieb voraus.


Prüfanker: [Bridge-Tests](../../tests/test_bridge.py), `test_auto_power_*`, `test_power_off_*`. Vollständiger realer Abschalt-/Messzyklus hier nicht geprüft. [Kosten](costs-journal.md) nutzt Messwerte; [Betrieb](../operations.md) beschreibt Restoregrenzen.

Deploymentprüfung 2026-11-25: 301 lokale Tests, isolierter NAS-Kandidat mit verlustfreiem Testrestore, produktive HTTP-Routen und MCP-Schutzprüfungen erfolgreich. Native Daten unverändert. Keine Hardwareaktion oder neue visuelle Browserprüfung. Beim damaligen Deployment waren alle KI-Schaltanfragen mangels Web-Anmeldung gesperrt; bestehender HTTPS-Zugang nicht erreichbar. Details: [Betrieb](../operations.md#bereitstellung-des-mcp-stands).

Seit dem lokalen Rückbau am 28. November erfolgt das Schalten über die vorhandene Geräteoberfläche oder die auftragsgebundene Abschaltautomatik. Der für die Leistungsmessung verwendete Lesepfad bleibt bestehen.


Produktiver Rückbau 2026-11-28: vollständiger lokaler Bridge-Stand als `bambu-spoolman-plus:local-only-20261128` auf NAS bereitgestellt und per SHA-256 bestätigt. Gemeinsame lokale 3MF-Vorprüfung, Desktop/PWA, MQTT-/FTPS-Optimierungen und lokale Tapo-Steuerung erhalten; Assistenzrouten fehlen. Hauptcontainer gesund, Tunnel-Client und MCP-Adapter beendet, aktive MCP-Variablen entfernt. 295 lokale Tests erneut bestanden, isolierter NAS-Testrestore und künstlicher Vorprüfungs-Cachefall erfolgreich; produktive Seiten und native Daten geprüft. Drucker offline: echte MQTT-/FTPS-Verbindung nicht bestätigt, keine Geräteaktionen. [Aktueller Betriebsnachweis](../operations.md#rückbau-der-chatgpt-anbindung).

## Inaktivitätsabschaltung · Draft 2026-11-29

Zusätzlich zur bisherigen jobbezogenen [auto_power](../../bridge/auto_power.py) nutzt [idle_power](../../bridge/idle_power.py) eine getrennte, einstellbare Einmalautomatik (15/30/60 Minuten, Nutzerwahl aktiviert + 30). Zeit zählt nur durchgängig beobachteten Online-Leerlauf; neue Geräteaktivität, Verbindungsverlust, unbekannter Zustand, Aufheizen, laufende/ungeklärte Druckjobs oder laufende Job-Abschaltautomatik sperren. Browserbedienung allein ist nicht das Geräte-Aktivitätssignal. Startzeit ist absichtlich flüchtig; nach Neustart nicht rückwirkend rechnen. Der isolierte [tapo_worker](../../bridge/tapo_worker.py) validiert kurz vor dem Ausschalten einen nur einmal gültigen Idle-Token über `/api/printer/shutdown-status`. Unbestätigter Schaltversuch wird nicht blind wiederholt. Keine neue hardcodierte Abkühltemperatur: der Nutzer will keine pauschale Wartezeit bis Betttemperatur/Hotend Raumtemperatur. Entwurf nur Branch, kein Schalt- oder Hardwaretest. Einzelne Sicherheitsbedingungen vor Freigabe am A1 prüfen.

## Produktive Erweiterung vom 29. November 2026

Neue Nutzerentscheidung: Inaktivität aktiviert/30 Minuten, 15/30/60 wählbar, PWA-Nutzung zählt nicht. Positive frische Meldungen derselben Verbindung zu Zustand, Null-Heizsollwerten, AMS/RFID und Phase erforderlich. Alle Abschaltpfade berücksichtigen Datei-/Archiv-/Restore-Sperre. Neustart zählt nicht rückwirkend; unbestätigter Versuch bleibt persistent gesperrt. Kein Zwang zu Raumtemperatur, aber aktive/unklare Heizsollwerte sperren.

337 lokale Python-Tests und synthetische Browserprüfungen; NAS-Testimage separat geprüft. `bambu-spoolman-plus:nas-archive-20261129` produktiv gesund, A1 frisch IDLE/verbunden, Archivmount und Videoliste geprüft. Inaktivität aktiviert/30 Minuten, Lichtautomatik aus/konfigurierbar. Ein echtes Kamerabild lesend bestätigt; keine Geräte-Schreibtests. [Betrieb und genaue Grenzen](../../docs/nas-archive.md).

## 2026-12-01 · Leerlauf nach FINISH

Der Nutzer meldete einen über Nacht eingeschalteten Drucker bei `FINISH` und 100 %. Live waren 30 Minuten konfiguriert und der Countdown in `waiting_status`. Der bestehende Schaltstatus-Endpunkt bestätigte Leerlauf. Beide Heizsollwerte waren null, die Druckphase war 255 und die auftragsbezogene Automatik war aus. Zwei Druckaufträge standen auf `WAITING_MAPPING`.

Die korrigierte Leerlaufautomatik akzeptiert `IDLE` und `FINISH`. Die Bestätigung von MQTT-Frische, Heizsollwerten, AMS/RFID und Druckphase bleibt erforderlich. Ausstehende manuelle Zuordnungen bleiben im Journal. Sie sperren den Leerlauf-Countdown nicht mehr. FTPS-Lesezugriffe zur Verbrauchsermittlung nutzen nun den gemeinsamen Interlock. Andere ungeklärte Druckzustände und die Buchungsvoraussetzung der separaten auftragsbezogenen Abschaltung gelten weiter. [Zustandsprüfung](../../bridge/idle_power.py) · [Bridge-Integration](../../bridge/bridge.py) · [Regressionstest](../../tests/test_bridge.py)

Produktiv bestätigt in `idle-finish-20261201`. Nach Neustart begann bei frischem `FINISH` der 30-Minuten-Countdown. Zwei manuelle Zuordnungen blieben offen. Der tatsächliche Steckdosenschaltvorgang liegt außerhalb dieser Bereitstellungsprüfung. [Betriebsnachweis](../../DEPLOYMENT.md#vorheriger-produktivstand--leerlaufabschaltung-nach-finish)
