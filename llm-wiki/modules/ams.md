# AMS und Rollenbindung

[INDEX](../INDEX.md) · [Architektur](../ARCHITECTURE.md) · [Projektstand](../PROJECT_STATE.md)

Stand: 2026-11-18, Codeabgleich des uncommitteten Arbeitsbaums.

Zwei Ebenen: physischer AMS-Schacht → konkrete Bestandsrolle; Slicer-Filamentposition → verwendeter Schacht. T0/T1 ist keine sichere physische Schacht-ID. Quellen: [Bridge](../../bridge/bridge.py), [ams_selection](../../bridge/ams_selection.py).

[ams_control](../../bridge/ams_control.py) und [pressure_advance](../../bridge/pressure_advance.py) prüfen Schachtzustand, Material/Farbe und Drucksteuerung. [Telemetrie](../../bridge/printer_telemetry.py) bestätigt neue Druckerwerte. `/devices/ams/assign` bindet Bestand; `/devices/ams/filament` führt den bestätigten Schreibablauf aus. Unklare Antworten dürfen nicht als Erfolg gelten oder blind wiederholt werden.

[ams_ui](../../bridge/ams_ui.py) und [mobile app.js](../../bridge/pwa/app.js) bieten Vorschau/Bestätigung. Aktive oder angeforderte Schächte sind geschützt; externe Rollenbindung ist separat. Profil/K-Faktor nicht aus einer Bestandsfarbe ableiten.

Prüfanker: [Bridge-Tests](../../tests/test_bridge.py), [Drucksteuerung](../../tests/test_pressure_advance.py), [Telemetrie](../../tests/test_printer_telemetry.py). Siehe [Filament](filament.md) und [Drucker](printer.md).


## RFID-Diagnose am 2026-11-28

Rein lesender Nutzertest mit zwei eigenen MIFARE-Classic-Karten und Ohne-Karte-Kontrolle. Physischer Slot 3 durch manuelle Bambu-Studio-Aktualisierung als AMS-ID 0 / Tray-ID 2 bestätigt (`tray_reading_bits=4`, `tray_read_done_bits` f/b/f). Beide Karten: kurzer `ams_rfid_status`-Wechsel 0/1/0, danach `tag_uid=0000000000000000` und `tray_uuid=00000000000000000000000000000000`. Kontrollversuch ohne Karte: derselbe Lesezyklus und dieselben Nullkennungen, kein entsprechender Wechsel des RFID-Status beobachtet. Das ist keine gesicherte Dekodierung des Statusfelds und kein Nachweis einer Firmware-Filterregel oder erfolgreichen Kartenidentifikation.

Die Nutzer-UIDs waren weder normal noch mit umgekehrter Bytefolge oder Nullauffüllung in den erfassten Kennungsfeldern vorhanden. Ein `success` für den Leseauftrag ist von einer erkannten Karte zu unterscheiden. Delta-Reports während des Lesens enthielten teils nur die Tray-ID; fehlende Felder sind kein neuer gültiger Identitätswert.

Quellen im Projekt: [PrinterTelemetry.update](../../bridge/printer_telemetry.py) übernimmt aktuell keine `tag_uid`/`tray_uuid`; [Bridge.on_connect](../../bridge/bridge.py) fordert Status aktiv an und wurde deshalb nicht als Diagnosecallback genutzt. Separater Listener abonnierte nur Reports, ohne Publish, ohne DB-Zugriff und ohne Diensteingriff. Bestehende Produktion unverändert.

Für eine spätere UID-Zuordnung existiert bereits [spool_tags](../../bridge/inventory_db.py) mit eindeutiger Kombination `tag_type`/`tag_value` und Verweis auf eine physische Rolle. Notwendig wären deltafeste Identitäts-/Frischeverarbeitung und eine Zuordnungsintegration unter den vorhandenen Schutzregeln ([load_mapping/save_mapping](../../bridge/bridge.py)). Mit Nullwerten im Roh-MQTT genügt diese Softwareerweiterung nicht; als Alternative wäre ein separater UID-Leser mit eindeutigem Slotkontext zu prüfen. Hier wurde nichts implementiert.


