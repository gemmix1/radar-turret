# Radar-Turret 2.0 – Spezifikation Elektrik, Netzwerk, Kabel

Stand 11.12.2026 · Konzept, noch nicht gebaut · **einzige Quelle** für Elektrik, Netz und Kabel.
Neuaufbau aus den Projektnotizen (die erste Fassung ging verloren); Inhalte entsprechen dem Stand nach
der Abschlussprüfung vom 15./16.11.2026. Werte mit **(DB prüfen)** vor Kauf/Bau im Datenblatt oder am Teil prüfen.
Mechanik: `v2/MECH.md`.

Kennzeichen: `T<Turm>-<Gruppe><Nr>` – A Baugruppe/Rechner, B Sensor, M Motor, U Wandler, F Sicherung,
K Relais, S Schalter/Taster, H Leuchte/Strahler, L Laser, X Stecker/Klemme, P Platine, R Widerstandsnetz, G Netzteil.
Kabel: W01 … W37 (Liste §5).

## 1. System

| Turm | Aufgabe | Ort |
|---|---|---|
| **Turm 1 – Radar** | 3D-Raumüberwachung 360° (LiDAR) + Bewegungsradar | Boden, Raummitte |
| **Turm 2 – Leitstand** | Rechenzentrale (Pi 5 mit KI-Modul), Router, Switch, zentrales 24-V-Netzteil, Not-Aus | an der Wand bei der Steckdose |
| **Turm 3 – Schuss-Turm** | Pan/Tilt mit Kamera, zeigt Ziele mit dem Ziel-Laser an | im Raum, Absperrung ≥ 1 m |

- **Kein Beschuss, keine Trefferziele.** Ein Treffer wird nur **angezeigt**: Ziel-Laser Klasse 2 (< 1 mW) auf dem Ziel,
  Kamera bestätigt. LiDAR Klasse 1.
- Ziele werden in der Software ausgewählt (Dashboard), nicht mechanisch.
- Alles läuft **ohne Internet** im eigenen Netz. Zugriff per Browser über das WLAN des Routers.
- Versorgung: **ein zentrales 24-V-Netzteil** im Leitstand; jeder Turm regelt selbst herunter.
- **Kein PoE.** Daten über normale Patchkabel, Strom über eigene Kabel mit Speakon NL4.

## 2. Geräte je Turm

### Turm 1 – Radar (192.168.50.11, Hostname `radar`)
| Kennz. | Gerät | Anschluss / Bemerkung |
|---|---|---|
| T1-B1 | 3D-LiDAR **Unitree L1** (360° × 90°, bis 30 m, 12 V, ca. 6 W) – Wahl offen (Unitree L2 oder Selbstbau, siehe §8) | USB/UART zum Pi Zero (DB prüfen), 12 V von T1-A2 |
| T1-B2 | Radar **HLK-LD2450** (24 GHz, bis 3 Ziele, ±60°, 6 m) | UART 256000 Bd zum Pi Zero (über USB-UART-Adapter), 5 V |
| T1-A3 | **Raspberry Pi Zero 2 W** (SD-Karte mit overlayfs) | 5 V von T1-A5 |
| T1-A4 | **USB-Ethernet-Hub** für Pi Zero (z. B. „RPIZ MULTI HUB“, Reichelt, DB prüfen) | W01 zum Switch |
| T1-A2 | Wandler **24 → 12 V**, fest, ≥ 1 A (Recom/Traco, kein Poti-Modul, DB prüfen) | für T1-B1 |
| T1-A5 | **TRACO TSR 2-2450** (24 → 5 V, 2 A, fest) auf Lochraster-Trägerplatte 30 × 20 | Pi Zero, LD2450 |
| T1-X1 | **2 × WAGO 221-413** (je ein Potential: +24 V / GND) | Verteilung in der Box |
| T1-X2 | **Speakon NL4** Einbaubuchse (Rückwand) – **nur Pol 2± belegt** | W35 vom Leitstand |
| T1-S1 | kein eigener Schalter – Turm 1 wird über F6 im Leitstand bzw. Stecker W35 abgeschaltet | |

