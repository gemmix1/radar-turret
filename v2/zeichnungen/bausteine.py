"""Hilfsbausteine für die Zeichnungsblätter (baut auf stil.py auf).

Blatt = Seite + Selbstprüfung: meldet Texte, die sich überlappen, von Leitungen geschnitten werden,
über den Rahmen oder ins Schriftfeld laufen, sowie Text, der nicht in seinen Kasten passt.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import ImageFont  # noqa: E402
from stil import Seite, FARBE, legende, html_dokument, NAMEN  # noqa: E402,F401
from kabel_daten import KABEL, FARBKEY, FARBE_EXTRA, kabel as kabel_zeile  # noqa: E402,F401

_FD = "/usr/share/fonts/truetype/dejavu/"
_FONT = {False: ImageFont.truetype(_FD + "DejaVuSans.ttf", 200), True: ImageFont.truetype(_FD + "DejaVuSans-Bold.ttf", 200)}

ALLE_FARBEN = dict(FARBE)
ALLE_FARBEN.update(FARBE_EXTRA)


def br(s, sz, bold=False):
    """Textbreite in mm bei Schriftgröße sz (mm)."""
    return _FONT[bool(bold)].getlength(str(s)) * sz / 200.0


def umbruch(s, sz, maxb, bold=False):
    """Bricht s an Leerzeichen auf Zeilen höchstens maxb mm breit; zu lange Wörter an '/' '-' oder hart."""
    out = []
    for absatz in str(s).split("\n"):
        zeile = ""
        for wort in absatz.split(" "):
            test = (zeile + " " + wort) if zeile else wort
            if br(test, sz, bold) <= maxb or not zeile:
                zeile = test
            else:
                out.append(zeile)
                zeile = wort
        out.append(zeile)
    # harte Trennung, falls ein einzelnes Wort zu breit ist
    fin = []
    for z in out:
        while br(z, sz, bold) > maxb and len(z) > 2:
            k = len(z)
            while k > 1 and br(z[:k], sz, bold) > maxb:
                k -= 1
            fin.append(z[:k])
            z = z[k:]
        fin.append(z)
    return fin


class Rt:
    """Rechteck mit Ankerpunkten."""

    def __init__(self, x, y, b, h):
        self.x, self.y, self.b, self.h = x, y, b, h

    def p(self, fx, fy):
        return (self.x + self.b * fx, self.y + self.h * fy)

    @property
    def L(self):
        return (self.x, self.y + self.h / 2)

    @property
    def R(self):
        return (self.x + self.b, self.y + self.h / 2)

    @property
    def T(self):
        return (self.x + self.b / 2, self.y)

    @property
    def B(self):
        return (self.x + self.b / 2, self.y + self.h)

    def l(self, f):  # linke Kante bei Bruchteil f der Höhe
        return (self.x, self.y + self.h * f)

    def r(self, f):
        return (self.x + self.b, self.y + self.h * f)

    def t(self, f):
        return (self.x + self.b * f, self.y)

    def u(self, f):
        return (self.x + self.b * f, self.y + self.h)

    @property
    def x2(self):
        return self.x + self.b

    @property
    def y2(self):
        return self.y + self.h


class Blatt(Seite):
    SF = (179.0, 184.0, 289.0, 202.0)   # Schriftfeld (x0, y0, x1, y1)
    RAND = (8.0, 8.0, 289.0, 202.0)

    def __init__(self, titel, blatt, inhalt="", kopf=True):
        super().__init__(titel, blatt, inhalt)
        self.tb, self.sg, self.rc, self.warn = [], [], [], []
        self._skip = None
        if kopf:
            Seite.text(self, 12, 15.5, f"{blatt}  {titel}", 5.0, "start", "#111", "bold")
            self.tb.append((12, 15.5 - 3.8, 12 + br(f"{blatt}  {titel}", 5.0, True), 15.5 + 1.1, f"{blatt}  {titel}", None))
            if inhalt:
                self.text(12, 20.2, inhalt, 2.7, "start", "#555")

    # ---------- registrierte Grundelemente
    def text(self, x, y, s, sz=3.0, a="start", c="#111", w="normal", rot=None, kursiv=False):
        super().text(x, y, s, sz, a, c, w, rot, kursiv)
        wd = br(s, sz, w == "bold")
        if rot in (90, -90, 270):
            # gedreht um den Ankerpunkt: Text läuft nach oben (-90) oder unten (90)
            if rot == -90 or rot == 270:
                bb = (x - sz * 0.8, y - (wd if a == "start" else wd / 2 if a == "middle" else 0),
                      x + sz * 0.25, y + (0 if a == "start" else wd / 2 if a == "middle" else wd))
            else:
                bb = (x - sz * 0.25, y - (0 if a == "start" else wd / 2 if a == "middle" else wd),
                      x + sz * 0.8, y + (wd if a == "start" else wd / 2 if a == "middle" else 0))
        else:
            x0 = x if a == "start" else x - wd / 2 if a == "middle" else x - wd
            bb = (x0, y - sz * 0.76, x0 + wd, y + sz * 0.22)
        self.tb.append(bb + (str(s), self._skip))

    def linie(self, pts, c="#111", w=0.4, strich=None, kabel=None, kabel_pos=0.5, pfeil=False):
        lid = len(self.sg)
        self._skip = lid if kabel else None
        super().linie(pts, c, w, strich, kabel, kabel_pos, pfeil)
        self._skip = None
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            self.sg.append((x1, y1, x2, y2, lid))

    def fahne(self, x, y, s, c="#111"):
        super().fahne(x, y, s, c)

    def box(self, x, y, b, h=None, titel=None, zeilen=(), fuell="#fff", rand="#222", w=0.35, sz=2.6, r=1.0,
            strich=None, a="middle", tfarbe="#111", reg=True, mitte=False):
        """Kasten mit automatischem Zeilenumbruch. h=None → Höhe aus Inhalt. Gibt Rt zurück."""
        innen = b - 2.4
        zl = []
        if titel:
            for l in umbruch(titel, sz + 0.3, innen, True):
                zl.append((l, sz + 0.3, True, tfarbe))
        for z in zeilen:
            if isinstance(z, tuple):
                txt, col = z
            else:
                txt, col = z, "#333"
            for l in umbruch(txt, sz - 0.25, innen):
                zl.append((l, sz - 0.25, False, col))
        need = 1.3 + sum(s_ * 1.32 for _, s_, _, _ in zl) + 0.5
        if h is None:
            h = need
        elif need > h + 0.05:
            self.warn.append(f"Kasten '{titel}' zu niedrig: braucht {need:.1f}, hat {h:.1f}")
        self.e.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{b:.2f}" height="{h:.2f}" rx="{r}" fill="{fuell}" '
                      f'stroke="{rand}" stroke-width="{w}"' + (f' stroke-dasharray="{strich}"' if strich else "") + '/>')
        if reg:
            self.rc.append((x, y, x + b, y + h, titel or ""))
        yy = y + 1.3
        if mitte:   # senkrecht mittig
            yy = y + (h - (need - 1.8)) / 2 + 0.2
        for txt, s_, bold, col in zl:
            yy += s_ * 0.88
            if a == "middle":
                self.text(x + b / 2, yy, txt, s_, "middle", col, "bold" if bold else "normal")
            else:
                self.text(x + 1.4, yy, txt, s_, "start", col, "bold" if bold else "normal")
            yy += s_ * 0.44
        return Rt(x, y, b, h)

    def rahmen_box(self, x, y, b, h, titel=None, strich="2 1.2", rand="#666", sz=3.0, w=0.4, tx=None, fuell="none"):
        """Gruppenrahmen (gestrichelt) mit Titel oben links; Titel zählt als Text, Rahmen nicht."""
        self.e.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{b:.2f}" height="{h:.2f}" rx="1.5" fill="{fuell}" '
                      f'stroke="{rand}" stroke-width="{w}" stroke-dasharray="{strich}"/>')
        if titel:
            self.text(x + 2 if tx is None else tx, y + sz + 0.8, titel, sz, "start", "#333", "bold")
        self.rc.append((x, y, x + b, y + h, "rahmen:" + (titel or "")))
        return Rt(x, y, b, h)

    def bauteil(self, x, y, b, titel, sub=(), links=(), rechts=(), pitch=4.0, sz=2.35, fuell="#fff", mind_h=0,
                pinfarbe="#222", tsz=2.9):
        """Bauteil mit beschrifteten Anschlüssen. links/rechts: Liste (schluessel, label) oder label.
        Gibt (Rt, pins) zurück; pins[schluessel] = (x, y) am Kastenrand."""
        innen = b - 2.4
        kopf = []
        for l in umbruch(titel, tsz, innen, True):
            kopf.append((l, tsz, True))
        for z in sub:
            for l in umbruch(z, sz - 0.1, innen):
                kopf.append((l, sz - 0.1, False))
        hk = 1.2 + sum(s_ * 1.32 for _, s_, _ in kopf) + 0.8
        n = max(len(links), len(rechts))
        h = max(hk + n * pitch + 1.0, mind_h)
        self.e.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{b:.2f}" height="{h:.2f}" rx="1" fill="{fuell}" '
                      f'stroke="#222" stroke-width="0.35"/>')
        self.rc.append((x, y, x + b, y + h, titel))
        yy = y + 1.2
        for t_, s_, bo in kopf:
            yy += s_ * 0.88
            self.text(x + b / 2, yy, t_, s_, "middle", "#111" if bo else "#444", "bold" if bo else "normal")
            yy += s_ * 0.44
        pins = {}
        wl = max([br(p[1] if isinstance(p, tuple) else p, sz) for p in links] + [0])
        wr = max([br(p[1] if isinstance(p, tuple) else p, sz) for p in rechts] + [0])
        if wl + wr + 5 > b:
            self.warn.append(f"Bauteil '{titel}': Pinbeschriftung {wl:.1f}+{wr:.1f} breiter als {b}")
        for i, p in enumerate(links):
            k, lab = p if isinstance(p, tuple) else (p, p)
            py = y + hk + i * pitch + pitch / 2 + 0.2
            self.text(x + 2.0, py + sz * 0.33, lab, sz, "start", "#111")
            self.punkt(x, py, pinfarbe, 0.6)
            pins[k] = (x, py)
        for i, p in enumerate(rechts):
            k, lab = p if isinstance(p, tuple) else (p, p)
            py = y + hk + i * pitch + pitch / 2 + 0.2
            self.text(x + b - 2.0, py + sz * 0.33, lab, sz, "end", "#111")
            self.punkt(x + b, py, pinfarbe, 0.6)
            pins[k] = (x + b, py)
        return Rt(x, y, b, h), pins

    def tab(self, x, y, spalten, zeilen, kopf=None, sz=2.4, zmin=3.9, maxy=None, kopf_fuell="#e8edf2", pad=1.0):
        """Tabelle mit automatischem Umbruch. Zelle: str oder (str, {"c": Textfarbe, "w": "bold", "sw": Farbfeld})."""
        bg = sum(spalten)
        yy = y

        def zelle(z):
            if isinstance(z, tuple):
                return z[0], z[1]
            return z, {}

        def hoehe(row, bold=False):
            m = 1
            for b_, z in zip(spalten, row):
                t_, o = zelle(z)
                aw = b_ - 2 * pad - (4.2 if o.get("sw") else 0)
                m = max(m, len(umbruch(t_, sz, aw, bold or o.get("w") == "bold")))
            return max(zmin, m * sz * 1.28 + 1.5)

        def zeichne(row, yy_, h, bold=False, fuell=None):
            if fuell:
                self.e.append(f'<rect x="{x}" y="{yy_:.2f}" width="{bg}" height="{h:.2f}" fill="{fuell}"/>')
            xx = x
            for b_, z in zip(spalten, row):
                t_, o = zelle(z)
                off = 0
                if o.get("sw"):
                    self.e.append(f'<rect x="{xx + pad:.2f}" y="{yy_ + 0.9:.2f}" width="3.2" height="{max(1.2, h - 1.8):.2f}" '
                                  f'fill="{o["sw"]}" stroke="#333" stroke-width="0.15"/>')
                    off = 4.2
                aw = b_ - 2 * pad - off
                bo = bold or o.get("w") == "bold"
                for k, l in enumerate(umbruch(t_, sz, aw, bo)):
                    self.text(xx + pad + off, yy_ + 0.7 + sz * 0.88 + k * sz * 1.28, l, sz, "start", o.get("c", "#111"),
                              "bold" if bo else "normal")
                xx += b_

        if kopf:
            h = hoehe(kopf, True)
            zeichne(kopf, yy, h, True, kopf_fuell)
            yy += h
        for i, row in enumerate(zeilen):
            h = hoehe(row)
            zeichne(row, yy, h, False, "#f6f8fa" if i % 2 else None)
            yy += h
        self.e.append(f'<rect x="{x}" y="{y}" width="{bg}" height="{yy - y:.2f}" fill="none" stroke="#9aa3a6" stroke-width="0.25"/>')
        # Spaltentrenner
        xx = x
        for b_ in spalten[:-1]:
            xx += b_
            self.e.append(f'<line x1="{xx}" y1="{y}" x2="{xx}" y2="{yy:.2f}" stroke="#c4cacd" stroke-width="0.15"/>')
        self.rc.append((x, y, x + bg, yy, "tabelle"))
        if maxy and yy > maxy + 0.01:
            self.warn.append(f"Tabelle bei y={y:.0f} endet bei {yy:.1f} > {maxy}")
        return yy

    # ---------- Prüfung
    def pruefe(self):
        w = list(self.warn)
        sf = self.SF
        rx0, ry0, rx1, ry1 = self.RAND
        T = self.tb
        for i, a in enumerate(T):
            if a[0] < rx0 + 0.5 or a[2] > rx1 - 0.5 or a[1] < ry0 + 0.5 or a[3] > ry1 - 0.5:
                w.append(f"Text außerhalb Rahmen: '{a[4]}' {a[0]:.0f},{a[1]:.0f}")
            if a[2] > sf[0] and a[0] < sf[2] and a[3] > sf[1] and a[1] < sf[3]:
                w.append(f"Text im Schriftfeld: '{a[4]}' {a[0]:.0f},{a[1]:.0f}")
            for b in T[i + 1:]:
                ox = min(a[2], b[2]) - max(a[0], b[0])
                oy = min(a[3], b[3]) - max(a[1], b[1])
                if ox > 0.25 and oy > 0.35:
                    w.append(f"Textüberlappung: '{a[4]}' ~ '{b[4]}' bei {max(a[0], b[0]):.0f},{max(a[1], b[1]):.0f}")
            for s in self.sg:
                if a[5] is not None and a[5] == s[4]:
                    continue
                if _seg_rect(s[:4], (a[0] + 0.1, a[1] + 0.35, a[2] - 0.1, a[3] - 0.25)):
                    w.append(f"Leitung schneidet Text: '{a[4]}' bei {a[0]:.0f},{a[1]:.0f}")
                    break
        for r in self.rc:
            if r[4].startswith("rahmen:") and False:
                continue
            if r[2] > sf[0] and r[0] < sf[2] and r[3] > sf[1] and r[1] < sf[3]:
                w.append(f"Kasten im Schriftfeld: {r[4]}")
            if r[0] < rx0 or r[2] > rx1 or r[1] < ry0 or r[3] > ry1:
                w.append(f"Kasten außerhalb Rahmen: {r[4]}")
        for s in self.sg:
            if s[0] > sf[0] and s[0] < sf[2] and s[1] > sf[1] and s[1] < sf[3]:
                w.append(f"Leitung im Schriftfeld bei {s[0]:.0f},{s[1]:.0f}")
        return w

    def svg(self):
        for m in self.pruefe():
            print(f"  [{self.blatt}] WARNUNG: {m}")
        return super().svg()


def _seg_rect(seg, rect):
    """Schneidet der Strecke seg das Rechteck rect (x0,y0,x1,y1)?"""
    x1, y1, x2, y2 = seg
    rx0, ry0, rx1, ry1 = rect
    if rx1 <= rx0 or ry1 <= ry0:
        return False
    # Liang-Barsky
    dx, dy = x2 - x1, y2 - y1
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, x1 - rx0), (dx, rx1 - x1), (-dy, y1 - ry0), (dy, ry1 - y1)):
        if abs(p) < 1e-12:
            if q < 0:
                return False
        else:
            t = q / p
            if p < 0:
                if t > t1:
                    return False
                t0 = max(t0, t)
            else:
                if t < t0:
                    return False
                t1 = min(t1, t)
    return t0 <= t1


def farbe_kabel(nr):
    k = FARBKEY.get(nr)
    return ALLE_FARBEN.get(k, "#111") if k else "#999"


def schreibe(name, seiten, titel):
    """Schreibt out/<name>.html aus Blatt-Objekten."""
    os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out"), exist_ok=True)
    pfad = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", name + ".html")
    with open(pfad, "w", encoding="utf-8") as f:
        f.write(html_dokument([s.svg() for s in seiten], titel))
    print("geschrieben", pfad, len(seiten), "Seiten")


def legende_extra(s, x, y, eintraege, spalten=5, dx=26):
    """Legende mit Zusatzfarben (Motor, HDMI)."""
    for i, k in enumerate(eintraege):
        xx, yy = x + (i % spalten) * dx, y + (i // spalten) * 4.5
        name = NAMEN.get(k, {"motor": "Motorleitung", "hdmi": "HDMI"}.get(k, k))
        s.linie([(xx, yy), (xx + 7, yy)], ALLE_FARBEN[k], 0.8, strich="1.6 1" if k == "notaus" else None)
        s.text(xx + 8.5, yy + 1, name, 2.4)
