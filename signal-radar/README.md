# Signal-Radar – Funkverkehr sichtbar machen (v1 und v2)

Erweiterung für den Radar-Turret: Neben dem **physischen** Lagebild (LiDAR/Radar, Kamera) zeigt das
Signal-Radar, **aus welcher Richtung wie viel Funkverkehr** im 2,4-GHz-Band kommt. Beides wird in
einer gemeinsamen 3D-Ansicht überlagert und kann aufgezeichnet werden.

> **Grundsatz: zählen, nicht dekodieren.** Der Sniffer zählt pro 50-ms-Fenster und Kanal nur die
> Anzahl der Pakete (Verwaltung/Daten) und misst die Signalstärke. Paketinhalte, MAC-Adressen,
> Netznamen (SSIDs) werden **nie gelesen und nie gespeichert** – im Datenformat gibt es dafür gar
> kein Feld (siehe `lib/funk_logik/funk_logik.h`, Test `test_datenschutz`). Das Mitlesen fremder
> Kommunikation wäre verboten (§ 5 TDDDG, § 202b StGB) und ist nicht Teil des Projekts.
> Vor der Vorführung kurz mit der Lehrkraft abstimmen.

## Was man sieht

| Ansicht | Inhalt |
|---|---|
| **3D-Lagebild** | Turret in der Mitte, physische Punkte/Ziele (Ballons, Person) mit Höhe, Funk als farbiger „Vorhang“ je Richtung (v1) bzw. als Zellen auf einer Halbkugel mit Höhe (v2). Drehen/Zoomen per Finger oder Maus. |
| **Radar von oben** | Radarringe, physische Punkte, Funkring außen (Farbe = Pakete/s), aktuelle Antennenrichtung |
| **Kanäle** | Balken je Kanal 1–13 (Pakete/s, Signalstärke) und Wasserfall über die Zeit |
| **Kamera** | Kamerabild mit eingeblendeter Funkaktivität im Sichtfeld |
| **Aufnahme** | Start/Stopp, Download als CSV (Excel, deutsches Format) oder JSON |

Farbskala: dunkelgrün = wenig, gelb = mittel, rot = viel Verkehr (logarithmisch).
Alte Messungen verblassen nach ca. 20 s.

## Bausteine

```
signal-radar/
├─ lib/funk_logik/funk_logik.h   gemeinsame Rechenlogik (Zählen, Funkformat, Zeitabgleich, Winkel, Karte)
├─ sniffer/                      Firmware für den Sniffer (XIAO ESP32-C3), PlatformIO, env v1 / v2
├─ v1_empfaenger/
│   ├─ src/funk_empfang.h        zum Einbau in die v1-Haupt-Firmware (ESP-NOW-Empfang + JSON)
│   └─ src/main.cpp              eigenständige Test-Firmware „FUNKTEST“ (ohne Turret ausprobieren)
├─ v2_dienst/funk_dienst.py      v2: Pi Zero (Turm 3) und Brücke auf dem Pi 5
├─ web/funk_overlay.html         Oberfläche (offline, ohne externe Dateien, mit Simulation)
└─ test/                         Host-Tests C++ und Durchgangstest v2
```

### Datenfluss

```
v1:  Sniffer (Radarkopf, dreht mit) ──ESP-NOW──▶ Haupt-ESP32 ──WebSocket /ws──▶ Handy/Laptop
                                                  ▲ Radarwinkel (Pan + Radar)
v2:  Sniffer (Kamerawippe Turm 3) ──USB──▶ Pi Zero T3 ──MQTT──▶ Pi 5 ──WebSocket──▶ Browser
                                            ▲ Lage Pan/Tilt (MQTT turret/t3/lage)
```

## Hardware

| Teil | Zweck | Preis ca. |
|---|---|---|
| Seeed Studio **XIAO ESP32-C3** (U.FL-Antennenanschluss) | Sniffer | 5–7 € |
| **2,4-GHz-Patch-Richtantenne** ca. 8–9 dBi, Halbwertsbreite ca. 60–70° (DB prüfen) | gibt die Richtung | 10–20 € |
| Adapterkabel U.FL → (RP-)SMA, ca. 10–15 cm (Stecker zur Antenne passend wählen!) | Verbindung | 2–4 € |
| v1 Test-Empfänger: vorhandenes ESP32 (z. B. D1 R32) | nur zum Ausprobieren | – |
| optional: SDR-Stick (RTL-SDR) am Laptop | Energie 433/868 MHz als Wasserfall, nicht Teil dieser Software | 30–40 € |

Die XIAO ESP32-C3 hat **keine Platinenantenne** – ohne angesteckte Antenne empfängt sie fast nichts.