### Turm 2 – Leitstand (192.168.50.10, Hostname `zentrale`)
| Kennz. | Gerät | Anschluss / Bemerkung |
|---|---|---|
| T2-A1 | **Raspberry Pi 5, 4 GB**, mit **AI HAT+ (13 TOPS)**, NVMe/SD | **offizielles 27-W-USB-C-Netzteil** an Steckdosenleiste T2-X1 (W25) |
| T2-A2 | Router **GL.iNet Opal (GL-SFT1200)** – WLAN 192.168.60.0/24, Firewall | 5 V über T2-U2 (DB prüfen: Eingang 5 V/2 A) |
| T2-A6 | Switch **TP-Link TL-SG105** (5 × Gigabit, **kein PoE**) | eigenes Steckernetzteil an T2-X1 (W33) |
| T2-G1 | Netzteil **Mean Well GST120A24** (24 V / 5 A, 120 W, Tischnetzteil, Ausgang 24,0 V) | 230 V über T2-X1 (W32) |
| T2-U2 | **TRACO TSR 2-2450** (24 → 5 V) auf Trägerplatte | Router + Lüfter |
| T2-M1 | Lüfter 5 V, 40–60 mm | über T2-U2, Lüftungsgitter Rückwand |
| T2-X1 | Steckdosenleiste 230 V (3-fach, mit Schalter) | Netz |
| T2-X2 | **Sicherungen als Einzelhalter** (Flachsicherung ATO): **F1 5 A** Haupt (G1-Ausgang) · **F3 1 A** U2/Router · **F4 3 A** Turm 3 geschaltet (über K1) · **F5 1 A** Not-Aus-Kreis · **F6 1 A** Turm 1 (W35) · **F7 1 A** Turm 3 ungeschaltet | gedruckter Rahmen, 2 × 3 |
| T2-X5 | **GND-Verteiler** WAGO 221-415 | alle 24-V-Minus-Leitungen |
| T2-S1 | **Not-Aus-Pilztaster** rot/gelb, rastend, Öffner NC1 | Frontplatte rechts |
| T2-S2 | Taster „Antriebe frei“ (grün, Schließer) | Frontplatte |
| T2-H1 | Leuchtmelder grün 24 V „24 V an Turm 3“ | parallel zur Spule K1 |
| T2-K1 | Relais **Finder 40.52, Spule 24 V DC**, 2 Wechsler 8 A, im **Sockel Finder 95.05** | auf T2-P1 |
| T2-D1 | Freilaufdiode 1N4007 an der Spule K1 (Kathode an +) | auf T2-P1 |
| T2-P1 | Lochrasterplatine 80 × 60 (Not-Aus-/Relaisplatine) | §3, `v2/platinen` |
| T2-X3 | **Speakon NL4** Einbaubuchse (Rückwand) für W08 → Turm 3: **Pol 1± geschaltet** (F4 über K1), **Pol 2± dauernd** (F7) | |
| T2-X4 | **Speakon NL4** Einbaubuchse (Rückwand) für W35 → Turm 1: **nur Pol 2± belegt** (F6), Pol 1 frei | |

