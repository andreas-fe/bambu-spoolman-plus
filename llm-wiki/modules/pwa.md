# PWA und mobile Oberfläche

[INDEX](../INDEX.md) · [Architektur](../ARCHITECTURE.md) · [Projektstand](../PROJECT_STATE.md)

Stand: 2026-11-18, Codeabgleich des uncommitteten Arbeitsbaums.

[register_pwa](../../bridge/pwa.py) registriert `/pwa`, `/pwa/`, Kontext-API und erlaubte Assets. `/p` ist in diesen Routen nicht implementiert; siehe [offene Punkte](../PROJECT_STATE.md). [printer_storage](../../bridge/printer_storage.py) und [storage_mobile](../../bridge/storage_mobile.py) ergänzen `/pwa/storage` mit gemeinsamen Speicherabläufen.

[index.html](../../bridge/pwa/index.html), [app.js](../../bridge/pwa/app.js), [style.css](../../bridge/pwa/style.css): untere Navigation Start/Drucker/Filament/Kamera/Mehr. Dashboard mit Drucker-/AMS-/Steckdosenstatus; mobile Suche/Gewicht/AMS, Kamera-Licht/Vollbild, Tapo, Historie/Kosten und Diagnose/Live-Log. Keine separate Inventardatenbank.

[Manifest](../../bridge/pwa/manifest.webmanifest) und [Service Worker](../../bridge/pwa/sw.js) sind auf `/pwa/` ausgerichtet. Worker cached keine Seiten/Befehle, keine Offlinewarteschlange. [push_notifications](../../bridge/push_notifications.py) verarbeitet optionale Abschlussmeldungen getrennt; Browser-Push-Dienst ist beteiligt. Installation/Push benötigen geeigneten sicheren Kontext und Browserunterstützung.

Seit 2026-11-25 im lokalen Arbeitsbaum und auf dem NAS bereitgestellt: Der gemeinsam genutzte [Dateidialog](../../bridge/storage_ui.py) enthält die 3MF-/Bestandsvorprüfung auch in der mobilen Speicheransicht.

Prüfanker: [Bridge-Tests](../../tests/test_bridge.py), `test_mobile_routes_*`, `test_pwa_*`; [Push-Tests](../../tests/test_push_notifications.py). Gerätespezifische Installation und echte Push-Zustellung hier unverifiziert. Ausführlich: [PWA-Doku](../../docs/pwa.md). Siehe [Kamera](camera.md), [Tapo](tapo.md), [Kosten/Journal](costs-journal.md).