## Quellrecherche zu originalen RFID Lesern

Am 2026-11-28 fünf öffentliche Repository-Stände lesend verglichen: [vollständiger Bericht mit Commit- und Zeilenverweisen](../rfid-ams-lite-research.md). Die bekannte AMCU-NFC-Antwort ist Emulatorcode, im V2-Dispatcher sogar deaktiviert. Auch die 131-Byte-Nutzlast der langen Filamentantwort ist eine Emulatorvorlage; dort nicht gesetzte UID-Bereiche beweisen nichts über Originalpakete. Ein fremder UID-Export der originalen Lite-Firmware ist nicht belegt. Der dokumentierte SPI-Readout mit ESP32 aus Aleitao2 betrifft Standard-AMS am P1S. Als nächste Hypothesenprüfung ist ein passiver RS485-Mitschnitt der Originalhardware sinnvoll; kein Mitschnitt, Flash oder Eingriff wurde in dieser Recherche ausgeführt.

## Lokale UX-Optimierung · 2026-11-29

[Desktop](../../bridge/ams_ui.py) und [PWA](../../bridge/pwa/app.js) verwenden denselben [SpoolPicker](../../bridge/pwa/spool-picker.js) mit [Stilen](../../bridge/pwa/spool-picker.css), ausgeliefert durch [PWA-Assetroute](../../bridge/pwa.py). Der native Select bleibt als Formularzustand erhalten und wird nach erfolgreicher Erweiterung verborgen. Combobox mit `aria-expanded`, `aria-controls`, `aria-activedescendant`, Listbox/Optionen; Pfeile, Home/End, Enter, Escape und Tab. Touch-Auswahl und begrenzte Listenhöhe, ohne neue UI-Abhängigkeit.

Suche über exakten Materialtext, Bezeichnung, Hersteller und ID (auch `#ID`), ohne Groß-/Kleinschreibung. Zuletzt erfolgreich verwendete IDs im lokalen Browser zuerst, übrige Rollen nach Material/Name; jeder Eintrag genau einmal. Der Passend-Filter nutzt wie bisher Materialfamilie und exakte RGB-Farbe; Erklärung und Ausschalter bleiben sichtbar. Transparenz ist ein visueller Hinweis aus vorhandenem Transparenzflag, Alpha-00-Farbe oder eindeutiger Bezeichnung, keine gemessene Materialeigenschaft. Ungültige Farbe schraffiert; interne Rohfarbe `display_color` verhindert, dass der historische graue Kompatibilitätsersatz als echte Farbe erscheint. Die technische Bestands-/Planungsfarbe bleibt unverändert.

Aktuelle Druckermeldung, aktuelle Bestandsbindung und neue Auswahl sind getrennt sichtbar. Andere gebundene Rollen sind gekennzeichnet und nicht auswählbar. `ams_review` lehnt Doppelbelegung ab, `ams_assign_one` prüft sie erneut unter `BEGIN IMMEDIATE`; keine automatische Verschiebung und keine Datenmigration. Gelöschte/geänderte Spulen und veraltete Vorschauen werden weiterhin serverseitig verworfen. Der neue manuelle Ablauf entfernt keine historischen Doppelbindungen selbständig.

„An Drucker senden“, reine Bestandszuordnung und Automapping behalten die bestehenden Schutzprüfungen und Vorschau-Token. Automapping im Desktop berücksichtigt andere Belegungen. Keine neue Behauptung über Erfolg: Material/Farbe, Flussprofil und Bindung werden wie bisher separat bestätigt; bei Teilfehlern keine neue Bindung. Aktiver und angeforderter Schacht während Druck/ Pause bleiben geschützt; andere Schächte unter bisheriger Policy bedienbar.

Bei Rollenwechsel kein stilles `-1`: Ohne bestätigte gemerkte Zuordnung das Flussprofil bewusst wählen. Seit der Erweiterung unten können bekannte Produkte ihr bestätigtes Profil automatisch vorauswählen. Nur bei unveränderter gebundener Rolle kann das tatsächlich gemeldete kompatible Profil vorausgewählt werden. PWA zeigt passende geladene Profile, entscheidet bei neuen Rollen nicht selbst. Keine geschätzten K-Werte; `calibration_choice` prüft exakte Filamentvorlage/Düse und frische Liste, MQTT-Rücklesen bleibt Pflicht. Die explizite Wahl „Standard“ ist weiterhin möglich. Kein vollständiges Slicerprofil wird übertragen.

