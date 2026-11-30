# Mobile Ansicht V1

Die mobile Oberfläche liegt auf demselben internen Server unter `/pwa` (Port 7913). Desktop und Mobilansicht verwenden dieselben Sitzungen, geschützten Befehle, Aufträge und Bestandsdaten. Es werden weder ein zusätzlicher Port noch Nginx, TLS oder Fernzugriff eingerichtet.

Die untere Navigation enthält Start, Drucker, Filament, Kamera und Mehr. Start zeigt Druckstatus, Fortschritt, aktuelle gemeldete Restzeit, AMS-Bindungen und Steckdosenstatus. Die Druckerseite bündelt Tapo und die Abschaltung für einen laufenden Auftrag. Filament bietet Suche, absolute Restgewichtskorrektur ohne Änderung des Leerspulengewichts und geprüfte AMS-Bestandsbindung. Eine AMS-Bindung ändert keine Material-/Farbwerte am Drucker; abweichende Werte werden vor Bestätigung angezeigt. Kamera öffnet den Stream nur bei Bedarf und schließt ihn beim Verlassen oder Ausblenden. Licht-Erfolg setzt weiterhin eine neue passende Druckermeldung voraus. Mehr enthält Journal mit Nachladen, Kosten mit Messlücken und Schätzkennzeichnung, Live-Log und lokale Anzeige-/Installationseinstellungen; Verbindung und Betriebsmodus öffnen die bestehende Einstellungsseite.

Automatische Abschaltung ist standardmäßig aus, auf einen laufenden Druck begrenzt und benötigt das interne Inventar im Echtbetrieb. Mindestens 120 Sekunden Wartezeit nach bestätigtem Abschluss und Buchung; direkt vor dem Ausschalten erneute frische Leerlaufprüfung und zusätzliche Auftrags-/Geräteprüfung durch den Tapo-Prozess. Abbruch, neue Aufträge, ungeklärte Buchungen, fehlende Verbindung und unbestätigter Leerlauf führen nicht zum Ausschalten. Frühere Ein-Minuten-Konfigurationen werden auf mindestens zwei Minuten verlängert. Ein unbestätigter Schaltversuch wird nicht automatisch wiederholt. Keine temperaturgeführte Abkühlprüfung.

Manifest, PNG-App-Symbole und ein auf `/pwa/` begrenzter Service Worker sind vorbereitet. Der Worker speichert weder Seiten, Daten noch Befehle zwischen und bietet keinen Offlinebetrieb. Steuerungen benötigen eine aktuelle Serververbindung; es gibt keine Warteschlange und keine automatische Befehlswiederholung. Im internen HTTP-Kontext ist die Website benutzbar, eine App-Installation hängt vom Browser und dessen sicherem Kontext ab. HTTPS wird durch diese Version nicht eingerichtet. Die tatsächliche Installation auf iOS/Android ist separat zu prüfen.

Prüfung: automatische Tests umfassen vorhandene Geräte-/Buchungssicherungen, PWA-Routen und Sitzungsschutz, bestätigte Lichttelemetrie, Mindestwartezeit einschließlich bestehender Konfigurationen sowie idempotente Restgewichtskorrektur bei bekanntem/unbekanntem Bestand mit unverändertem Leerspulengewicht. Browserprüfung bei 390 Pixeln mit künstlichen Daten für Gewicht und AMS; produktiv ausschließlich lesende Prüfung, ohne Bestandsänderung oder Schaltbefehl. Der Drucker war ausgeschaltet, daher keine erneute Hardwarebestätigung von Kamera, Licht oder vollständigem automatischem Abschaltzyklus.

## AMS-Erweiterung

