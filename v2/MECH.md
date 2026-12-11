# Radar-Turret 2.0 – Mechanische Festlegungen

Stand 11.12.2026 · Konzept · Grundlage für CAD (`v2/cad`), 3D-Modell und Zeichnungen. Elektrik/Kabel: `v2/SPEZ.md` (Kabel W01 … W37).
Neuaufbau aus den Projektnotizen; Werte entsprechen dem Stand nach der Abschlussprüfung (Direktantrieb, ohne PoE, Speakon NL4).
Alle Maße in mm. Kaufteil-Maße mit **(DB prüfen)** vor dem Bau am Teil nachmessen; im CAD stehen sie als Konstanten oben im Skript.

## 0. Allgemein
- Koordinaten je Turm: Ursprung Mitte Grundfläche, x rechts, y vorne, z oben. „Vorne“ = Pan 0°.
- Holz: Sperrholz/Pappel 6 und 9 mm, Kanthölzer 20 × 20. Druckteile PETG.
- Verbindungen: Holzschrauben in Holz, M3/M4 mit **Einschmelzmuttern** in Druckteilen, M4 mit Mutter durch Holz.

## 0a. Platz für Montage und Wartung (Lehre aus v1 – dort war alles zu eng)
- Platinen und Geräte auf **abnehmbaren Montageplatten**, außerhalb bestücken und verkabeln, dann einsetzen.
- Abstand zwischen Platinen/Geräten ≥ 15 mm, zu Wänden ≥ 20 mm, Luft über Bauteilen ≥ 40 mm (unter Hauben/Deckeln).
- Über jedem Schraubenkopf ein freier **Werkzeugzylinder Ø 8 × 80** (im CAD geprüft); wo nicht möglich: Wartungsklappe.
- Kabel mit Reserve (≥ 100 mm) und Zugentlastung; Stecker statt Lötstellen zwischen Baugruppen.

## 0b. Fertigungsregeln 3D-Druck (der Drucker ist ungenau und macht Fehldrucke)
- **Alles, was genau sein muss, wird gekauft:** Lager, Wellen, Kupplungen, Naben, Zahnräder/Riemen (keine gedruckten Zähne).
- Bohrungen +0,4 (M3 → Ø 3,4, M4 → Ø 4,5), Einschmelzmuttern M3 Ø 4,1 × 5,7 / M4 Ø 5,6 × 8,1.
- Langlöcher ± 2 für alle Befestigungen, die ausgerichtet werden müssen.
- Spalte zwischen Teilen ≥ 0,5; **Halterahmen für Kaufteile mit 1,5 mm Spiel**, Gerät mit Kabelbinder/Klett sichern.
- Wandstärke ≥ 2,0 (Rahmen 2,4). Ausnahme: Füllplatten 1 mm (Alternative: M2-Scheiben stapeln).
- Teile ≤ 200 × 200 (größere teilen), stützenfrei druckbar (Überhänge ≤ 45°, Brücken ≤ 10).
- Höhen, die stimmen müssen, sind **einstellbar** (Füllplatten, Langlöcher, Klemmtiefe in Kupplungen).
- Vor dem Druck aller Teile das **Toleranz-Testteil** drucken und Bohrungen/Einschmelzmuttern prüfen.
- Holzbohrungen für Gegenstücke **durch das aufgelegte Teil anzeichnen**, nicht nach Maß bohren.

## 1. Turm 3 – Schuss-Turm
**Sockel (fest)** 320 × 320 × **127**: Boden und Deckel 9 mm, Wände 6 mm (109 hoch), Eckpfosten 20 × 20 × 109.
Vorder- und Rückwand fest, **beide Seitenwände sind Wartungsklappen** (je 4 Schrauben). Rückwand: **Speakon NL4** T3-X1
(D-Ausschnitt Ø 24,5, 2 × Ø 3,4 im Raster 19 × 24) bei x −100 / Höhe 60, **RJ45-Keystone** T3-X4 (14,8 × 19,5) bei x −50 / Höhe 60.
Deckel: Mittelloch Ø 60, Kabelloch Ø 31 bei (−120 | −135) für den Galgen.