### Turm 3 – Schuss-Turm (192.168.50.12, Hostname `schuss`)
| Kennz. | Gerät | Anschluss / Bemerkung |
|---|---|---|
| T3-A2 | **Raspberry Pi Zero 2 W** (overlayfs) – Kamera, Videostream, Verbindung zum Nucleo | 5 V über W36 von T3-P1 X8 |
| T3-A1 | **USB-Ethernet-Hub** für Pi Zero (wie T1-A4) | W02b über den Kabelgalgen |
| T3-A3 | **Raspberry Pi Camera Module 3 Wide NoIR** (Reichelt „RASP CAM 3 W N“, 120° diag., ohne IR-Sperrfilter) | CSI, Flachkabel W17 (0,3 m) |
| T3-A4 | **STM32 Nucleo-64** (vorhanden) – Echtzeit-Motorsteuerung | USB W16 zum Pi Zero, J1/W13 zu T3-P1 |
| T3-A5 / A6 | **TMC2209**-Module Pan / Tilt, UART-Adresse **0** (Pan, MS1 = MS2 = GND) / **1** (Tilt, MS1 = VIO) | auf T3-P1 |
| T3-M1 | **NEMA 17 mit Doppelwelle**, Pan, **Direktantrieb 1:1**, 3200 Schritte/U (1/16) | im Sockel, W11 über den Galgen |
| T3-M2 | **NEMA 17 Pancake** (42 × 42 × 23), Tilt, direkt an der Wange, Kupplung 5 → 8 | W12 |
| T3-B1 | **AS5600** (I²C 0x36), Pan, unter der hinteren Motorwelle (1:1, absolut) | W14 von T3-P1 J9 |
| T3-B2 | **AS5600L** (I²C 0x40), Tilt, am Wellenende rechts | W15 von T3-P1 J10 |
| T3-L1 | **Ziel-Laser Klasse 2** (< 1 mW, z. B. Conrad LM01RDD Ø 9) | 5 V von T3-U1, geschaltet über Q1 (AO3400A) an PC7, W18 |
| T3-H2 | **IR-Strahler** 850 nm, 12 V, CCTV (ca. 80 × 60 × 60, ca. 20 €, Leistung DB prüfen, Rechenwert 10 W) | 12 V von T3-U3 (X7), W37 |
| T3-U1 | **TRACO TSR 1-2450** (24 → 5 V, 1 A) – Laser, aus **geschalteter** Leitung | auf T3-P1 |
| T3-U2 | **TRACO TSR 2-2450** (24 → 5 V, 2 A) – Pi Zero + Nucleo, aus **ungeschalteter** Leitung | auf T3-P1, Ausgang X8 |
| T3-U3 | **TRACO TSR 1-2412** (24 → 12 V) – IR-Strahler, aus **geschalteter** Leitung (DB prüfen) | auf T3-P1, Ausgang X7 |
| T3-R | Spannungsteiler 24-V-Erkennung: **33 kΩ / 4,7 kΩ 1 %**, BAT54S (Klemmung), 100 nF → **PA0 als ADC**, Schwelle 16 V mit Hysterese | auf T3-P1 |
| T3-C1 | Elko 1000 µF / 35 V an der geschalteten 24 V, TVS-Diode SMBJ24A | auf T3-P1 |
| T3-P1 | Lochrasterplatine 100 × 80 (Treiberplatine) | `v2/platinen` |
| T3-X1 | **Speakon NL4** Einbaubuchse, Sockel-Rückwand: Pol 1± geschaltet, Pol 2± dauernd | W08 außen, W10 innen |
| T3-X3 | **Masse-Sternpunkt** auf T3-P1 (Zweige P Leistung, L Logik, Q Laser, U Wandler) | |
| T3-X4 | **RJ45-Einbaukupplung** (Keystone, Cat6), Sockel-Rückwand | W02 außen, W02b innen |
| T3-X5 / X6 | 24-V-Eingänge auf T3-P1: X5 geschaltet, X6 dauernd | Ende von W10 |
| T3-X7 / X8 | Ausgänge auf T3-P1: X7 12 V IR, X8 5 V Pi Zero | W37 / W36 |

**Nucleo-Pinbelegung (unverändert festgelegt):**
| Pin | Arduino | Funktion |
|---|---|---|
| PA8 | D7 | STEP Pan (TIM1) |
| PB10 | D6 | DIR Pan |
| PB4 | D5 | STEP Tilt (TIM3) |
| PB3 | D3 | DIR Tilt |
| PB5 | D4 | EN beider Treiber (aktiv LOW), Pull-up R5 10 kΩ an 3,3 V |
| PA9 / PA10 | D8 / D2 | UART TX / RX zu den TMC2209 (Eindraht, TX über R8 1 kΩ) |
| PB8 / PB9 | D15 / D14 | I²C SCL / SDA, Pull-ups R6/R7 2,2 kΩ an 3,3 V |
| PC7 | D9 | Laser (Gate Q1 AO3400A, R1 100 Ω, R2 100 kΩ nach GND) |
| PA0 | A0 | 24-V-Erkennung (ADC) |

**Stecker J1 (T3-P1 ↔ Nucleo, Kabel W13, 11 Adern, Reihenfolge):** 1 STEP Pan · 2 DIR Pan · 3 EN · 4 GND · 5 UART RX (PA10) ·
6 UART TX (PA9) · 7 3,3 V (VIO der TMC2209) · 8 STEP Tilt · 9 DIR Tilt · 10 SCL (PB8) · 11 SDA (PB9).

**Drehender / fester Teil Turm 3:** Drehend: Pi Zero + Hub, Kamera, Nucleo, T3-P1, Tilt-Motor, AS5600L, Laser.
Fest (Sockel): X1, X4, Pan-Motor M1, AS5600 Pan. Verbindung über den **Kabelgalgen** (W02b, W10, W11, W14), Pan ±185°.

## 3. Not-Aus (fail-safe, unabhängig von Software und Netz) – im Leitstand

