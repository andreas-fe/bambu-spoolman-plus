# Änderungen

## 2026-12-24 · AMS-Zuordnung und Druckbuchung stabilisieren

Ein MQTT-Paket nur mit Schacht-ID wird nicht mehr als entfernte Spule interpretiert. Ein Slot ohne gespeicherte Bestandsbindung kann für einen Auftrag nur dann automatisch einer Rolle zugeordnet werden, wenn AMS-Schacht und Slicer-Material/Farbe passen und genau eine aktive passende Spule mit unbekanntem oder positivem Restbestand existiert. Doppelte Rollen, leere Rollen und Bindungen an einen anderen Slot bleiben zur manuellen Prüfung offen. Die globale AMS-Bindung wird durch diese Einzelfall-Erkennung nicht verändert.

Ein SQLite-Sperrfehler beim ergänzenden AMS-Fingerabdruck darf die Verarbeitung eines MQTT-FINISH nicht mehr abbrechen. Die Fingerabdruckprüfung wird beim nächsten Statusbericht erneut versucht. Die vorhandene Abschaltautomatik bleibt erhalten. Der GitHub-Commit [`f72908a`](https://github.com/andreas-fe/bambu-spoolman-plus/commit/f72908a3f2880f439db7201b3d64ab8c3fd07a01) ist bereits auf `main`; die lokale Integration enthält dieselbe Zustandsmaschine. Bei einer offenen historischen Zuordnung können jetzt alle aktiven Bestandsspulen auftragsspezifisch gewählt werden. Die Auswahl verändert keine globale AMS-Belegung. Die Übersichtssektion zeigt ausschließlich Aufträge mit mindestens einer offenen, nicht eindeutigen Filamentposition. Ein einzelner exakter Material-/Farbtreffer kann automatisch zugeordnet werden; mehrere Treffer bleiben zur Auswahl offen. **380 Tests bestanden.** Vor dem Deployment wurden vollständige Sicherungen der aktiven Projektkonfiguration, Datenbanken und Archivdaten erstellt und Prüfsummen verifiziert. Ein isolierter Testimport der gesicherten Bestandsdaten bestand Integritäts- und Fremdschlüsselprüfungen. Die Bridge wurde mit den bestehenden Compose-Einstellungen aktualisiert und neu gestartet. Health und MQTT-Verbindung sind wiederhergestellt; der laufende Auftrag blieb `RUNNING`. Der erneute Start hat sieben zuvor offene historische Aufträge bei eindeutigem Material-/Farbabgleich abgeschlossen und acht Verbrauchszeilen erzeugt. Die sieben Zuordnungen betrafen abgeschlossene Jobs, nicht den laufenden Auftrag.

## 2026-12-01 · Timelapse vom Drucker früher abspielen

Der Desktop- und PWA-Player kann MP4-Bereiche beziehungsweise umgewandelte AVI-Abschnitte liefern, während der Druckertransfer noch läuft. AVI erhält nach der Aufbereitung vollständige Zeitsprünge. Der Originaldownload bleibt unverändert. [Player bedienen](docs/storage-browser.md#timelapse-abspielen)

## 2026-12-01 · Leerlaufabschaltung nach Druckende

Die Leerlaufabschaltung startet ihren Countdown auch bei sicher bestätigtem `FINISH`. Eine ausstehende manuelle Filamentzuordnung bleibt im Journal und blockiert den Countdown nicht. FTPS-Lesezugriffe der Verbrauchsermittlung sind über dieselbe Sperre gegen gleichzeitiges Abschalten geschützt. [Abschaltbedingungen](docs/nas-archive.md#licht-und-inaktivitätsabschaltung)

## 2026-12-01 · Timelapse und Druckdateien herunterladen

Im Desktop-Speicherbrowser und in der PWA lassen sich Modelle (`.3mf`), G-Code und Timelapse-Aufnahmen (`.mp4`, `.avi`) mit ihrem Originalnamen von der Drucker-Speicherkarte herunterladen. Das funktioniert im bestätigten Leerlauf auch ohne eingebundenes NAS-Archiv. [Bedienung](docs/storage-browser.md#originaldateien-herunterladen)

Timelapse-Aufnahmen vom Drucker und aus dem NAS-Archiv lassen sich per **Abspielen …** in einem Fenster mit Zeitleiste ansehen. Der Player bereitet AVI vorübergehend als MP4 auf. [Player bedienen](docs/storage-browser.md#timelapse-abspielen)

## 2026-11-30 · Lange Dateinamen im Dashboard

Das Desktop-Dashboard bricht lange Druckdateinamen innerhalb des Dateifelds um. Der vollständige Name bleibt sichtbar und die benachbarte Restzeit bleibt lesbar.

## 2026-11-29 · NAS-Archiv und korrigierte Betriebsoptimierungen produktiv

Draft #3 nach Quell-/Produktivabgleich integriert und sicherheitsrelevante Punkte korrigiert: HMS-Bitfelder/Module, MQTT-Reconnect-Frische, tatsächlicher MJPEG-Reader für Desktop/PWA, manuelle Lichtpriorität, positive Inaktivitätsbelege und persistente Fehlversuchssperre. Gemeinsamer Transfer-/Schaltinterlock für alle eigenen Abschaltpfade. Separates NAS-Archiv mit persistenten Jobs, Streaming/Hashkontrolle, zweistufigem Move, eindeutiger Restore-Datei und vollständigem Rücklesen, Video-/Download-/MP4-Range-Unterstützung sowie Desktop/PWA-Oberfläche.

337 lokale Tests, isolierte NAS- und synthetische Browser-/Mountprüfungen; genaue Ergebnisse und Grenzen in [NAS-Archiv](docs/nas-archive.md). Produktiv als `bambu-spoolman-plus:nas-archive-20261129` gesund. A1/FTPS/Timelapse-Verzeichnis/Archivmount und ein Kamerabild lesend geprüft; Inaktivität aktiviert/30 Minuten. Daten erhalten, Altimage/Rückweg gesichert. Keine Hardware-Schreibaktion oder echte Upload-/Off-/Löschprüfung.

## 2026-11-29 · Vollständiger Produktivstand und Dokumentation veröffentlicht

Öffentliche Dokumentation zu Desktop/PWA, visueller Spulensuche und gemerkter Flusskalibrierung aktualisiert. Neue ausführliche Funktions-/Betriebsübersicht, aktualisierte Bedienung/Architektur/Prüfgrenzen und synthetische Screenshots. Vollständiger bereits produktiver Quellstand inklusive bisher noch fehlender Module und Tests; 300 lokale Tests bestanden. Private Daten und Konfigurationen nicht veröffentlicht. [Aktueller Stand](docs/current-state.md).

## 2026-11-29 · Filamentbezogene Flussprofil-Erinnerung

Einmal erfolgreich übertragene Flusskalibrierung pro Filamentprodukt, Drucker und Düse merken und in Desktop/PWA vorauswählen; manuelle Auswahl bleibt erhalten. Erst bestätigter Transfer lernt, Standard löscht die Erinnerung. Fehlende/geänderte Profile und Produktänderungen verlangen erneute Wahl. Bestehende Sicherheits-/Rückleseprüfungen bleiben erhalten; keine Slicerprofilsynchronisierung. 300 Python-Tests und synthetische Desktop-/Mobile-Browserprüfung inklusive Vorauswahl und manueller Übersteuerung bestanden.

Produktiv bereitgestellt: `bambu-spoolman-plus:profile-memory-20261129` gesund, Drucker verbunden/IDLE, vollständiger Quellstand und unveränderte Daten bestätigt. Sicherungen/Testrestore geprüft, keine Geräteaktion ausgelöst. [Details](llm-wiki/operations.md#bereitstellung-der-flussprofil-erinnerung).

## 2026-11-29 · Spulenwechsel-UX auf NAS bereitgestellt

`bambu-spoolman-plus:spool-ux-20261129` läuft gesund; vollständiger Quellstand per SHA-256 bestätigt. Daten/Altimage/Konfiguration doppelt gesichert, finale Sicherung und isolierter Testrestore geprüft. Bestehender Datenmount, drei Netze, interner Inventarmodus und Echtbetrieb erhalten; native Bestands-/Zuordnungs-/Kosten-/Journaldaten unverändert. Desktop/PWA und neue Auswahl-Assets geprüft, Drucker nach Neustart verbunden und `IDLE`. Tunnel und MCP-Adapter weiterhin beendet. Keine Geräteaktion oder neuer Port; tatsächliche AMS-Übertragung und echte mobile Tastatur bleiben ungeprüft. [Betriebsdetails](llm-wiki/operations.md#bereitstellung-der-spulenwechsel-ux).

## 2026-11-29 · Spulenwechsel lokal verbessert

- Gemeinsame durchsuchbare Spulenauswahl für Desktop und PWA: echte Farbchips, Material/Name, Hersteller, gerundetes Restgewicht, unbekannte Farben/Gewichte und Transparenzmarker. Letzte erfolgreich zugeordnete Rollen werden ausschließlich im jeweiligen Browser bevorzugt; keine Favoritenverwaltung oder zusätzliche Bestandsfelder.
- Druckerwerte und aktuelle physische Bestandsbindung getrennt. Andere Schachtbelegungen sichtbar und gesperrt; Backend prüft Belegung vor Freigabe und erneut in der Zuordnungstransaktion. Bestehende Mehrfachbindungen werden nicht automatisch verändert.
- Keine automatische Standard-Profilwahl bei Rollenwechsel. Vorhandenes gemeldetes Profil wird auf Desktop nur bei unveränderter gebundener Rolle und passendem Kontext vorausgewählt. Neue Rollen benötigen bewusste Flussprofilwahl; Standard entfernt die Profilauswahl, ohne erfundene K-Werte. Materialvorlage, AMS-Metadaten und Flusskalibrierung bleiben getrennt; keine Slicerprofilsynchronisation.
- Lokal: 297 Python-Tests bestanden; Chromium-Browserprüfung mit synthetischem Bestand auf 1440×1000 und 390×844 bestanden (Suche, Tastatur, Escape, Farbvarianten, Doppelbindung und horizontales Layout). Keine Hardwareaktion und kein Deployment. Reale Bildschirmtastatur, Screenreader und Druckerübertragung sind nicht hier hardwaregetestet.

## 2026-11-28 · ChatGPT-Anbindung zurückgebaut

Rückbau am 28. November 2026 auf NAS produktiv abgeschlossen: `bambu-spoolman-plus:local-only-20261128` läuft gesund. Vollständiger lokaler Bridge-Quellstand per SHA-256 bestätigt; bestehende Compose-Netze, Datenmount, interner Inventarmodus und Echtbetrieb erhalten. Tunnel-Client und MCP-Adapter beendet, aktive Bridge-Konfiguration ohne beide MCP-Variablen. 295 lokale Tests erneut bestanden; doppelte geprüfte Sicherung einschließlich bisherigem Hauptimage, finale konsistente SQLite-Kopie und isolierter verlustfreier Testrestore erfolgreich. Desktop, PWA, Inventar, lokale Vorprüfung und Wegfall der Assistenzrouten geprüft; Bestände, AMS-Bindungen, Journal, Kosten und Einstellungen unverändert. Drucker weiterhin offline, reale MQTT-/FTPS-Erreichbarkeit deshalb unverifiziert; Optimierungen und lokale Tapo-Steuerung im vollständigen Quellstand erhalten. Keine Druck-, AMS-, Steckdosen- oder Lichtaktion. Kein Rollback erforderlich. [Betriebsdetails](llm-wiki/operations.md#rückbau-der-chatgpt-anbindung).

## 2026-11-25 — Direktes Einschalten über ChatGPT repariert

- Nach ausdrücklicher Betreiberfreigabe kann `MCP_ALLOW_POWER_ON=true` direktes Einschalten über MCP erlauben. Standardmäßig deaktiviert; Ausschalten behält Web-Freigabe und alle Leerlaufprüfungen.
- Einschalten wird erst nach bestätigtem Steckdosenzustand als erfolgreich gemeldet. Bereinigte, konkrete MCP-Fehler statt allgemeinem Verbindungsfehler; 40 Sekunden Zeitbudget für Schaltanfragen, kein automatisches Wiederholen unklarer Aktionen.
- 313 lokale Tests erfolgreich; NAS-Deployment mit geprüften doppelten Sicherungen und verlustfreiem Testrestore. Ein autorisierter echter MCP-Einschaltaufruf und anschließende unabhängige Statusabfrage bestätigten eingeschaltete Steckdose. [Betriebsdetails](llm-wiki/operations.md#reparatur-direktes-chatgpt-einschalten).

## 2026-11-25 — MCP-/PWA-Stand auf NAS bereitgestellt

- Deployment auf Nutzerauftrag, mit geprüften Sicherungen und isoliertem verlustfreiem Testrestore. 301 lokale Tests, produktive HTTP-/MCP-Prüfung und unveränderte native Daten bestätigt.
- KI-Schalten mangels Web-Anmeldung weiterhin gesperrt; vorhandener HTTPS-Zugang nicht erreichbar. Keine Hardwareaktion ausgeführt. Details in [DEPLOYMENT](DEPLOYMENT.md).

## 2026-11-25 — Entwicklungszweig: MCP, 3MF-/Bestandsprüfung und freigegebene Tapo-Aktionen

- Optionaler lokaler MCP-stdio-Prozess; separate Token-Authentifizierung und kuratierte, lesende Drucker-/AMS-/Inventar-/Kosten-/Journal- und Dateifunktionen. Keine Gerätegeheimnisse in den Antworten.
- Reine Simulation der geslicten 3MF-Platte gegen Druckermodelldaten, Düse, tatsächliche AMS-Bindungen und bekannte Restgewichte; exakte Material-/Farberkennung, Summierung je Rolle, Hinweise auf Lagerrollen und klare Unsicherheitskennzeichnung. Im Dateidialog aufrufbar, unabhängig von der Druckstartfreigabe.
- KI-gesteuerte Tapo-Ein-/Ausschaltung nur als kurzlebige Anfrage. Einmalige Freigabe in der bisherigen Weboberfläche, zweiter Bestätigungsdialog, tatsächliches Ausschalten nur mit bestehender frischer Leerlaufprüfung. Kein wiederholtes Schalten bei unklarer Rückmeldung.
- Zusätzliche Tests der Vorprüfung und menschlichen Freigabe. **Keine Freigabe zur produktiven Schaltung oder Deployment durch dieses Commit.**

## 2026-11-18 — Korrekte Plattenbilder und dunkle Formdetails

- Vorschaubilder werden zur tatsächlich enthaltenen G-Code-Modellplatte gewählt; Projektübersichten und ungeslicte andere Platten ersetzen kein passendes Plattenbild mehr. Größere Plattenbilder bevorzugt, Standardeintrag in neu geprüften Metadaten und 3D-Auswahl zur Archiv-Reihenfolge passend.
- Gezielte Versionierung des Bildcaches und der Bild-URLs ersetzt falsche alte Bilder. Bereits geprüfte Plattenmetadaten liefern passende Bilder ohne erneuten vollständigen Download; vorhandene 3D-Geometrie bleibt im Cache.
- Dunkle Filamentfarben für erkennbare Innen- und Formdetails aufgehellt, Beleuchtung ergänzt und Standardansicht leicht erhöht. Darstellungs-Hinweis ergänzt; gespeicherte Farben und Druckdaten bleiben erhalten.
- „Schließen“ in Bild-/3D-Vorschau und Dateidialog einheitlich unten rechts in erreichbarer Fußleiste.
- 270 Tests lokal und im NAS-Container bestanden. Vier betroffene reale Archivanfänge lieferten die korrekten Plattenbilder nach nur 88–164 KiB; blaue und schwarze Horn-Geometrie sowie Desktop-/Mobilbedienung im Browser geprüft. Vollsicherung, verlustfreier Testimport und frischer Snapshot vor Aktivierung. Produktive Bildauslieferung der vier korrigierten Fälle und unveränderte native Inventar-/Zuordnungsdaten bestätigt.

## 2026-11-18 — Transferdiagnose und stabile Leseprüfung

- Vergleichstests mit identischen Daten: näherer WLAN-Zugangspunkt, curl, TCP_QUICKACK, Empfangspuffer und AES-128-GCM brachten keinen relevanten Rohtransfergewinn gegenüber etwa 0,19 MiB/s. ChaCha20 wurde nicht ausgehandelt. Keine erfolglosen Transportänderungen übernommen, Verschlüsselung bleibt erhalten.
- Reproduzierter Abbruch bei weiterhin IDLE und 48,6/54,6 Sekunden alten Zustandsmeldungen: Für das Fortsetzen reiner Lesevorgänge gilt jetzt ein separates, begrenztes 90-Sekunden-Fenster bei bestehender Verbindung und ohne aktiven Auftrag. Prüfung alle 15 Sekunden; Aktivität/Offline stoppen sofort bei dieser Prüfung, ohne Bestätigung nach Ablauf bleibt der Transfer gesperrt. Neue Downloads und alle schreibenden/steuernden Aktionen behalten ihre strengeren Prüfungen.
- Messmethoden und Unterschiede zwischen Druckerdownload, erstmaliger Geometrieaufbereitung und Cacheantwort in eigener Leistungsdokumentation erläutert. Keine Zugangsdaten oder Modellarchive veröffentlicht.
- 266 Tests lokal und im NAS-Container bestanden; neue Tests prüfen die Grenzen des Lesefensters, getrennte Abschaltprüfung, Aktiv-/Offline-Sperre und weiterhin frische Freigabe neuer Downloads. Vollsicherung und verlustfreier Testimport vor Aktivierung. Vollständiger realer 18,08-MiB-Download in 94,81 Sekunden mit identischer Prüfsumme und unveränderten nativen Daten bestätigt.

## 2026-11-18 — Kontrast und schnellere Modellvorschau

- Automatischer kontrastreicher Viewer-Hintergrund anhand der Filamentfarben; manuelle Wahl Hell/Dunkel mit gespeicherter Browserpräferenz in beiden Dialogen.
- Dateidetails, 3D-Vorschau und Plattenwechsel verwenden kurzzeitig denselben geprüften Archivdownload. Kein zweiter vollständiger FTPS-Transfer direkt nach der Dateiprüfung. Private temporäre Zwischenablage: zwei Archive, zusammen 128 MiB, feste fünf Minuten Lebensdauer mit automatischer Löschung; zusätzliche Leerung über die vorhandene Cachefunktion.
- Fehlende Leerlaufbestätigung bei Dateitransfers wird einmal erneut angefordert und als Wartezustand angezeigt. Bekannte Aktivität und Offlinezustand bleiben sofort gesperrt; ohne neue Bestätigung stoppt auch der Wiederholungsversuch. Fehlermeldungen behaupten bei fehlender Rückmeldung nicht mehr, dass ein Druck läuft.
- Unvollständige Transfers werden nicht wiederverwendet, Cacheleerung storniert laufende Prüfungen. Druckstart-, Abschalt-, Bestands- und Zuordnungsregeln bleiben erhalten.
- Unterstützung für das große Maze-Modell erweitert: bis zu 1,25 Mio. Segmente / fünf Mio. G-Code-Zeilen / 64 MiB Geometrie-JSON / 180 Sekunden Aufbereitung. Begrenzte konturerhaltende Pfadvereinfachung statt ausgelassener Bahnen; Querschnitt großer Szenen zur GPU-Entlastung vereinfacht. Bestehende kompatible Geometriecacheeinträge bleiben gültig.
- Geometriecache auf 50 Modelle / 128 MiB erweitert; schnelle Kompression, ausgehandelte gzip-Übertragung großer Antworten und speichersparendes Base64-Decoding im Browser.
- 263 Tests lokal und im NAS-Container bestanden, einschließlich einmaligem Transfer für Details plus 3D, Cachegrenzen/automatischer Löschung, Abbruch/Leerungsrennen, Konturfehlergrenze und gzip-Aushandlung sowie fehlender, aktiver und unterbrochener Statusbestätigung. Browserprüfung für schwarze/weiße/gemischte Modelle, manuelle Hintergründe und gespeicherte Präferenz erfolgreich; große Maze-Geometrie mit rund 1,17 Mio. Segmenten dargestellt. Nach Vollsicherung und verlustfreiem Testimport deployt; isolierte NAS-Aufbereitung und produktiver Cacheaufruf ohne weiteren Druckertransfer bestätigt, native Inventar-/Zuordnungsdaten unverändert.

## 2026-11-17 — Überarbeitete 3D-Vorschau

- Gemeinsamer Betrachter in „Vorschau öffnen“ und „Details & Drucken“, ausdrücklich nachladbar; zusätzliche Modellplattenauswahl im Vorschaudialog.
- Räumliche beleuchtete Druckbahnen mit Slicerbreite/-höhe statt dünner Linien; instanziertes WebGL mit Linienfallback. Schichtregler, feste Ansichten und Vollbild ergänzen Maus-/Touch-/Tastaturbedienung.
- IJK-/R-Kreisbögen, Vollkreise, Helices und Ebenenwechsel rekonstruiert. Markierte Start-/Reinigungsbahnen und Wipe-Tower ausgeblendet; Modellgrenzen nur aus verbleibender Geometrie.
- Keine pauschale Segmentausdünnung mehr: exakte kollineare Zusammenfassung, ansonsten vollständige Konturen bis zur dokumentierten Grenze. Parser-Version 3 trennt alte Cacheergebnisse. Große Resultate bleiben nach Fertigstellung nur im begrenzten komprimierten Cache.
- Architektur bleibt vollständig lokal; keine Übernahme fremden Viewer-Codes, keine zusätzlichen Browserbibliotheken oder externen Dienste. Bedienideen aus den drei in der Anleitung verlinkten Viewerprojekten bewertet.
- 252 Tests lokal und im NAS-Container bestanden; vier betroffene reale Druckdateien erfolgreich rekonstruiert und im Browser dargestellt, inklusive Schichtwahl, Ansichten, Vollbild, Abbruch, Ressourcenfreigabe und Mobilansicht. Vollsicherung und verlustfreier Testimport vor NAS-Aktivierung; reale 3MF, identischer Cachetreffer und Transferabbruch am A1 bestätigt. Native Filament-, Zuordnungs- und Kostendaten unverändert.

## 2026-11-17 — Einklappbare Produkte und erster 3D-Druckwegprototyp

- Filamentprodukte sind standardmäßig eingeklappt und merken sich ihren eigenen Browserzustand. Bearbeiten, Anlegen, Produktlinks und Speichern öffnen den Bereich automatisch; bewusstes Schließen entfernt überholte Bearbeitungslinks. Die zusätzliche Inventarverwaltung bleibt unabhängig einklappbar.
- Bewusst nachladbare, dreh-/zoombare WebGL-Druckwegvorschau für die gewählte Modellplatte im Dateidialog. Maus, Touch, Tastatur und Zoom-/Resetbuttons; vollständig lokal ohne externe Bibliotheken oder Dienste. Vorschau startet keinen Druck und verändert keine Datei oder Filamentzuordnung.
- G-Code wird ausschließlich gelesen: absolute/relative Koordinaten und Extrusion, Rückzüge, G92 und auswertbare T-Farbwechsel. Leerfahrten ausgeblendet; Bögen als gerade Verbindungen angenähert und ausdrücklich gekennzeichnet. Linien zeigen Druckwege, kein CAD-Modell und keine reale Düsenbreite.
- Lange Bambu-Konfigurationskommentare werden speicherschonend übersprungen; tatsächliche Einzelbefehle bleiben auf 4 KiB begrenzt.
- Begrenzte Verarbeitung (192 MiB entpackter G-Code, 3 Mio. Zeilen, 25 Sekunden Aufbereitung), bei Bedarf verteilte Vereinfachung auf maximal 60.000 Segmente statt Abschneiden des Modellendes. Abbruch bei Dialogschluss, Plattenwechsel oder über Abbruchbutton. Dateisystemsperre wird vor CPU-Aufbereitung freigegeben; keine Teilgeometrie im Cache.
- Separater persistenter 3D-Cache: maximal 20 Modelle / 32 MiB / 30 Tage, getrennt nach Drucker, Datei, Plattenindex und Parser-Version. Explizites Leeren der App-Vorschaudaten entfernt Bilder und 3D-Daten; Druckdateien, Inventar und Buchungsdaten bleiben erhalten. Metadaten und 3D-Ergebnisse können sich nicht gegenseitig als Startfreigabe ersetzen.
- 249 Tests lokal und im NAS-Container sowie Browserprüfungen für Darstellung, Rotation, Maus-/Tastatur-/Zwei-Finger-Zoom, Zurücksetzen, Cache-Wiederverwendung, Ressourcenfreigabe, Abbruch, Mobilansicht und Produkt-Klappzustand erfolgreich. Bestehender Detailabbruch und Druckstartdialog ebenfalls geprüft, einschließlich wieder freigegebener Druckprüfung nach 3D-Abbruch. Reale 3MF mit 5.060 Segmenten, identischer Cachetreffer und Abbruch eines größeren Transfers am A1 bestätigt; native Inventar- und Kostendaten unverändert.

## 2026-11-17 — Historische Kostenbeispiele und vereinfachte Filamentverwaltung

- Neue Spulen starten im Formular und bei fehlendem Startgewichtsparameter mit 1.000 g. Bewusst leere Angaben bleiben unbekannt, 0 und andere Werte bleiben möglich; bestehende Rollen werden nicht geändert.
- Filamentprodukte als eigener Bereich unter den Spulenkarten. Zusätzliche Spulenliste, Hersteller und Lagerorte unter „Weitere Inventarverwaltung“, standardmäßig eingeklappt und mit gespeicherter Browserpräferenz. Bearbeiten/Hinzufügen und direkte Bereichslinks öffnen die passende Ansicht; Tastaturbedienung bleibt erhalten.
- Ausdrücklich veranlasste historische Kostenergänzung als separate, unveränderliche Referenzschätzung je abgeschlossenem Druck. Vorrang für gebuchte Mengen, damalige Preissnapshots und verfügbare Slicerzeiten; sonst gepflegte heutige Rollenpreise, Vergleichspreise und dokumentierte Mengen-/Zeitannahmen. Ohne Messung beispielhaft 80 W mittlere Leistung, ohne Tarif 0,35 €/kWh. Vorhandene Messenergie bleibt erhalten.
- „Historische Rückrechnung“ samt aufklappbaren Annahmen in der Kostenübersicht und Kennzeichnung in der Dateihistorie. Keine zusätzlichen Filamentabzüge, keine Veränderung ursprünglicher Buchungen und keine erfundene Messabdeckung. Aktive Aufträge und Simulationen werden ausgeschlossen; Wiederholung erzeugt keine Duplikate.
- Additives Schema/Austauschformat 6 sichert historische Schätzungen mit; Exporte 2–5 bleiben importierbar. 244 Tests lokal und im NAS-Container sowie Browserprüfungen für neue Struktur, Klappzustand, 1.000-g-Standard und Annahmenanzeige erfolgreich. Historische Rückrechnung zunächst auf isolierter Kopie, dann produktiv für zwölf abgeschlossene Aufträge geprüft; ausschließlich separate Schätzungen ergänzt, ursprüngliche Daten unverändert.

## 2026-11-17 — Druckkosten mit eingefrorenen Rollenpreisen

- Kaufpreis je physischer Rolle in Euro und optionale Preis-Bezugsmenge in Gramm. Ohne Bezugsmenge wird das Nenngewicht des Filamentprodukts verwendet; aktuelles Rest- oder Eröffnungsgewicht wird nicht als Kaufmenge geraten. Kostenlose Rollen mit Preis 0 und unbekannte Preise bleiben unterscheidbar. Bestehende Fremdwährungswerte werden ohne bewusste Euroeingabe beibehalten.
- Jede neue interne Verbrauchsbuchung speichert ihren damaligen Preis samt Bezugsmenge und Währung atomar mit der Buchung. Spätere Preisänderungen, Wiederholungen und Wiegekorrekturen verändern keine historischen Kosten. Materialkosten umfassen die tatsächlich gebuchte Menge inklusive eines gebuchten Flusszuschlags.
- Separater Strompreis in €/kWh in den Einstellungen, eingefroren beim Erkennen des neuen Druckauftrags. Browserunabhängige Tapo-Abfrage etwa alle 30 Sekunden während eines aktiven Auftrags; gemeinsam mit der Gerätebedienung gesperrter Lesezugriff. Anfang/Ende wecken den Messdienst; Kostenfehler blockieren weder MQTT-Verarbeitung noch Verbrauchsbuchung.
- Energie als gekennzeichnete Schätzung aus Leistungsmessungen: trapezförmige Integration zwischen frischen Werten, kurze Anfangs-/Endabschnitte maximal 45 Sekunden mit Randwert; keine Hochrechnung von Ausfällen, veralteten oder ungültigen Werten. Messabdeckung sichtbar, fehlende Preise/Intervalle verhindern eine vermeintlich vollständige Gesamtsumme. Summe entspricht den auf Cent gerundeten Komponenten.
- Helles Design: Tabellenaktionen und Sortierbuttons verwenden eine explizite dunkle Textfarbe und passende Hover-/Aktivzustände. 192 aktive Button-/Zustandskombinationen in sechs Bereichen mit mindestens 4,5:1 Textkontrast geprüft, ebenso dunkles Design und Mobilansicht.
- Einklappbare Kostenübersicht der letzten zehn Druckaufträge auf der Startseite; Kostenstatus auch in der dateibezogenen Historie. Ältere Drucke bleiben ohne nachträglich erfundene Preise oder Energieangaben.
- Additives Inventarschema und Austauschformat Version 5, Verlustfreiheit einschließlich Preissnapshots und Messstand geprüft; bestehende Exporte der Versionen 2–4 bleiben importierbar. 241 Tests lokal und im NAS-Container sowie Browserkontrollen für Kostenzerlegung, Preiseingabe, Stromtarif und Mobilansicht erfolgreich. Vollsicherungen, verlustfreier Testimport und produktiver Healthstatus geprüft; reale Tapo-Leistung gelesen. Bestände und AMS-Zuordnungen erhalten, keine rückwirkenden Kosten erzeugt. Ein kompletter echter Druckzyklus mit Kostenmessung ist noch zu bestätigen.

## 2026-11-17 — Eindeutige Modellplatten und Druckbettoberflächen

- Schließen bleibt auch bei sehr langen Dateinamen und in der Mobilansicht oben rechts; Dateititel darf umbrechen.
- Modellplattennummer und optionaler Bambu-Studio-Plattenname werden getrennt von der Druckbettoberfläche angezeigt. Oberflächenwerte stammen aus `curr_bed_type` beziehungsweise der platteneigenen `bed_type`-Einstellung; bekannte Werte erhalten die Bambu-Bezeichnungen einschließlich Cool Plate SuperTack. Unbekannte Werte bleiben lesbar, fehlende Werte werden nicht geraten.
- Oberflächenhinweis bereits in vorläufigen Dateidaten, falls vorhanden, und in der Startbestätigung. Die Anzeige beschreibt die gespeicherte Datei und erkennt keine physische Platte; Startbefehl und geslicte Datei bleiben unverändert. Ältere Metadaten-Caches werden beim nächsten Öffnen einmal neu gelesen.
- 225 Tests lokal und im NAS-Container sowie Browserprüfung für lange Titel, Desktop/Mobilansicht, Modellplattennamen und Oberflächenanzeige erfolgreich. Nach gesicherter Aktivierung am NAS mit einer echten 3MF einschließlich Cool Plate SuperTack und anschließendem Cachetreffer bestätigt; Bestände, AMS-Bindungen und Journal unverändert.

## 2026-11-17 — Abbrechbare Dateiprüfung und sichtbare Drucksteuerung

- Schließen, Escape und Seitenwechsel brechen laufende Detaildownloads ab. Daten-/Steuerkanäle werden geschlossen, unvollständige Dateien verworfen und Dateizugriffe wieder freigegeben. Schneller Modellwechsel und verspätete Antworten werden abgefangen; weitere offene Ansichten derselben Datei bleiben berücksichtigt.
- Profil und gemeldeter K-Faktor des gewählten AMS-Schachts direkt im Druckdialog, mit Verknüpfung zur vorhandenen AMS-Profilwahl und Aktualisierung der Druckerangaben. Keine versteckte Profil-/K-Änderung durch bloßes Zuordnen. Geänderte Drucksteuerung macht eine alte Startprüfung ungültig.
- 223 Tests lokal und im NAS-Container bestanden, einschließlich unterbrochenem blockierendem Datenkanal, Freigabe des Dateizugriffs, fehlendem Teilcache, Abbruch vor Registrierung, mehreren Ansichten und Profil-/K-Fingerabdruck. Browserprüfung für Schließen/ESC, verspätete Antworten, schnellen Modellwechsel und Profilanzeige. Am A1 wurde ein laufender 21,5-MB-Transfer nach 8 KiB abgebrochen; die Dateiliste war nach rund 0,9 Sekunden wieder erreichbar. Ein anderes Modell wurde anschließend vollständig geprüft. Vollsicherung, verlustfreier Testimport und unveränderte Bestände/Zuordnungen/Journal bestätigt.

## 2026-11-17 — Direkte lokale Einstellungen und flüssigere Dateiverwaltung

- Details-Dialog mit sofort bedienbaren Optionen und früher Anzeige vorläufiger Platten-/Filamentdaten. Vollständige Prüfung bleibt Startvoraussetzung; bereits gewählte Optionen und Rollen werden erhalten. Kein 3D-Neurendering, vorhandener Metadatencache bleibt wirksam.
- Veraltete Bestandsverwaltungs-Karte und Inventar-Verbindungsanzeige entfernt; tote Vorlagenfelder, alte Bezeichnungen und ungenutzte interne Bestandsabfragen bereinigt.
- Dateiumbenennung im bisherigen Verzeichnis mit Kollisions-/Auftragsschutz, Übernahme vorhandener Cachebilder und Metadaten sowie Historie über frühere Namen.
- Drucker- und Tapo-Verbindungen direkt in den lokalen Einstellungen, ohne zusätzliche Anmeldung. Getrennte private Speicherung, keine Ausgabe gespeicherter Passwörter und keine Aufnahme in Filamentexporte; kontrollierte Übernahme ohne laufenden Druck. Bestehender Betriebsmodus bleibt erhalten.
- 220 Tests lokal und im NAS-Container bestanden. Browserprüfungen für frühe Optionen, gesperrten vorläufigen Start, erhaltene Auswahl, Umbenennen, lokale Verbindungseinstellungen, Passwortmaskierung und Mobilansicht. FTPS-Umbenennen am A1 mit eigenen temporären Dateien geprüft.

## 2026-11-16 — Druckstart, Dateidetails und Flusserkennung

- Geprüfter 3MF-Druckstart mit tatsächlicher Druckplatte, expliziter AMS-/Extern-Zuordnung, Optionen und Bestätigung der freien Druckplatte. Einmalige kurze Startprüfung, erneute Datei-/Zustandsprüfung, Fingerabdruck und Sperre bei unklarem Start; keine automatischen Wiederholungen.
- Hintergrund-Dateidetails mit Dauer, Bedarf, Modell/Düse, Objekten, Hinweisen und plattenspezifischem Bild; begrenzter persistenter Metadatencache. Dateibezogene Druck-/Verbrauchshistorie, Listen-/Kachelansicht, Alters-/Größenfilter und Platzberechnung für bewusst ausgewählte Löschungen.
- Frisch gemeldete dynamische Flusskalibrierung wird dauerhaft je Auftrag erfasst und im Journal von bloßer Anforderung beziehungsweise unbekanntem Zustand unterschieden. Zuschlag wahlweise pauschal oder nur bei positivem Nachweis; Regel bleibt pro Auftrag eingefroren. Keine rückwirkende Umbuchung.
- MQTT-Wiederanlauf schützt Bestandsbindungen eine Minute lang vor vorübergehend leeren AMS-Startmeldungen. Vollständige Material-/Farbänderungen und später bestätigte Leerbelegung bleiben wirksam.
- 211 Tests lokal und im NAS-Container bestanden; Browserprüfung mit simuliertem Druckstart, Zuordnung, Plattenwahl, Optionsänderungen, Einmalbestätigung, Historie, Filtern, Kachelpräferenz und Mobilansicht. Echten Druckstart nicht zu Testzwecken ausgelöst.

## 2026-11-16 — Große 3MF-Vorschauen und umschaltbares Design

- Vorschaubilder werden direkt während des Lesens der ZIP-Einträge erkannt. Nach dem Bild und dessen erfolgreicher Prüfsummenprüfung wird der Transfer beendet; der nachfolgende G-Code muss nicht heruntergeladen werden. Keine REST-Unterstützung am Drucker erforderlich.
- Stream-ZIPs mit Datenbeschreibungen, gespeicherten oder Deflate-Einträgen und ZIP64 werden unterstützt. Die bisherige 24-MiB-Grenze der Gesamtdatei entfällt. Stattdessen gelten Grenzen für gelesenen Archivanfang, entpackte Daten, Bildgröße und Laufzeit. Verbindungsfehler werden nicht mehr als vermeintlich fehlendes Bild erklärt.
- Helles und dunkles Design mit browserseitig gespeicherter Auswahl in allen Bereichen; angepasste Eingaben, Karten, Tabellen, Hinweise und AMS-Grafik. Tatsächliche Filamentfarben bleiben erhalten.
- 192 Tests lokal und im NAS-Container bestanden; Browserprüfung für sechs Bereiche, Speicherung, Mobilansicht und unverändertes Vorschau-Caching. Die drei betroffenen realen Vorschauen konnten vor dem Deployment mit dem neuen Leser in etwa einer Sekunde geladen werden; nach dem Deployment wurden alle drei über die App samt Cachetreffer und Inline-Bild verifiziert. Vollständige Sicherung, verlustfreier Testimport, Health und unveränderte Bestände/Zuordnungen/Journal geprüft. Keine Druckerdateien verändert.

## 2026-11-16 — Persistente Modellminiaturen im Druckerspeicher

- Vorschaubilder werden unabhängig vom Inventar im NAS-Datenverzeichnis zwischengespeichert und neben dem Vorschau-Button angezeigt. Bereits vorhandene Bilder benötigen beim Öffnen keinen neuen FTPS-Transfer.
- Optionales serielles Nachladen für sichtbare 3MF-Zeilen; standardmäßig aus. Neue Downloads nur im bestätigten Leerlauf; fehlender Leerlauf oder Verbindungsprobleme pausieren die Automatik.
- Cache-Gültigkeit 30 Tage, maximal 200 Bilder / 64 MiB Bilddaten mit Verdrängung. Dateipfad, Größe, Datum und Druckeridentität trennen Einträge. Erfolgreiches Löschen einer Druckdatei entfernt deren Bildcache. Eigene bestätigte Aktion zum Leeren ausschließlich des App-Bildcaches.
- 179 Tests lokal und im NAS-Container bestanden, einschließlich Persistenz, Grenzen, Ablauf und Cachetreffer ohne Druckerverbindung. Browserprüfung für Inline-Miniaturen, sichtbares Nachladen, Wiederverwendung, getrenntes Leeren und Mobilansicht. Dokumentation unterscheidet App-Bildcache von Druckdateien im Drucker-Verzeichnis /cache; keine automatische Druckerbereinigung.

## 2026-11-16 — Eigener Reiter Druckerspeicher

- Lokale FTPS-Dateiverwaltung für Hauptverzeichnis, Druckcache und Modelle: Suche, Größe, Datum, Sortierung und explizite Mehrfachauswahl für reguläre Druckdateien.
- Bedarfsgesteuerte Vorschau aus eingebetteten Bambu-Plattenbildern beziehungsweise Thumbnails; begrenzte Archive/Bilder und Laufzeiten. Kein interaktives 3D-Rendering und keine automatischen Massendownloads.
- Signierte Dateiauswahl, erneute Prüfung von Größe/Datum, Schutz laufender/offener Aufträge und explizite Löschbestätigung. Löschung nur bei bestätigtem Leerlauf, keine automatische Bereinigung und kein Zugriff auf beliebige Systempfade. Teilfehler werden mit bereits bestätigten Löschungen angezeigt; keine automatische Wiederholung.
- 177 Tests lokal und im NAS-Container bestanden; Browserprüfung mit künstlichen Dateien. Journal und Bestände werden durch Speicheraktionen nicht verändert. Produktive Dateien wurden nicht zu Testzwecken gelöscht.

## 2026-11-16 — AMS-Lite-Grafik näher am Original

- Schlankere, höhere Spulen mit ausgeprägten grauen Flanschen, direkter Materialbeschriftung und Bearbeiten-Symbol. Kürzere Arme rücken die Rollen deutlich näher an den zentralen Ständer.
- Schachtbezeichnungen A1–A4, korrekte Reihenfolge, anklickbare Auswahl und aktive Filamentführung bleiben erhalten. Materialtext und Symbol wechseln passend zur Spulenhelligkeit zwischen heller und dunkler Darstellung. Externe Spule verwendet dieselbe Formensprache.
- Browserprüfung für Auswahl, Filamentweg und mobile Darstellung; aktueller Beispielscreenshot ergänzt.

## 2026-11-16 — Metadatenlose Aufträge ausdrücklich schließen

- Für beendete, ungebuchte PRINT-Aufträge in WAITING_METADATA ohne gespeicherte Verbrauchsmengen gibt es „Auftrag ohne Buchung schließen“ mit ausdrücklicher Bestätigung.
- Neuer Endzustand CLOSED_NO_USAGE entfernt den Auftrag aus offenen Aufgaben und Wiederholungsversuchen. Historie bleibt erhalten; das gemeinsame Journal zeigt „Ohne Buchung geschlossen“ mit Menge „—“ statt erfundener Null- oder Verbrauchswerte.
- Laufende/gerade verarbeitete Aufträge, vorhandene Mengen, Buchungspositionen und gespeicherte Verbrauchspläne sind geschützt. Keine Bestandsänderung, keine Geräteaktion und kein automatisches Ausschalten durch diesen Abschluss.
- 174 Tests lokal und im NAS-Container einschließlich Einmalabschluss, Bestätigungsschutz, Verbrauchsschutz, Journalnachweis und Abschaltsperre bestanden.

## 2026-11-16 — Kompaktes, einklappbares Buchungsjournal

- Journal startet mit zehn Einträgen; „10 weitere Einträge laden“ ergänzt die nächste Seite bis zum Ende. Die gespeicherte Historie wird weder gelöscht noch gekürzt.
- Verbrauch und manuelle Korrekturen werden gemeinsam datenbankseitig paginiert. Signierte Positionscursor, eindeutige Sortierung auch bei gleichen Zeitstempeln und passende Zeitindizes vermeiden übersprungene oder doppelte Einträge beim Nachladen.
- Journal lässt sich wie Diagnose & Live-Logs einklappen; der Zustand wird im Browser gespeichert. Bereits nachgeladene Historie bleibt bei Live-Updates stehen, neue Einträge sind über einen ausdrücklichen Rücksprung erreichbar. Fehler und doppelte Klicks verändern geladene Seiten nicht.
- Statusantworten und initiale Ansicht liefern nur die neueste Zehnerseite. Tests für gemischte Historie, identische Zeitstempel, neue Buchungen während Pagination, ungültige Cursor und leere Historie ergänzt. 170 Tests lokal und im NAS-Container bestanden; Browserprüfung für Nachladen, Fehlerwiederholung, Einklappen und mobile Darstellung erfolgreich.
- Dokumentation präzisiert Flusskontrolle: Eine beobachtete dynamische Kalibrierungsphase kann die Ausführung belegen, fehlende Meldung jedoch kein sicheres Nein. Aktuell keine dauerhafte pro-Auftrag-Erkennung und keine automatische Änderung des manuellen 2-g-Zuschlags.

## 2026-11-16 — Dynamische Drucksteuerung und gerichteter AMS-Abgleich

- Neuer AMS-Unterbereich: Drucker mit Farbe, Material, Profil und K-Faktor links; Bestandsspule und gewünschte Drucksteuerung rechts; explizite Übertragungsrichtungen in der Mitte. Mobil steht die Auswahl vor der Aktion. Der Filter für passende Rollen ist dauerhaft sichtbar.
- „← An Drucker senden“ übernimmt Material, Farbe und eine bewusst gewählte dynamische Drucksteuerung. Standard löst das gespeicherte Profil, alternativ werden vorhandene Druckerprofile mit Namen, K-Faktor und passender Düse angeboten. Kein automatisches Erben des alten Rollenprofils, keine geratenen K-Werte und keine automatische Kalibrierung.
- Druckerprofile werden gelesen und vor gespeicherter Profilauswahl erneut validiert. Materialvorlage, Düse und Inhalt gehören zur bestätigten Vorschau. Zwei getrennte Befehle mit separater Rückbestätigung; neue Bestandsbindung erst nach vollständigem Erfolg. Teilfehler werden ausdrücklich angezeigt und nicht automatisch wiederholt.
- „Automapping →“ bereitet ausschließlich die Bestandszuordnung vor. Eindeutige Treffer verlangen Bestätigung; mehrere passende Rollen werden zur Auswahl angezeigt, ohne automatisch eine physische Rollenidentität zu behaupten.
- Aktive und angeforderte Schächte bleiben geschützt. Weitere Regressionstests für Profilkontext, veraltete Listen, neue Schachtmeldungen, Ablehnungen und Teilfehler; 167 Tests lokal und im NAS-Container bestanden; Browserprüfung für Richtungen, Profile, Mehrdeutigkeit und mobile Ansicht. Hardware: Profilliste gelesen und vorhandenes Profil auf inaktivem Schacht während Druck frisch bestätigt; kein Wechsel auf ein anderes Profil, keine Bewegung und keine Bestandsänderung.

## 2026-11-16 — Nachträgliche Auftragszuordnung und Datenbanksperren

- Eine bestätigte Auftragszuordnung ergänzt nun auch ursprünglich fehlende Schacht→Bestandsrollen im Auftragssnapshot. Bereits erfasste Rollen bleiben erhalten; ergänzt werden ausschließlich ausdrücklich gewählte Schächte. Neue Rollen werden bei Bedarf in den Bestandssnapshot aufgenommen.
- Vorhandene 3MF-Verbrauchsdaten bleiben verwendbar, auch wenn die Druckdatei nicht mehr erreichbar ist. Bereits versuchte oder abgeschlossene Buchungen können weiterhin nicht neu zugeordnet werden.
- Unveränderte AMS-Statusmeldungen benötigen keine SQLite-Schreibsperre mehr. WAL wird bei der Datenbankinitialisierung statt beim Öffnen jeder Verbindung gesetzt. Änderungen werden unter einer Schreibtransaktion erneut geprüft.
- Verständlicher Hinweis bei fehlender Bestandsrolle im Auftrag. Regressionstests für nachträgliche Zuordnung, Snapshot-Erhaltung, Wiederholungsschutz und Statusabgleich bei belegter Schreibsperre ergänzt. 161 Tests lokal und im NAS-Container bestanden. Ein gesicherter betroffener Auftrag wurde auf einer isolierten Kopie ohne erneuten Dateidownload exakt einmal abgerechnet.

## 2026-11-16 — Gewichtsrundung, Flusszuschlag und vollständige Dokumentation

- AMS-Rollenauswahl zeigt eine Nachkommastelle mit deutschem Dezimalkomma statt binärer Fließkommareste. Neue Restbestände aus Verbrauch, Teilkorrektur und Wiegekorrektur werden auf zwei Nachkommastellen gerundet; historische Journalmengen bleiben unverändert.
- Abschaltbare Option „Flusskontrolle berücksichtigen · 2 g je Farbe“: einmalig 2 g je Slicer-Filamentposition mit positivem geplantem Verbrauch. Einstellung wird beim Erkennen des neuen Auftrags festgeschrieben; Zuschlag gehört zum eingefrorenen Plan und erscheint als Schätzung. Standardmäßig aus; keine automatische Aktivierung oder Erkennung der Druckerkalibrierung.
- Bei Abbruch bleiben Farben und Grundmengen geschätzt; jede positive Position erhält den vollen Zuschlag, null geschätzter Verbrauch keinen Zuschlag. Getrennte gleichfarbige Slicer-Positionen werden getrennt behandelt.
- README, Bedienungs-, Architektur-, Betriebs- und Zuordnungsdokumentation aktualisiert. LAN-only plus Entwicklermodus als Voraussetzung für AMS-Schreibaktionen hervorgehoben; Grenzen der Firmware-/Kalibrierungserkennung beschrieben.
- Zehn aktuelle Bereichsscreenshots aus der echten Oberfläche mit ausschließlich künstlichen Daten ergänzt.
- 158 Tests lokal und im NAS-Container bestanden; Health und tatsächliche Gewichtsanzeige sowie verfügbare, deaktivierte Zuschlagsoption geprüft.

## 2026-11-15 — Grafisches AMS, bestätigte Rollenübernahme und Abschaltautomatik

- Eigene schematische A1- und anklickbare AMS-Lite-Grafik mit aktuellen Farben, Materialkategorien, aktivem Filamentweg und tastaturbedienbarer Schachtauswahl.
- Primärer Rollenwechsel über die App: Rolle wählen, Änderung prüfen und bestätigen. Bereits passende Angaben benötigen nur die Bestandszuordnung; sonst werden Material/Farbe an den Drucker übertragen und erst nach bestätigtem Zustand gebunden.
- Einzelaktionen schützen aktive und bereits angeforderte Schächte, erlauben eindeutig inaktive Schächte auch während eines Drucks und verändern keine anderen Bindungen. Fallback für Änderungen in Bambu Studio oder direkt am Drucker mit bewusst bestätigbarer Abweichung.
- Geprüfte Vorschau, kurze Gültigkeit, Einmalversuch und Schutz gegen parallele/überholte Änderungen. Keine automatische Wiederholung unklarer AMS-Befehle. Wiederverwendung ausschließlich aktueller bekannter Druckerprofile samt Temperaturbereich.
- Materialfamilien ermöglichen etwa PLA→PLA+/PLA Meta und PETG→PETG-CF bei gleichem Farbcode; detaillierte Bestandsbezeichnungen und Slicer-Profile bleiben erhalten.
- Firmware-Ablehnungen werden ausdrücklich ausgewertet. Erfolg erfordert passende neue und stabile Schachtmeldungen; vorübergehend leere/repopulierte AMS-Daten führen nicht mehr zu verfrühter Bestandsbindung.
- Druckrelevante Rollenwechsel verlangen vor der späteren Buchung eine Auftragsprüfung; historische Zuordnungssnapshots werden nicht unbemerkt ersetzt.
- Gemeinsames Journal zeigt auch manuelle Bestands- und Wiegekorrekturen, ohne sie als Druckverbrauch zu zählen.
- Auftragsbezogene automatische Tapo-Abschaltung nach normalem Ende, vollständig geklärter Buchung, 1–3 Minuten Verzögerung und erneuter Leerlaufprüfung; standardmäßig aus. Neuer Druck, Abbruch oder ungeklärter Ausgang verhindern unbeabsichtigte Wiederholungen. Keine Temperaturprüfung.
- Druckerrestzeit aus Telemetrie ergänzt; alte/unbekannte Angaben werden nicht als aktuelle Restzeit weiterverwendet.
- 155 Tests für den stabilisierten AMS-Stand bestanden. Echter Farbwechsel an Slot 3 im Leerlauf nach Aktivierung von LAN-/Entwicklermodus bestätigt; ursprüngliche Farbe und Bindung wiederhergestellt. Farbwechsel während laufenden Drucks und vollständiger automatischer Ausschaltzyklus bleiben als Hardwareprüfungen offen.

## 2026-11-14 bis 2026-11-15 — Filamentpflege und nachvollziehbare Korrekturen

- Separates Leerspulengewicht und freies Feld „Sonstiges“ am Produkt; Bezeichnung und genauer Filamenttyp ersetzen zusätzliche Pflichtpflege von Farbname, Artikelnummer und Variante. Frühere Daten bleiben gespeichert.
- Wiegekorrektur setzt Restbestand aus Gesamtgewicht minus Leergewicht, einschließlich zuvor unbekannter Bestände. Produkt-Leergewicht dient als Standard, individuelle Rollenwerte können abweichen.
- Löschen unbenutzter Einträge und historienerhaltendes Entfernen archivierter Rollen ergänzt. Aktuelle Zuordnungen und offene Aufträge bleiben geschützt; identische andere Rollen werden nicht entfernt.
- Sortierbare Tabellen, Such-/Statusfilter, Farbvergleich und kompaktere Produktspalten mit erreichbaren Aktionen. Hersteller direkt beim Produktanlegen ergänzbar.
- Journal und Logs mit Datum und Uhrzeit; bei Abbruch ausdrücklicher Hinweis „Teilmenge bis Abbruch gebucht“ statt unklarer Standarddetails.

## 2026-11-12 — Korrektur Lichtsteuerung und Abschaltprüfung

- MQTT-Anfragen verwenden QoS 0 und begrenzte, threadsicher erzeugte Sequenznummern statt Nanosekunden-Zeitstempeln für Lichtbefehle.
- Lichtaktionen werden erst nach einer neuen passenden Zustandsmeldung als erfolgreich angezeigt; fehlende Bestätigung ergibt eine Fehlermeldung.
- Bereits frische explizite Druckerzustände gelten für die Abschaltprüfung; nur veraltete Zustände benötigen eine neue Statusantwort. Offline- und Aktivzustände bleiben gesperrt, finale Prüfung bleibt erhalten.
- 105 lokale Tests erfolgreich. Hardwareprüfung und Deployment dieser Korrektur stehen aus.

## 2026-11-12 — Oberfläche, Geräte und Filamentkatalog

- Gemeinsame responsive Navigation und modernisierte Druckübersicht.
- Spulenkarten mit Suche und Filtern, lesbare Produktauswahl, erweiterte Angaben und gerichtete Bestandskorrekturen.
- Öffentliche SpoolmanDB-Suche als Vorlage für neue Produkte; Herkunft wird gespeichert, Hersteller bei Bedarf angelegt.
- Eigene Kameraseite mit explizitem Öffnen/Schließen und MQTT-Lichtsteuerung.
- Tapo-Leistung, Tages-/Monatsenergie und Laufzeit mit optionalen Live-Abfragen; erneute Leerlaufbestätigung vor Abschalten.
- Ausführliche Bedienungsanleitung; erweiterte Ausschlüsse privater Dateien.
- Validierung: 101 lokale Tests erfolgreich. Hardware-/Drucknachweis und Simulation sind an der jeweiligen Installation gesondert zu prüfen.

## v3.0.0-plus — 2026-11-11

- Native Hersteller-, Produkt-, Spulen- und Lagerortverwaltung mit AMS-Zuordnung, SQLite-Einstellungen und JSON-/Produktexport.
- Validierter, verlustarm archivierter Spoolman-Import mit unabhängigen internen IDs und gesichertem Offline-Umschaltpunkt.
- Bestand, Verbrauch und bisheriges Journal werden intern atomar und idempotent gebucht; Altbuchungen bleiben gesperrt.
- Kamera bei Bedarf, fehlertolerante Druckertelemetrie und isolierter Tapo-Client mit Abschaltsperre bei unbekanntem Druckerstatus.
- 92 Regressionstests einschließlich Nebenläufigkeit, tatsächlichem Prozessabbruch und JSON-Wiederherstellung. Sicherungs-/Rollback-Verfahren dokumentiert.

## v2.4.3 — 2026-11-07

- 3MF-Filamentdaten, Extruder-Mapping und gesonderte AMS-Druckstart-Zuordnung dokumentiert; keine feste Farbcodeliste der Bridge, sondern Vergleich mit den tatsächlich gemeldeten AMS-RGB-Werten.

- Alltagstauglichen Ablauf für AMS-Farben, aktuelle Slicer-Projektfarben und Spoolman-Bestandsdaten dokumentiert, einschließlich Synchronisierung, Filamentprofilen und importierten Projekten.
- Tatsächlich empfangenen AMS-Materialtyp und RGB-Farbcode direkt unter jedem Slot angezeigt, damit der Slicer-Abgleich ohne Farbraten möglich ist.
- Keine dauerhaften Farbfreigaben angelegt und keine Farben oder Materialdaten automatisch verändert.

## v2.4.2 — 2026-11-07

- Nicht zugeordnete Filamente nennen jetzt die konkrete Slicer-Farbe und das Material beziehungsweise eine fehlende Spoolman-Zuweisung oder fehlende AMS-Daten.
- Zuordnungsformulare zeigen Slicer-Farben und Material sowie die zum Druckbeginn gespeicherten AMS-Farben. Bereits eindeutig geplante Slots sind vorausgewählt; der Bearbeitungsstand wird als Anzahl zugeordneter Filamente dargestellt.
- Regressionstest für ein zweifarbiges Modell mit abweichendem Slicer-Grün ergänzt. Die exakte Farblogik bleibt erhalten und unvollständige Aufträge werden nicht teilweise abgebucht.

## v2.4.1 — 2026-11-07

- Kommunikations- und Verarbeitungsflow in getrennte Diagrammabschnitte und eigene Einzelansichten für unabhängiges Zoomen aufgeteilt.

- Erfolgreiche Buchungen werden als „Buchung durch Spoolman bestätigt“ angezeigt. Historische erfolgreiche HTTP-Details werden lesbar dargestellt, ohne gespeicherte Audit-Daten zu verändern.
- Repository-Kurzbeschreibung ergänzt; README um Funktionsübersicht, Kommunikations- und Verarbeitungsdiagramme sowie einen aktuellen GUI-Screenshot mit anonymisierten Beispieldaten erweitert.
- Detailliertes Konzept für MQTT, FTPS/3MF, Slicer-Verbrauchsdaten, Zuordnung, Spulenaufteilung, Reserven, Abbruchschätzung und sichere Wiederaufnahme dokumentiert.

## v2.4.0 — 2026-11-07

- Gleichartige AMS-Spulen werden nach beobachteter Nutzung und kleinstem positivem Restgewicht zugeordnet; rechnerischer Verbrauch kann auf mehrere Spulen verteilt werden.
- Passende Reservespulen aus Spoolman werden bei Bedarf einbezogen. Übersteigt der Verbrauch auch deren Bestand, wird die Differenz der letzten passenden Spule belastet und gekennzeichnet.
- Abgebrochene Drucke werden anhand des letzten bekannten Fortschritts geschätzt und automatisch abgerechnet. Schätzungen und ihre Berechnungsbasis sind im Journal sichtbar.
- Hintergrund-Worker sichert Slicer-Daten und Bestandsgewichte bereits zum Druckstart, ohne während des Druckens zu buchen.
- Buchungspläne bleiben nach dem ersten API-Versuch unverändert; erfolgreiche Teilbuchungen und historische Dry-Runs werden nicht wiederholt.
- Regressionstests für 30/70-Aufteilung, Reservespulen, Bestandsmangel, Abbruch, Fortschrittsreset und Wiederholungen ergänzt.

## v2.3.0 — 2026-11-07

- Automatische Slicer→AMS-Zuordnung bei exakt gleicher RGB-Farbe und Materialtyp ergänzt, wenn kein ausdrücklich bestätigtes oder vom Drucker geliefertes Mapping vorliegt.
- AMS-Bestand zum Druckstart und Filament-Metadaten pro Auftrag gespeichert; partielle MQTT-Meldungen überschreiben bekannte Attribute nicht mehr.
- Mehrdeutige oder unvollständige Aufträge warten vollständig auf Bestätigung, ohne vorab Teilpositionen zu buchen.
- Herkunft der Zuordnung im Journal dokumentiert; externe Spulen bleiben explizit zuzuordnen.
- Sitzungsschlüssel dauerhaft in SQLite gespeichert, damit Formulare Container-Updates überstehen. Ungültige Formulare zeigen eine verständliche Fehlerseite und buchen nichts.
- Aktualisieren lädt auch die auftragsbezogenen Zuordnungsformulare neu.
- Regressionstests für automatische Zuordnung, Mehrdeutigkeit, Inventar-Snapshots und Formularsitzungen ergänzt.

## v2.2.1 — 2026-11-07

- Auftragsbezogene Slicer→AMS-Zuordnung in der Oberfläche ergänzt, falls die Firmware kein Mapping liefert.
- Bereits simulierte, gebuchte oder gerade verarbeitete Positionen können nicht umgeleitet werden.
- Bestätigte Zuordnungen werden nicht auf nachfolgende Drucke übertragen.
- Weitere Regressionstests für die Zuordnungsformulare und parallele Verarbeitung ergänzt.

## v2.2.0 — 2026-11-07

- Aktuellen v2.1-Stand mit SQLite-Journal und Mehrmaterialunterstützung in das Repository übernommen.
- Separate bestehende Spoolman-Instanz über konfigurierbare URL angebunden; Compose startet keinen zweiten Spoolman.
- MQTT-Abhängigkeit auf Callback-API v2 abgestimmt, Abhängigkeiten festgelegt.
- Persistierte JSON-Filament-IDs normalisiert; Druckplatte eindeutig ausgewählt und Download-/XML-Größen begrenzt.
- Fehlgeschlagene Positionen werden nicht mehr pauschal als erledigt markiert. Sichere Wiederaufnahme, atomare Buchungsfreigabe und Schutz unklarer API-Anfragen vor automatischer Wiederholung.
- Historische Dry-Runs werden beim Moduswechsel nicht nachgebucht.
- MQTT-Deltas erhalten Slot und Fortschritt; AMS-Metadaten werden auch ohne Zustandsmeldung gespeichert.
- Spulenzuordnungen pro Auftrag gespeichert; unbekannte Filamentzuordnung blockiert die automatische Abbuchung.
- Web-Anmeldung und Formularprüfung aktiviert, ungültige manuelle Grammwerte abgefangen.
- Container-Healthcheck, wiederholbares SSH-Deployment mit Datensicherung, Pfadmigration und Rückfall auf den vorherigen Stack ergänzt.
- Hardcodierte Drucker-Zugangsdaten aus dem aktuellen Code entfernt. Historische Git-Commits wurden nicht umgeschrieben.
- Regressionstests für Buchungen, Mehrmaterial, Neustart, Dry-Run, API-Ausfälle und Webformulare ergänzt.

## 18. November 2026 · Mobile PWA V1

- Eigene mobile Oberfläche unter `/pwa` mit fünf Bereichen und bestehenden Backend-Funktionen, ohne weitere Netzwerkfreigabe.
- Restgewicht direkt und idempotent korrigieren, Leerspulengewicht erhalten; AMS-Bestandsbindung mit signierter Prüfung.
- Kamera, bestätigte Lichtmeldung, Verbindungsanzeige, Historie/Kosten und Diagnose; keine Offlinebefehle.
- Abschaltautomatik mindestens zwei Minuten, auch für alte Ein-Minuten-Konfigurationen; Desktop-Automatik beim Drucker und Link zur mobilen Ansicht.
- Details und Prüfgrenzen: [Mobile Ansicht V1](docs/pwa.md).

### PWA · AMS-Erweiterung

- Originale interaktive AMS-Lite-Grafik und AMS-App-Symbol, RGB-Farbpunkte in AMS/Filament.
- Mobile Material-/Farbübertragung mit Vorschau, Profilwahl und bestehenden Hardwarebestätigungen; reine Bestandsbindung getrennt.
- Installationsbereiche vereinheitlicht, versionierte App-Symbole und Apple-Touch-Icon ergänzt; HTTPS weiterhin ausstehend.

### Mobile Druckerspeicheransicht

- Druckerspeicher unter Mehr und Drucker, mit Dateikarten, unabhängiger Ansichtspräferenz und einklappbaren Zusatzoptionen.
- Gemeinsame getestete Bild-/3D-Vorschau und Speicheraktionen in mobiler Seitenhülle; Touchflächen und Dialoge angepasst.
- Optionales Compose-Beispiel für ein gemeinsames Reverse-Proxy-Netz.

### PWA · 3D-Bedienung, Design und Druckende-Push

- Mobiles Grafikprofil und stabile Zeichenfläche; reduzierte Interaktionsauflösung, Uniform-Cache, ruhigere Drehung sowie Zwei-Finger-Zoom/Verschieben. Zoom/Reset auch im einfachen Vorschaudialog.
- Explizite Hell-/Dunkel-Auswahl in den Einstellungen, weiterhin lokal gespeichert und mit dem mobilen Druckerspeicher geteilt.
- Standardmäßig ausgeschaltete Web-Push-Abos pro Gerät für tatsächliche zukünftige Druckabschlüsse, mit Browserfreigabe, Abmelden, lokaler Testmeldung, verschlüsseltem Versand und Doppelmeldungs-/Abbruchschutz. Keine Dateinamen im Push-Inhalt.

### PWA · gezielte Großmodellkorrektur

- Vollständige schnelle Linienansicht während Gesten für Modelle über 300.000 Segmenten; danach wieder vollständige Oberflächen. Keine Druckbahnen entfernt.
- Stabile Grafikpuffergröße bei großen Modellen, Schichtbegrenzung im Vertex-Shader und höhere nutzbare Tiefenauflösung gegen Darstellungsflackern.
- Schichtliste ohne temporäres Array mit einem Eintrag je Druckbahn aufgebaut.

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

2026-11-30: Das G-Code-PNG wird mit dem [gemeinsamen WebGL-Renderer](bridge/model_renderer.py) aus dem ersten 3D-Bild erstellt. Desktop und PWA geprüft, inklusive pixelgleichem Vergleich am Desktop. 358 lokale Python-Tests bestanden.

- 2026-11-30: Speicherübersicht mit NAS-Volumebelegung, frei verfügbarem Platz, Archivgröße und Summe der gefundenen Druckdateien ergänzt.

- microSD-Nennkapazität für den Drucker einstellbar, Vorgabe 32 GB, mit gekennzeichneter Obergrenze für freien Platz.

- G-Code-PNGs bleiben im gemeinsamen Vorschaucache über das Neuladen hinaus verfügbar. Desktop und PWA verwenden dieselben Cache-Einträge.

- Vorschaubild-Cache ohne Zeit- oder LRU-Verdrängung. Zyklische Bereinigung nur nach bestätigtem Dateibestand pro Quelle.

- Automatische Vorschaubilder blockieren Suche, Auswahl und Filter nicht mehr. Manuelle Speicheraktionen erhalten Vorrang vor der Vorschauwarteschlange.
