# Kamera, Licht und Vollbild

[INDEX](../INDEX.md) · [Architektur](../ARCHITECTURE.md) · [Projektstand](../PROJECT_STATE.md)

Stand: 2026-11-18, Codeabgleich des uncommitteten Arbeitsbaums.

[devices.camera_frames](../../bridge/devices.py) liest den LAN-Kamerastream; `register_devices` stellt Kamera- und Lichtrouten bereit. [PrinterTelemetry.wait_for_light](../../bridge/printer_telemetry.py) verlangt nach dem Befehl eine passende neue Lichtmeldung. MQTT-Versand allein ist kein Licht-Erfolg.

[PWA-HTML](../../bridge/pwa/index.html) und [app.js](../../bridge/pwa/app.js) bieten Livebild öffnen/schließen, Vollbild und Licht. Der Stream wird bedarfsgesteuert genutzt und beim Verlassen/Ausblenden beendet. Die Desktopansicht verwendet die Geräteimplementierung. Lichtstatus ist keine Leerlaufprüfung für Tapo.

Prüfanker: [Bridge-Tests](../../tests/test_bridge.py), insbesondere fragmentierte Frames, CSRF und unbestätigter Lichtbefehl. Frühere Nutzerbestätigung zu Kamera/Licht ist in [PWA-Doku](../../docs/pwa.md) berichtet; hier keine neue Hardwareprüfung. Siehe [Tapo](tapo.md).

## Kamera/Licht · OctoPrint-Vergleichs-Entwurf 2026-11-29

[PWA-App](../../bridge/pwa/app.js) stellt bei Fehler des bestehenden MJPEG-Endpunkts `/devices/camera` höchstens fünf verzögerte Wiederverbindungsversuche an; manuelles Schließen und Verlassen der Kameraansicht stoppen die Wiederverbindung. Keine neue dauerhafte Kameraverbindung oder RTSP-Pipeline. Optionale [AutoLight](../../bridge/auto_light.py) reagiert nur auf bestätigte Start-/Ende-Zustandsübergänge, löst Lichtsteuerung über die bestehende bestätigte `set_printer_light`-Route aus und lässt manuellen Befehlen Vorrang. Lichtaktionen werden seriell verarbeitet. Entwurf nicht am Drucker geprüft, standardmäßig Lichtautomatik aus.

## Produktive Erweiterung vom 29. November 2026

Gemeinsamer `pwa/camera-stream.js` für Desktop und PWA: tatsächliche MJPEG-Frame-Ankunft, EOF/20-s-Timeout, maximal fünf Wiederverbindungen, 1/2/4/8/15-s-Backoff. Stop bei manueller Schließung, Verlassen/Ausblenden. `auto_light` optional, manuelle Priorität; bestätigte serialisierte Lichtfunktion und gemeinsame Schaltsperre.

337 lokale Python-Tests und synthetische Browserprüfungen; NAS-Testimage separat geprüft. `bambu-spoolman-plus:nas-archive-20261129` produktiv gesund, A1 frisch IDLE/verbunden, Archivmount und Videoliste geprüft. Inaktivität aktiviert/30 Minuten, Lichtautomatik aus/konfigurierbar. Ein echtes Kamerabild lesend bestätigt; keine Geräte-Schreibtests. [Betrieb und genaue Grenzen](../../docs/nas-archive.md).