Die Startansicht enthält die originale AMS-Lite-Grafik, deren Spulen den gemeldeten Farbwert anzeigen. Antippen öffnet den Schachtdialog mit Rollenwahl. Farbpunkt und RGB-Hexcode erscheinen auch in den AMS- und Filamentkarten. „Filamentwechsel am Drucker prüfen“ zeigt die Änderung vorab; erst „Material & Farbe verbindlich senden“ überträgt sie. Eine bestätigte Produktzuordnung wählt das Flussprofil automatisch vor. Bei neuen Produkten ein passendes vorhandenes Profil bewusst wählen; manuelle Änderung bleibt möglich. Erst der bestätigte Transfer merkt die Wahl pro Produkt, Drucker und Düse; bestätigtes Standard löscht die Erinnerung. Bestandsbindung folgt nur nach Bestätigung aller erforderlichen Druckerwerte; Unsicherheit wird nicht automatisch wiederholt. Die reine Bestandszuordnung bleibt separat verfügbar. Für externe Spulen ist nur diese Bestandsbindung vorgesehen.

Das App-Symbol stammt aus derselben AMS-Grafik. Start-URL, Manifest-Scope und Service-Worker-Scope sind auf `/pwa/` abgestimmt. PNGs in 192/512 Pixeln und Apple-Touch-Icon sind vorhanden; Installation bleibt vom sicheren Kontext und Browser abhängig. Unter internem HTTP ist eine fehlende Installationsaufforderung erwartbar. HTTPS wird nicht eingerichtet. Kamera und Licht wurden inzwischen vom Nutzer als funktionierend bestätigt.

## Druckerspeicher

