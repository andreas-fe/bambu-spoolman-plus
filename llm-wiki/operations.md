# Betrieb

[INDEX](INDEX.md) · [Architektur](ARCHITECTURE.md) · [Entwicklung](development.md)

Codequellen: [Dockerfile](../bridge/Dockerfile), [Compose](../docker-compose.yml), [Konfigurationsvorlage](../.env.example), [runtime_config](../bridge/runtime_config.py). Ausführliche Verfahren: [DEPLOYMENT](../DEPLOYMENT.md), [Plus-Betrieb](../docs/plus-operations.md), [PWA](../docs/pwa.md).

- Standardport 7913; `/health` meldet Version, Simulationsmodus und Inventarbackend ([Bridge](../bridge/bridge.py), `health`). Kein Health-Erfolg beweist Hardwarefunktion.
- `INVENTORY_BACKEND` entscheidet zwischen `internal` und `spoolman`; Code-Default ist `spoolman`. Am 2026-11-25 produktiv `internal` und Echtbetrieb geprüft. Kein stiller Fallback bei internen Buchungsfehlern.
- `DB_PATH` und `MAPPING_FILE` gehören ins persistente Datenverzeichnis. Geräte-Overrides liegen in `device-settings.json`; Werte niemals ins Wiki kopieren. Native Exporte ersetzen kein vollständiges Betriebsbackup.
- Vor Migration/Restore konsistentes SQLite-Backup über Backup-API erstellen, private Konfiguration, Push-Dateien, Quellstand und passendes Image geschützt mitsichern. Testrestore getrennt von Produktion; produktive Schreiber beim Umschalten stoppen. Details im Betriebsleitfaden.
- `web-push.sqlite3` und `web-push-private.pem` sind separate private Push-Persistenz ([push_notifications](../bridge/push_notifications.py)); Inventarexport enthält diese nicht.
- Nach Restore zuerst Backend, DRY_RUN, offene/unklare Aufträge, Zuordnungen und Abschaltautomatik prüfen. Unklare externe Buchungen oder Schaltversuche nicht einfach erneut auslösen.
- Proxy/TLS ist optional über [Proxy-Beispiel](../docker-compose.proxy.example.yml); ein bestehendes Netz und Zugangsregeln müssen passen. PWA-Installation/Push benötigen passenden sicheren Browserkontext. Keine öffentliche Freigabe durch Wiki-Auftrag.

## Aktueller Speicherbrowser