```
+24 V ─F1─┬─F5─ S1 (NC1) ─┬─ S2 (Schließer) ─┬─ K1 Spule ─ GND      (D1 parallel, H1 parallel)
          │               └─ K1 21–24 ───────┘   (Selbsthaltung)
          └─F4─ K1 11–14 ─── W08 Pol 1+  ──▶ Turm 3 (Motoren, Laser, IR)
          └─F7────────────── W08 Pol 2+  ──▶ Turm 3 (Pi Zero, Nucleo – bleiben an)
          └─F6────────────── W35 Pol 2+  ──▶ Turm 1
```
- Not-Aus drücken → K1 fällt ab → Pol 1 stromlos (Motoren, Laser, IR aus). Pi Zero und Nucleo bleiben an (Pol 2) und melden den Zustand.
- **Kein selbsttätiger Wiederanlauf (Hardware)** bei: Not-Aus-Taster, F5 defekt, Netzausfall. Wieder einschalten nur:
  Pilz entriegeln → S2 „Antriebe frei“ → im Dashboard „Freigabe“ (zweite Stufe, EN der Treiber).
- **W08 abziehen und wieder anstecken:** K1 bleibt angezogen, beim Wiederanstecken liegt Pol 1 sofort an. Schutz dann:
  Pol 2 war ebenfalls weg → Nucleo startet neu → EN bleibt über R5 HIGH (gesperrt) → Motoren stromlos bis zur erneuten
  Freigabe im Dashboard (Software). Prüfpunkt im Testprotokoll.
- **F7 defekt:** Nucleo aus → VIO der TMC2209 (J1.7) = 0 V → TMC in Reset (VCC_IO-Unterspannung, DB prüfen), keine STEP-Pulse
  → sicher, Motoren ohne Haltemoment.
- **Kabel vertauscht:** Alle Buchsen sind NL4; Pol 1 (geschaltet) gibt es nur an T2-X3/W08/T3-X1. W35 an Turm 3 liefert nur
  Pol 2 (wie F7). W08 an Turm 1 liefert dort nur Pol 2. W08 in T2-X4 → Turm 3 bekommt nur Pol 2 → Motoren aus. Jede
  Vertauschung ist sicher.
- Der Pi Zero misst die 24 V an PA0 (über den Nucleo) und meldet „Not-Aus aktiv“ ans Dashboard.

**Not-Aus-Testprotokoll (vor jeder Vorführung):** S1 drücken → Motoren frei drehbar, Laser aus · F5 ziehen → K1 ab ·
Netz aus/an → K1 bleibt aus · W08 ab/an → Motoren stromlos bis Freigabe · S2 ohne Entriegeln → nichts.

## 4. Netzwerk

| Netz | Bereich | Zweck |
|---|---|---|
| Turm-Netz (LAN) | 192.168.50.0/24 | Router .1, Pi 5 .10, Turm 1 .11, Turm 3 .12 (feste Adressen) |
| WLAN Besucher/Bedienung | 192.168.60.0/24 | Handys, Laptop (DHCP .100–.199), SSID „TURRET2“ (WPA2) |

**Switch TL-SG105:** P1 Turm 1 (W01) · P2 Turm 3 (W02) · P3 Pi 5 (W03) · P4 frei (Wartung/Laptop) · P5 Router-LAN (W04).
Link: Turm 1/3 100 Mbit/s (USB-Ethernet), Pi 5 1 Gbit/s (DB prüfen).

| Dienst | Port | von → nach |
|---|---|---|
| Dashboard (HTTP + WebSocket) | **TCP 80** | WLAN → Pi 5 |
| Video WebRTC (mediamtx) | **TCP 8889, UDP 8189** | WLAN → Pi 5 |
| MQTT (mosquitto) | TCP 1883 | Turm 1/3 → Pi 5 (nur LAN) |
| Punktwolke LiDAR | UDP 5600 | Turm 1 → Pi 5 |
| Kamera RTSP | TCP 8554 | Pi 5 ← Turm 3 |
| NTP (chrony) | UDP 123 | alle ← Pi 5 |
| SSH (Wartung) | TCP 22 | nur vom LAN-Port P4 |

**Firewall (Router):** WLAN → LAN nur TCP 80, TCP 8889, UDP 8189 zu 192.168.50.10. Alles andere gesperrt. Kein Internet-Uplink.
Datenraten: Punktwolke ca. 1–3 Mbit/s, Video 2–4 Mbit/s je Stream, MQTT < 0,1 Mbit/s. Latenz Ziel → Laser ca. 80–100 ms.

