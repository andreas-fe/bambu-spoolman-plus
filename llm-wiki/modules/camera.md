# Kamera, Licht und Vollbild

[INDEX](../INDEX.md) · [Architektur](../ARCHITECTURE.md) · [Projektstand](../PROJECT_STATE.md)

Stand: 2026-11-18, Codeabgleich des uncommitteten Arbeitsbaums.

[devices.camera_frames](../../bridge/devices.py) liest den LAN-Kamerastream; `register_devices` stellt Kamera- und Lichtrouten bereit. [PrinterTelemetry.wait_for_light](../../bridge/printer_telemetry.py) verlangt nach dem Befehl eine passende neue Lichtmeldung. MQTT-Versand allein ist kein Licht-Erfolg.

[PWA-HTML](../../bridge/pwa/index.html) und [app.js](../../bridge/pwa/app.js) bieten Livebild öffnen/schließen, Vollbild und Licht. Der Stream wird bedarfsgesteuert genutzt und beim Verlassen/Ausblenden beendet. Die Desktopansicht verwendet die Geräteimplementierung. Lichtstatus ist keine Leerlaufprüfung für Tapo.

Prüfanker: [Bridge-Tests](../../tests/test_bridge.py), insbesondere fragmentierte Frames, CSRF und unbestätigter Lichtbefehl. Frühere Nutzerbestätigung zu Kamera/Licht ist in [PWA-Doku](../../docs/pwa.md) berichtet; hier keine neue Hardwareprüfung. Siehe [Tapo](tapo.md).
