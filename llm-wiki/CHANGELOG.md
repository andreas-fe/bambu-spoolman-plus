# Wiki-Änderungen


## 2026-11-29 · Diagnose/Automatik geprüft und NAS-Archiv implementiert – Produktivfreigabe offen

Draft-PR #3 (`e4b8e36`, Basis `484ab99`) fachlich geprüft und in den erhaltenen lokalen Arbeitsbaum integriert. Der tatsächlich laufende NAS-Quellstand wurde gegen den zuvor verifizierten Manifeststand abgeglichen: weiterhin unverändert `bambu-spoolman-plus:profile-memory-20261129`. Kandidat `bambu-spoolman-plus:nas-archive-20261129` vollständig gebaut. Kein Produktivstop oder Schalt-/Druck-/AMS-/Löschtest.

- HMS-Modul-/Schweregradkorrektur anhand offiziellem Bambu-Studio-Code; deltafeste Diagnose, Phasen, MQTT-Sitzungsfrische. Gemeinsamer echter MJPEG-Reader statt alleiniger `img.onload`-/`onerror`-Annahme, Desktop und PWA, begrenzter Backoff und Stop.
- Lichtautomatik optional, manuelle Priorität, serialisierte bestätigte Befehle. Nutzerentscheidung Leerlaufabschaltung aktiviert/30 Minuten im Kandidaten; 15/30/60 wählbar. Positive aktuelle Null-Heizsollwerte, unaktiver AMS-/RFID-/Phasenzustand aus derselben Verbindung erforderlich. Fehlend/alt/unbekannt sperrt. Neustartfeste Fehlversuchssperre und kurzlebiges Header-Token im Tapo-Worker.
- Gemeinsame Datei-/Licht-/Steckdosen-Sperre für manuelle, jobbezogene und Leerlauf-Schaltung. Archivjobs halten sie auch bei geschlossener PWA; Ende startet neue beobachtete Leerlaufzeit.
- Separates persistentes Archivmodul mit Index/Jobs, gestreamten Kopien, Hash-/Größen-/Quellverifikation, atomarer Veröffentlichung, getrennter Originalentfernung und verifizierter Wiederherstellung unter neuem eindeutigen Namen. Desktop/PWA-Speicheransichten erweitert; AVI/MP4, Download/MP4-Range, Suche/Sortierung/Kategorien. Videoverzeichnisse ohne tatsächliche Geräteprüfung nicht freigegeben.
- Lokal 337 Python-Tests (Python 3.14.10); NAS-Python-3.11-Prüfung siehe Betriebsnachweis. Synthetische Browserprüfung für Archivkopie/Wiederherstellung/Videos/Mobilansicht/Kamera und bisherige Spulensuche; keine produktiven Datenmounts in Tests. Isolierter Testrestore/Integrität, separates NAS-Testarchiv und Persistenz über Containerneustart geprüft. Backups von Daten/Konfiguration/Quellen/Compose/Altimage mit Prüfsummen und zweiter Kopie verifiziert.
- **Blocker:** Drucker weiterhin offline, kein aktueller bestätigter Leerlauf, keine lesend verifizierten realen Videopfade. Neues Archivverzeichnis auf vorhandener NAS-Umgebung vorbereitet, aber noch kein produktiver Archivmount. Benutzerantwort „ok, dann implementiere alles“ ist keine physische Zustandsbestätigung; keine Leerlauffreigabe daraus abgeleitet. Für Produktivwechsel Drucker einschalten, frischen Leerlauf/FTPS/Statusfelder prüfen; dann finale Sicherung und kontrollierte Umschaltung. Vorhandene Tunnel-/MCP-Prozesse bleiben beendet.

[Bedienung, Konfiguration, API-Grenzen und Tests](../docs/nas-archive.md) · [Archiv-Modul](modules/nas-archive.md). Veröffentlicht wird ein Entwicklungs-/Prüfstand, kein behauptetes Produktivdeployment. Bestehende uncommittete Arbeit und ursprünglicher Branch/HEAD bleiben erhalten.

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