## 5. Kabelliste (feste Nummern – alle Zeichnungen verwenden diese)

| Nr. | von | nach | Typ | Länge | Stecker |
|---|---|---|---|---|---|
| W01 | Switch P1 | Turm 1 Hub T1-A4 | Cat6 Patchkabel (fertig) | 10 m | RJ45 |
| W02 | Switch P2 | T3-X4 (Sockel) | Cat6 Patchkabel (fertig) | 10 m | RJ45 |
| W02b | T3-X4 innen | Hub T3-A1 (über Galgen) | Cat6 flexibel, dünn | 1,2 m | RJ45 |
| W03 | Switch P3 | Pi 5 | Cat6 Patchkabel | 0,5 m | RJ45 |
| W04 | Switch P5 | Router LAN | Cat6 Patchkabel | 0,3 m | RJ45 |
| W05 | – | – | entfällt (früher PoE) | | |
| W06 | G1 Ausgang | F1 (X2) | 2 × 1,5 mm² | 0,5 m | Hohlstecker/Klemme |
| W07 | F3 | T2-U2 | 2 × 0,75 mm² | 0,3 m | Klemme |
| W08 | T2-X3 (K1 Pol 1, F7 Pol 2) | T3-X1 | **LiYY 4 × 0,75 mm²** (1 = Pol 1+, 2 = Pol 1−, 3 = Pol 2+, 4 = Pol 2−) | 5–10 m | Speakon NL4 |
| W09 | U2 | Router + Lüfter | 2 × 0,5 mm² / USB | 0,3 m | |
| W10 | T3-X1 innen | T3-P1 X5/X6 (über Galgen) | 4-adrig: 2 × 0,75 (Pol 1) + 2 × 0,5 (Pol 2), hochflexibel | 1,2 m | Lötkelch / Klemme |
| W11 | T3-P1 J7 (TMC Pan) | Pan-Motor M1 (Sockel, über Galgen) | 4 × 0,25 mm² flexibel | 1,4 m | JST-XH |
| W12 | T3-P1 J8 (TMC Tilt) | Tilt-Motor M2 | 4 × 0,25 mm² | 0,4 m | JST-XH |
| W13 | T3-P1 J1 | Nucleo | 11 × Dupont | 0,2 m | Dupont |
| W14 | T3-P1 J9 | AS5600 Pan (Sockel, über Galgen) | 4 × 0,14 mm² geschirmt | 1,4 m | JST-XH 4 |
| W15 | T3-P1 J10 | AS5600L Tilt | 4 × 0,14 mm² | 0,4 m | JST-XH 4 |
| W16 | Nucleo USB | Pi Zero (Hub) | USB kurz (Masseschleife im Deck klein halten) | 0,2 m | USB |
| W17 | Kamera | Pi Zero CSI | Flachkabel 22/15 pol. | 0,3 m | FFC |
| W18 | T3-P1 J6 | Laser T3-L1 | 2 × 0,25 mm² | 0,5 m | JST-XH 2 |
| W19 | PA0-Teiler | Nucleo A0 | in W13 / Platine | – | – |
| W20 | Pi 5 | Monitor/Beamer (optional) | Micro-HDMI → HDMI | 2 m | HDMI |
| W21 | F5 → S1 → S2/K1 | Not-Aus-Kreis Frontplatte | 2 × 0,5 mm², Schraub-/WAGO-Klemmen (keine Crimps) | 0,6 m | Klemme |
| W22 | T2-P1 | H1 | 2 × 0,5 mm² | 0,4 m | Klemme |
| W23 | F4 | T2-P1 (K1 11) | 2 × 0,75 mm² | 0,3 m | Klemme |
| W24 | T2-P1 (K1 14) | T2-X3 Pol 1+ | 0,75 mm² | 0,4 m | Lötkelch |
| W25 | Pi-5-Netzteil 27 W | Pi 5 | USB-C (fest am Netzteil) | 1,2 m | USB-C |
| W26 | F7 | T2-X3 Pol 2+ | 0,5 mm² | 0,4 m | Lötkelch |
| W27 | F6 | T2-X4 Pol 2+ | 0,5 mm² | 0,4 m | Lötkelch |
| W28 | T2-X5 | Minus aller Abgänge | 0,75 mm² | je 0,4 m | Klemme |
| W29 | LD2450 | Pi Zero T1 (USB-UART) | 4 × 0,14 mm² | 0,3 m | fertiges Kabel |
| W30 | Nucleo GND | T3-X3 Sternpunkt | 0,5 mm² | 0,2 m | Klemme |
| W31 | F1 | Sicherungsgruppe (Verteilung) | 1,5 mm² | 0,3 m | Klemme |
| W32 | X1 | G1 (230 V) | Kaltgerätekabel | 1,0 m | C13 |
| W33 | X1 | Switch-Netzteil (230 V) | Steckernetzteil | – | Schuko |
| W34 | Wandsteckdose | X1 | Zuleitung Steckdosenleiste | 1,5 m | Schuko |
| W35 | T2-X4 (F6) | T1-X2 | LiYY 4 × 0,75 mm² (nur Adern 3/4 = Pol 2± belegt) | 5–10 m | Speakon NL4 |
| W36 | T3-P1 X8 | Pi Zero 5 V | USB-Kabel mit offenen Enden oder 2 × 0,5 mm² an 5-V-Pads | 0,3 m | Klemme / Lötpunkt |
| W37 | T3-P1 X7 | IR-Strahler T3-H2 | 2 × 0,5 mm² | 1,0 m | Klemme / Hohlstecker |

