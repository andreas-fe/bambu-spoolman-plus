# Entscheidungen

[INDEX](INDEX.md) · [Projektstand](PROJECT_STATE.md) · [Architektur](ARCHITECTURE.md)

Datum dieser Erfassung: 2026-11-18; ursprüngliche Beschlussdaten außerhalb des referenzierten Chats sind nicht verifiziert.

| ID | Entscheidung / Herkunft | Codeabgleich und Konsequenz |
|---|---|---|
| D01 | Desktop und PWA parallel (Projektchat/Auftrag) | [Bridge](../bridge/bridge.py), [PWA](../bridge/pwa.py): gemeinsame Anwendung; Desktop nicht ersetzen |
| D02 | Mobiler Einstieg `/p` (Auftrag) | Abweichung: implementiert `/pwa/`; kein Alias ergänzt, offen in [Projektstand](PROJECT_STATE.md) |
| D03 | Untere Navigation, Dashboard mit Drucker/AMS/Steckdose (Auftrag) | [PWA-HTML](../bridge/pwa/index.html), [app.js](../bridge/pwa/app.js): Start, Drucker, Filament, Kamera, Mehr |
| D04 | Mobile Filamente, Kamera mit Licht/Vollbild, TAPO, Historie/Diagnose (Auftrag) | [PWA](modules/pwa.md), [Kamera](modules/camera.md), [Tapo](modules/tapo.md), [Kosten/Journal](modules/costs-journal.md): vorhandene Abläufe erhalten |
| D05 | Bestandsbindung und Druckerwerte getrennt bestätigen (implementierte Regel) | [AMS](modules/ams.md): keine stille Material-/Profiländerung durch reine Zuordnung |
| D06 | Keine Offline-Befehlswarteschlange (implementierte Regel) | [Service Worker](../bridge/pwa/sw.js): network-only; unklare Geräteaktionen nicht automatisch wiederholen |
| D07 | Kompaktes Markdown-Wiki als Stufe 1 (Projektchat/Auftrag) | AGENTS + gezielte Modulseiten; kein Suchdienst, keine Vektordatenbank und kein automatischer Synchronisationsjob |

Änderungen an Entscheidungen mit Anlass, Quelle, Auswirkung und Status hier ergänzen. Nutzerwünsche und tatsächlich implementierten Stand getrennt benennen.

## 2026-11-25 · D08: Direktes MCP-Einschalten

Ausdrücklicher Nutzerwunsch im Reparaturauftrag: „es darf alleine einschalten, ohne Freigabe“. Umsetzung: ausschließlich Einschalten über vorhandenen Loopback-/Token-geschützten MCP-Weg mit separatem, standardmäßig deaktiviertem `MCP_ALLOW_POWER_ON`. Ausschalten behält Web-Anmeldung, einmalige Freigabe, frischen Leerlauf und Tapo-Unterprozessprüfung. Kein direktes Druckstart-/AMS-Recht abgeleitet. Historischer Stand, abgelöst durch D09.

## 2026-11-28 · D09: ChatGPT-Anbindung zurückgebaut

Der Nutzer bat wegen des geringen Zusatznutzens um den Rückbau der Schnittstelle. Desktop und PWA behalten die Druckvorprüfung, lokale Gerätefunktionen und die Verbesserungen der Druckerkommunikation. Dieser Beschluss löst D08 ab.

## 2026-11-29 · D10: Gemeinsame Spulensuche ohne Hardwareergänzung

Nutzerauftrag Spulenwechsel-UX: kleine Vanilla-JS-Combobox für beide Oberflächen, keine zusätzliche Bibliothek angesichts des bestehenden servergerenderten/Vanilla-Aufbaus. Native Selects als Formularzustand erhalten; vorhandene Übertragungs-/Bestätigungspfade bleiben maßgeblich. Zuletzt verwendete Rollen lokal im Browser statt neuer Datenbankverwaltung. Andere Belegungen ausdrücklich lösen statt Rollen still umzuhängen. Kein voreingestelltes Standard-Flussprofil für eine neue Rolle. Lokal implementiert und getestet, noch nicht produktiv bereitgestellt.

## 2026-11-29 · D11: Bestätigte Profilwahl pro Produkt wiederverwenden

Nutzerwunsch: etwa PETG Metal Gold nach einmaliger manueller Auswahl mit passender Flusskalibrierung wieder laden. Umsetzung speichert pro Filamentprodukt/Drucker/Düse erst nach bestätigtem Transfer und atomarer Bestandsbindung. Neue Farben werden nicht allein anhand gleichen Herstellers zugeordnet. Bestehende `settings` statt neuer Datenbanktabelle, Export/Restore bleiben nutzbar. Expliziter Standard löscht Erinnerung; manuelle Wahl hat Vorrang. Automatische Vorauswahl ersetzt keine Transferbestätigung und keine Slicerprofile.

## 2026-11-29 · D12: Geräteinaktivität und NAS-Archiv

Ausdrücklicher aktueller Nutzerauftrag: alle Optimierungen aus Draft #3 fachlich prüfen, Archiv in vorhandene Speicherverwaltung integrieren und nach erfolgreicher Sicherheitsfreigabe bereitstellen. Inaktivitätsabschaltung aktiviert/30 Minuten (15/30/60), PWA-Nutzung zählt nicht als Geräteaktivität. Fehlende Frischebelege dürfen nie als Leerlauf gelten; produktiven Wechsel bei unbestätigter Hardware-Sicherheit anhalten. Dies ersetzt die Opt-in-Annahme des Drafts für diese Installation.

