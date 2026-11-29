# Fremde RFID UIDs am originalen AMS Lite

[INDEX](INDEX.md) · [AMS](modules/ams.md) · [Projektstand](PROJECT_STATE.md)

Stand: 2026-11-28. Ausschließlich Quell- und Dokumentationsanalyse. Keine Hardwareverbindung, Busbefehle, Firmwarezugriffe oder produktiven Änderungen in dieser Recherche. Vorheriger MQTT-Hardwaretest wird ausdrücklich getrennt verwendet.

## Entscheidung

**[Unbekannt]** Ein funktionierender Weg, beliebige MIFARE-Classic-1K-UIDs mit unverändertem A1 und originalem AMS Lite über MQTT oder einen dokumentierten Bus-Raw-UID-Befehl auszulesen, ist in den untersuchten Ständen nicht nachgewiesen. Das ist kein Beweis technischer Unmöglichkeit.

**[Technische Hypothese]** Der nächste sinnvolle Schritt ist ein passiver RS485-Mitschnitt an Originalhardware, einschließlich langer Filamentpakete. Enthält dieser bereits die fremde UID, können Originalfirmwares unverändert bleiben. Falls nicht, ist die interne digitale Verbindung zwischen RFID-Frontend und AMS-Lite-Controller die nächste Messstelle. Eine Firmwareänderung am A1 sollte nicht der erste Schritt sein.

## Evidenzklassen und Umfang

- **Durch Quellcode belegt:** konkrete Implementierung oder prüfbare Struktur einer versionierten Quelldatei/Schaltplanquelle. Belegt Verhalten des Codes, nicht automatisch Verhalten der Originalhardware. README-Angaben werden als Autorenangaben benannt.
- **Durch Hardwaretest dokumentiert:** vorheriger eigener MQTT-Test oder ausdrücklich als solcher gekennzeichneter Projekt-Autorenbericht; keine neue Reproduktion hier.
- **Technische Hypothese:** Schlussfolgerung, Messvorschlag, Architekturübertragung oder Aufwandsschätzung.
- **Unbekannt:** in den geprüften Quellen nicht belegt. Insbesondere ist eine ergebnislose Suche kein Beweis, dass es weltweit keinen Mod gibt.

Die Bestandsaufnahme umfasst Projektcode und relevante Dokumentation der fünf Repositories im jeweiligen folgenden Snapshot, eine Sichtprüfung des veröffentlichten RFID-Schaltplanbildes und ergänzende Suchläufe nach originalen AMS-Lite-Firmwaremods/Debugzugängen. Keine Binaries wurden ausgeführt oder geflasht. Keine Vollständigkeitsbehauptung über unbekannte Firmwarekommandos.