**Drehteller:** Lazy-Susan-Lager **6"** (150 × 150, Lochbild ± 65, Bauhöhe 8,5, DB prüfen) auf dem Deckel;
Drehteller Sperrholz Ø 280 × 9, **Unterkante z 135,5**, Oberkante 144,5. Quetschspalt Teller/Deckel 8,5 (Hinweis/Absperrung).

**Pan = Direktantrieb (1:1, 3200 Schritte/U):** NEMA 17 mit **Doppelwelle** senkrecht mittig im Sockel an einer gedruckten
**Motorplatte** 110 × 76 × 8 (Langlöcher ± 2) auf **4 Kanthölzern 20 × 20 × 74** (Mitte bei ± 45 | ± 28). Obere Welle →
**flexible Kupplung 5 → 8** → **Stahlwelle Ø 8 × 23** → **Flanschnabe** unter dem Teller (4 × M3 auf r 11).
Das Lazy-Susan trägt allein (kein Lager im Sockel), die Kupplung gleicht Fluchtfehler aus.
Hintere Welle: **Magnetkappe** mit Magnet Ø 6 × 2,5 über dem **AS5600** auf gedrucktem Ständer; Luftspalt **1,5 ± 0,5** über
Füllplatten 1 mm (6 drucken, 3 eingebaut).
Höhen (z): AS5600 21,0 … 22,6 · Magnet unten 25,1 · Motor 43,1 … 83,1 · Motorplatte 83,1 … 91,1 · Kupplung 96,1 … 121,1 ·
Nabe ab 123,5 · Teller 135,5. Kupplung ↔ Nabe 2,4 frei; Höhenausgleich über die Klemmtiefe der Kupplung (± 3).
**Endanschlag:** Nocke = Zylinderstift Ø 6 × 12 im Sackloch Ø 6,1 der Tellerunterseite bei (0 | −116), Mitnehmerring auf dem
Deckel → mechanisch ca. ± 185°, Software ± 180° (Reserve ≥ 3° auch bei ± 0,5 Druckfehler).

**Tilt = Direktantrieb:** **Pancake** (42,3 × 42,3 × 23) außen an der **linken Wange** auf 4 Abstandsbolzen M3 × 40 (Langlöcher ± 2),
flexible Kupplung 5 → 8, **Welle Edelstahl Ø 8 × 164** in **2 × Flanschlager KFL08** (links innen, rechts außen, je 2 × M4 in
Langlöchern ± 2,5, Lochabstand 42). Stellringe links innen und rechts außen; Wippennabe als Anlaufscheibe (1,2 Spiel).
Tilt-Achse y 80 / z 260, Wangen-Innenmaß 110, Bereich −60 … +90° (kollisionsfrei).
**Wippe:** Kameraträger 32 × 32 × 6 (Kamera auf 4 Bolzen M2), Laserhülse mit Klemmschrauben, **Ausgleichsgewicht 4 × M8-Mutter**,
Schwerpunkt auf der Achse, ca. 179 g. AS5600L-Halter an der rechten Wange (Luftspalt 1,5 über Bohrungsspiel).
Hinweis: Pancake auf 40-mm-Bolzen – bei Schwingen eine Querstrebe zwischen die Bolzen drucken. Pancake ragt bis r 163.

**Kabelgalgen** (statt Kabelschlaufe – zwischen Teller und Sockelkante sind nur 20 mm): Alu-Rohr (innen Ø 16) als Mast hinten links
bei (−120 | −135), Arm in **340 mm** Höhe bis genau über die Pan-Achse, dort Spiralschlauch Ø 20 hinab in die Kabelrinne auf dem
Teller (0 | 45). Biegeradius ≥ 102, Verdrillung ± 185° auf ca. 86 mm (≈ 2,2°/mm) – am Aufbau testen; sonst Drehstutzen oder Schleifring.
Kabel im Galgen: W02b (1,2 m), W10 (1,2 m), W11 (1,4 m), W14 (1,4 m).

