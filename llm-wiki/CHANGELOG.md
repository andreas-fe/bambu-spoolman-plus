# Wiki-Änderungen

## 2026-12-24 · Filamentzuordnung und Buchungsstabilität

- Belegte Fehlerpfade, eindeutige AMS-/Bestandserkennung und Schutz vor Verlust der MQTT-FINISH-Verarbeitung dokumentiert. Die manuelle Auftragszuordnung umfasst aktive Spulen außerhalb des AMS und die Startseite blendet erledigte Zuordnungen aus. 380 lokale Tests bestanden. Keine Hardwarebereitstellung, weil zum Prüfzeitpunkt ein Druck aktiv war und vor dem Datenbankwechsel Sicherung und Testimport ausstehen.

## 2026-12-01 · Progressives Timelapse dokumentiert

- [Player und Datenfluss](modules/nas-archive.md#timelapse-player), [Entscheidung D19](DECISIONS.md#2026-12-01--d19-drucker-timelapse-beim-lesen-streamen), [Projektstand](PROJECT_STATE.md#2026-12-01--progressive-timelapse-wiedergabe) und [Bereitstellung](../DEPLOYMENT.md#aktueller-produktivstand--progressives-timelapse-streaming) ergänzt.

## 2026-12-01 · Timelapse-Player und Direktdownloads bereitgestellt

- [Player und Datenfluss](modules/nas-archive.md#timelapse-player), [Bedienung](../docs/storage-browser.md#timelapse-abspielen) und [Produktivnachweis](PROJECT_STATE.md#2026-12-01--timelapse-player-und-direktdownloads) ergänzt. [D18](DECISIONS.md#2026-12-01--d18-timelapse-player-im-speicherbrowser) hält Originaldownload und temporäre AVI-Konvertierung fest.

## 2026-12-01 · Abschaltbedingungen nach Druckende korrigiert

- [Tapo](modules/tapo.md#2026-12-01--leerlauf-nach-finish) und [Projektstand](PROJECT_STATE.md#2026-12-01--leerlaufabschaltung-nach-finish) dokumentieren Live-Befund, lokale Korrektur und Testnachweis. [D17](DECISIONS.md#2026-12-01--d17-geräte-leerlauf-nach-druckende) hält die Behandlung ausstehender Zuordnungen fest.
- [Bereitstellung](../DEPLOYMENT.md#vorheriger-produktivstand--leerlaufabschaltung-nach-finish) dokumentiert den produktiven Countdown bei `FINISH` und 100 % sowie den Sicherungs- und Rückweg.

## 2026-12-01 · Direktdownloads dokumentiert

- [NAS-Archiv und Druckerspeicher](modules/nas-archive.md#direktdownloads-vom-drucker--2026-12-01) verlinkt den gemeinsamen Leseweg und seine Schutzprüfungen. [Bedienung](../docs/storage-browser.md#originaldateien-herunterladen) und [Projektstand](PROJECT_STATE.md#2026-12-01--timelapse-und-druckdateien-herunterladen) ergänzen die Desktop-/PWA-Schritte und den lokalen Prüfnachweis.

## 2026-11-30 · Dateinamen im Dashboard

- [Desktop-Modul](modules/desktop-gui.md) und [Projektstand](PROJECT_STATE.md#2026-11-30--lange-dateinamen-im-dashboard) dokumentieren Korrektur, lokale Browserprüfung und Produktivprüfung nach der kurzen MQTT-Neuverbindung.

## 2026-11-30 · Speicherbrowser und Verarbeitung dokumentiert

- [Bedienung und Screenshots](../docs/storage-browser.md) für Desktop, PWA, G-Code-Betrachter und Kartengröße ergänzt.
- [Verarbeitungsdiagramme](../docs/flows/processing.md#vorschau-von-druckerdateien-und-nas-archiven) für Vorschaupriorität, Bereinigung, Archivierung und Restore ergänzt. Architektur, Betriebsstand und Querverweise abgeglichen.
- Die neuen Aufnahmen verwenden eine isolierte Browser-Fixture. Sie dokumentieren den simulierten Speicherbrowser einschließlich gemeinsam genutztem G-Code-Bildcache.

## 2026-11-29 · NAS-Archiv und geprüfte Geräteoptimierungen produktiv

`bambu-spoolman-plus:nas-archive-20261129` läuft gesund; vollständiger Bridge-Quellstand per SHA-256 bestätigt. Quellcode-Commit `c292a34` auf dem erweiterten Draft-PR #3; ursprünglicher lokaler Branch/HEAD und alle vorbestehenden uncommitteten Änderungen erhalten. Anfangsblocker Offline-Drucker nach Einschalten durch den Betreiber aufgehoben: bestehende MQTT-Verbindung frisch `IDLE`, Heizsollwerte und AMS-/RFID-Status 0, keine aktive Sonderphase. Ein begrenzter rein lesender Zusatzlistener bestätigte diese Felder und wurde danach beendet; keine zweite permanente Verbindung.

- Draft #3 geprüft und korrigiert: HMS-Bitfelder/Module, Phase 0, Reconnect-Frische, gemeinsamer tatsächlicher MJPEG-Reader, bestätigte serialisierte Lichtautomatik mit manueller Priorität, positive Geräte-Inaktivitätsbelege, persistente Sperre unklarer Schaltversuche und kurzlebiges Header-Token statt URL.
- NAS-Archiv in vorhandener Desktop-/PWA-Speicherverwaltung: persistente Jobs und separater Bind-Mount, Streaming/Größe/SHA/Quellkontrolle, atomare Veröffentlichung, zweistufiges Move, eindeutiger Restore mit vollständigem Rücklesen, AVI/MP4 und Download/MP4-Range. Keine automatische Druckauslösung oder Aufnahme. `/timelapse` und `/recorder` am konkreten A1 lesend verifiziert; nur `/timelapse` als Timelapse-Quelle freigegeben, dort aktuell keine passenden Videos. Kein Videoerfolg erfunden.
- 337 Tests lokal (Python 3.14.10), erneut in Veröffentlichungsarbeitskopie; NAS Python 3.11: 335 bestanden, zwei Node-Tests ohne Node übersprungen und lokal bestanden. Syntax-/Desktop-/Mobile-Browserprüfungen einschließlich bestehender Spulensuche, synthetischem Kopieren/Restore/Videos und begrenztem Kamera-Reconnect erfolgreich. 32-MiB-Video mit Python-Allokationspeak unter 4 MiB. Separates NAS-Testarchiv über Containerneustart mit Hash/Metadaten bestätigt.
- Private Konfiguration, Quellen, Compose, Daten und bisheriges Image doppelt mit Prüfsummen gesichert. Finale konsistente Sicherung bei gestoppter Bridge sowie isolierter verlustfreier Testrestore/Integrität/Referenzen erfolgreich. Ursprünglicher Datenmount, drei Netze, Ports, Inventarmodus und Echtbetrieb erhalten; genau ein Archivmount ergänzt. Kein Schemawechsel.
- Produktiv Health, Desktop/PWA/Inventar/Geräte-/Speicherseiten, Archiv-/Videoliste, Einstellungen und Assets geprüft; lokaler Vorprüfungsfehler konservativ abgelehnt. Ein echtes JPEG-Kamerabild lesend empfangen, Request beendet, kein Bild gespeichert. Leerlaufabschaltung explizit aktiviert/30 Minuten persistiert, Countdown im bestätigten IDLE beobachtet; Lichtautomatik weiterhin bewusst wählbar und aus. Kein tatsächliches Ausschalten getestet.
- Sämtliche nativen Bestands-/AMS-/Profil-/Journal-/Kostendaten und bisherige Einstellungen gegenüber finaler Sicherung erhalten. Nur `idle_power_config` und `idle_power_attempt_latch` wie ausdrücklich beauftragt ergänzt. Kein realer Druck-, AMS-, Licht-, Tapo-, Upload- oder Dateilöschtest. Reale FTPS-Rückübertragung und Timelapse-Kopie mit tatsächlicher Aufnahme bleiben getrennt zu prüfen.
- Tunnel-Client/MCP-Adapter weiterhin beendet und beide MCP-Variablen inaktiv. Kein neuer Port. Rollback vorbereitet, nicht benötigt; Altimage/Quellen/Compose erhalten, aktuelle Daten und neue Archivdateien bei Rückweg niemals überschreiben.

[Bedienung und technische Grenzen](../docs/nas-archive.md) · [Betriebsnachweis](operations.md#nas-archiv-und-geraeteautomatiken-produktiv). Betreiber erlaubt künftig eigenständiges Einschalten über vorhandenen bestätigten Einschaltweg, falls ausgeschalteter Drucker die Arbeit blockiert; keine pauschale Abschalt-/Druck-/AMS-/Löschfreigabe daraus ableiten.

## 2026-11-29 · OctoPrint-Komponentenvergleich (Draft-PR #3)
- `printer_insights.py`: lesende HMS-/Druckphasen- und MQTT-Diagnose; originalen Code aus AGPL-Projekten nicht übernommen.
- `idle_power.py`: separate, bestätigte 30-Minuten-Leerlaufabschaltung (Nutzerwahl: aktiviert, Zeit 30), mit Gerätezustandsprüfung, Einmal-Token im isolierten Tapo-Worker, Abbruch bei unsicherem Zustand und ohne automatische Wiederholungen.
- `auto_light.py` und PWA: optionale Drucklichtautomatik, begrenzter Kamera-Reconnect, mobile/desktop Konfiguration.
- Neue synthetische Tests. Noch keine NAS-/Hardwareprüfung und kein Deployment; Timelapse/RFID abgelehnt.

[INDEX](INDEX.md) · [Projektstand](PROJECT_STATE.md) · [Pflegeprozess](development.md#pflege-und-handover)

## 2026-11-29 · GitHub-Dokumentation und vollständiger Quellstand

Veröffentlichung des aktuellen integrierten Produktivstands aus einer getrennten Arbeitskopie auf Basis des aktuellen GitHub-`main`. README, Bedienung, PWA-Anleitung, Architektur und Deploymentprüfstand auf den 29. November aktualisiert; [ausführliche Übersicht](../docs/current-state.md) mit Funktionsquellen, Profil-Lernablauf, 300 lokalen Tests, getrennten NAS-Prüfungen und verbleibenden Hardwaregrenzen ergänzt. Neue Desktop-/Mobile-Screenshots ausschließlich aus synthetischer Fixture.

Der veröffentlichte Bridge-Quellstand entspricht per SHA-256 exakt dem zuvor geprüften Produktivimage `bambu-spoolman-plus:profile-memory-20261129`. Lokaler ursprünglicher Entwicklungsbranch und bestehende uncommittete Arbeit bleiben erhalten; kein Reset oder pauschales Staging in diesem Arbeitsbaum. Private Konfigurationen, Datenbanken, Schlüssel, Logs und Backups ausgeschlossen; lokale Dokumentationsziele und verdächtige Zugangsdatenmuster geprüft. Kein erneutes NAS-Deployment und keine Hardwareaktion aus dieser Veröffentlichung.

## 2026-11-29 · Filamentbezogene Flussprofil-Erinnerung

Einmal erfolgreich übertragene Flusskalibrierung pro Filamentprodukt, Drucker und Düse merken und in Desktop/PWA vorauswählen; manuelle Auswahl bleibt erhalten. Erst bestätigter Transfer lernt, Standard löscht die Erinnerung. Fehlende/geänderte Profile und Produktänderungen verlangen erneute Wahl. Bestehende Sicherheits-/Rückleseprüfungen bleiben erhalten; keine Slicerprofilsynchronisierung. 300 Python-Tests und synthetische Desktop-/Mobile-Browserprüfung inklusive Vorauswahl und manueller Übersteuerung bestanden.

Produktiv bereitgestellt: `bambu-spoolman-plus:profile-memory-20261129` gesund, Drucker verbunden/IDLE, vollständiger Quellstand und unveränderte Daten bestätigt. Sicherungen/Testrestore geprüft, keine Geräteaktion ausgelöst. [Details](operations.md#bereitstellung-der-flussprofil-erinnerung).

## 2026-11-29 · Spulenwechsel-UX auf NAS bereitgestellt

`bambu-spoolman-plus:spool-ux-20261129` läuft gesund; vollständiger Quellstand per SHA-256 bestätigt. Daten/Altimage/Konfiguration doppelt gesichert, finale Sicherung und isolierter Testrestore geprüft. Bestehender Datenmount, drei Netze, interner Inventarmodus und Echtbetrieb erhalten; native Bestands-/Zuordnungs-/Kosten-/Journaldaten unverändert. Desktop/PWA und neue Auswahl-Assets geprüft, Drucker nach Neustart verbunden und `IDLE`. Tunnel und MCP-Adapter weiterhin beendet. Keine Geräteaktion oder neuer Port; tatsächliche AMS-Übertragung und echte mobile Tastatur bleiben ungeprüft. [Betriebsdetails](operations.md#bereitstellung-der-spulenwechsel-ux).

## 2026-11-29 · Spulenwechsel lokal verbessert

- Gemeinsame durchsuchbare Spulenauswahl für Desktop und PWA: echte Farbchips, Material/Name, Hersteller, gerundetes Restgewicht, unbekannte Farben/Gewichte und Transparenzmarker. Letzte erfolgreich zugeordnete Rollen werden ausschließlich im jeweiligen Browser bevorzugt; keine Favoritenverwaltung oder zusätzliche Bestandsfelder.
- Druckerwerte und aktuelle physische Bestandsbindung getrennt. Andere Schachtbelegungen sichtbar und gesperrt; Backend prüft Belegung vor Freigabe und erneut in der Zuordnungstransaktion. Bestehende Mehrfachbindungen werden nicht automatisch verändert.
- Keine automatische Standard-Profilwahl bei Rollenwechsel. Vorhandenes gemeldetes Profil wird auf Desktop nur bei unveränderter gebundener Rolle und passendem Kontext vorausgewählt. Neue Rollen benötigen bewusste Flussprofilwahl; Standard entfernt die Profilauswahl, ohne erfundene K-Werte. Materialvorlage, AMS-Metadaten und Flusskalibrierung bleiben getrennt; keine Slicerprofilsynchronisation.
- Lokal: 297 Python-Tests bestanden; Chromium-Browserprüfung mit synthetischem Bestand auf 1440×1000 und 390×844 bestanden (Suche, Tastatur, Escape, Farbvarianten, Doppelbindung und horizontales Layout). Keine Hardwareaktion und kein Deployment. Reale Bildschirmtastatur, Screenreader und Druckerübertragung sind nicht hier hardwaregetestet.

## 2026-11-28 · RFID-Busquellen und Lösungswege dokumentiert

- Recherchebericht mit festen Ständen der fünf angefragten Repositories, NFC-/Status-/Filamentpaketen, V1-/V2-/fake-Unterschieden und konkreten Zeilenverweisen ergänzt. Evidenzklassen durchgängig getrennt.
- Standard-AMS-Hardwarebericht von originalem AMS Lite und Emulator-Debugpfaden abgegrenzt. Firmwaremod-Erfolg und Raw-UID-Export nicht als belegt ausgegeben.
- Passiven RS485-Entscheidungstest, interne Reader-Messung und Aufwandsschätzungen dokumentiert, ohne Hardwarezugriff oder Umsetzung. AMS-Seite, INDEX und PROJECT_STATE verlinkt.

## 2026-11-28 · RFID-Test dokumentiert

- AMS-Modul und Projektstand um ausschließlich lesenden Test mit zwei Fremdkarten und Ohne-Karte-Kontrolle ergänzt. Slotbezug, Null-UIDs/UUIDs, beobachtete Lesestatuswechsel und fehlenden Firmwarefilter-Nachweis getrennt festgehalten.
- Bestehenden Datenpfad und konzeptionelle Erweiterung mit `spool_tags` benannt. Keine Implementierung, produktiven Konfigurations-/Datenbankänderungen oder eigenen MQTT-Steuerbefehle.

## 2026-11-28 · ChatGPT-Anbindung zurückgebaut

Produktiven Rückbau dokumentiert: neuer Hauptcontainer läuft gesund, Tunnel-Client und MCP-Adapter beendet. Aktive MCP-Variablen entfernt, bestehende Netze/Datenmount/Betriebsart erhalten. 295 lokale Tests erneut erfolgreich; doppelte geprüfte Sicherung, isolierter verlustfreier Testrestore, lokale 3MF-Vorprüfung, produktive HTTP-/404-Prüfungen und unveränderte native Daten bestätigt. Offline-Drucker als Grenze echter MQTT-/FTPS-Verifikation festgehalten. Keine Geräteaktion. Quellen/Details in [Betrieb](operations.md#rückbau-der-chatgpt-anbindung), Projektstand sowie Drucker-/PWA-/Tapo-Modulen aktualisiert.

## 2026-11-25 · Direktes Einschalten dokumentiert

- D08 aus ausdrücklicher Nutzerfreigabe ergänzt. Betrieb, Tapo-Modul, Projektstand und MCP-/Bedienanleitung um standardmäßig deaktivierte Direktfreigabe ausschließlich für Einschalten aktualisiert; Ausschaltfreigaben bleiben unverändert.
- Reproduzierten 403-Grund, konkrete MCP-Fehler, 313 lokale Tests, geprüfte doppelte Sicherungen/Testrestore, NAS-Wechsel und genau einen erfolgreichen echten Einschaltaufruf dokumentiert. Steckdose bestätigt, Drucker danach verbunden/IDLE; eingeschaltet belassen, keine Druck-/AMS-/Ausschaltaktion.
- Tunnel nach Neustart weiter gesund/bereit; ChatGPT-Oberflächentest von diesem direkten Adapter-/Hardwaretest unterschieden.

## 2026-11-25 · Tunnel nach Schlüsseleingabe gestartet

- Fehlenden-Schlüssel-Blocker in Projektstand, Betrieb und MCP-Anleitung durch tatsächliche Prüfung ersetzt: doctor erfolgreich, Runtime läuft gesund und bereit, `/readyz=ready`, Control-Plane-Polling erfolgreich, Tunnel-/Workspace-Zuordnung geprüft.
- Direkten stdio-Werkzeug-/Statustest wiederholt, Client weiterlaufen gelassen. Formularwerte dokumentiert; ChatGPT-Erstellung und Ende-zu-Ende-Aufruf mangels Browserzugriff noch offen. Keine Hardwareaktionen.

## 2026-11-25 · Private Tunnel-Einrichtung geprüft und vorbereitet

- Betrieb/Projektstand mit offizieller Clientinstallation, geprüftem stdio-Adapter, separater Schlüsselreferenz und nativer Runtime-Steuerung ergänzt.
- Fehlenden OpenAI-Laufzeitschlüssel als konkreten doctor-Blocker dokumentiert; Bereitschaft, Polling und ChatGPT-Ende-zu-Ende-Prüfung ausdrücklich ausstehend. Kein unbelegter Wartezeitpunkt für das Anfragelimit.

## 2026-11-25 · Zusammengeführten Stand bereitgestellt

- PROJECT_STATE, Betrieb und betroffene Drucker-/PWA-/Tapo-Seiten auf tatsächlich erfolgtes Deployment aktualisiert; 301 lokale Tests, konsistente doppelte Sicherungen, isolierter verlustfreier Testrestore und produktive HTTP-/MCP-Prüfungen dokumentiert.
- Unveränderte native Daten, Quellvergleich, Rückweg und erfolgreiche Wiederholung nach temporärem Skriptfehler festgehalten. Keine Hardwareaktionen.
- Offen bleiben bestehender HTTPS-Verbindungsfehler, Web-Anmeldung und konkrete MCP-Client-Anbindung; KI-Schalten bleibt gesperrt.

## 2026-11-25 · Deploymentzugang geprüft

- NAS erreichbar und öffentlicher Deployment-Schlüssel akzeptiert; privater Schlüssel passphrasengeschützt, kein erreichbarer SSH-Agent. Zugang auch außerhalb der Sandbox erfolglos geprüft.
- PROJECT_STATE und Betriebsablauf korrigiert: kein Netzwerkblock mehr, stattdessen erforderliche Schlüsselentsperrung. Keine produktiven Änderungen, Sicherungen oder Deploymentprüfungen durchgeführt.

## 2026-11-25 · MCP und Druckvorbereitung ergänzt

- Lokale Assistenzrouten, gemeinsame 3MF-Vorprüfung in Desktop und PWA sowie Tapo-Freigabe in den betroffenen Modulen dokumentiert.
- Projektstand und Betriebsablauf um die zusammengeführte Fassung, 301 bestandene lokale Tests und den blockierten NAS-Zugang ergänzt.

## 2026-11-18 · Stufe 1 eingerichtet

- Kompakte AGENTS.md und verlinkte Wissensbasis mit acht Fachmodulen, Architektur, Entscheidungen, Betrieb sowie Pflege-/Handover-Prozess erstellt.
- Arbeitsbaum mit HEAD `8f03347`, 24 vorbestehenden geänderten und 78 ungetrackten Dateien aufgenommen. Technische Aussagen gegen aktuelle Quellen geprüft; Chatwünsche und historische Berichte separat markiert.
- Pfadabweichung `/p` gegenüber `/pwa/`, überholte Abschaltwartezeit im älteren Architekturtext und noch unbestätigte Geräte-/Deploymentprüfungen festgehalten.
- Lokaler Test: `python -m pytest -q -p no:cacheprovider tests/test_bridge.py -k 'mobile or pwa'` mit vorhandener Workspace-Umgebung: **3 bestanden, 126 abgewählt**. Kein vollständiger Regressionstest, keine neue Browser-/Hardware-/NAS-Prüfung.
- Alle relativen Markdownlinks einschließlich Überschriftenanker sowie Erreichbarkeit der Wikiseiten geprüft. 123 bestehende Dateien per SHA-256 vor/nach verglichen: 122 unverändert; ausschließlich DEPLOYMENT.md wurde parallel außerhalb dieser Aufgabe aktualisiert (siehe PROJECT_STATE). Durch diese Aufgabe nur AGENTS.md und llm-wiki-Dateien hinzugefügt; keine Credentials übernommen, kein Commit oder Deployment.

## 2026-11-29 · Archiv-Mehrfachauswahl und gemeinsame Quellenansicht

- Stapelkopie, zweistufiges Verschieben, Restore und vorhandenes Mehrfachlöschen mit Mengenbestätigung/Teilfehlermeldung geprüft.
- Reiter Drucker/NAS-Archiv/Beide; Quellenhintergründe Blau/Grün plus Beschriftung. NAS-Dateien mit lokalen Details, Vorschaubild und 3D.
- Datierter Speicherortvergleich ohne unbestätigte Hashbehauptung; Wiederherstellungsorte additiv im Archivindex.
- 345 isolierte Tests und synthetische Desktop-/Mobile-Browserprüfung bestanden; Deploymentnachweis im Projektstand.

Produktivnachweis der Erweiterung: `nas-browser-20261129`, Code `85db74e`, gesund; vollständiger SHA-Abgleich, alle nativen Tabellen/Bestände/Einstellungen und vorhandene Archivbytes erhalten. NAS 343 bestanden/2 Node-Tests lokal bestätigt. Getrennte finale Backups/Testrestore und Rollback geprüft; keine produktiven Hardware-Schreibtests. Betriebs-/Deployment-/Bedienungsdokumentation aktualisiert.

## 2026-11-30 · Archividentität, Speicherort-Löschen und G-Code-Vorschau

Identische Archivbytes wiederverwenden, alte Duplikate explizit bereinigen, Tags in allen Ansichten und gemeinsamer Löschdialog mit Ortswahl/Fehlerbehandlung. Druckcache standardmäßig ausgeblendet und zuschaltbar, Einstellungen eingeklappt. Reiner G-Code mit erzeugtem Vorschaubild und interaktiven Druckwegen, keine Druckfreigabe. Prüfung/Deployment getrennt im Projektstand dokumentiert.

Produktiv bestätigt als `storage-fix-20261130` aus Code `7c22587`: gesund, alle Quelldateien per SHA, Daten/Einstellungen/Archivbytes unverändert. 354 Tests lokal, NAS 352 bestanden/2 Node-Tests lokal erfolgreich. Vollständige doppelte Sicherung und Testrestore/Altimage-Rückweg erhalten; nur lesende Produktivprüfung.

2026-11-30: Wiederherstellungsziel standardmäßig **Hauptverzeichnis (`/`)**, gemeinsam für Einzel-/Mehrfachauswahl auf Desktop/PWA und bei fehlendem API-Ziel. Druckcache und Modelle bleiben bewusst wählbar. Kein automatischer Transfer.

Restore-Nachbesserung in Prüfung: neue Kontroll-/Datenverbindung für vollständige Uploadverifikation, eng begrenzte TLS-EOF-Auflösung ohne erneutes Senden und bereinigte konkrete Fehlerdiagnosen. G-Code-PNG mit gefüllten Breiten-/Höhenkörpern und eigenem Cacheversionswechsel. 357 Tests lokal bestanden; realer neuer Restore noch zu bestätigen.

2026-11-30: G-Code auch in automatische Vorschauen aufgenommen, Erzeugung seriell und abbrechbar; synthetischer Browsertest erwartet PNG vor dem ersten manuellen Detailaufruf.

2026-11-30 produktiv bestätigt: `restore-ftps-20261130`, Code `233b855`. Standard-Restoreziel Hauptverzeichnis, A1-TLS-Uploadabschluss und frische Vollverifikation; echte Wiederherstellung der betroffenen Nutzerdatei 1/1 mit 668.978 Bytes erfolgreich, kein Druck/Überschreiben. G-Code-PNG mit gefüllten Bahnbreiten/-höhen, automatische G-Code-Erzeugung und Abbruch. 359 lokale Tests, NAS 357 bestanden/2 Node-Tests lokal erfolgreich; Desktop/PWA geprüft. Native Daten und Archivoriginale erhalten, ein bestätigter Rootort ergänzt.

2026-11-30: Das G-Code-PNG wird mit dem [gemeinsamen WebGL-Renderer](../bridge/model_renderer.py) aus dem ersten 3D-Bild erstellt. Desktop und PWA geprüft, inklusive pixelgleichem Vergleich am Desktop. 358 lokale Python-Tests bestanden.

- 2026-11-30: Speicherübersicht mit NAS-Volumebelegung, frei verfügbarem Platz, Archivgröße und Summe der gefundenen Druckdateien ergänzt.

- microSD-Nennkapazität für den Drucker einstellbar, Vorgabe 32 GB, mit gekennzeichneter Obergrenze für freien Platz.
- Lokalen Projektordner auf Betreiberwunsch in `aktuelle_Version` umbenannt und die Einstiegspfade im Wiki aktualisiert.

- G-Code-PNGs bleiben im gemeinsamen Vorschaucache über das Neuladen hinaus verfügbar. Desktop und PWA verwenden dieselben Cache-Einträge.

- Vorschaubild-Cache ohne Zeit- oder LRU-Verdrängung. Zyklische Bereinigung nur nach bestätigtem Dateibestand pro Quelle.

- Automatische Vorschaubilder blockieren Suche, Auswahl und Filter nicht mehr. Manuelle Speicheraktionen erhalten Vorrang vor der Vorschauwarteschlange.
