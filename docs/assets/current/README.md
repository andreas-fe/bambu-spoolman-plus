# Aktuelle Screenshots

Stand: 30. November 2026. Die älteren Aufnahmen stammen vom 17. November, die Spulensuche vom 29. November und die Speicherbrowser-Bilder vom 30. November. Die PNG-Dateien wurden mit einem Browser aus den aktuellen Python-/Jinja-Vorlagen dieser Anwendung gerendert. Produkte, Hersteller, Rollen, Auftragsnamen, Journalzeilen und Energiemesswerte sind ausschließlich künstliche Dokumentationsdaten. Es wurden keine produktiven Datenbanken, privaten Konfigurationen oder Kameraaufnahmen verwendet. Die Aufnahmen lösten keine Geräteaktionen aus.

| Datei | Bereich |
|---|---|
| printer.png | A1-Status, Fortschritt, Restzeit und aktiver Schacht |
| spool-picker-desktop.png | Neue gemeinsame Spulensuche, Bestands-/Druckertrennung und gemerktes Beispielprofil (29.11.) |
| spool-picker-mobile.png | Mobile Combobox mit Farbchips und anderer Schachtbelegung (29.11.) |
| ams-lite.png | Grafisches AMS Lite, Rollenwahl und Material-/Farbvergleich |
| spools.png | Suchbare physische Spulen |
| products.png | Produktstammdaten einschließlich Leerspulengewicht |
| weighing.png | Ausgefüllte Wiegekorrektur mit Rechenvorschau |
| journal.png | Beispielbuchungen, Abbruch und manuelle Korrektur |
| camera.png | Kamera geschlossen, Lichtschalter oberhalb der Bildfläche |
| power.png | Tapo-Bedienung und künstliche Messwerte |
| auto-power-off.png | Auftragsbezogene Abschaltung mit Verzögerung |
| storage.png | Frühere Druckerspeicheransicht mit Beispieldaten (17.11.) |
| storage-browser-desktop.png | Desktop mit Speicherwerten, Quellenreitern, Tags und G-Code-Miniatur |
| storage-browser-pwa.png | Mobile Speicheransicht mit Tags und gespeichertem G-Code-PNG |
| storage-gcode-3d.png | Synthetische Werkzeugschale im interaktiven Druckweg-Betrachter |
| storage-card-settings.png | Einstellung der microSD-Nennkapazität mit 32 GB als Vorgabe |
| storage-start.png | Modellplatte, Druckbettoberfläche, Filamentzuordnung und Startprüfung |
| connections.png | Lokale Verbindungseinstellungen mit künstlichen Werten |
| light-overview.png | Übersicht im hellen Design |
| light-products.png | Lesbare Tabellenaktionen und Sortierung im hellen Design |
| spool-price.png | Euro-Kaufpreis und Bezugsmenge einer Beispielrolle |
| cost-settings.png | Stromtarif für künftige Aufträge |
| inventory-management.png | Zusätzliche Inventarverwaltung eingeklappt |
| print-costs.png | Material-/Stromkosten mit Messabdeckung eines Beispieldrucks |
| settings.png | Simulation, Zuordnung und deaktivierter Flusszuschlag |

Die Gerätezustände sind Beispieldaten und kein Hardwaretestnachweis. Die Kamera bleibt bewusst geschlossen; das Bild enthält keinen künstlich als Livebild ausgegebenen Stream. Der Stand der Hardwareprüfungen steht in [DEPLOYMENT.md](../../../DEPLOYMENT.md). Die ältere Aufnahme `../gui-v2.4.3.jpg` ist eine historische Oberfläche und beschreibt nicht den heutigen Plus-Stand.

Die neuen Spulensuche-Aufnahmen wurden aus der isolierten UI-Fixture erzeugt, für die Darstellung mit verkürztem synthetischem Farbnamen. Keine produktive Datenbank oder Geräteverbindung.

Für die Speicherbrowser-Bilder rendert Chromium die echten Vorlagen mit der [isolierten Browser-Fixture](../../../tests/ui/operations_preview.py), eigener synthetischer G-Code-Geometrie und beispielhaften Volumenwerten. Dieselbe Datei wurde in das Testarchiv kopiert. Die PWA lädt ihr PNG bei gesperrter Modellroute aus dem gemeinsamen Bildcache. [Kontext der Bilder](../../storage-browser.md)