Verifikation: 297 isolierte Python-Tests; Browserprüfung siehe [Entwicklung](../development.md#lokale-browserprüfung-spulenwechsel). Vorhandene Sicherheits-, Kalibrierungs-, Kosten- und Verbrauchstests bestanden. Keine produktiven Gerätebefehle oder Bestandsänderungen. Echte Telefon-Tastatur, Screenreader und A1-Rücklesetest sind noch nicht durchgeführt.

Produktiv seit 2026-11-29: `bambu-spoolman-plus:spool-ux-20261129` gesund, vollständiger lokaler Quellstand verifiziert, Desktop/PWA und Auswahl-Assets erfolgreich ausgeliefert, Bestandsdaten unverändert. MQTT nach Neustart verbunden, Drucker `IDLE`; kein echter AMS-Schreibtest. [Deploymentnachweis](../operations.md#bereitstellung-der-spulenwechsel-ux).

## Gemerkte Flusskalibrierung · 2026-11-29

[calibration_memory](../../bridge/calibration_memory.py) speichert bestätigte Auswahl in vorhandenen `settings` (Präfix `ams-profile:`, nicht geheim, durch Export/Restore abgedeckt). Schlüssel: Drucker, Düse, konkrete Filamentprodukt-ID; ohne Produkt-ID nur Spulen-ID. Produkt-Signatur und Snapshot des realen Profils verhindern ungeprüfte Wiederverwendung nach Produkt-/Profiländerung. Kein Zuordnen anhand von Namen, Farbe oder Herstellerähnlichkeit allein. Gleiche Herstellerfarbe bei anderem Produkt muss zunächst manuell bestätigt werden.

`GET /api/ams/profile-choice` prüft gespeicherte Auswahl und kompatible Optionen serverseitig über `filament_payload` und `calibration_choice`. Stale Profillisten werden bei bestehender Verbindung lesend abgefragt; keine Profilaktivierung durch diesen Endpunkt. Desktop `loadRememberedAMS` und PWA `loadRememberedMobile` wählen das bestätigte Profil vor, lassen manuelle Wahl zu und verwerfen verspätete Antworten nach geändertem Kontext oder manueller Auswahl. Bestehende Vorschau/Token/Leerlauf-/Schachtschutz- und Rückleseprüfungen bleiben maßgeblich.

`ams_assign_one(...,calibration=...)` merkt erst nach bestätigter Material-/Kalibrierungsübertragung gemeinsam mit der Bestandsbindung atomar. Reine Bestandsbindung, Vorschau und fehlgeschlagener/abgebrochener Transfer speichern nichts. Manuelle spätere Profilwahl ersetzt die Erinnerung; bestätigtes Standard entfernt sie. K-Werte werden weder geraten noch allein aus dem Bestand übertragen. Vollständige Slicerprofile bleiben unverändert. Fehlt ein aktueller passender Material-/Temperaturkontext im Drucker, bleibt die Übertragung wie bisher gesperrt.

300 Python-Tests und synthetische Desktop-/Mobile-Browserprüfung inklusive gespeicherter Vorauswahl und manuellem Standard bestanden. Quellen: [Memory-Tests](../../tests/test_calibration_memory.py), [Bridge-Tests](../../tests/test_bridge.py), [UI-Prüfung](../../tests/ui/spool_change.cjs). Kein echter AMS-Schreibtest.

Flussprofil-Erinnerung produktiv (2026-11-29): `bambu-spoolman-plus:profile-memory-20261129` gesund, vollständiger Quellvergleich und unveränderte Bestandsdaten bestätigt. MQTT verbunden, `IDLE`; Integration und Profilzuordnungsroute lesend geprüft. Kein produktiver Lern-/AMS-Schreibtest. [Betrieb](../operations.md#bereitstellung-der-flussprofil-erinnerung).