### Einbau v1 (Radarkopf)
- Sniffer und Patchantenne **auf den Radarkopf**, Antenne zeigt in **dieselbe Richtung wie der TF-Luna**
  (sonst Versatz in `funkLage()` addieren, siehe Kalibrierung).
- Strom: 5 V und GND vom TF-Luna-Anschluss im Radarkopf abzweigen (der Radar-Schleifring führt sie bereits).
  Zusätzlicher Strom ca. 100 mA – Belastbarkeit des Schleifrings prüfen (DB prüfen). Keine weiteren Adern nötig,
  die Daten gehen per Funk (ESP-NOW).
- Gewicht ca. 30–40 g zusätzlich auf dem 28BYJ-48 – Unwucht vermeiden (gegenüber ausgleichen), Lauf prüfen.

### Einbau v2 (Turm 3)
- Sniffer und Antenne **auf die Kamerawippe**, Antenne parallel zur Kamera. Dann liefert Pan den Azimut
  und Tilt den Höhenwinkel → echtes 3D-Bild.
- USB-Kabel (kurz, flexibel) entlang der Tilt-Achse zum Pi Zero, freier Port am USB-Hub. Kabel mit Bogen
  wie das Kamera-Flachkabel führen, damit Tilt frei läuft.
- Zusätzlich ein „Funk-Scan“-Ablauf in der Turm-3-Software: im Ruhezustand langsam Pan 0…360° bei
  Tilt 0/20/40° fahren (Turm-3-Software, noch zu schreiben).

## Software

### Sniffer (beide Versionen)
VS Code + PlatformIO, Ordner `sniffer/` öffnen:
```
pio run -e v1 -t upload      # v1: sendet per ESP-NOW
pio run -e v2 -t upload      # v2: sendet JSON-Zeilen über USB
pio device monitor           # zeigt beim Start die eigene MAC und alle 2 s eine Statuszeile (v1)
```
Einstellungen oben in `sniffer/src/main.cpp`: Kanäle (Standard 1/6/11), Fensterlänge 50 ms,
`AP_KANAL` (v1: **muss** dem Kanal des Turret-Access-Points entsprechen).

### v1 ausprobieren ohne Turret (Test-Firmware)
Ordner `v1_empfaenger/` in PlatformIO öffnen:
```
pio run -t upload            # Firmware aufs ESP32
pio run -t uploadfs          # Oberfläche (web/funk_overlay.html) ins LittleFS
```
Mit dem WLAN **FUNKTEST** (Passwort `funk1234`) verbinden, `http://192.168.4.1` öffnen.
Antenne von Hand in eine Richtung drehen und im Reiter „Aufnahme & Info“ den Winkel nachstellen.

### v1 in die Haupt-Firmware einbauen
1. `lib/funk_logik/` und `v1_empfaenger/src/funk_empfang.h` ins v1-Projekt kopieren.
2. Access-Point mit festem Kanal starten: `WiFi.softAP(name, passwort, 1);` (Kanal = `AP_KANAL` im Sniffer).
3. In `setup()` danach: `funkEmpfangStarten();`
4. Bei jeder Antennenbewegung: `funkLage(millis(), weltwinkel, NAN);` mit **weltwinkel = Pan + Radarwinkel**.
5. Bei Pan/Tilt-Änderung: `funkBlick(pan, tilt);` (für das Kamera-Overlay).
6. In `loop()` etwa 1× pro Sekunde: `if (funkLoop()) { String s; funkJson(s); ws.textAll(s); }`
7. `web/funk_overlay.html` ins LittleFS legen bzw. als Reiter in die v1-Oberfläche übernehmen.

**Physische Daten:** Die Oberfläche versteht `{"type":"physisch","punkte":[[x,y,z],…],"ziele":[{id,x,y,z,status}]}`
(cm, x rechts, y vorne, z oben) und `{"type":"radar","punkte":[[winkel°, entfernung_cm],…]}`.
Das tatsächliche v1-Radarformat steht in der v1-Firmware – ggf. den kleinen Adapter in `beiNachricht()`
anpassen (die v1-Dateien lagen beim Schreiben dieses Moduls nicht vor).

### v2
```
pip install pyserial paho-mqtt websockets
python3 funk_dienst.py --selbsttest
# Pi Zero Turm 3 (Sniffer an USB):
python3 funk_dienst.py turm3 --seriell /dev/ttyACM0 --mqtt 192.168.50.10
# Pi 5 (Leitstand):
python3 funk_dienst.py bruecke --mqtt 127.0.0.1 --ws-port 8765
```
- Die Turm-3-Software veröffentlicht die Wippenlage auf `turret/t3/lage` als
  `{"t": <CLOCK_MONOTONIC in ms>, "pan": <Grad Welt>, "tilt": <Grad>}` (mind. 20×/s).
