# BambuLab Spoolverwaltung: Einstieg für Entwicklungsrunden

Arbeitsverzeichnis ist dieses Git-Repository (`alte_Version/` im übergeordneten Workspace).
Lies zuerst [INDEX](llm-wiki/INDEX.md) und [PROJECT_STATE](llm-wiki/PROJECT_STATE.md), danach nur die betroffenen Module.

- Vor Änderungen `git status --short` und den aktuellen Code prüfen. Vorhandene uncommittete Arbeit erhalten; kein pauschales Reset, Staging oder Commit.
- Desktop-Weboberfläche und PWA parallel erhalten. Mobile Route ist aktuell `/pwa/`; `/p` ist kein bestätigter Alias. Gemeinsame APIs und Schutzprüfungen verwenden.
- Keine echten Druck-, AMS-, Licht-, Steckdosen-, Bestands- oder Deploymentaktionen aus Dokumentationsarbeit ableiten. Hardwareprüfung braucht einen passenden Auftrag.
- Keine Credentials, privaten Geräteadressen, `.env`, Datenbanken, Backups oder private Logs ins Wiki übernehmen. Nur Konfigurationsnamen und synthetische Beispiele dokumentieren.
- Code ist technische Quelle; Chatentscheidungen als solche markieren. Nicht verifiziert, historisch berichtet und lokal getestet klar trennen.
- Passende isolierte Tests aus [development](llm-wiki/development.md) ausführen; Anwendungsimport kann eine Datenbank initialisieren, deshalb nicht mit produktiven Pfaden importieren.
- Zum Abschluss betroffene Wikiseiten, Quellen, PROJECT_STATE und Wiki-CHANGELOG nach [Pflege und Handover](llm-wiki/development.md#pflege-und-handover) aktualisieren. Keine automatische Aktualisierung installiert.
