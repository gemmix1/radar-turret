"""Gemeinsamer Zeichnungsstil für Radar-Turret 2.0 (A4 quer, Maße in mm).

Benutzung:
    from stil import Seite, FARBE, html_dokument, legende
    s = Seite("Netzwerkplan", blatt="N-01", inhalt="Turm-Netz und WLAN")
    s.text(20, 30, "Hallo"); s.linie([(10, 40), (100, 40)], FARBE["eth"], w=0.6, kabel="W01")
    open("out/netz.html", "w").write(html_dokument([s.svg()], "Netzwerk"))
Rendern: node render.js out/netz.html  →  out/netz.pdf + out/netz-1.png …
"""
import html

E = html.escape

FARBE = {
    "24v": "#d7261e", "12v": "#e0507a", "5v": "#f08a24", "3v3": "#e6a800", "gnd": "#111111",
    "eth": "#1f5fbf", "usb": "#8e44ad", "sig": "#18a558", "i2c": "#119a9a",
    "notaus": "#c0392b", "csi": "#666666", "230v": "#7a4a00",
    "rahmen": "#222222", "fein": "#9aa3a6", "flaeche": "#f4f6f7", "akzent": "#1f5fbf",
}

PROJEKT = "Radar-Turret 2.0"
STAND = "11.12.2026 · Konzept"