- Die Karte erscheint auf `turret/funk/karte`; physische Daten erwartet die Brücke auf `turret/physisch`.
- Wegen der Firewall (vom WLAN nur TCP 80 zum Pi 5) den Webserver des Pi 5 so einstellen, dass
  `/funk-ws` an `127.0.0.1:8765` weitergereicht wird; die Oberfläche dann mit
  `funk_overlay.html?ws=ws://192.168.50.10/funk-ws` öffnen.
- Beide Rollen als systemd-Dienst starten (Neustart bei Fehler).

### Parameter der Oberfläche (URL)
`?ws=` WebSocket-Adresse · `?kamera=` Bild-/MJPEG-URL · `?hfov=` Kamera-Sichtfeld in Grad (Standard 62, DB prüfen;
Camera Module 3 Wide ca. 102°) · `?rmax=` Radarreichweite cm (500) · `?anth=` Antennenhöhe cm (120) · `?sim=v2` Simulation mit Höhe.
Ohne Verbindung startet automatisch die **Simulation** (für Präsentation und Test).

## Kalibrierung
1. **Antennen-Nullrichtung:** Handy mit Hotspot in 2 m Abstand genau „vorne“ (0°) aufstellen, Hotspot
   viel Verkehr erzeugen lassen (Video). Die stärkste Richtung muss bei 0° liegen, sonst Versatz in
   `funkLage(…, weltwinkel + VERSATZ, …)` bzw. in der Lage-Nachricht (v2) eintragen.
2. **Kanal des Access-Points** in Sniffer und Haupt-ESP32 gleich einstellen.
3. **Kamera-Sichtfeld** `?hfov=` so wählen, dass das Overlay mit dem Bild übereinstimmt (Handy-Hotspot im Bild).

## Grenzen (ehrlich)
- Richtung nur auf ca. **±15–30°** genau (Keulenbreite der Antenne, Reflexionen an Wänden).
- Entfernung nicht messbar, nur grob über die Signalstärke.
- Nur **2,4 GHz** (WLAN b/g/n, ein Teil von Bluetooth). 5-GHz-WLAN bräuchte einen anderen Chip (z. B. ESP32-C5).
- Es werden die Kanäle 1/6/11 nacheinander gemessen (je 50 ms) – kurze Funkstöße können zwischen den Messungen liegen.
- Der eigene Turret-Verkehr (Videostream zu den Handys) zählt mit. Tipp: Access-Point auf **Kanal 13**
  legen und 13 nicht abhören (`AP_KANAL = 13`, Kanäle bleiben 1/6/11) – dann misst das Signal-Radar
  nur den übrigen Funk im Raum.

## Tests
```
cd test
g++ -std=c++17 -Wall -Wextra -I../lib/funk_logik test_funk_logik.cpp -o t && ./t                      # Rechenlogik
g++ -std=c++17 -Imock -I../lib/funk_logik -I../v1_empfaenger/src test_funk_empfang.cpp -o e && ./e    # v1-JSON
python3 ../v2_dienst/funk_dienst.py --selbsttest                                                       # v2-Logik
python3 test_v2_integration.py     # v2 Durchgang (braucht pyserial paho-mqtt websockets amqtt)
```
Stand: Rechenlogik 84 Prüfungen bestanden, v1-JSON gültig, v2-Selbsttest und Durchgangstest bestanden,
Oberfläche auf Handy- und Laptopbreite ohne Fehler. **Die ESP32-Firmware (Sniffer, Test-Empfänger) wurde
noch nicht kompiliert** (in der Entwicklungsumgebung war kein ESP32-Compiler verfügbar) – beim ersten
`pio run` auf Fehlermeldungen achten, besonders bei der Bibliothek `ESP32Async/ESPAsyncWebServer`.

## Offene Punkte
- Firmware kompilieren und auf echter Hardware testen (Reichweite, Kanalwechsel, ESP-NOW neben dem AP).
- v1: Einbau in die Haupt-Firmware (v1-Dateien nötig), Adapter für das v1-Radarformat prüfen.
- v1: Verkehr des eigenen Netzes (WebSocket-Nachrichten je Typ und Größe) in der Haupt-Firmware mitzählen
  und im Reiter „So geht's“ anzeigen.
- v2: Turm-3-Software muss `turret/t3/lage` senden und einen Funk-Scan-Ablauf bekommen.
