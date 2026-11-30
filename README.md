# Bambu-Spoolman-Plus

**Produktiv erweitert:** NAS-Archiv, HMS-/Phasen-/MQTT-Diagnose, gemeinsamer Kamera-Reconnect und abgesicherte Licht-/Inaktivitätsautomatiken. Container gesund; Archiv/FTPS und A1 im Leerlauf lesend geprüft, Inaktivität aktiviert/30 Minuten. [Funktionen, Bedienung, Tests und verbleibende Hardwareprüfungen](docs/nas-archive.md).

Lokale Docker-Anwendung für Bambu Lab A1/A1 mini und AMS Lite: Filamentbestand verwalten, eingelegte Rollen samt Material und Farbe dem Drucker zuweisen, Verbrauch nach dem Druck buchen und Kamera, Licht sowie Tapo-Steckdose bedienen.

![Aktuelle Druckübersicht mit A1-Darstellung – künstliche Beispieldaten](docs/assets/current/printer.png)

**Stand: 30. November 2026.** Die Screenshots stammen vom 17., 29. und 30. November und wurden mit künstlichen Beispieldaten erstellt; ihr jeweiliger Umfang steht in den Screenshot-Hinweisen. Sie enthalten keine echten Bestände oder Zugangsdaten. Die Funktionen und ihre Grenzen beschreibt die [ausführliche Bedienungsanleitung](docs/user-guide.md).

## Aktueller Stand

Der aktuelle lokale Funktionsstand wurde auf dem Referenz-NAS bereitgestellt: Desktop und mobile PWA, visuelle Spulensuche, gemerkte Flusskalibrierung, lokale 3MF-Vorprüfung, MQTT-/FTPS-Optimierungen und NAS-Archiv mit Mehrfachaktionen, Quellenreitern und lokaler NAS-Vorschau/3D. **360 isolierte Python-Tests** und synthetische Browserprüfungen auf Desktop-/Smartphone-Breite bestanden. Der Hauptcontainer wurde gesund und der Drucker lesend als verbunden/IDLE geprüft. Der jüngste echte Spulenwechsel mit Profil-Erinnerung ist noch kein Hardwaretestnachweis.