class Seite:
    """Eine A4-Seite (quer) mit Rahmen und Schriftfeld; alle Koordinaten in mm."""

    B, H = 297.0, 210.0

    def __init__(self, titel, blatt, inhalt="", rand=8.0):
        self.titel, self.blatt, self.inhalt, self.rand = titel, blatt, inhalt, rand
        self.e = []

    # ---- Grundelemente
    def text(self, x, y, s, sz=3.0, a="start", c="#111", w="normal", rot=None, kursiv=False):
        tr = f' transform="rotate({rot} {x:.2f} {y:.2f})"' if rot is not None else ""
        st = ' font-style="italic"' if kursiv else ""
        self.e.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{sz}" text-anchor="{a}" fill="{c}" '
                      f'font-weight="{w}"{st}{tr}>{E(str(s))}</text>')

    def linie(self, pts, c="#111", w=0.4, strich=None, kabel=None, kabel_pos=0.5, pfeil=False):
        d = " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)
        da = f' stroke-dasharray="{strich}"' if strich else ""
        me = ' marker-end="url(#pfeil)"' if pfeil else ""
        self.e.append(f'<polyline points="{d}" fill="none" stroke="{c}" stroke-width="{w}" '
                      f'stroke-linejoin="round" stroke-linecap="round"{da}{me}/>')
        if kabel:
            segs = list(zip(pts, pts[1:]))
            (x1, y1), (x2, y2) = max(segs, key=lambda s: abs(s[1][0] - s[0][0]) + abs(s[1][1] - s[0][1]))
            self.fahne(x1 + (x2 - x1) * kabel_pos, y1 + (y2 - y1) * kabel_pos, kabel, c)

    def fahne(self, x, y, s, c="#111"):
        b = 1.6 * len(s) + 1.6
        self.e.append(f'<rect x="{x - b / 2:.2f}" y="{y - 1.9:.2f}" width="{b:.2f}" height="3.8" rx="0.6" '
                      f'fill="#fff" stroke="{c}" stroke-width="0.25"/>')
        self.text(x, y + 1.05, s, 2.6, "middle", c, "bold")

    def kasten(self, x, y, b, h, titel=None, zeilen=(), fuell="#fff", rand="#222", w=0.35, sz=2.8, r=1.2, strich=None):
        da = f' stroke-dasharray="{strich}"' if strich else ""
        self.e.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{b:.2f}" height="{h:.2f}" rx="{r}" fill="{fuell}" '
                      f'stroke="{rand}" stroke-width="{w}"{da}/>')
        yy = y + 4.2
        if titel:
            self.text(x + b / 2, yy, titel, sz + 0.4, "middle", "#111", "bold")
            yy += sz + 1.4
        for z in zeilen:
            self.text(x + b / 2, yy, z, sz - 0.3, "middle", "#333")
            yy += sz + 0.6

    def punkt(self, x, y, c="#111", r=0.7):
        self.e.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" fill="{c}"/>')

    def roh(self, svg_fragment):
        self.e.append(svg_fragment)

    def tabelle(self, x, y, spalten, zeilen, kopf=None, sz=2.5, zh=4.2, kopf_fuell="#e8edf2"):
        """spalten: Liste Breiten in mm; zeilen: Liste von Listen (Strings). Gibt Endhöhe zurück."""
        if kopf:
            self.e.append(f'<rect x="{x}" y="{y}" width="{sum(spalten)}" height="{zh}" fill="{kopf_fuell}"/>')
            xx = x
            for b, k in zip(spalten, kopf):
                self.text(xx + 1, y + zh - 1.2, k, sz, "start", "#111", "bold")
                xx += b
            y += zh
        for i, z in enumerate(zeilen):
            if i % 2:
                self.e.append(f'<rect x="{x}" y="{y}" width="{sum(spalten)}" height="{zh}" fill="#f6f8fa"/>')
            xx = x
            for b, k in zip(spalten, z):
                self.text(xx + 1, y + zh - 1.2, k, sz)
                xx += b
            y += zh
        n = len(zeilen) + (1 if kopf else 0)
        self.e.append(f'<rect x="{x}" y="{y - zh * n}" width="{sum(spalten)}" height="{zh * n}" fill="none" '
                      f'stroke="#9aa3a6" stroke-width="0.25"/>')
        return y

    # ---- Seite
    def _rahmen(self):
        r = self.rand
        out = [f'<rect x="{r}" y="{r}" width="{self.B - 2 * r}" height="{self.H - 2 * r}" fill="none" '
               f'stroke="{FARBE["rahmen"]}" stroke-width="0.5"/>']
        bx, by, bb, bh = self.B - r - 110, self.H - r - 18, 110, 18   # Schriftfeld unten rechts 110 × 18
        out.append(f'<rect x="{bx}" y="{by}" width="{bb}" height="{bh}" fill="#fff" stroke="#222" stroke-width="0.4"/>')
        out.append(f'<line x1="{bx}" y1="{by + 7}" x2="{bx + bb}" y2="{by + 7}" stroke="#222" stroke-width="0.25"/>')
        out.append(f'<line x1="{bx + 80}" y1="{by}" x2="{bx + 80}" y2="{by + bh}" stroke="#222" stroke-width="0.25"/>')

        def t(x, y, s, sz, w="normal", a="start"):
            out.append(f'<text x="{x}" y="{y}" font-size="{sz}" font-weight="{w}" text-anchor="{a}" fill="#111">{E(s)}</text>')
        t(bx + 2, by + 5, self.titel, 3.6, "bold")
        t(bx + 2, by + 11.5, self.inhalt, 2.5)
        t(bx + 2, by + 15.8, f"{PROJEKT} · {STAND}", 2.3)
        t(bx + 95, by + 5, "Blatt", 2.4, a="middle")
        t(bx + 95, by + 13, self.blatt, 4.2, "bold", "middle")
        return out

    def svg(self):
        defs = ('<defs><marker id="pfeil" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" '
                'orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="#333"/></marker></defs>')
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="297mm" height="210mm" viewBox="0 0 297 210" '
                f'font-family="DejaVu Sans, Arial, sans-serif">{defs}<rect width="297" height="210" fill="#fff"/>'
                + "".join(self.e) + "".join(self._rahmen()) + "</svg>")


NAMEN = {"24v": "24 V", "12v": "12 V", "5v": "5 V", "3v3": "3,3 V", "gnd": "GND", "eth": "Ethernet", "usb": "USB",
         "sig": "Signal", "i2c": "I²C", "notaus": "Not-Aus", "csi": "Kamera (CSI)", "230v": "230 V"}


def legende(s, x, y, eintraege=tuple(NAMEN)):
    for i, k in enumerate(eintraege):
        xx, yy = x + (i % 5) * 26, y + (i // 5) * 4.5
        s.linie([(xx, yy), (xx + 7, yy)], FARBE[k], 0.8, strich="1.6 1" if k == "notaus" else None)
        s.text(xx + 8.5, yy + 1, NAMEN[k], 2.4)


def html_dokument(svgs, titel):
    return ('<!doctype html><html lang="de"><head><meta charset="utf-8"><title>' + E(titel) + '</title>'
            '<style>@page{size:297mm 210mm;margin:0}html,body{margin:0;background:#fff}'
            'svg{display:block;page-break-after:always}*{-webkit-print-color-adjust:exact;print-color-adjust:exact}'
            '</style></head><body>' + "".join(svgs) + '</body></html>')
