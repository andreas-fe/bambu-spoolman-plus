# Entwicklung und Pflege

[INDEX](INDEX.md) · [Projektstand](PROJECT_STATE.md) · [Entscheidungen](DECISIONS.md) · [Betrieb](operations.md)

## Einstieg und Tests

1. Git-Wurzel prüfen, `git status --short` und relevante Diffs lesen. Bei diesem Snapshot liegen viele vorbestehende Änderungen vor.
2. INDEX, PROJECT_STATE und nur relevante Module lesen; technische Behauptungen im verlinkten Code nachprüfen.
3. Python 3.11 gemäß [CI](../.github/workflows/test.yml) und [Dockerfile](../bridge/Dockerfile); Abhängigkeiten aus [requirements](../bridge/requirements.txt), zusätzlich pytest. Kein Frontend-Buildschritt im Dockerfile.
4. Aus der Repository-Wurzel `python -m pytest -q` mit einer geeigneten isolierten Umgebung. Gezielter PWA-Test: `python -m pytest -q tests/test_bridge.py -k 'mobile or pwa'`. Fixtures setzen temporäre DB und Testkonfiguration; reale Geräte sind kein Ersatz für diese Tests.
5. Reine Dokumentation: relative Markdownlinks, Quellen, Begriffe und Statusangaben prüfen; bei dieser Aufgabe zusätzlich Bestandsdateien per SHA-256 vergleichen. Nicht den Server mit produktiven Einstellungen für eine Dokumentationskontrolle starten.

[Tests](../tests/test_bridge.py) schützen unter anderem Buchungen, Kamera/Licht, Abschaltung, Journal und mobile Routen. Weitere fachliche Tests sind auf den Modulseiten verlinkt. Lokale Tests bestätigen keine reale Installation oder Hardware.

## Pflege und Handover

Nach jeder Entwicklungsaufgabe verpflichtender Arbeitsablauf für künftige Agenten; kein installierter Hook oder automatischer Dienst:

1. Betroffene Modulseite mit konkreten Codequellen und Verifikationsdatum aktualisieren. Veraltete Aussage ersetzen, nicht widersprüchliche Absätze anhängen.
2. PROJECT_STATE auf aktuellen Arbeitsbaum/Commit, offene Fehler und nächste Aufgaben bringen. Entscheidungen mit Grund und Herkunft in DECISIONS erfassen.
3. Wiki-CHANGELOG nur für Wissensbasisänderungen pflegen; fachliche Änderungen zusätzlich im bestehenden Anwendungs-CHANGELOG nach Repository-Konvention.
4. Links und Konsistenz prüfen. Ausgeführte Tests mit Ergebnis, Umfang und Einschränkungen nennen. „Historisch berichtet“ nie in „hier getestet“ umwandeln.
5. Übergabe nach folgender Vorlage; keine komplette Chatabschrift und keine geheimen Konfigurationswerte speichern.

## Handover-Vorlage

- Stand: Datum, Commit und relevante uncommittete Dateien.
- Ziel und Ergebnis: geändertes Verhalten beziehungsweise reine Dokumentation.
- Betroffene Quellen/Wikiseiten: relative Links und wichtige Symbole.
- Entscheidungen: IDs oder neuer Beschluss mit Herkunft.
- Prüfung: genaue Befehle, Ergebnis, simuliert/lokal/Hardware, Einschränkungen.
- Offen: Reproduktion, erwartetes Verhalten und nächster konkreter Schritt; Unverifiziertes markieren.
- Betrieb: Migration/Restore/Deployment nur falls tatsächlich ausgeführt, mit verbleibenden Risiken.

Für Fehler einen kurzen Eintrag in PROJECT_STATE anlegen: Symptom → Reproduktion → Quelle → Status → nächster Nachweis. Größere Fehlerlisten erst bei tatsächlichem Bedarf auslagern.

## Lokale Browserprüfung Spulenwechsel

Synthetischer Server ohne Worker, produktive Daten oder MQTT-Client: aus Repositorywurzel `python tests/ui/spool_change_preview.py`. Er verwendet eine neue temporäre Datenbank und lauscht nur auf Loopback. Server nach Prüfung mit Ctrl-C beenden.

Optionales Browserwerkzeug außerhalb des Projekts installieren: `npm install --prefix /tmp/spool-ux-browser --cache /tmp/spool-ux-npm-cache playwright`, anschließend `PLAYWRIGHT_BROWSERS_PATH=/tmp/spool-ux-browsers /tmp/spool-ux-browser/node_modules/.bin/playwright install chromium`. Prüfung: `NODE_PATH=/tmp/spool-ux-browser/node_modules PLAYWRIGHT_BROWSERS_PATH=/tmp/spool-ux-browsers node tests/ui/spool_change.cjs`. Sie navigiert ausschließlich zum synthetischen Loopback-Server, löst keine Geräteaktion aus und schreibt Ansichtsaufnahmen nach `/tmp/spool-ux-{desktop,mobile}.png`.

