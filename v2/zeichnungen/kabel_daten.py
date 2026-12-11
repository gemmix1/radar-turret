"""Gemeinsame Kabelliste Radar-Turret 2.0 – identisch mit SPEZ.md §5 (Wortlaut ohne Fettmarkierung).
Spalten: Nr., von, nach, Typ, Länge, Stecker.  FARBKEY: Zuordnung zur Zeichnungsfarbe (SPEZ §7)."""

KABEL = [
    ('W01', 'Switch P1', 'Turm 1 Hub T1-A4', 'Cat6 Patchkabel (fertig)', '10 m', 'RJ45'),
    ('W02', 'Switch P2', 'T3-X4 (Sockel)', 'Cat6 Patchkabel (fertig)', '10 m', 'RJ45'),
    ('W02b', 'T3-X4 innen', 'Hub T3-A1 (über Galgen)', 'Cat6 flexibel, dünn', '1,2 m', 'RJ45'),
    ('W03', 'Switch P3', 'Pi 5', 'Cat6 Patchkabel', '0,5 m', 'RJ45'),
    ('W04', 'Switch P5', 'Router LAN', 'Cat6 Patchkabel', '0,3 m', 'RJ45'),
    ('W05', '–', '–', 'entfällt (früher PoE)', '', ''),
    ('W06', 'G1 Ausgang', 'F1 (X2)', '2 × 1,5 mm²', '0,5 m', 'Hohlstecker/Klemme'),
    ('W07', 'F3', 'T2-U2', '2 × 0,75 mm²', '0,3 m', 'Klemme'),
    ('W08', 'T2-X3 (K1 Pol 1, F7 Pol 2)', 'T3-X1', 'LiYY 4 × 0,75 mm² (1 = Pol 1+, 2 = Pol 1−, 3 = Pol 2+, 4 = Pol 2−)', '5–10 m', 'Speakon NL4'),
    ('W09', 'U2', 'Router + Lüfter', '2 × 0,5 mm² / USB', '0,3 m', ''),
    ('W10', 'T3-X1 innen', 'T3-P1 X5/X6 (über Galgen)', '4-adrig: 2 × 0,75 (Pol 1) + 2 × 0,5 (Pol 2), hochflexibel', '1,2 m', 'Lötkelch / Klemme'),
    ('W11', 'T3-P1 J7 (TMC Pan)', 'Pan-Motor M1 (Sockel, über Galgen)', '4 × 0,25 mm² flexibel', '1,4 m', 'JST-XH'),
    ('W12', 'T3-P1 J8 (TMC Tilt)', 'Tilt-Motor M2', '4 × 0,25 mm²', '0,4 m', 'JST-XH'),
    ('W13', 'T3-P1 J1', 'Nucleo', '11 × Dupont', '0,2 m', 'Dupont'),
    ('W14', 'T3-P1 J9', 'AS5600 Pan (Sockel, über Galgen)', '4 × 0,14 mm² geschirmt', '1,4 m', 'JST-XH 4'),
    ('W15', 'T3-P1 J10', 'AS5600L Tilt', '4 × 0,14 mm²', '0,4 m', 'JST-XH 4'),
    ('W16', 'Nucleo USB', 'Pi Zero (Hub)', 'USB kurz (Masseschleife im Deck klein halten)', '0,2 m', 'USB'),
    ('W17', 'Kamera', 'Pi Zero CSI', 'Flachkabel 22/15 pol.', '0,3 m', 'FFC'),
    ('W18', 'T3-P1 J6', 'Laser T3-L1', '2 × 0,25 mm²', '0,5 m', 'JST-XH 2'),
    ('W19', 'PA0-Teiler', 'Nucleo A0', 'in W13 / Platine', '–', '–'),
    ('W20', 'Pi 5', 'Monitor/Beamer (optional)', 'Micro-HDMI → HDMI', '2 m', 'HDMI'),
    ('W21', 'F5 → S1 → S2/K1', 'Not-Aus-Kreis Frontplatte', '2 × 0,5 mm², Schraub-/WAGO-Klemmen (keine Crimps)', '0,6 m', 'Klemme'),
    ('W22', 'T2-P1', 'H1', '2 × 0,5 mm²', '0,4 m', 'Klemme'),
    ('W23', 'F4', 'T2-P1 (K1 11)', '2 × 0,75 mm²', '0,3 m', 'Klemme'),
    ('W24', 'T2-P1 (K1 14)', 'T2-X3 Pol 1+', '0,75 mm²', '0,4 m', 'Lötkelch'),
    ('W25', 'Pi-5-Netzteil 27 W', 'Pi 5', 'USB-C (fest am Netzteil)', '1,2 m', 'USB-C'),
    ('W26', 'F7', 'T2-X3 Pol 2+', '0,5 mm²', '0,4 m', 'Lötkelch'),
    ('W27', 'F6', 'T2-X4 Pol 2+', '0,5 mm²', '0,4 m', 'Lötkelch'),
    ('W28', 'T2-X5', 'Minus aller Abgänge', '0,75 mm²', 'je 0,4 m', 'Klemme'),
    ('W29', 'LD2450', 'Pi Zero T1 (USB-UART)', '4 × 0,14 mm²', '0,3 m', 'fertiges Kabel'),
    ('W30', 'Nucleo GND', 'T3-X3 Sternpunkt', '0,5 mm²', '0,2 m', 'Klemme'),
    ('W31', 'F1', 'Sicherungsgruppe (Verteilung)', '1,5 mm²', '0,3 m', 'Klemme'),
    ('W32', 'X1', 'G1 (230 V)', 'Kaltgerätekabel', '1,0 m', 'C13'),
    ('W33', 'X1', 'Switch-Netzteil (230 V)', 'Steckernetzteil', '–', 'Schuko'),
    ('W34', 'Wandsteckdose', 'X1', 'Zuleitung Steckdosenleiste', '1,5 m', 'Schuko'),
    ('W35', 'T2-X4 (F6)', 'T1-X2', 'LiYY 4 × 0,75 mm² (nur Adern 3/4 = Pol 2± belegt)', '5–10 m', 'Speakon NL4'),
    ('W36', 'T3-P1 X8', 'Pi Zero 5 V', 'USB-Kabel mit offenen Enden oder 2 × 0,5 mm² an 5-V-Pads', '0,3 m', 'Klemme / Lötpunkt'),
    ('W37', 'T3-P1 X7', 'IR-Strahler T3-H2', '2 × 0,5 mm²', '1,0 m', 'Klemme / Hohlstecker'),
]