Archiv separat persistent statt Erweiterung von Inventardatenbank/Previewcache. Kopieren und Originalentfernung bleiben zwei ausdrücklich bestätigte Schritte. Wiederherstellung verwendet neue zufällige Namen statt riskanter Originalüberschreibung, Größen-/SHA-Rücklesen ist Pflicht. Nur tatsächlich geprüfte Videoverzeichnisse freigeben; keine Aufnahme-/Prime-Tower-Steuerung. Ein gemeinsamer Interlock schützt alle eigenen Abschaltpfade während Dateioperationen. Anfänglicher Offline-Blocker wurde nach Einschalten durch den Betreiber und tatsächlicher Leerlauf-/FTPS-Prüfung aufgehoben; keine Prüfungen gelockert.

## 2026-11-29 · D13: Eigenständiges Einschalten bei Betriebsblocker

Ausdrückliche Betreiberfreigabe im aktuellen Auftrag: Falls ein ausgeschalteter Drucker künftige Arbeiten verhindert, den vorhandenen autorisierten Einschaltweg selbstständig verwenden und Ergebnis bestätigen. In dieser Runde schaltete der Betreiber selbst ein. Kein pauschales Off-/Druck-/AMS-/Löschrecht und keine neue App-Autostartfunktion daraus abgeleitet; bestehende Interlocks/Bestätigungen bleiben erhalten.

## D14 · Gemeinsame Dateioberfläche mit expliziter Quellen- und Evidenzkennzeichnung

2026-11-29, Nutzerauftrag: Mehrfachauswahl für Archivaktionen, identische NAS-Details/Bild/3D und Reiter Drucker/NAS-Archiv/Beide. Quellenfarben nur zusätzlich zu Text; Metadatenübereinstimmung darf keine frisch gehashte Identität behaupten. Löschen bleibt nach Mengen-/Namensbestätigung auf Druckeroriginale begrenzt, Move zweiphasig. Fehler stoppt restlichen Stapel, bestätigte Teilergebnisse bleiben erhalten. Bestehende Leser und APIs wiederverwenden; kein direkter Druckstart vom NAS.

## D15 · Inhaltsidentität, Löschort und erzeugte G-Code-Vorschau

2026-11-30, Betreiberwunsch: nur eine Archivkopie identischer Bytes, Tags für beide Orte in allen Ansichten und Löschen nach ausdrücklicher Ortswahl. Inhaltsidentität nach voller SHA-/Größenprüfung; unterschiedliche Versionen behalten. Vorhandene Duplikate erst nach gesonderter Bereinigungsbestätigung entfernen. NAS-Löschjobs unabhängig vom Drucker, aber unter gemeinsamer Dateisperre; Crashreste erkennbar. Reine G-Code-Darstellung ausschließlich lesend, PNG als erzeugt kennzeichnen, keine Material-/Profil- oder Druckfreigabe. Cache-Dateien standardmäßig ausblendbar, Einstellungen eingeklappt (vorläufige Interpretation des Cache-Wunschs bis zur Rückmeldung).

## D16 · Rootvorgabe, A1-Uploadabschluss und gefüllte automatische G-Code-Bilder

2026-11-30, Betreiberwunsch: Wiederherstellung standardmäßig ins Hauptverzeichnis; G-Code automatisch berücksichtigen und als gefüllte Bahnkörper wie im 3D-Betrachter darstellen. A1-Adapter schließt TLS-Datenkanal vor Abschlussantwort; bei unklarer Quittung keine Wiederholung, sondern nur nach vollständig gesendeten Bytes neue vollständige Größen-/SHA-Verifikation. Tatsächliche Nutzerdatei erfolgreich wiederhergestellt, ohne Druck/Überschreiben. Unbekannte Querschnittsmaße weiter als angenähert kennzeichnen. OctoPrint als möglicher künftiger Vergleich festgehalten; keine zusätzliche Implementierung nötig, nachdem konkreter Transfer bestätigt wurde.

## 2026-12-01 · D17: Geräte-Leerlauf nach Druckende

Auslöser war der Nutzerbericht über ausbleibendes Abschalten bei `FINISH` und 100 %. Der Zustand zählt bei frischen positiven Gerätebelegen als Leerlauf. Reine manuelle Zuordnungsrückstände aus beendeten Druckaufträgen sperren den Leerlauf-Countdown nicht mehr. Die separate Funktion „Nach diesem Druck ausschalten“ setzt weiterhin eine abgeschlossene Buchung voraus. Tatsächliches FTPS-Lesen für die Verbrauchsermittlung nutzt denselben Schaltinterlock wie der Speicherbrowser. [Tapo-Modul](modules/tapo.md#2026-12-01--leerlauf-nach-finish)

## 2026-12-01 · D18: Timelapse-Player im Speicherbrowser

Nutzerauftrag: Originaldownload und ein Wiedergabefenster wie bei der 3D-Vorschau, einschließlich Bereitstellung. Das Fenster nutzt native Videosteuerung. Druckeraufnahmen werden zur Unterstützung von Zeitsprüngen einmal temporär auf die Bridge gelesen. Die echte A1-Aufnahme lag als AVI vor. FFmpeg konvertiert AVI für die Wiedergabe in H.264-MP4. Herunterladen gibt das ursprüngliche Format aus. [Technische Quellen](modules/nas-archive.md#timelapse-player)

## 2026-12-01 · D19: Drucker-Timelapse beim Lesen streamen

Anlass: Nutzer meldet lange Anlaufzeit und fragt nach Streaming. Lokale Umsetzung: Der Player wartet bei Druckerquellen nicht mehr grundsätzlich auf die vollständige Vorbereitung. MP4 nutzt den wachsenden Puffer, AVI früh verfügbare MP4-Fragmente mit separater, fertig aufbereiteter Version für vollständige Zeitsprünge. FTPS-Schutz, Archivintegritätsprüfung und Originaldownload bleiben erhalten. [Technische Quellen](modules/nas-archive.md#timelapse-player)