Deploymentprüfung 2026-11-25: 301 lokale Tests, isolierter NAS-Kandidat mit verlustfreiem Testrestore, produktive HTTP-Routen und MCP-Schutzprüfungen erfolgreich. Native Daten unverändert. Keine Hardwareaktion oder neue visuelle Browserprüfung. KI-Schaltfreigabe mangels Web-Anmeldung gesperrt; bestehender HTTPS-Zugang nicht erreichbar. Details: [Betrieb](../operations.md#bereitstellung-des-mcp-stands).


Produktiver Rückbau 2026-11-28: vollständiger lokaler Bridge-Stand als `bambu-spoolman-plus:local-only-20261128` auf NAS bereitgestellt und per SHA-256 bestätigt. Gemeinsame lokale 3MF-Vorprüfung, Desktop/PWA, MQTT-/FTPS-Optimierungen und lokale Tapo-Steuerung erhalten; Assistenzrouten fehlen. Hauptcontainer gesund, Tunnel-Client und MCP-Adapter beendet, aktive MCP-Variablen entfernt. 295 lokale Tests erneut bestanden, isolierter NAS-Testrestore und künstlicher Vorprüfungs-Cachefall erfolgreich; produktive Seiten und native Daten geprüft. Drucker offline: echte MQTT-/FTPS-Verbindung nicht bestätigt, keine Geräteaktionen. [Aktueller Betriebsnachweis](../operations.md#rückbau-der-chatgpt-anbindung).

## Spulenwechsel · lokal geprüft 2026-11-29

Gemeinsame Farbchip-Combobox mit Suche und sichtbarer anderer Schachtbelegung; aktuelle Druckerwerte und Bestandsbindung bleiben getrennt. Neue Rollen benötigen bewusste Flussprofilwahl. Quellen, Sicherheitsregeln und Grenzen stehen im [AMS-Modul](ams.md#lokale-ux-optimierung--2026-11-29). 297 Python-Tests und synthetische Desktop-/Mobile-Chromium-Prüfung bestanden; kein Deployment oder echter Gerätewechsel. Mobile Bildschirmtastatur und Screenreader bleiben manuell zu prüfen.

Produktiv seit 2026-11-29: `bambu-spoolman-plus:spool-ux-20261129` gesund, vollständiger lokaler Quellstand verifiziert, Desktop/PWA und Auswahl-Assets erfolgreich ausgeliefert, Bestandsdaten unverändert. MQTT nach Neustart verbunden, Drucker `IDLE`; kein echter AMS-Schreibtest. [Deploymentnachweis](../operations.md#bereitstellung-der-spulenwechsel-ux).

Gemerkte Flusskalibrierung (2026-11-29): Nach einmal bestätigter Übertragung wird die Profilwahl für dasselbe Filamentprodukt, denselben Drucker und dieselbe Düse vorausgewählt; manuell änderbar. Speicherung erst nach Erfolg, Standard löscht sie. [Regeln und Quellen](ams.md#gemerkte-flusskalibrierung--2026-11-29). 300 Python-Tests und synthetische Desktop-/Mobile-Browserprüfung bestanden.

Flussprofil-Erinnerung produktiv (2026-11-29): `bambu-spoolman-plus:profile-memory-20261129` gesund, vollständiger Quellvergleich und unveränderte Bestandsdaten bestätigt. MQTT verbunden, `IDLE`; Integration und Profilzuordnungsroute lesend geprüft. Kein produktiver Lern-/AMS-Schreibtest. [Betrieb](../operations.md#bereitstellung-der-flussprofil-erinnerung).

## Neue Diagnose- und Geräteoptionen · Draft 2026-11-29

PWA-Startkarten zeigen Druckphasen und gegebenenfalls HMS-Diagnose, Diagnoseansicht den MQTT-Zustand und die Zahl der Reconnects. Auf der Druckerseite kann die neue (separate) Leerlaufabschaltung mit 15/30/60 Minuten gewählt werden; auf Kameraseite die optionale Lichtautomatik. Kamera-Neuverbindung nach Abbruch begrenzt. Keine Timelapse-/RFID-Funktion geplant. Quellstand ausschließlich auf Draft-PR-Branch, nicht auf NAS bereitgestellt, Mobil- und Gerätetests ausstehend.

## Produktive Erweiterung vom 29. November 2026

Vorhandene mobile Speicheransicht gemeinsam um NAS-Archiv erweitert; Kopie/Move mit separater Originalentfernung, Restore unter neuem Namen, Video-/Downloadbereich, Fortschritt/Abbruch. Gemeinsamer echter MJPEG-Reader und Einstellungen für Licht-/Leerlaufautomatik; bestehende Vorschau/3D/AMS-/Profil-Erinnerungswege erhalten.

337 lokale Python-Tests und synthetische Browserprüfungen; NAS-Testimage separat geprüft. `bambu-spoolman-plus:nas-archive-20261129` produktiv gesund, A1 frisch IDLE/verbunden, Archivmount und Videoliste geprüft. Inaktivität aktiviert/30 Minuten, Lichtautomatik aus/konfigurierbar. Ein echtes Kamerabild lesend bestätigt; keine Geräte-Schreibtests. [Betrieb und genaue Grenzen](../../docs/nas-archive.md).

2026-11-29, Erweiterung produktiv als `nas-browser-20261129` geprüft: gemeinsame Quellenreiter und farblich/textlich getrennte Drucker-/NAS-Zeilen, dieselben lokalen NAS-Details/Bilder/3D, bestätigte Stapelaktionen 1–50. Metadaten-Speicherortvergleich ist kein frischer Hashnachweis; unbekannte Druckerbestände bleiben unbekannt. [Bedienung und Prüfungen](../../docs/nas-archive.md), [gemeinsame Oberfläche](../../bridge/storage_browser_ui.py), [Stapeltest](../../tests/test_nas_archive.py). 345 lokale Tests, NAS 343 bestanden/2 Node-Tests lokal bestätigt; Produktivleseprüfung im Projektstand.

2026-11-30, produktiv als `storage-fix-20261130` aus Code `7c22587` bestätigt: Inhaltsdeduplizierung und explizite Altduplikat-Bereinigung, gemeinsame Speicherort-Tags, direkt modaler Löschdialog für Drucker oder NAS, ausgeblendeter Druckcache mit Schalter und reine G-Code-Druckweg-/PNG-Vorschau. Keine produktiven Löschtests. Quellen und Grenzen im [Archivleitfaden](../../docs/nas-archive.md), 354 Tests lokal, NAS 352 bestanden/2 Node-Tests lokal erfolgreich; tatsächliche rein lesende Betriebsprüfung im PROJECT_STATE.

2026-11-30 produktiv bestätigt: `restore-ftps-20261130`, Code `233b855`. Standard-Restoreziel Hauptverzeichnis, A1-TLS-Uploadabschluss und frische Vollverifikation; echte Wiederherstellung der betroffenen Nutzerdatei 1/1 mit 668.978 Bytes erfolgreich, kein Druck/Überschreiben. G-Code-PNG mit gefüllten Bahnbreiten/-höhen, automatische G-Code-Erzeugung und Abbruch. 359 lokale Tests, NAS 357 bestanden/2 Node-Tests lokal erfolgreich; Desktop/PWA geprüft. Native Daten und Archivoriginale erhalten, ein bestätigter Rootort ergänzt.
