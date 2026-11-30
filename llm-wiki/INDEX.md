# LLM-Wiki · BambuLab Spoolverwaltung

Stand: 2026-11-18. Stufe 1: kleine versionierbare Markdown-Wissensbasis, ohne Datenbank oder RAG.

Start: [Projektstand](PROJECT_STATE.md) → [Architektur](ARCHITECTURE.md) → betroffenes Modul.
[Entscheidungen](DECISIONS.md) · [Wiki-Änderungen](CHANGELOG.md) · [Betrieb](operations.md) · [Entwicklung und Handover](development.md) · [AGENTS](../AGENTS.md).

| Modul | Nachschlagen bei |
|---|---|
| [Speicherbrowser](../docs/storage-browser.md) | Desktop-/PWA-Screenshots, Speicherschätzung, Vorschau- und Bereinigungsfluss |
| [NAS-Archiv](modules/nas-archive.md) | Quellen-Tags, Inhaltsidentität, Speicherort-Löschdialog, G-Code-/NAS-Vorschau/3D, FTPS-Jobs und Schaltsperren |
| [printer](modules/printer.md) | MQTT, Status, Druckdateien, Druckstart |
| [AMS](modules/ams.md) | Spulenwechsel mit Farbchip-Suche, Rollenbindung, Material/Farbe, gemerkte Drucksteuerung |
| [RFID-Busquellen](rfid-ams-lite-research.md) | Originale AMS-Lite-Leser, NFC-Pakete, Firmwaregrenzen und passive Messoptionen |
| [filament](modules/filament.md) | Produkte, Rollen, Bestand, Austausch |
| [camera](modules/camera.md) | Stream, Licht, Vollbild |
| [tapo](modules/tapo.md) | Steckdose, Messung, Abschaltautomatik |
| [desktop-gui](modules/desktop-gui.md) | Desktop-Weboberfläche |
| [PWA](modules/pwa.md) | mobile Navigation, Installation, Push |
| [3MF-Druckvorprüfung](../docs/preflight.md) | Filamentbedarf, AMS-Zuordnung und Bestand |
| [costs-journal](modules/costs-journal.md) | Kosten, Buchungen, Historie, Diagnose |

Quellenregel: Links auf Implementierungen benennen die verantwortlichen Dateien/Symbole. „Codegeprüft“ bedeutet statisch geprüft, keine Hardwarefreigabe. Projektchatentscheidungen stammen aus „LLM Wiki planen“ (Chat-ID `6afd938a-5cdc-83eb-afbf-950a72e22c70`) und dem aktuellen Auftrag. Frühere Test-/Deploymentberichte sind keine hier wiederholten Prüfungen. Bei Widersprüchen Code erneut lesen und offene Frage festhalten.

Bestehende ausführliche Dokumentation: [README](../README.md), [Bedienung](../docs/user-guide.md), [Deployment](../DEPLOYMENT.md), [PWA](../docs/pwa.md), [Architektur](../docs/architecture.md). Gezielt lesen; nicht alles in jeden Kontext laden.

Öffentlicher Einstieg zum aktuellen Funktions-, Test- und Betriebsstand: [Aktueller Stand](../docs/current-state.md).