## 6. Leistungsbilanz (Richtwerte, Wirkungsgrad Wandler 85 %)

| Verbraucher | Zweig | Leistung |
|---|---|---|
| Turm 1: LiDAR 6 W + Pi Zero/Hub/LD2450 3,5 W | F6 | ca. 11 W |
| Turm 3 geschaltet: 2 Motoren (Haltestrom bis Spitze), Laser, IR 10 W | F4 | typ. 15–25 W, Spitze ca. 48 W |
| Turm 3 dauernd: Pi Zero + Hub + Kamera + Nucleo | F7 | ca. 4–5 W |
| Router + Lüfter | F3 | ≤ 6 W |
| Pi 5 + AI HAT+ | eigenes 27-W-Netzteil | 8–15 W (nicht am 24-V-Netz) |
| **24-V-Netz gesamt** | F1 | typ. **31–45 W** (ohne IR), **43–57 W** mit IR, Spitze **ca. 72 W** = 60 % von 120 W, ca. 3,0 A |

Sicherungsreserven: F1 1,5× · F3 3,4× · F4 1,5× (2,0 A Spitze) · F6 2,1× · F7 4×.
**Spannungsfall** (ρ = 0,0178 Ω·mm²/m): W08 Pol 1, 10 m, 2,0 A, 0,75 mm²: **0,95 V (4,0 %)**; W08 + W10: 1,06 V (4,4 %) → am Deck ca. 22,9 V.
Massezweige Turm 3: P (Motoren), L (Logik), Q (Laser), U (Wandler) nur am Sternpunkt X3 verbunden; kleine Schleife über USB W16 im Deck ist zulässig.

## 7. Stil für Zeichnungen
A4 quer, Schriftfeld unten rechts, deutsche Beschriftung. Farben: 24 V rot `#d7261e`, 12 V rosa `#e0507a`, 5 V orange `#f08a24`,
3,3 V gelb `#e6a800`, GND schwarz, Ethernet blau `#1f5fbf`, USB violett `#8e44ad`, Signal grün `#18a558`, I²C türkis `#119a9a`,
Not-Aus rot gestrichelt `#c0392b`, CSI grau `#666`, 230 V braun `#7a4a00`.

## 8. Grenzen und offene Entscheidungen
- Keine zertifizierte Sicherheitstechnik: Not-Aus ist bewusst einfach (Relais mit Selbsthaltung). Absperrung ≥ 1 m um Turm 3,
  Netzteil auf 24,0 V, Quetschspalt Teller/Deckel 8,5 mm, Pancake-Motor ragt bis r 163 über den Teller.
- Bei Not-Aus bleiben Turm 1, Pi Zero und Nucleo an (gewollt: Zustand bleibt sichtbar).
- **LiDAR offen:** A Unitree L1 (ab 349 $) · B Unitree L2 (ab ca. 395 $, ca. 3× Punktrate) · C Selbstbau 2D-LiDAR gekippt (60–120 €) ·
  D zusätzlich 3 × LD2450 rundum für bewegte Ziele. Empfehlung B + D.
- Erweiterung Signal-Radar (Funkverkehr zählen, nicht dekodieren): `signal-radar/`.