Der jüngste dokumentierte Referenzstand ist `preview-priority-20261130` aus `549019b`. Der Bildcache liegt im vorhandenen dauerhaften App-Datenverzeichnis. Archivindex und Archivdateien liegen im separaten Archivmount. Der Bildcache lässt sich aus den Quellen regenerieren. Archivinhalte benötigen weiterhin ein eigenes Backup. Nach einem Neustart kann die Bereinigung nach rund fünf Minuten anlaufen und prüft jede erreichbare Quelle unter derselben Sperre wie der Dateizugriff. [Betriebsnachweis](PROJECT_STATE.md#2026-11-30--automatische-vorschau-ohne-seitensperre) · [Bereinigungsdiagramm](../docs/flows/processing.md#tägliche-bereinigung-der-bildvorschau).

## Root-Restore und G-Code-Vorschauen produktiv

2026-11-30: `bambu-spoolman-plus:restore-ftps-20261130`, Code `233b855`, gesund und alle Bridge-Dateien per SHA bestätigt. Nach reproduziertem Timeout des bisherigen Restorepfads A1-Uploadadapter korrigiert: TLS-Datenkanal schließen, dann Abschlussantwort; neue Verbindung für vollständigen Größen-/SHA-Vergleich, danach eindeutige Veröffentlichung und zweite Vollprüfung. Kein automatischer Wiederholungsupload.

Reale zuvor fehlgeschlagene Nutzerdatei über geschützten Job im Root erfolgreich: **1/1, 668.978 Bytes**. Keine Überschreibung und kein Druck. Inventar, Bestand, AMS-Bindungen, Flussprofile, Journal, Kosten und Einstellungen unverändert; Archivoriginale/Metadaten unverändert und eine bestätigte Root-Quellassoziation ergänzt. Datei darf bei Rollback erhalten bleiben; nicht automatisch entfernen oder erneut übertragen.

Frischer IDLE/Heiz-/AMS-/RFID-Nachweis vor Umschaltung, keine offenen Jobs/Transfers. Vollständige doppelte Backups und getrennte verlustfreie Testrestores/Integrität bestätigt. Nach unterbrochenen SSH-/Umschaltaufrufen jeweils tatsächlichen Quell-/Konfigurations-/Containerstand geprüft und Wiederanlauf kontrolliert vervollständigt; keine aktuellen Daten zurückgesetzt. Finale gestoppte SQLite-/Archivbytes doppelt gehasht, unveränderten bereits zweifach verifizierten Quell-/Konfigurationssnapshot wiederverwendet. Alle Mounts/Netze/Ports/Modi erhalten. Vorhandene Abschalt-Fehlversuchssperre bleibt bestehen; Tunnel/MCP beendet.

359 lokale Tests; NAS 357 bestanden/2 Node-Tests lokal erfolgreich. Synthetische Desktop/PWA-Prüfung: Rootvorgabe, automatische G-Code-PNG-Erzeugung vor Detailöffnung, gefüllte Bahnbreiten-/Höhenkörper, mobile Bild-/3D-Ansicht. Produktionsprüfung liest Zustand/Tags und stellt die konkret fehlgeschlagene Nutzerdatei wieder her; keine Druck-/AMS-/Licht-/Tapo-Aktion oder produktive Dateilöschung. Zurückwechseln nur Image/Quellen/Compose/Umgebung, aktuelle Daten und wiederhergestellte Dateien erhalten. [Grenzen](../docs/nas-archive.md).

## Archivkorrekturen und G-Code produktiv

2026-11-30: `bambu-spoolman-plus:storage-fix-20261130`, Code `7c22587`, gesund und vollständig per SHA-256 bestätigt. Vor Stop verbundener frischer IDLE, Null-Heizsollwerte/Phase und passiver MQTT-Nachweis AMS/RFID 0. Begrenzter Zusatzlistener beendet; keine offenen Jobs/Transfers/Datei-/Kamerasitzung. Vorhandene Fehlversuchssperre der 30-Minuten-Automatik unverändert erhalten, nicht für Deployment reaktiviert.

Konfiguration, Quellen, Compose, Altimage und sämtliche Daten/Archivbytes gesichert. SQLite-Backup-API, Hashprüfung, zweite lokale Kopie und getrennte verlustfreie Inventar-/Archiv-Testrestores bestätigt, einschließlich finaler Sicherung bei gestoppter Bridge. Eine unterbrochene große Sicherungsübertragung vor Wechsel separat vollständig vervollständigt/nachverifiziert. Alle Mounts/Netze/Ports/Modi/Einstellungen und nativen Tabellen unverändert; Archivdatensätze, Quellassoziationen und alle Dateihashes erhalten. Keine automatische Altduplikat-Löschung.

354 lokale Tests; NAS Python 3.11 352 bestanden/2 Node-Tests lokal erfolgreich. Synthetische Desktop/PWA-Prüfung einschließlich Dedup-Move, Speicherort-Löschdialog/Fehlerfreigabe, Cachefilter und mobilem G-Code-PNG/3D bestanden. Produktiv neue Oberflächenbestandteile, Health/Inventar/Geräte/Speicher, tatsächlicher Speicherortvergleich und lokale NAS-3MF-Details rein lesend bestätigt. Kein produktiver Upload-/Lösch-/Geräte-Schreibtest; Tunnel/MCP beendet, Variablen fehlen.

Rollback ohne Datenüberschreiben: vorheriges `nas-browser-20261129` mit gesicherten Quellen/Compose/Umgebung starten, aktuelle Inventar-/Archivdaten erhalten. Lokale Löschreste `.deleting` zuerst mit neuem Code/Index abgleichen: bei noch indexierter Datei wiederherstellen, bei bereits gelöschtem Indexeintrag Bereinigung abschließen. Nicht manuell alte Indexkopien über neue Dateien legen. Vor beabsichtigter Altduplikat-Bereinigung UI-Bestätigung und vollständige Hashprüfung abwarten. [Bedienung und Grenzen](../docs/nas-archive.md).

## Mehrfachauswahl und gemeinsame Archivansicht produktiv

2026-11-29: `bambu-spoolman-plus:nas-browser-20261129`, vollständiger Quellstand `85db74e`, gesund und per SHA-256 bestätigt. Zusätzliche Erweiterung nach Merge von PR #3, über PR #4 veröffentlicht. Vor Stop frischer verbundener IDLE und positiv bestätigter Idle-Countdown; keine offenen Aufträge/Archivjobs/FTPS-/Kameraverbindung. Bisherige Konfiguration, Quellen, Compose und `nas-archive-20261129`-Image gesichert. Produktive Archivdatei samt Index und Originalbytes mit voller Prüfsumme geschützt gesichert, zweite Kopie verifiziert. Finale gestoppte konsistente SQLite-Sicherungen, separater verlustfreier Inventarrestore und Archivrestore mit neuer additiver Tabelle erfolgreich.

Alle Mounts/Netze/Ports, Inventarmodus/Echtbetrieb, Umgebung und Einstellungen unverändert; nur Hauptimage gewechselt. Native Tabellen unverändert, alle Archivmetadaten und Bytes erhalten. Health, Desktop/PWA, Inventar/Geräte/Speicher, Quellenreiter/-farben und Archivstatus erfolgreich; vorhandene NAS-3MF lokal auf Metadaten/Platten geprüft, Drucker-/Archivvergleich lesend erfolgreich. Keine produktive Transfer-/Lösch-/Druck-/AMS-/Licht-/Tapo-Aktion. Inaktivitätsabschaltung weiterhin aktiviert/30 Minuten; Tunnel/MCP beendet, aktive Variablen fehlen.

345 Tests lokal; NAS Python 3.11 343 bestanden/2 mangels Node übersprungen (lokal bestanden). Synthetische Browserprüfung Desktop/Mobil einschließlich zweifach bestätigtem Mehrfachverschieben und lokalem NAS-3D erfolgreich. Rollback nicht benötigt: vorheriges Image/Quellen/Compose/Umgebung einsetzen, aktuelle Daten und Archivdateien erhalten. Additive `printer_copies` kann beim alten Image bestehen bleiben. Backup des Archivindexes und aller `<ID>.data` zusammen; keine alten Daten über neue schreiben. [Bedienung/Grenzen](../docs/nas-archive.md).

## NAS-Archiv und Geraeteautomatiken produktiv

2026-11-29: `bambu-spoolman-plus:nas-archive-20261129` aus vollständigem `bridge/` bereitgestellt, alle Dateien per SHA-256 bestätigt; Quellcode `c292a34`. Alter produktiver Stand `profile-memory-20261129` mit privater Konfiguration, Quellen, Compose und Daten geschützt gesichert. Prüfsummen, zweite lokale Kopie, finale gestoppte SQLite-Sicherung und isolierter verlustfreier Testrestore/Integrität/Referenzen erfolgreich. Synthetische Tests ohne produktive Datenmounts. Separates NAS-Testarchiv einschließlich Persistenz nach Neustart geprüft.

Anfangs A1 offline; Betreiber schaltete ein. Vor Wechsel frischer verbundener IDLE, keine offenen/aktiven Jobs, keine aktive Abschaltautomatik oder Datei-/Kameraverbindung. Positiv gemeldete Heizsollwerte 0, AMS/RFID unaktiv und keine Sonderphase lesend bestätigt. Der begrenzte Diagnoseclient wurde beendet. Reale FTPS-Verzeichnisse `/timelapse` und `/recorder` vorhanden; nur `/timelapse` freigegeben, aktuell keine passenden Videos.

Bestehender Datenmount, drei Netze, Ports, internes Inventar und Echtbetrieb erhalten; genau ein gesonderter Archiv-Bind-Mount ergänzt, privater Hostpfad aus vorhandener NAS-Umgebung abgeleitet. Keine geheimen Pfade/Umgebungswerte im Wiki. Produktiver Archivindex wurde geöffnet, Status/freier Speicher und leere Archiv-/Videoliste geprüft. Health, Desktop/PWA/Inventar/Geräte-/Speicherseiten, Assets, Einstellungen und lokale Vorprüfung erfolgreich. Ein echtes JPEG-Bild rein lesend empfangen und Stream geschlossen, ohne Aufnahme/Speicherung oder Lichtbefehl.

Inaktivität explizit aktiviert/30 Minuten persistiert, Countdown bei IDLE beobachtet; kein tatsächliches Ausschalten ausgelöst. Lichtautomatik bleibt aus/konfigurierbar. Sämtliche nativen Bestands-, Zuordnungs-, Profil-Erinnerungs-, Journal- und Kostendaten sowie vorherige Einstellungen erhalten; ausschließlich autorisierte Idle-Konfiguration und Fehlversuchslatch ergänzt. Tunnel/MCP weiter beendet, aktive MCP-Variablen fehlen. Kein echter Druck-, AMS-, Licht-, Tapo-, Upload- oder produktiver Dateilöschtest.

Rollback vorbereitet und nicht benötigt: bisheriges Image/Quellen sowie private Compose-/Umgebungskonfiguration wieder einsetzen; aktuelle Inventar- und Archivdaten niemals durch alte Kopien überschreiben. Archivindex und Originalbytes auch bei Rückkehr zum alten Image erhalten. Künftige Archivbackups bei ruhenden Transferjobs/gestoppter Bridge konsistent erstellen; nur Inventarexport ist kein Archivbackup. [Bedienung, Tests und Grenzen](../docs/nas-archive.md).

Betreiberfreigabe: Falls ein ausgeschalteter Drucker künftige Arbeiten blockiert, darf der Betriebsagent den vorhandenen bestätigten Einschaltweg selbstständig verwenden. In diesem Auftrag schaltete der Betreiber selbst ein. Daraus folgt keine generelle Freigabe für Abschalten, Drucken, AMS-Wechsel oder produktive Dateilöschungen.

## Bereitstellung der Flussprofil-Erinnerung

Hauptcontainer `bambu-spoolman-plus:profile-memory-20261129` läuft gesund. Vollständiges lokales `bridge/` aus dem erhaltenen Arbeitsbaum übernommen und alle Dateien im laufenden Image per SHA-256 bestätigt. Bisheriger Spulenwechsel-UX-Stand als Rückweg gesichert; kein Staging/Commit, kein Schemawechsel.

- Vor Wechsel frischer Druckerstatus: MQTT verbunden, `IDLE`, kein aktiver/offener Auftrag und keine aktive Abschaltautomatik. Finale Prüfung unmittelbar vor Stop wiederholt. Nach Wechsel erneut verbunden und `IDLE`.
- Vollständige Quellen, private Konfiguration, Daten und bisheriges Hauptimage geschützt gesichert. Unterbrochene Sicherungskomprimierung separat vervollständigt; Archivintegrität, Prüfsummen und zweite lokale Kopie geprüft. Finale konsistente Datensicherung bei gestoppter Bridge ebenfalls doppelt verifiziert; isolierte Kandidatenmigration und verlustfreier nativer Testrestore erfolgreich.
- Bisheriger Datenmount, drei bestehende Netze, interner Inventarmodus, Echtbetrieb und übrige Umgebung unverändert. Keine neuen Ports. Tunnel-Client und MCP-Adapter weiter beendet; entfernte MCP-Variablen weiter inaktiv.
- Lokal 300 Python-Tests und synthetische Desktop-/Mobile-Chromium-Prüfung bestanden. Produktiv Health, Desktop/PWA/Manifest/Inventar/Geräte-/Speicherseiten und neue Profilzuordnungsintegration geprüft. Der lesende Endpunkt liefert für ein noch nicht angelerntes Produkt keine erfundene Auswahl. Lokale 3MF-Vorprüfung sowie unveränderte Sicherheits-/Rückleseprüfungen erhalten.
- Sämtliche nativen Bestands-/AMS-Bindungs-/Journal-/Kosten-/Einstellungstabellen nach Wechsel unverändert gegenüber finaler Sicherung. Private Geräte-/Mapping-/Push-Schlüsseldateien erhalten. Kein realer AMS-/Kalibrierungs-, Druck-, Licht-, Steckdosen- oder Bestands-Schreibtest. Keine produktive Zuordnung vorab angelernt; der nächste vom Nutzer bestätigte erfolgreiche Spulenwechsel lernt sie.
- Kein Rollback nötig. Vorheriges Image und Quellen/Konfiguration erhalten; vorbereiteter Rückweg überschreibt keine seit dem Wechsel entstandenen Daten.

## Bereitstellung der Spulenwechsel-UX

Hauptcontainer läuft mit `bambu-spoolman-plus:spool-ux-20261129` und ist gesund. Vollständiges lokales `bridge/` übernommen, alle laufenden Quelldateien per SHA-256 bestätigt. Bestehender Arbeitsbaum und HEAD unverändert; kein Staging/Commit.

- Ausgangsstand, Compose-Projekt/-Dienst, Datenmount und drei bestehende Netze geprüft. Internes Inventar, Echtbetrieb und übrige Laufzeitwerte erhalten. Keine neuen Ports oder Netzfreigaben.
- Drucker zunächst offline. Betreiber bestätigte ausgeschalteten Drucker und schaltete ihn selbst ein; alte Bridge meldete weiterhin offline. Auf dieser ausdrücklichen Bestätigung und ohne aktiven/offenen Auftrag oder Abschaltautomatik umgeschaltet. Nach Neustart MQTT verbunden, Drucker `IDLE`, lesend bestätigt.
- Daten, private Konfiguration, Quellstand und bisheriges Hauptimage vor Wechsel gesichert; Prüfsummen und separate lokale Kopie verifiziert. Finale konsistente Sicherung bei gestoppter Bridge ebenfalls doppelt geprüft. Kandidatenmigration, verlustfreier nativer Testrestore sowie SQLite-Integrität/Fremdschlüsselprüfung erfolgreich. Unterbrochene erste Übertragung der Sicherung vervollständigt und vor Wechsel vollständig nachgeprüft.
- Produktiv `/health`, Desktop, `/pwa/`, Manifest, Inventar, Geräte-/Speicherseiten und neue gemeinsame Spulenauswahl-Assets erfolgreich geprüft. Lokale 3MF-Vorprüfung lehnt ungültige Auswahl sicher ab; isolierte signierte Vorprüfung und synthetischer Positivfall erfolgreich. Vorherige lokale Prüfung: 297 Python-Tests und Desktop-/Mobile-Chromium-Prüfung bestanden.
- Nach Wechsel sämtliche nativen Exporttabellen einschließlich Bestand, AMS-Bindungen, Journal, Kosten und Einstellungen gegen finale Sicherung unverändert; private Geräte-/Mapping-/Push-Schlüsseldateien erhalten. Keine Druck-, AMS-, Licht-, Steckdosen- oder Bestandsaktion ausgelöst. Echte AMS-Übertragung, FTPS und reale Smartphone-Tastatur/Screenreader in dieser Deploymentrunde nicht geprüft.
- Tunnel-Client und MCP-Adapter bleiben beendet: Hostprozesse und laufende Container geprüft. Beide MCP-Variablen weiterhin weder in aktiver Konfigurationsdatei noch Containerumgebung vorhanden.
- Kein Rollback erforderlich. Rückweg im Deploymentskript vorbereitet: bisheriges Hauptimage/Quellen/Konfiguration einsetzen, aktuelle Daten nicht überschreiben; Tunnel bleibt aus. Sicherungen und Altimage erhalten.

## Rückbau der ChatGPT-Anbindung

Am 28. November 2026 produktiv durchgeführt: Hauptimage `bambu-spoolman-plus:local-only-20261128` aus dem vollständigen lokalen `bridge/` gebaut, gesamter Image-Quellstand per SHA-256 gegen den lokalen Kandidaten bestätigt. Hauptcontainer läuft gesund. Bestehende Compose-Datei, Datenmount, alle bestehenden Netze, interner Inventarmodus und Echtbetrieb erhalten. Übrige Umgebungswerte gegen den vorherigen Container geprüft. `MCP_BRIDGE_TOKEN` und `MCP_ALLOW_POWER_ON` aus aktiver Konfigurationsdatei entfernt und ihre Abwesenheit in der laufenden Containerumgebung bestätigt.

Den vorhandenen `tunnel-control.sh stop` ausgeführt: bereits beendet, `process_running=false`. Abschließende Hostprozessprüfung ohne Tunnel-Client oder `bridge.mcp_server`, keine laufenden MCP-Adaptercontainer. Tunnel und Adapter bleiben beendet; keine Plattform-/ChatGPT-Pluginlöschung oder Schlüsselwiderrufe aus diesem NAS-Auftrag abgeleitet. Private Altartefakte und Sicherungen bleiben geschützt und inaktiv.

Vor Imagewechsel private Konfiguration, vollständigen Quell-/Dateistand, aktuelle Daten und vorheriges Hauptimage gesichert. SQLite-Backup-API, nativer Export, Prüfsummen und zweite Kopie geprüft; finale konsistente Sicherung bei gestoppter Hauptbridge. Kandidat ohne Netzwerk auf separater temporärer Datenkopie: Migration, verlustfreier nativer Testrestore, Integritäts-/Fremdschlüsselprüfung, Desktop/PWA/Inventar und lokale Vorprüfung erfolgreich. Die lokale Vorprüfungsroute wurde mit einem signierten künstlichen Cacheeintrag getestet; zusätzlich positiver synthetischer Vergleich und konservative Offlinebewertung. Keine produktiven Metadaten dafür ergänzt.

Hier erneut 295 lokale Tests bestanden. Produktiv `/health`, `/`, `/pwa/`, Manifest, Inventar, Geräte- und Speicherseiten erfolgreich; lokale Vorprüfung verwirft ungültige Auswahl mit 409. Geprüfte frühere Assistenzrouten antworten mit 404. Die entfernten Assistenz-/Adaptermodule fehlen im Image. Nach Wechsel native Exporttabellen einschließlich Bestand, Journal, AMS-Bindungen, Kosten und Einstellungen sowie private Geräte-/Mapping-/Push-Schlüsseldateien gegen finale Sicherung verglichen: unverändert. SQLite-Integrität und Referenzen einwandfrei.

Drucker vor und nach Wechsel `OFFLINE`, kein aktiver/offener Auftrag und keine aktive Abschaltautomatik. Kein bestätigter aktueller Hardware-Leerlauf verfügbar; kein Drucker eingeschaltet. Die lesenden Desktop-/PWA-Statusabfragen funktionieren, reale MQTT-/FTPS-Erreichbarkeit bleibt bei ausgeschaltetem/offline gemeldetem Drucker unverifiziert. MQTT-/FTPS-Optimierungen und lokale Tapo-Steuerung sind durch vollständige unveränderte Quellübernahme erhalten. Keine Druck-, AMS-, Steckdosen- oder Lichtaktion, keine neue visuelle Browserprüfung.

Rückweg vorbereitet, nicht benötigt: aktuellen Datenstand zunächst sichern und schreibende Bridge stoppen. Vorheriges Hauptimage sowie gesicherte Quellen/Konfiguration einsetzen, MCP-Variablen auch dabei entfernt lassen und Tunnel nicht neu starten. Aktuelles Datenvolume nicht durch eine alte Kopie überschreiben. Schema-/Datentauglichkeit des alten Images wurde für diesen Stand vorab an der Sicherung geprüft; bei späteren Schemaänderungen erneut bewerten. Details zu Datenabgleichen: [Plus-Rollback](../docs/plus-operations.md#rollback).

Die folgenden Betriebsberichte vom 25. November dokumentieren den damaligen MCP-Stand.

## Bereitstellung des MCP-Stands

Bereitstellung am 2026-11-25 abgeschlossen: Bridge-Image `bambu-spoolman-plus:mcp-20261125`, Adapter `bambu-spoolman-mcp:20261125`. Der passphrasengeschützte SSH-Schlüssel wurde über einen vom Nutzer entsperrten, erreichbaren SSH-Agent verwendet. SSH_AUTH_SOCK muss auf diesen Agent zeigen; Passphrase und Token nicht protokollieren.

Sicherungen von Quellen, privater Konfiguration, Daten und bisherigem Image sowie finale konsistente SQLite-Kopien wurden mit Prüfsummen und zweiter Kopie geprüft. Kandidatenmigration, verlustfreier nativer Testrestore, Integrität und Referenzen waren erfolgreich. Bestehende Compose-Konfiguration, Netzwerke und Datenmount blieben erhalten. Der vollständige Bridge-Quellstand im laufenden Container entspricht dem lokalen Kandidaten (SHA-256).

Produktive HTTP-Routen, MCP-stdio-Initialisierung/Werkzeugliste/Status, Token- und Loopback-Sperren sowie abgelehnte leere Vorprüfung wurden kontrolliert. Native Bestands-, Zuordnungs-, Journal-, Kosten- und Einstellungstabellen blieben unverändert. Keine vollständige NAS-pytest-Suite oder neue visuelle Browser-/Hardwareprüfung.

Der gemeinsame MCP_BRIDGE_TOKEN liegt ausschließlich in geschützter NAS-Konfiguration. Der Adapter startet bei Bedarf per privatem stdio-Startskript im Netzwerk-Namespace der Bridge, ohne Datenmount oder öffentlichen Listener. Der private OpenAI-Tunnel-Client ist inzwischen eingerichtet und bereit; ChatGPT-Plugin-Erstellung bleibt mangels Browserzugriff in dieser Sitzung beim Nutzer (siehe unten). WEB_USERNAME und WEB_PASSWORD sind nicht eingerichtet. Nach ausdrücklich freigegebener Reparatur erlaubt `MCP_ALLOW_POWER_ON=true` direktes Einschalten; Ausschaltanfragen bleiben deshalb mit 403 gesperrt. Der vorhandene HTTPS-Zugang war bereits vor dem Wechsel nicht erreichbar (Verbindung abgelehnt); keine Proxy-Änderung vorgenommen.

Rückweg: bisheriges Image, Compose und private Konfiguration sind gesichert; bisheriger Quellordner blieb geschützt erhalten. Vor Rückwechsel Bridge stoppen und aktuellen Datenstand sichern. Es wurde kein Schemawechsel benötigt. Seit dem Deployment entstandene Daten nicht durch alte Sicherungen überschreiben; siehe [Rollback](../docs/plus-operations.md#rollback). Ein fehlgeschlagener erster Konfigurationsschritt hat diesen Rückweg ohne Datenreset durchlaufen; nach Skriptkorrektur war der erneute Wechsel erfolgreich.

- Den zusammengeführten Quellstand einschließlich des vollständigen Verzeichnisses `bridge/` als Kandidat verwenden. Der ältere GitHub-Quellbranch allein enthält die späteren lokalen PWA-Erweiterungen nicht.
- Auf dem NAS aktive Compose-Konfiguration, Netzwerke, Datenmount, Backend und Betriebsmodus verifizieren. Beim Imagewechsel vorhandene Compose-Konfiguration als Ausgangspunkt verwenden. Das historische [SSH-Skript](../scripts/deploy-remote.sh) kopiert nur einzelne Bridge-Dateien und ist für diesen Modulstand ungeeignet.
- Vor dem Wechsel das bisherige Image, private Konfiguration, Quellen und Daten sichern. Prüfsummen, konsistente SQLite-Kopie und verlustfreien nativen Testimport auf separater Datenbank prüfen. Containerwechsel bei ruhendem Drucker mit dokumentiertem Rückweg zum bisherigen Image.
- Den MCP-Adapter separat als stdio-Prozess im Loopback-Netzwerk der Bridge betreiben. Bridge und Adapter erhalten denselben privaten `MCP_BRIDGE_TOKEN`. Die Web-Freigabe setzt eine eingerichtete Web-Anmeldung voraus. Nur direktes Einschalten kann nach ausdrücklicher Betreiberfreigabe separat mit `MCP_ALLOW_POWER_ON=true` aktiviert werden; Ausschalten bleibt unverändert geschützt. Vor Aktivierung den tatsächlichen HTTPS-Zugang und die Proxy-Konfiguration prüfen.
- Nach Aktivierung `/health`, Desktop und `/pwa/`, Bestands-/Zuordnungsdaten, MCP-Authentifizierung und die gemeinsame Vorprüfung kontrollieren. Schaltfreigaben mit einer abgelehnten Testanfrage prüfen, die keinen Schaltbefehl ausführt.

Handover enthält nur Konfigurationsnamen, keine Kennwörter, Tokens, Seriennummern oder realen Hostadressen. Logs und Backups vor Weitergabe gezielt redigieren.


## Private ChatGPT-MCP-Anbindung

Prüfung am 2026-11-25 auf Nutzerauftrag: Kein laufender Tunnel-Client in der NAS-Prozessprüfung, kein Client im Suchpfad oder den üblichen privaten Installationsorten. Der vorhandene stdio-Adapter ist unabhängig davon funktionsfähig. Über das bestehende geschützte Startskript wurden MCP-Initialisierung, alle neun Werkzeugnamen und `printer_status` erfolgreich geprüft. Kein schreibendes Werkzeug aufgerufen.

Offiziellen OpenAI `tunnel-client` 0.0.21 aus dem zum Prüfzeitpunkt aktuellen [Release](https://github.com/openai/tunnel-client/releases/latest) privat auf dem NAS installiert und gegen die veröffentlichten SHA-256-Prüfsummen geprüft. Profil `bambu-private` verwendet den vom Nutzer angegebenen Tunnel und das bestehende `run-stdio.sh`. Der bestehende MCP_BRIDGE_TOKEN bleibt ausschließlich beim Bridge-/Adapterzugriff; für OpenAI wird ein **separater** CONTROL_PLANE_API_KEY mit Tunnels Read + Use benötigt. Profil enthält nur eine `file:`-Geheimnisreferenz, keinen Schlüsselwert.

**Aktueller Stand (2026-11-25, ab etwa 16:29 Europe/Berlin):** Nutzer hat den separaten OpenAI-Laufzeitschlüssel lokal verdeckt hinterlegt. `tunnel-client doctor --profile bambu-private --explain` erfolgreich. Native Runtime gestartet: `process_running=true`, `healthy=true`, `ready=true`, `runtime_state=ready`; `/readyz` liefert `ready`. Kontrollierte Metadaten bestätigen den vorgesehenen Tunnel und eine Workspace-Zuordnung. Control Plane meldet aktives Polling mit erfolgreicher Anfrage und null aufeinanderfolgenden Fehlern. Client bleibt für ChatGPT-Discovery weiter aktiv. Keine Schlüsselwerte ausgegeben.

Über das vorhandene stdio-Startskript wurden erneut Initialisierung, neun Werkzeuge und der ausschließlich lesende `printer_status` geprüft. Das ist ein direkter Adaptertest; ein Werkzeugaufruf aus ChatGPT durch den Tunnel ist noch **nicht** nachgewiesen. Der Tunnel-MCP-Kindprozess läuft. Die Plugin-Suche lieferte keinen vorhandenen Eintrag; die Sitzung hat keinen Browserzugriff (Browser-Host nicht verfügbar) und keine Funktion zum Erstellen privater Plugins.

Geschützte NAS-Steuerung `tunnel-control.sh` ist vorbereitet: `doctor`, `connect`, `status`, `ready`, `stop`. `connect` nutzt die offizielle native Verwaltung `tunnel-client runtimes connect`, keine nohup-/disown-Konstruktion. TUNNEL_CLIENT_STATE_DIR und Profilverzeichnis bleiben privat. Health-/Adminzugriff ausschließlich dynamisch auf `127.0.0.1`; keine öffentliche Portfreigabe. Bridge und Proxy wurden für diese Einrichtung nicht neu gestartet oder geändert.

Für die damalige Einrichtung war ein anschließender ChatGPT-Test vorgesehen.

Ein Kontingent-/Anfragelimit ist derzeit nicht als Ursache bestätigt. Falls ChatGPT es trotz bereit laufendem Client weiterhin meldet, genaue Fehlermeldung und gegebenenfalls Retry-After prüfen; keine zusätzliche Wartefrist wurde beobachtet. Der Client muss für Discovery und spätere Aufrufe weiterlaufen. Keine automatische Einrichtung nach NAS-Neustart bislang eingerichtet.

Quellen: [OpenAI Secure MCP Tunnel](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels), [offizielles Onboarding](https://github.com/openai/tunnel-client/blob/master/docs/onboarding.md), lokale CLI-Hilfe `help quickstart`, `init --help`, `runtimes connect --help`; historische Adapterimplementierung. Keine Schlüssel, private Hostadressen oder private Logauszüge im Wiki.


## Reparatur: direktes ChatGPT-Einschalten

Nutzer meldete fehlgeschlagenes Einschalten aus ChatGPT. NAS-Diagnose bestätigte erreichbare, ausgeschaltete Tapo-Steckdose und HTTP 403 `KI-Schalten gesperrt: Web-Anmeldung muss eingerichtet sein.` Der MCP-Adapter verdeckte diesen Grund bisher mit einem allgemeinen Fehler. Nutzer hat direktes Einschalten ohne weitere Freigabe ausdrücklich autorisiert ([D08](DECISIONS.md)).

Korrektur: Bridge-Option `MCP_ALLOW_POWER_ON` (Default false). Bei true führt ausschließlich `request_tapo_power(action=on)` die vorhandene Tapo-Schaltung direkt aus; Token- und Loopback-Sperren bleiben aktiv. `done` und `result.on=true` bestätigen die tatsächliche Steckdose; Druckerboot anschließend getrennt lesen. Ausschalten behält Web-Anmeldung, einmalige Web-Freigabe und unmittelbare Leerlauf-/Workerprüfung. Unbestätigter Zustand ergibt `unknown`; keine automatische Wiederholung. MCP-Fehler sind bereinigt und maschinenlesbar, Schaltzeitlimit 40 Sekunden.

Bereitgestellt als `bambu-spoolman-plus:mcp-power-on-20261125` und `bambu-spoolman-mcp:power-on-20261125`; vorhandenes stdio-Startskript auf neues Adapterimage umgestellt, privater Tunnel neu gestartet. Bestehende Schlüssel, Compose-Netzwerke, Datenmount und Betriebsmodus erhalten. Beide bisherigen Images sowie Quellen/Konfiguration/Daten vorab gesichert, finale gestoppte Sicherung und separate Kopie mit Prüfsummen geprüft; isolierter nativer Testrestore verlustfrei. Desktop-/PWA-/Inventarrouten, Authentifizierung, ausgeschlossene Ausschaltanfrage und Datenintegrität kontrolliert. Quellstand vollständig per SHA-256 gegen lokalen Kandidaten verglichen; native Tabellen und private Zuordnungs-/Geräte-/Push-Schlüsseldateien nach Wechsel unverändert.

Auf ausdrückliche Freigabe genau einen echten MCP-Einschaltaufruf über das bestehende NAS-Startskript ausgeführt: `done`, eingeschaltete Steckdose bestätigt, unabhängige Tapo-Abfrage `on=true` bei etwa 16 W. Kein Ausschalt-, Druckstart- oder AMS-Schreibbefehl. Tunnel danach `healthy=true`, `ready=true`, `/readyz=ready`, erfolgreiche OpenAI-Polls ohne aufeinanderfolgende Fehler. Direkter Adaptertest, kein hier ausgeführter ChatGPT-Oberflächentest. Drucker bleibt eingeschaltet. Nach dem Start meldete der Drucker `connected=true`, Zustand `IDLE`.