| Repository | untersuchter Commit | Commitdatum UTC |
|---|---|---|
| [Bambu-Research-Group/Bambu-Bus](https://github.com/Bambu-Research-Group/Bambu-Bus/tree/c873706ba9b78783d149bf005a0bdc9393fa497a) | `c873706ba9b7` | 2025-01-27T19:20:28Z |
| [Doridian/OpenBambuAPI](https://github.com/Doridian/OpenBambuAPI/tree/cc383a2c96576a9f53391c879acfb8dca5c534e4) | `cc383a2c9657` | 2026-08-07T20:33:28Z |
| [Bambu-Research-Group/RFID-Tag-Guide](https://github.com/Bambu-Research-Group/RFID-Tag-Guide/tree/a26cf83d7b296b71c558f8c332d464f4e5b9c314) | `a26cf83d7b29` | 2025-09-30T14:00:23Z |
| [Aleitao2/bambu-ams-rfid](https://github.com/Aleitao2/bambu-ams-rfid/tree/eb59b3cf041506dc4bf9fd17652a57a3aafd8e30) | `eb59b3cf0415` | 2026-10-28T16:17:05Z |
| [funTechCn/fake-ams-lite](https://github.com/funTechCn/fake-ams-lite/tree/776caa70f0ca5f234c51c98e27a43385f8a6f74a) | `776caa70f0ca` | 2025-10-21T05:50:18Z |

## Bus und NFC Kommandos

**[Durch Quellcode belegt]** Der dokumentierte Bus ist UART über RS485. Der V2-UART-Treiber setzt 8 Datenbits, gerade Parität und ein Stopbit; die Dokumentation nennt 1.228.800 Baud. Kurzrahmen beginnen mit 0x3D und besitzen CRC8 im Header sowie CRC16 am Ende. Langrahmen tragen zusätzlich Adressen und einen zweibytigen Kommandotyp. Geräteadresse 0x12 bezeichnet AMS Lite; 0x07 als Geräteadresse bezeichnet Standard-AMS und ist nicht mit dem Kurzrahmen-Kommandotyp 0x07 gleichzusetzen. [Busdefinition](https://github.com/Bambu-Research-Group/Bambu-Bus/blob/c873706ba9b78783d149bf005a0bdc9393fa497a/README.md#L4-L70), [UART](https://github.com/Bambu-Research-Group/Bambu-Bus/blob/c873706ba9b78783d149bf005a0bdc9393fa497a/AMCU/AMCU-v2/src/BambuBus.cpp#L144-L155), [Langrahmen](https://github.com/Bambu-Research-Group/Bambu-Bus/blob/c873706ba9b78783d149bf005a0bdc9393fa497a/AMCU/AMCU-v2/src/BambuBus.cpp#L359-L388).

| Typ | geprüfte Bedeutung/Implementierung | Evidenz und Einschränkung |
|---|---|---|
| Kurz 0x07 | NFC-Lese-/Erkennungsanforderung, `send_for_NFC_detect` | Durch Quellcode belegt; Emulatorantwort ist kein universelles UID-Lesekommando |
| Kurz 0x04 | Bewegung/Status; V2 führt NFC-Warte-/Erkennungsflags in der Antwort | Durch Quellcode belegt; Statusbits sind keine Tagidentität |
| Kurz 0x06 | README unbekannt; V1 antwortet mit Statusvorlage, V2-Handlerkörper auskommentiert | Durch Quellcode belegt; keine dokumentierte UID-Semantik |
| Kurz 0x08 | `send_for_Set_filament`: schreibt Material-ID, RGBA, Temperaturen und Namen | Durch Quellcode belegt; kein Nur-Lese-Befehl und kein RFID-UID-Ersatz |
| Kurz 0x03 / 0x05 / 0x20 | Bewegung, Online-Erkennung, Heartbeat | Durch Quellcode belegt; kein implementierter UID-Extraktionspfad |
| Lang 0x0211, Bytefolge 11 02 | Filamentinformationen; Parser nennt (cmd_set=2, cmd_id=17) `ack_tray_info` | Durch Quellcode belegt; wichtiger möglicher Träger zusätzlicher Originaldaten |
| Lang 0x021A | MC-Online-Antwort | Durch Quellcode belegt; V2 sendet sechs vorbereitete Nutzbytes |
| Lang 0x0103 / 0x0402 | Geräteversion/-name beziehungsweise Geräteseriennummer | Durch Quellcode belegt; Geräteseriennummer nicht mit Tag-UID verwechseln |

Quellen: [V2-Dispatcher](https://github.com/Bambu-Research-Group/Bambu-Bus/blob/c873706ba9b78783d149bf005a0bdc9393fa497a/AMCU/AMCU-v2/src/BambuBus.cpp#L391-L443), [V1 0x06](https://github.com/Bambu-Research-Group/Bambu-Bus/blob/c873706ba9b78783d149bf005a0bdc9393fa497a/AMCU/AMCU-v1/src/BambuBus.cpp#L365-L406), [V2 0x06](https://github.com/Bambu-Research-Group/Bambu-Bus/blob/c873706ba9b78783d149bf005a0bdc9393fa497a/AMCU/AMCU-v2/src/BambuBus.cpp#L769-L806), [V2 Statusflags](https://github.com/Bambu-Research-Group/Bambu-Bus/blob/c873706ba9b78783d149bf005a0bdc9393fa497a/AMCU/AMCU-v2/src/BambuBus.cpp#L697-L763), [V2 Filament-Schreibpfad](https://github.com/Bambu-Research-Group/Bambu-Bus/blob/c873706ba9b78783d149bf005a0bdc9393fa497a/AMCU/AMCU-v2/src/BambuBus.cpp#L1003-L1020), [Parser-Kommandotabelle](https://github.com/Bambu-Research-Group/Bambu-Bus/blob/c873706ba9b78783d149bf005a0bdc9393fa497a/scripts/parseproto.py#L22-L45). Die Namen sind Reverse-Engineering-Ergebnisse, keine vollständige Hersteller-Spezifikation.

## AMCU v1 gegenüber AMCU v2 und fake ams lite

**[Durch Quellcode belegt]** V1 baut mit PlatformIO für STM32H750; V2 für Raspberry Pi Pico. Der Bambu-Bus-README nennt AMCU ausdrücklich einen Emulator. Die Targets sind kein Beleg für den MCU des originalen AMS Lite. [V1-Konfiguration](https://github.com/Bambu-Research-Group/Bambu-Bus/blob/c873706ba9b78783d149bf005a0bdc9393fa497a/AMCU/AMCU-v1/platformio.ini#L11-L16), [V2-Konfiguration](https://github.com/Bambu-Research-Group/Bambu-Bus/blob/c873706ba9b78783d149bf005a0bdc9393fa497a/AMCU/AMCU-v2/platformio.ini#L11-L18), [Einordnung](https://github.com/Bambu-Research-Group/Bambu-Bus/blob/c873706ba9b78783d149bf005a0bdc9393fa497a/README.md#L73-L77).

**[Durch Quellcode belegt]** In V1 ist die NFC-Antwort 13 Byte lang, davon sechs Nutzbytes bei Kurzrahmen. Die Funktion übernimmt nur Eingabebytes 6 und 7 in die Antwort und berechnet die CRC neu. Der frühere Erkennungsflag-Setter ist auskommentiert. Es existiert kein UID-Readout in dieser Funktion. Der Dispatcher ruft sie in V1 noch auf. [V1-Funktion](https://github.com/Bambu-Research-Group/Bambu-Bus/blob/c873706ba9b78783d149bf005a0bdc9393fa497a/AMCU/AMCU-v1/src/BambuBus.cpp#L426-L434), [V1-Aufruf](https://github.com/Bambu-Research-Group/Bambu-Bus/blob/c873706ba9b78783d149bf005a0bdc9393fa497a/AMCU/AMCU-v1/src/BambuBus.cpp#L590-L608).

**[Durch Quellcode belegt]** V2 hat dieselbe 13-Byte-Vorlage und dieselben zwei Echo-Bytes. Hinzu kommen `last_detect=20` und ein aus dem Slot berechnetes Bit. `send_for_Dxx` verarbeitet diesen Zähler und erzeugt entsprechende Statusbytes. Das sind Antwortzyklen, nicht nachgewiesene Sekunden oder echte RF-Messungen. Entscheidend: Der Aufruf von `send_for_NFC_detect` ist im geprüften V2-Dispatcher auskommentiert. [V2-Funktion](https://github.com/Bambu-Research-Group/Bambu-Bus/blob/c873706ba9b78783d149bf005a0bdc9393fa497a/AMCU/AMCU-v2/src/BambuBus.cpp#L857-L868), [Zählerauswertung](https://github.com/Bambu-Research-Group/Bambu-Bus/blob/c873706ba9b78783d149bf005a0bdc9393fa497a/AMCU/AMCU-v2/src/BambuBus.cpp#L749-L761), [deaktivierter Aufruf](https://github.com/Bambu-Research-Group/Bambu-Bus/blob/c873706ba9b78783d149bf005a0bdc9393fa497a/AMCU/AMCU-v2/src/BambuBus.cpp#L1072-L1074).

**[Durch Quellcode belegt]** `fake-ams-lite` hat sowohl die NFC-Funktion als auch ihren Aufruf auskommentiert. Die Materialantwort bleibt aktiv. Der eigene USB-/SWD-/OpenOCD-Debugpfad betrifft den Pico-Emulator. Er ist kein dokumentierter Zugang zu einem originalen AMS Lite. [Funktion](https://github.com/funTechCn/fake-ams-lite/blob/776caa70f0ca5f234c51c98e27a43385f8a6f74a/src/BambuBus.cpp#L757-L768), [Dispatcher](https://github.com/funTechCn/fake-ams-lite/blob/776caa70f0ca5f234c51c98e27a43385f8a6f74a/src/BambuBus.cpp#L972-L995), [Pico-Debugkonfiguration](https://github.com/funTechCn/fake-ams-lite/blob/776caa70f0ca5f234c51c98e27a43385f8a6f74a/platformio.ini#L14-L51).

### Lange Filamentinformationen

**[Durch Quellcode belegt]** V1 enthält eine 146-Byte-Gesamtantwort `X05_MC_AP_Read_filament_res`. V2 und fake-ams-lite erzeugen 131 Nutzbytes plus 15 Rahmenbytes, ebenfalls 146 Byte. Längen wurden zusätzlich offline aus den Initialisierern gezählt. Die V2-Handler befüllen folgende Nutzlastoffsets, jeweils nullbasiert ab `data.datas`, nicht ab Rahmenanfang:

| Nutzlastoffset | Funktion im Emulator |
|---|---|
| 0 / 1 | AMS-Nummer / Filamentslot |
| 19–26 | Materialprofil-ID, etwa GFB00; **keine Chip-UID** |
| 27–46 | Materialname |
| 59–62 | RGBA |
| 79–80 / 81–82 | maximale / minimale Temperatur |
| übrige Bereiche | in der Vorlage überwiegend null; keine gesicherte UID-/UUID-Zuordnung |

[V1-Gesamtantwort und Setter](https://github.com/Bambu-Research-Group/Bambu-Bus/blob/c873706ba9b78783d149bf005a0bdc9393fa497a/AMCU/AMCU-v1/src/BambuBus.cpp#L443-L493), [V2-Nutzlast und Setter](https://github.com/Bambu-Research-Group/Bambu-Bus/blob/c873706ba9b78783d149bf005a0bdc9393fa497a/AMCU/AMCU-v2/src/BambuBus.cpp#L901-L936), [fake-ams-lite](https://github.com/funTechCn/fake-ams-lite/blob/776caa70f0ca5f234c51c98e27a43385f8a6f74a/src/BambuBus.cpp#L798-L833), [V2-Datenmodell ohne UID-Feld](https://github.com/Bambu-Research-Group/Bambu-Bus/blob/c873706ba9b78783d149bf005a0bdc9393fa497a/AMCU/AMCU-v2/src/BambuBus.cpp#L10-L28). V1 benutzt teilweise andere Dispatch-Sonderfälle statt des generischen V2-Langrahmenparsers; die Materialstruktur bleibt vergleichbar.

**[Unbekannt]** Die Nullbereiche einer Emulatorvorlage beweisen nicht, dass eine Originalantwort dieselben Felder unbenutzt lässt. Insbesondere ist der Bereich vor der Material-ID ein Messkandidat, kein identifiziertes UID-Feld. Ein Schluss „0x07 ist kurz, also kann der Bus keine UID liefern“ ist unzulässig. Auch eine feste Geräte-/Online-Seriennummer oder die Material-ID darf nicht als rohe Kartenkennung interpretiert werden.

## Weitere APIs und Tagdaten

**[Durch Quellcode belegt]** OpenBambuAPI dokumentiert `print.ams_get_rfid` als Scananforderung mit AMS-/Slotindex; die unmittelbare Beispielantwort enthält Erfolg und Indizes, keine rohe UID. Die Kennungen stehen separat im normalen Tray-Status. `ams_user_setting` setzt die automatische Scanpolitik, liest aber keine rohe UID. Keiner dieser dokumentierten Pfade ist ein Reader-Register-/FIFO-Passthrough. [Scan](https://github.com/Doridian/OpenBambuAPI/blob/cc383a2c96576a9f53391c879acfb8dca5c534e4/mqtt.md#L599-L628), [Politik](https://github.com/Doridian/OpenBambuAPI/blob/cc383a2c96576a9f53391c879acfb8dca5c534e4/mqtt.md#L631-L645), [Statusfelder](https://github.com/Doridian/OpenBambuAPI/blob/cc383a2c96576a9f53391c879acfb8dca5c534e4/mqtt.md#L174-L195).

**[Durch Quellcode belegt]** `OpenBambuAPI/local-printer-api.md` erklärt ausdrücklich, dass seine REST-Endpunkte eine Community-Verwaltungsschicht sind. `/api/refresh_spool_rfid` ist deshalb kein zusätzlicher originaler A1-Hardwareendpunkt. [Geltungsbereich](https://github.com/Doridian/OpenBambuAPI/blob/cc383a2c96576a9f53391c879acfb8dca5c534e4/local-printer-api.md#L1-L9), [Refresh](https://github.com/Doridian/OpenBambuAPI/blob/cc383a2c96576a9f53391c879acfb8dca5c534e4/local-printer-api.md#L140-L150).

**[Durch Quellcode belegt]** RFID-Tag-Guide unterscheidet die Chip-UID in Block 0 von der 16-Byte-Tray-Identität in Block 9, Materialprofilen und signierten Inhaltsdaten. Der Guide beschreibt unverschlüsselte UID sowie sektorbezogene Authentifizierung und RSA-signierte Nutzdaten. Eine UID nur als lokalen Spulenschlüssel zu verwenden erfordert begrifflich keine Fälschung gültiger Bambu-Filamentdaten. [Blockübersicht/UID](https://github.com/Bambu-Research-Group/RFID-Tag-Guide/blob/a26cf83d7b296b71c558f8c332d464f4e5b9c314/BambuLabRfid.md#L8-L50), [UID-Feld](https://github.com/Bambu-Research-Group/RFID-Tag-Guide/blob/a26cf83d7b296b71c558f8c332d464f4e5b9c314/BambuLabRfid.md#L72-L82), [UID/Signaturmodell](https://github.com/Bambu-Research-Group/RFID-Tag-Guide/blob/a26cf83d7b296b71c558f8c332d464f4e5b9c314/README.md#L144-L173). Das ist keine Aussage darüber, wo eine konkrete Firmware die Identität verwirft.

**[Durch Quellcode belegt]** Ergänzender offizieller Bambu-Studio-Quellstand `23a33758933e`: `DevAmsRfidRefreshCtrl` kennt `ams_get_slots_rfid` einschließlich Probevariante `try=true`. Die Zielauswahl verlangt aber den Typ `ZMULTI_B` und eine besondere Fähigkeit. Daraus folgt keine Unterstützung durch unser AMS Lite und kein Raw-UID-Export; keine solche Anforderung wurde gesendet. [Zielauswahl und Anforderung](https://github.com/bambulab/BambuStudio/blob/23a33758933e712c6041e1f8f135f7d6b50004aa/src/slic3r/GUI/DeviceCore/DevAmsRfidRefreshCtrl.cpp#L33-L81), [Probeantwort](https://github.com/bambulab/BambuStudio/blob/23a33758933e712c6041e1f8f135f7d6b50004aa/src/slic3r/GUI/DeviceCore/DevAmsRfidRefreshCtrl.cpp#L108-L122).

**[Unbekannt]** Ein weiterer nachgewiesener Bambu-Bus-Befehl, der beliebige MIFARE-Antikollisions-UIDs oder Rohregister/FIFO aus dem Original-AMS-Lite exportiert, wurde in diesen fünf Snapshots nicht gefunden. Nicht identifizierte Kommandos können dadurch nicht ausgeschlossen werden.

## Elektronik und tatsächlich dokumentierte Wiederverwendung

**[Durch Quellcode belegt]** Der Tag-Guide lokalisiert die AMS-Lite-Lesestellen an jedem Spulenhalter; Standard-AMS-Lesestellen liegen dagegen zwischen je zwei Spulen. Diese Topologien sind ausdrücklich getrennt beschrieben. [Lesestellen](https://github.com/Bambu-Research-Group/RFID-Tag-Guide/blob/a26cf83d7b296b71c558f8c332d464f4e5b9c314/TagSniffing.md#L17-L29).

**[Durch Quellcode belegt]** Die veröffentlichte `SCH_BBL-RFID.png` zeigt ein RFID-Frontend mit SPI-Netzen MISO/MOSI/SCK/NSS, Reset/Powerdown, Oszillator und HF-Anpassung/Spule. Darin ist kein separater frei programmierbarer Firmware-MCU eingezeichnet. Diese Schaltplanquelle belegt genau diese rekonstruierte Platine, nicht automatisch die AMS-Lite-Platine oder deren aktuelle Revision. [Schaltplan](https://github.com/Bambu-Research-Group/RFID-Tag-Guide/blob/a26cf83d7b296b71c558f8c332d464f4e5b9c314/rfid-board/SCH_BBL-RFID.png), [Projektbeschreibung](https://github.com/Bambu-Research-Group/RFID-Tag-Guide/blob/a26cf83d7b296b71c558f8c332d464f4e5b9c314/README.md#L193-L195).

**[Durch Hardwaretest dokumentiert – Autorenbericht]** Aleitao2 beschreibt eine funktionierende Anlage an **P1S + Standard-AMS**: zusätzliche ESP32-Steuerung einer originalen `AMSRFID_V5_R06`-Platine mit FM17580 über SPI. Für den zweiten Leser wird PN532 verwendet, weil laut Autor eine Platine beim Test beschädigt wurde. Das ist die Nutzung vorhandener RFID-Elektronik mit zusätzlichem Controller, kein Mod der originalen AMS-Firmware und kein AMS-Lite-Hardwaretest. Selbst die Zuordnung der zwei Steuersignale am J74 wird im README noch als nachzuprüfen bezeichnet. [System und Modell](https://github.com/Aleitao2/bambu-ams-rfid/blob/eb59b3cf041506dc4bf9fd17652a57a3aafd8e30/README.md#L5-L25), [Platine, Pinout und Einschränkungen](https://github.com/Aleitao2/bambu-ams-rfid/blob/eb59b3cf041506dc4bf9fd17652a57a3aafd8e30/README.md#L29-L61).

**[Durch Quellcode belegt]** Die Implementierung liest mit `PICC_ReadCardSerial` die UID und sendet sie per HTTP-Webhook. Der zweite Kanal verwendet PN532-Antikollision. Das beweist den externen UID-Datenpfad des ESP32-Codes, nicht die Funktion auf einer unveränderten AMS-Lite-Platine. Die Home-Assistant-Automatik beinhaltet aktive Scan-/Spulenbewegungsanforderungen; sie wäre nicht als passiver Sniffer einsetzbar. [UID-Pfad](https://github.com/Aleitao2/bambu-ams-rfid/blob/eb59b3cf041506dc4bf9fd17652a57a3aafd8e30/esp32-ams-reader/esp32-ams-reader.ino#L485-L523), [Automatik](https://github.com/Aleitao2/bambu-ams-rfid/blob/eb59b3cf041506dc4bf9fd17652a57a3aafd8e30/home-assistant/automations/03_scan_timeout_spool_rotation.yaml#L1-L27).

**[Unbekannt]** Aus diesen Quellen sind exakter RFID-IC, Antennenumschaltung, interne digitale Pinbelegung und Debug-/Readoutschutz der konkreten originalen AMS-Lite-Revision unseres Geräts nicht gesichert. FM17580/J74 aus dem P1S-Projekt darf nicht auf unser Gerät übertragen werden. Antennenleitungen sind nicht automatisch ein SPI- oder UART-Anschluss.

## Originalfirmware und Debugschnittstellen

**[Unbekannt]** In den fünf Repositories und ergänzenden Suchläufen fand sich kein reproduzierbar dokumentierter Firmwaremod auf einer originalen AMS-Lite-Platine, der fremde rohe UIDs exportiert. Ebenfalls kein verifizierter originaler SWD-/JTAG-Pinout plus erfolgreicher Dump/Patch/Bootnachweis für dieses Ziel. Das ist ein begrenzter Recherchebefund, keine globale Nichtexistenzaussage.

**[Durch Quellcode belegt]** Die konkret auffindbaren DFU-, SWD-, CMSIS-DAP-, Picotool- und USB-Debuganweisungen gehören zu STM32-/Pico-Emulatorzielen. Eine Auswahl „AMS Lite“ oder eine passende gemeldete Firmwareversion macht einen Emulator nicht zur Originalfirmware. Aleitao2 flasht seinen zusätzlichen ESP32. Für keines dieser Projekte ist ein A1-MQTT-`Developer Mode` gleichbedeutend mit freiem Original-Firmware-Debugzugang. AMCU-Ziele siehe oben; [fake-Konfiguration](https://github.com/funTechCn/fake-ams-lite/blob/776caa70f0ca5f234c51c98e27a43385f8a6f74a/platformio.ini#L14-L51), [Aleitao-Setup](https://github.com/Aleitao2/bambu-ams-rfid/blob/eb59b3cf041506dc4bf9fd17652a57a3aafd8e30/README.md#L81-L85).

**[Technische Hypothese]** Wenn die UID den AMS-Lite-Controller nie verlässt, liegt der sinnvolle Patchpunkt näher am RFID-Frontend als im A1. Wenn die UID dagegen schon im Bus steht und erst später verschwindet, ist ein passiver Busdecoder einfacher als ein Firmwaremod. Ein A1-Mod wäre nur bei nachgewiesenem Zugriff auf die UID im A1 zielführend. Ein AMS-Lite-Mod könnte trotzdem einen nachfolgenden A1-Filter nicht automatisch beseitigen; ein eigener Datenexport würde einen separaten Transport benötigen.

**[Unbekannt]** Wo Kartentypprüfung, MIFARE-Authentifizierung und Inhalts-/Signaturprüfung auf der konkreten Originalhardware stattfinden und ob die UID davor noch verfügbar ist, ist nicht lokalisiert. Deshalb kann heute keiner der beiden Firmwaremods als nachweislich machbar zugesagt werden.

## Passiver Mitschnitt als Entscheidungstest

**[Technische Hypothese]** Ein ausreichend vollständiger RS485-Mitschnitt kann die wichtigste Zwischenfrage beantworten: „Verlässt die Fremd-UID das originale AMS Lite bereits in Richtung A1?“ Ein Treffer in CRC-gültigen, slotkorrelierten Antwortdaten wäre ein positiver Nachweis für einen Weg ohne Firmwareänderung. Ein fehlender Treffer beweist nicht, dass der RFID-Chip keine UID erkannt hat: Die Kennung könnte intern bleiben, anders kodiert sein oder vor Versand verworfen werden.

**[Technische Hypothese]** Vorgeschlagenes Vergleichsdesign, nicht durchgeführt: bekannter unveränderter Bambu-Tag als Positivkontrolle, beide eigenen Fremdkarten, ohne Karte; gleicher Slot, mehrere Wiederholungen. Alle Pakete vor, während und nach der vom Nutzer ausgelösten Aktualisierung mit Zeitbezug erfassen, nicht nur 0x07. Beide Richtungen, 0x04/0x06 und insbesondere lange 0x0211-Antworten berücksichtigen. Bekannte UIDs binär und als Text in beiden Bytefolgen, mögliche Auffüllung und BCC/Cascade-Kontexte suchen. Unbekannte variable Felder nicht voreilig als UID beschriften.

**[Technische Hypothese]** Mindesthardware: passende hochohmige RX-only-RS485-Ankopplung/Transceiver plus Aufnahmegerät. Entweder USB-UART, das tatsächlich 1.228.800 Baud mit 8E1 unterstützt, oder Logikanalysator am Logikausgang des Empfängers; etwa 24 MS/s sind eine sinnvolle Reserve. Sender hardwareseitig deaktivieren, TX nicht einspeisen, keine zusätzliche Terminierung/Biasung des bestehenden Busses. Adapterkabel mit verifizierter **AMS-Lite**-Pinbelegung; Strompins nicht mit Datenpins verwechseln. Nicht mit TTL-UART oder RS232 direkt an die differentiellen Leitungen gehen. Eine geeignete galvanisch getrennte Empfangslösung kann Masseprobleme vermeiden. Kein externer RFID-Leser erforderlich, aber zusätzliche Messhardware schon. Protokollparameter sind durch oben genannten Code belegt; dieses konkrete Messsetup ist nicht hardwaregetestet.

**[Technische Hypothese]** Falls der Bus keine UID liefert: zunächst rein passive interne SPI-/Digitalmessung am identifizierten RFID-Frontend prüfen. Sie könnte die UID vor einer späteren Authentifizierungs-/Berichtsentscheidung zeigen, sofern die Originalsteuerung Antikollision ausführt und die UID über diese Verbindung abholt. Für den konkreten AMS Lite ist das noch kein nachgewiesener Anschluss oder fertiger Decoder. Ein zusätzlicher aktiver Controller müsste Besitz/Arbitrierung des Frontends sauber lösen; zwei SPI-Master parallel anzuschließen ist kein belegter Koexistenzpfad.

## Aufwand und Auswahl

Alle folgenden Werte sind **[Technische Hypothese]**, grobe Entwicklungsgrößen für erfahrene Elektronik-/Embedded-Arbeit, keine Zusagen. Unbekannte Schutzmechanismen können einen Weg ganz verhindern.

| Weg | Firmwareänderung | Zusätzliche Hardware | Grober Aufwand | Entscheidung |
|---|---|---|---|---|
| Nur MQTT-Parser erweitern | keine | keine | Stunden | Mit bisher null gelieferten Fremd-UIDs keine Lösung |
| Passiver originaler RS485-Mitschnitt | keine | RX-Tap und Aufnahmegerät | 1–3 Tage Aufbau, zusätzlich 1–5 Tage Auswertung | Zuerst offene Datenpfadfrage klären |
| Dauerhafter Busdecoder, falls UID gefunden | keine | RX-Tap/kleiner Host | weitere 2–5 Tage Prototyp/Integration | Günstigster mögliche Pfad mit originalen Lesern |
| Interner passiver Digital-Tap | keine | Analyzer, sichere Kontaktierung | mehrere Tage bis Wochen | Zweite Stufe; Pinout/IC zuerst verifizieren |
| Frontend mit Zusatz-MCU übernehmen | evtl. Originalfirmware unverändert, Hardwaresteuerung aber geändert | MCU, Adapter/Arbitrierung | etwa 1–4 Wochen nach Hardwareidentifikation | Standard-AMS-Vorbild vorhanden, Lite-Übertragung offen |
| Original-AMS-Lite-Firmware patchen | ja | Debug-/Recoveryausrüstung | viele Wochen bis Monate, Erfolg offen | Näher am Reader, kein fertiger Mod belegt |
| A1-Firmware patchen | ja | unbekannte Debug-/Recoveryausrüstung | viele Wochen bis Monate, Erfolg offen | Nur sinnvoll bei dort nachgewiesener UID-Verfügbarkeit |
| AMCU/fake-ams-lite statt Originalelektronik | Ersatzfirmware/-hardware | Emulator und ggf. neue Readersteuerung | eigenständiges Projekt | Erfüllt Wiederverwendung des unveränderten Original-AMS-Lite nicht |

## Einbindung in die Spoolverwaltung

**[Durch Quellcode belegt]** Unser Projekt hat bereits `spool_tags(tag_type,tag_value,spool_id)` mit Eindeutigkeit von Typ/Wert. Die bestehende Telemetrie übernimmt `tag_uid`/`tray_uuid` nicht. [Schema](../bridge/inventory_db.py), [Telemetrie](../bridge/printer_telemetry.py), [Zuordnung](../bridge/bridge.py).

**[Technische Hypothese]** Nach einem echten UID-Nachweis reicht auf Anwendungsebene ein Eingangsadapter für die bestätigte UID samt AMS/Slot, deltafeste Frischebehandlung, Null-/Mehrdeutigkeitsprüfung und Lookup in `spool_tags`; anschließend vorhandene geschützte Zuordnung verwenden, ohne Mengen zu buchen oder Druckbefehle auszulösen. Ein Busdecoder ist von Material-/Farbübertragung zu trennen. Eine neue Tabelle allein schließt die fehlende Hardware-Datenquelle nicht.

## Praktischer Status

**[Durch Hardwaretest dokumentiert – frühere eigene Messung]** Vorheriger MQTT-Test: zwei Fremdkarten erzeugten kurzzeitigen RFID-Statuswechsel, die übertragenen UID-/UUID-Felder blieben null. Physischer Slot 3 ist AMS 0 / Tray 2. Das belegt bislang keinen Firmwarefilter und keine intern nie gelesene UID. [Messzusammenfassung](modules/ams.md#rfid-diagnose-am-2026-11-28).

**[Unbekannt]** Ob vollautomatische Spulenerkennung mit den originalen AMS-Lite-Lesern, eigenen ungeklonten Tags und unveränderten Originalfirmwares realisierbar ist, bleibt offen. Die Recherche begründet einen begrenzten passiven Busversuch; sie begründet noch kein Implementierungsprojekt und keinen Firmwareflash.