[Mobile Speicheransicht mit Screenshot und Bedienung](storage-browser.md#vorschaubilder-und-3d-druckwege).

Unter Mehr → Druckerspeicher oder über den Druckerbereich öffnet `/pwa/storage` die mobile Speicheransicht. Sie verwendet dieselben APIs und unveränderten Vorschau-, Platten-, 3D-, Druckstart-, Umbenennungs- und Löschabläufe wie die normale Oberfläche. Mobile Vorgabe: Dateikarten mit großen Bedienelementen, Suche/Ordnerwahl direkt sichtbar, weitere Filter und Cache-Einstellungen einklappbar. Die Ansichtspräferenz wird unabhängig von der Desktopansicht gespeichert. Bild- und 3D-Dialoge passen sich der Bildschirmgröße an; Drehen, Zwei-Finger-Zoom, Schichtauswahl und Vollbild bleiben verfügbar. Laden/Abbrechen und Freigabe des 3D-Betrachters verwenden die bestehenden Implementierungen. Keine Offline-Befehlswarteschlange.

Für Reverse-Proxy-Betrieb kann die optionale Datei `docker-compose.proxy.example.yml` als zusätzliche Compose-Datei verwendet werden. Das bestehende Proxy-Netz über `NGINX_PROXY_NETWORK` wählen; beide Container müssen es teilen. Internes Ziel: `http`, Hostname `bambu-spoolman-bridge` (ohne URL-Präfix), Port 7913. TLS endet am Proxy. Bestehende Zugangsregeln werden nicht automatisch geändert.

## 3D-Bedienung und Design

Die mobile Speicheransicht verwendet stabile Bildschirmhöhen und ein mobiles Grafikprofil: einfacherer Extrusionsquerschnitt, keine zusätzliche Multisample-Kantenglättung und reduzierte Pixelauflösung während einer Geste. Nach dem Loslassen wird mit höherer Auflösung neu gezeichnet. Geometrie und Schichtauswahl bleiben vollständig erhalten. Uniform-Adressen werden wiederverwendet. Ein Finger dreht mit geringerer Empfindlichkeit; zwei Finger zoomen und verschieben. Zoom-/Zurücksetzen-Schaltflächen stehen auch in der einfachen Vorschau bereit. Vollbild hat für Browser ohne native Unterstützung eine bildschirmfüllende Ersatzansicht. Die Desktopansicht verwendet weiterhin ihr bisheriges Grafikprofil.

Unter Mehr → Einstellungen → Design lässt sich Hell oder Dunkel ausdrücklich auswählen. Die lokale Auswahl gilt auch für den mobilen Druckerspeicher.

## Druckende-Benachrichtigungen

In den PWA-Einstellungen auf jedem gewünschten Gerät separat aktivieren und die Browserfreigabe erteilen. HTTPS und Web-Push-Unterstützung sind erforderlich; auf iPhone/iPad die vom Home-Bildschirm gestartete installierte App verwenden. Die Funktion ist standardmäßig aus. Abmelden ist jederzeit in denselben Einstellungen möglich. Die lokale Testmeldung prüft die Benachrichtigungsanzeige, nicht den Transport vom Server bei geschlossener App.

Der Server merkt ein Druckende erst bei einer tatsächlichen FINISH-Meldung für einen aktiven PRINT-Auftrag im Echtbetrieb vor. Keine Meldung bei Abbruch, Simulation, bloßem IDLE oder nachträglich erkannten alten Aufträgen. Die Verbrauchsbuchung kann nach dem physischen Druckende noch ausstehen. Nur nach Aktivierung erkannte Abschlüsse werden berücksichtigt; ein unklarer Versand wird nicht automatisch wiederholt. Abgelaufene Abos werden deaktiviert. Zustellung ist von Browser, Internetverbindung und Betriebssystem abhängig und kann verzögert oder unterdrückt werden.

Web Push verwendet den Push-Dienst des Browsers (Google, Mozilla oder Apple). Die Nachricht ist verschlüsselt und enthält keinen Dateinamen, nur einen allgemeinen Abschlusshinweis sowie eine interne Kennung zur Vermeidung doppelter Anzeigen. Abo-Schlüssel und Zustellungsdaten liegen separat in `web-push.sqlite3`, der VAPID-Privatschlüssel in `web-push-private.pem` (jeweils private Dateirechte) im persistenten Datenverzeichnis. Vollsicherungen müssen beide Dateien erhalten; Inventar-JSON-Exporte enthalten sie nicht. `WEB_PUSH_SUBJECT` enthält die öffentliche HTTPS-Adresse oder eine Administrator-Kontaktadresse. Der Versand erfolgt in einem eigenen Hintergrundthread und schaltet weder Drucker noch Steckdose.

Validiert sind Regelwerk, Verschlüsselung/Signierung mit simuliertem Transport und Browser-Einstellungen. Eine echte abgeschlossene Druckaufgabe mit Zustellung auf einem gesperrten Smartphone bleibt am gewünschten Gerät zu prüfen.

### Sehr große Modelle wie Maze+3

Bei mehr als 300.000 Druckbahnsegmenten schaltet die mobile Ansicht während Ziehen oder Zoomen auf Linien um. Dabei bleiben alle Segmente erhalten; nach dem Loslassen werden wieder die vollständigen Extrusionsoberflächen gezeichnet. Für große Modelle bleibt die Grafikpuffergröße während der Geste konstant, damit Umschaltungen keine Neuallokation auslösen. Die Schichtbegrenzung wird im Vertex-Shader mit hoher Genauigkeit statt über interpolierte Fragmentwerte ausgewertet. Der Tiefenbereich wird besser ausgenutzt. Kleine Modelle verwenden weiterhin ihr bisheriges mobiles Darstellungsprofil; Druckerdateien, Geometriecache und Bestandsdaten werden dadurch nicht verändert.

## Spulensuche und gemerkte Profile · 29. November 2026

![Mobile Auswahl mit echten Farbchips – ausschließlich synthetische Daten](assets/current/spool-picker-mobile.png)

Desktop und PWA verwenden dieselbe Suchkomponente: Material, Bezeichnung/Farbname, Hersteller oder Spulen-ID. Einträge zeigen Farbe, Material, Hersteller und gerundetes Restgewicht; fehlende Angaben bleiben unbekannt. Andere Schachtbelegungen sind sichtbar gesperrt. Der Filter vergleicht Materialfamilie und exakte Farbe, ist erklärbar und abschaltbar. Druckermeldung und Bestandsbindung bleiben getrennt.

Die Produkt-/Drucker-/Düsenbezogene Profil-Erinnerung gilt auf beiden Oberflächen und wird serverseitig gespeichert. Browserlokal ist nur die Reihenfolge zuletzt verwendeter Rollen. [Vollständiger Ablauf und Grenzen](user-guide.md#einmal-gewähltes-flussprofil-merken). 300 Python-Tests und synthetische Desktop-/Mobile-Browserprüfung bestanden; echte Bildschirmtastatur/Screenreader und neuer AMS-Schreibtest bleiben offen.

## NAS-Archiv, Diagnose und Geräteautomatiken

Die vorhandene `/pwa/storage`-Ansicht verwendet dieselben Archivjobs/-APIs/-Bestätigungen wie Desktop: Kopieren, zweistufiges Verschieben, verifizierte Wiederherstellung, Videos, Fortschritt und Abbruch. Schließen der PWA beendet keinen bereits gestarteten Servertransfer; Abschaltungen bleiben währenddessen gesperrt. Neue Kameraimplementierung liest echte MJPEG-Frames und stoppt Retries/Reader bei Schließen, Verlassen oder Ausblenden. Einstellungen für Lichtautomatik und 15/30/60-Minuten-Geräteinaktivität sind vorhanden; Seitenbedienung setzt deren Gerätetimer nicht zurück. Diagnose-/Phasen-/MQTT-Frische bleiben von tatsächlicher Hardwarefreigabe getrennt.

Produktiv als `nas-archive-20261129` gesund; A1 verbunden/IDLE, Archivmount und freigegebene Timelapse-Liste lesend geprüft. Inaktivität aktiviert/30 Minuten, Lichtautomatik weiterhin aus/konfigurierbar. Details und Testnachweise: [NAS-Archiv](nas-archive.md).

## Gemeinsame Drucker-/Archivansicht und Mehrfachauswahl

Die Speicherverwaltung bietet Drucker/NAS-Archiv/Beide mit gemeinsamer Suche, Liste/Kacheln, lokalen NAS-Details/Vorschaubild/3D und expliziten Quellenfarben/-texten. 1–50 markierte Dateien gemeinsam kopieren, zweistufig verschieben oder aus dem Archiv zurückübertragen; Mengenbestätigung und Teilergebnisse beachten. Der gemeinsame Löschdialog fragt ausdrücklich nach Drucker oder NAS-Archiv; nur der gewählte Speicherort wird gelöscht. Speicherortvergleich beruht auf Pfad/Name/Größe/Zeit, nicht auf erneutem Hash; Offline bleibt unbekannt. [Vollständige Bedienung, Architektur und Grenzen](nas-archive.md).

## Archividentität und reine G-Code-Vorschau · 30. November 2026

Identische Bytes werden im NAS-Archiv wiederverwendet. Vorhandene doppelte Kopien können nach Bestätigung/Hashprüfung auf eine Kopie reduziert werden. Drucker-/NAS-Tags erscheinen in jeder Ansicht, unbekannte Speicherorte bleiben gekennzeichnet. Druckcache-Dateien sind standardmäßig ausgeblendet und bewusst zuschaltbar. Reine G-Code-Dateien erhalten eine erzeugte PNG-Druckwegansicht und den vorhandenen interaktiven 3D-Betrachter; keine Befehlsausführung, keine gesicherten Material-/Profilangaben und kein Druckstart daraus. Der direkte Löschdialog zeigt Ziel, Namen, Anzahl und Fehler statt unbegrenztem Warten. [Details und Grenzen](nas-archive.md).

Wiederherstellung verwendet standardmäßig das Hauptverzeichnis. G-Code wird auch automatisch als Vorschau aufbereitet; erzeugte PNGs nutzen gefüllte Bahnkörper mit Breite und Schichthöhe entsprechend der 3D-Darstellung (unbekannte Maße angenähert). A1-Uploadabschluss und Vollverifikation sowie erfolgreiche reale Rückübertragung siehe [Archivleitfaden](nas-archive.md).