2026-11-29: Chromium 1440×1000 und 390×844, Suche nach Hersteller/Material/Name/ID, Tastatur/Enter/Escape, gesperrte Doppelbindung, Transparenz/ungültige Farbe, explizite Kalibrierungswahl, kein horizontaler Überlauf bestanden; Aufnahmen visuell geprüft. Zusätzlich `node --check` beider JS-Dateien und vollständige Python-Suite: 297 bestanden. Reale Bildschirmtastatur/Screenreader und Geräte-Rücklesen sind durch diese Prüfung nicht bestätigt.

Erweiterung 2026-11-29: Die synthetische UI-Fixture enthält eine bestätigte Beispiel-Profilzuordnung. Browserprüfung erwartet für diese Rolle automatische Vorauswahl und prüft anschließende manuelle Standardwahl auf beiden Oberflächen. Python-Suite aktuell 300 Tests erfolgreich; Memory-/Bridge-Tests prüfen Persistenz und Lernen ausschließlich nach Erfolg. Keine Hardwarebefehle aus diesen Tests.

## Synthetische Archiv-/Betriebsprüfung

`python -m pytest -q` umfasst Archiv/FTPS-/MQTT-/Tapo-Mocks, interlock, Neustarts und Header-/CSRF-Prüfung. Der neue UI-Server `python tests/ui/operations_preview.py` startet ohne Worker auf Loopback, benutzt ausschließlich temporäre Daten und blockiert physische Geräterouten. Mit vorhandenem Playwright: `NODE_PATH=/tmp/spool-ux-browser/node_modules PLAYWRIGHT_BROWSERS_PATH=/tmp/spool-ux-browsers node tests/ui/operations.cjs`. Danach Server beenden. Die UI-Fixture bietet synthetisches `/timelapse`, keinen echten Gerätenachweis.

Aktuell lokal Python 3.14.10; für die Produktionskompatibilität wurde die vollständige Suite zusätzlich in einem getrennten Python-3.11-NAS-Testimage ohne Netzwerk und ohne produktiven Datenmount ausgeführt. Node ist nur in der lokalen Browser-/Syntaxumgebung vorhanden; zwei Node-Tests sind im NAS-Testimage deshalb übersprungen. Konkrete Zählstände im aktuellen Betriebsnachweis; nicht mit historischen 300 Tests verwechseln.

Archiv-Erweiterung 2026-11-29: 345 Tests lokal, NAS Python 3.11 343 bestanden und zwei Node-Tests lokal erfolgreich. `tests/ui/operations.cjs` prüft nun 2-Datei-Stapelkopie/-restore, 4-Datei-Löschung und zweistufiges Mehrfachverschieben mit Mengenbestätigungen sowie NAS-Bild/Details/3D und Quellenfarben in beiden Oberflächen. Temporäre Fixture weiterhin ausschließlich synthetisch und nach Prüfung beenden.

Korrekturrunde 2026-11-30: 354 lokale Tests, NAS Python 3.11 352 bestanden/2 Node-Tests lokal erfolgreich. Neue Fälle: identische Inhalte/mehrere Quellen, signierte Dedup-Move-Quellen, explizite Offline-NAS-Löschung und Crashrest, verifizierte Altduplikat-Bereinigung/Corruption, reine G-Code-Geometrie/PNG/API ohne Druckfreigabe. Browserfixture prüft Modal-Ortswahl und 503-Fehlerfreigabe statt endlosem Warten sowie G-Code-Ansicht auch mobil. Produktionsdaten nicht für diese Tests verwendet.

Root-/FTPS-/Vorschaukorrektur 2026-11-30: 359 Tests lokal, NAS 357 bestanden/2 Node-Tests lokal erfolgreich. Neue Adaptertests kompilieren nur die tatsächliche FTPS-Klasse (kein App-/Datenbankimport) und prüfen Datenkanalschluss vor FTP-Antwort sowie Abbruch ohne Erfolg. Restoretests prüfen vollständige/unterbrochene Abschlussfehler und Rootziel. PNG-Test prüft größere gefüllte Fläche bei größerer Bahnbreite. Browserprüfung erwartet automatische G-Code-Bilder vor Detailöffnung und Rootvorgabe auf Desktop/PWA. Hardware-Restore ist getrennt im Betriebsnachweis dokumentiert.