# Farbschlüssel je Kabel (Schlüssel in stil.FARBE; "motor"/"hdmi" siehe FARBE_EXTRA)
FARBKEY = {'W01': 'eth', 'W02': 'eth', 'W02b': 'eth', 'W03': 'eth', 'W04': 'eth', 'W05': None, 'W06': '24v', 'W07': '24v', 'W08': '24v', 'W09': '5v', 'W10': '24v', 'W11': 'motor', 'W12': 'motor', 'W13': 'sig', 'W14': 'i2c', 'W15': 'i2c', 'W16': 'usb', 'W17': 'csi', 'W18': '5v', 'W19': 'sig', 'W20': 'hdmi', 'W21': 'notaus', 'W22': '24v', 'W23': '24v', 'W24': '24v', 'W25': '5v', 'W26': '24v', 'W27': '24v', 'W28': 'gnd', 'W29': 'usb', 'W30': 'gnd', 'W31': '24v', 'W32': '230v', 'W33': '230v', 'W34': '230v', 'W35': '24v', 'W36': '5v', 'W37': '12v'}

# Zusatzfarben für Leitungen, die SPEZ §7 nicht benennt (nur Zeichnung, in den Legenden erklärt)
FARBE_EXTRA = {"motor": "#4a4a4a", "hdmi": "#555555"}


def kabel(nr):
    for k in KABEL:
        if k[0] == nr:
            return k
    raise KeyError(nr)