**Elektronik-Deck:** zwei Druckschienen auf dem Teller, **Montageplatte 232 × 138 × 6** (Ecken auf r 136 beschnitten) mit
**T3-P1** (100 × 80) auf 4 Bolzen M3 × 6, Nucleo, Pi Zero + USB-Ethernet-Hub; Abstände ≥ 15. **Haube in 2 Hälften**
(je 119 × 144 × 73, Dach z 225,9, 40 Luft) mit Kabelausschnitt für den Galgenschlauch.

## 2. Turm 1 – Radar (Boden, Raummitte) – bewusst einfach
Kiste 300 × 300 × 150: Boden 9, Wände und Deckel 6, **Eckleisten 20 × 20 × 120** mit gedruckten Eckkappen (Einschmelzmuttern M4).
Deckel mit 4 × Ø 6 + Scheibe Ø 12 (Deckelschrauben M4 × 16 bei ± 134 | ± 134), Kabeldurchgang Ø 25 mit Tülle in der Mitte,
**LiDAR** auf gedruckter Adapterplatte (4 × Ø 6 bei ± 54, Löcher durch die Kappen anzeichnen). Gesamthöhe mit L1 ca. 225.
Montageplatte 260 × 200 × 6 innen mit Rahmen für: Pi Zero, USB-Hub, Wandler 24 → 12 V, TSR-Trägerplatte, **2 × WAGO**, Kabelhalter.
Vorderwand: LD2450 außen, Kabel Ø 10. Rückwand: **Speakon NL4** (W35, nur Pol 2) bei x +60 / z 70, Durchbruch 20 × 16 für W01.
Linke Wand: 7 Lüftungsschlitze 4 × 70.

## 3. Turm 2 – Leitstand (an der Wand)
Pult **550 × 380**, hinten 180, vorne 100 hoch, geneigte Frontplatte (ca. 33,7°) mit **Not-Aus rechts**, Taster S2, Leuchte H1.
Innen zwei abnehmbare Montageplatten: **Netzwerkplatte** (Pi 5, Router, Switch) und **Energieplatte** (Netzteil G1 im Rahmen 191 lang,
Sicherungsrahmen 2 × 3, GND-Verteiler T2-X5, T2-P1 mit Relais im Sockel, TSR U2). Abstand Niedervolt-Teile zu den 230-V-Klemmen von G1
≥ 20 (G1 mit Klemmenabdeckung). Rückwand: Netzkabel Ø 14, **Speakon NL4** W08 (x 30) und W35 (x 75), Lüfter mit Gitter, Kabelkanal.
Deckel mit Lüftungsschlitzen, Steckdosenleiste innen festgeschraubt.

## 4. Raum (für 3D-Modell und Aufstellplan)
Beispielraum 6 × 5 m: Leitstand an der Wand bei der Steckdose, Turm 1 in der Raummitte, Turm 3 mit 1 m Absperrung,
Sperrzonen vor Fenster und Tür (Laser nie dorthin). Kabel W01/W02/W08/W35 am Boden unter Kabelbrücken.

## 5. Platinen (Lochraster 2,54)
- **T3-P1** 100 × 80 (Treiberplatine Turm 3): 2 × TMC2209, Wandler U1/U2/U3, Teiler T3-R, Laser-MOSFET Q1, C1, TVS, Sternpunkt X3,
  Eingänge X5/X6, Ausgänge X7/X8, Stecker J1 (11-pol. zum Nucleo), J6 Laser, J7/J8 Motoren, J9/J10 Drehgeber (JST-XH, nicht PH).
- **T2-P1** 80 × 60 (Not-Aus/Relais): Sockel 95.05 mit K1, D1, Klemmen für F5, S1, S2, H1, F4, Ausgang Pol 1.
- Prüfplan vor dem Einstecken der Module: Durchgang, Kurzschluss, **Polarität an X5/X6 zuerst**, dann alle Spannungen.