[Ausführlicher Funktions-, Test- und Betriebsstand](docs/current-state.md) · [Bedienung des Spulenwechsels](docs/user-guide.md#spulen-im-ams-lite) · [LLM-Wiki](llm-wiki/INDEX.md).

Die frühere ChatGPT-/MCP-Anbindung ist zurückgebaut; Tunnel und Adapter sind beendet. RFID-/QR-Erkennung ist keine Funktion dieser Version.

## 3MF-Druckvorprüfung

Die Dateidetails prüfen den Filamentbedarf einer geslicten 3MF gegen AMS-Zuordnung und bekannten Bestand. [Bedienung und Prüfumfang](docs/preflight.md).

## Funktionen

- **Lokale Verbindungseinstellungen:** Druckeradresse, LAN-Zugangscode, Modell/Seriennummer und Tapo-Zugangsdaten direkt in der GUI pflegen; getrennte private Speicherung und kontrollierter Neustart ohne laufenden Druck.
- **Darstellung:** Helles oder dunkles Design für alle Bereiche, mit gespeicherter Auswahl pro Browser.
- **Druckübersicht:** Zustand, Fortschritt, Datei, aktiver AMS-Schacht und vom Drucker gemeldete Restzeit; schematische A1-Darstellung.
- **Grafisches AMS Lite:** Rolle auswählen, Material, Farbe und dynamische Drucksteuerung prüfen und bestätigen; gerichteter Abgleich zwischen Drucker und Bestand, Bestandsbindung erst nach vollständiger Druckerrückmeldung. Änderungen an eindeutig inaktiven Schächten sind auch während eines Drucks möglich; aktive und angeforderte Schächte bleiben geschützt.
- **Visuelle Spulensuche:** Echte Farbchips, Material/Farbname, Hersteller und gerundetes Restgewicht; Suche nach Name, Material, Hersteller oder Spulen-ID. Zuletzt verwendete Rollen zuerst, belegte Rollen gekennzeichnet und gegen versehentliche Doppelbindung geschützt.
- **Gemerkte Flusskalibrierung:** Einmal manuell wählen und erfolgreich übertragen; danach für dasselbe Filamentprodukt, denselben Drucker und dieselbe Düse vorauswählen und beim bestätigten Wechsel aktivieren. Manuelle Änderung bleibt möglich. Kein vollständiges Slicerprofil.
- **Integriertes Inventar:** Hersteller, Produkte, physische Rollen und Lagerorte; Suchfilter, sortierbare Tabellen, getrennte Leergewichte und freie Zusatzangaben. Hersteller direkt im Produktdialog anlegen.
- **Wiegekorrektur:** Gesamtgewicht eingeben; die App zieht das bekannte Leerspulengewicht ab und setzt den Restbestand. Auch unbekannte Bestände können so erfasst werden.
- **Katalogvorlagen:** Optionale SpoolmanDB-Suche für neue Produkte. Vorlagen prüfen und übernehmen; keine automatische Änderung bestehender Produkte oder Slicer-Profile.
- **Verbrauch und Journal:** Slicer-Grammwerte der gedruckten Platte, eingefrorene Bestands-/Zuordnungssnapshots, Abbruchschätzungen, manuelle Korrekturen und nachvollziehbare Wiegedaten mit Datum und Uhrzeit. Einklappbares Journal mit zehn Einträgen und schrittweisem Nachladen.
- **Flusskontrolle:** Optional 2 g Zusatzverbrauch pro positiver Slicer-Filamentposition, einmalig je Auftrag und als Schätzung gekennzeichnet. Die Option startet keine Kalibrierung. Frisch gemeldete Kalibrierungsphasen werden pro Auftrag gespeichert; der Zuschlag ist wahlweise pauschal oder nur bei positivem Nachweis möglich.
- **Druckerspeicher:** Eigener Reiter mit Listen-/Kachelansicht, Alters-/Größenfiltern, Modellminiaturen, Dateidetails mit Druckplatten und Historie, geprüftem 3MF-Druckstart und bestätigter Mehrfachlöschung samt Platzberechnung und Umbenennen mit Historienverknüpfung. Laufende/offene Druckaufträge bleiben geschützt; keine automatische Bereinigung.
- **Kamera und Licht:** Livebild bei Bedarf, Lichtschalter oberhalb der Bildfläche und neue Gerätezustandsbestätigung vor Erfolgsmeldung.
- **Tapo P110:** Ein-/Ausschalten, Live-Leistung, Tages-/Monatsenergie und Laufzeit. Ausschalten verlangt bestätigten frischen Druckerleerlauf; eingeschaltetes Licht blockiert nicht.
- **Auftragsbezogene Abschaltung:** Optional nach erfolgreichem Ende, abgeschlossener Buchung und 2–3 Minuten Wartezeit; standardmäßig aus. Keine temperaturgeführte Abkühlprüfung.
- **Zwei Bestandssysteme:** Bestehendes Spoolman oder nach kontrollierter Migration internes SQLite-Inventar. Genau ein schreibendes Bestandssystem; kein stiller Backendwechsel.

## Voraussetzungen

Für die **Übertragung von Material und Farbe an das AMS müssen am Drucker LAN-only und Entwicklermodus aktiviert sein**. Der Moduswechsel erfolgt am Drucker nach Druckende. Ohne diese Freigabe kann die getestete Firmware Schreibbefehle ablehnen, obwohl Status und Bambu Studio funktionieren. LAN-only verändert die bisherige Bambu-Cloud-/Handy-Nutzung. Die App ändert den Modus nicht selbst. [Druckermodus einrichten](docs/user-guide.md#voraussetzungen-und-druckermodus).

Weitere Voraussetzungen:

- Docker Compose v2 und persistentes Datenverzeichnis.
- Lokale Drucker-Erreichbarkeit: MQTT/TLS 8883, FTPS 990 und passive Datenports; für Livebild unterstützter LAN-Kamerastream.
- Aktueller LAN-Zugangscode und Druckerkennung ausschließlich in privater Konfiguration.
- Bei Spoolman-Betrieb eine erreichbare vorhandene Instanz und das in Compose angegebene externe Docker-Netzwerk. Bei internem Bestand bleibt dieses Netzwerk eine Compose-Voraussetzung, solange die mitgelieferte Datei unverändert verwendet wird; ein laufender Spoolman-Dienst ist dafür nicht erforderlich.
- Optional Tapo P110 und private Gerätezugänge für Schalten und Energiemessung.

## Oberfläche nach Bereichen

### AMS Lite

![Durchsuchbare Spulenauswahl mit Farbchips und getrennten Drucker-/Bestandswerten – synthetische Daten](docs/assets/current/spool-picker-desktop.png)

[Normaler Rollenwechsel, Fallback und Schutz während des Drucks](docs/user-guide.md#spulen-im-ams-lite).

### Filamentbestand

![Suchbare Spulenkarten mit Material, Farbe und Restbestand](docs/assets/current/spools.png)

[Produkte und Rollen](docs/user-guide.md#filamente-und-physische-spulen) · [Wiegekorrektur](docs/user-guide.md#wiegen-und-bestandskorrektur) · [Archivierte Rollen entfernen](docs/user-guide.md#löschen-und-archivieren).

### Buchungsjournal

![Journal mit Abbruch, Flusszuschlag und manueller Korrektur](docs/assets/current/journal.png)

[Aufträge und Buchungszustände verstehen](docs/user-guide.md#journal-und-offene-druckaufträge).

### Steckdose und Energie

![Tapo-Steuerung und künstliche Energiemesswerte](docs/assets/current/power.png)

[Manuell schalten und Live-Abfragen](docs/user-guide.md#steckdose-und-energie) · [Nach einem Druck ausschalten](docs/user-guide.md#automatisch-nach-dem-druck-ausschalten).

Screenshots für **Kamera, Produktverwaltung, Wiegen, Abschaltautomatik und Einstellungen** stehen in der [Bedienungsanleitung](docs/user-guide.md). Herkunft und Grenzen der Abbildungen: [Screenshot-Hinweise](docs/assets/current/README.md).

## Einrichtung und Aktualisierung

```sh
cp .env.example .env
# Private lokale Werte in .env eintragen.
mkdir -p data
# Das konfigurierte externe Netzwerk muss bereits vorhanden sein.
docker compose up -d --build
```

Die Weboberfläche ist unter `http://<Docker-Host>:7913` erreichbar. Im lokalen Betrieb ist keine zusätzliche Anmeldung erforderlich. Eine vorhandene optionale Web-Anmeldung bleibt erhalten. Standard: `INVENTORY_BACKEND=spoolman` und `DRY_RUN=true`. Im Spoolman-Modus ist die native Inventaransicht eine Vorschau; deren Bearbeitung wird erst nach kontrollierter Aktivierung des internen Backends freigeschaltet.

**Bestehende Installationen nicht mit einer leeren Datenbank neu aufsetzen.** Vor Aktualisierung oder Migration vollständige private Sicherungen erstellen, Kandidat mit einer Datenkopie prüfen und erst dann freigeben. Nach Start Health, Betriebsmodus, Journal, Bestände und Geräteansichten prüfen. Anleitung: [Betrieb, Migration, Backup und Rollback](docs/plus-operations.md).

Das historische `deploy_qnap.py` darf für diesen Plus-Stand **nicht unverändert** eingesetzt werden: Es bildet die neuen Python-Module und den vom laufenden Spoolman unabhängigen Betrieb nicht vollständig ab. Neue Images aus dem gesamten Verzeichnis `bridge/` bauen. Individuelle Infrastruktur und Deployment-Protokolle gehören nicht ins öffentliche Repository. [Prüf- und Freigabestand](DEPLOYMENT.md).

## Verarbeitung und Architektur

[Kommunikationsflow](docs/flows/communication.md) · [Verarbeitungsflow](docs/flows/processing.md) · [Ausführliche Architektur](docs/architecture.md) · [Filament-Workflow](docs/filament-workflow.md).

Die Slicer-Filamentposition ist kein physischer AMS-Schacht. Die Bridge verwendet ausdrückliche Auftragszuordnungen, Drucker-Mapping und als Fallback den exakten Farb-/Materialfamilienabgleich. Slot→Bestandsrolle und Auftragszuordnung werden getrennt behandelt. Während des Druckens wird kein Verbrauch abgebucht.

Nach FINISH werden die Grammwerte der ausgewählten Platte gebucht. Bei Abbruch wird nach Fortschritt geschätzt. Rollenaufteilungen, unbestätigte Reserven und Flusszuschlag bleiben als Schätzung kenntlich. Die interne Buchung aktualisiert Bestand, Verbrauch und Journal atomar und idempotent. Der externe Spoolman-Weg schützt unklare Ergebnisse vor automatischer Wiederholung.

## Validierung und bekannte Grenzen

Stand 30. November 2026. **360 Tests lokal bestanden.** Im isolierten Python-3.11-NAS-Testimage bestanden 358 Tests, zwei Node-Prüfungen waren dort mangels Node übersprungen und lokal erfolgreich. Historischer Stand vom 17. November: 270 Tests lokal und im NAS-Container berichtet. Die Tests verwenden temporäre Daten und simulierte Geräte. Browserprüfungen decken Rollenwahl, Vorschau, Einzelschachtaktionen, aktive Schachtsperre und mobile Darstellung ab.

Am Referenzsystem wurden Licht, manuelles Schalten und ein tatsächlicher AMS-Farbwechsel im Leerlauf geprüft; ursprüngliche Farbe und Bestandsbindung wurden danach wiederhergestellt. Ein echter Farbwechsel während eines laufenden Drucks nach Modusumstellung sowie ein vollständiger automatischer Abschaltzyklus der neuen Funktion sind noch nicht hardwarebestätigt. Das ist kein Freigabenachweis für andere Modelle oder Firmwarestände.

## Dokumentation

- [Bedienungsanleitung mit Screenshots](docs/user-guide.md)
- [Speicherbrowser mit aktuellen Desktop- und PWA-Screenshots](docs/storage-browser.md)
- [Verarbeitungsfluss für Vorschau, Bereinigung und Archivtransfer](docs/flows/processing.md#vorschau-von-druckerdateien-und-nas-archiven)
- [Betrieb, Migration, Sicherung und Wiederherstellung](docs/plus-operations.md)
- [Architektur und Datenquellen](docs/architecture.md)
- [Filament- und Auftragszuordnung](docs/filament-workflow.md)
- [Changelog](CHANGELOG.md)
- [Prüfstand](DEPLOYMENT.md)

Private `.env`, SSH-Schlüssel, Passwörter, Druckerzugänge, Datenbanken, Logs und Inventarexporte niemals veröffentlichen. Die Anwendung gehört in ein vertrauenswürdiges lokales Netz; keine ungeschützte Internetfreigabe einrichten.

Druckkosten: Kaufpreis je Rolle und Strompreis in den Einstellungen; eingefrorene Preise je Buchung, browserunabhängige Tapo-Leistungsmessung je Auftrag und eine Kostenübersicht mit sichtbarer Messabdeckung. Details und Grenzen stehen in der [Bedienungsanleitung](docs/user-guide.md#druckkosten-rollenpreis-und-stromtarif).

3D-Druckwegvorschau: Unter „Vorschau öffnen“ und „Details & Drucken“ lassen sich Modelle drehen und zoomen, schichtweise betrachten sowie von oben/vorne oder im Vollbild anzeigen. Kreisbögen werden aufgelöst, markierte Start-/Reinigungsbahnen ausgeblendet und Bahnen räumlich beleuchtet dargestellt. Vollständig lokal, abbrechbar und mit begrenztem Cache; siehe [Bedienungsanleitung](docs/user-guide.md#3d-druckwegvorschau).

Mobile PWA: Auf demselben internen Server unter `/pwa/` mit Start, Drucker, Filament, Kamera und Mehr. Gemeinsame Datenbasis, sichere auftragsbezogene Abschaltung frühestens nach zwei Minuten und keine Offline-Steuerbefehle. Installation abhängig vom sicheren Browserkontext; keine neue Fernzugriffsfreigabe. [Bedienung und Prüfgrenzen](docs/pwa.md).
