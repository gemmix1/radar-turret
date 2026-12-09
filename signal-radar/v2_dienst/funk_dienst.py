#!/usr/bin/env python3
"""Signal-Radar – Dienst für v2 (Raspberry Pi).

Rollen:
  turm3     läuft auf dem Pi Zero in Turm 3: liest den Sniffer über USB (JSON-Zeilen),
            ordnet jedem Fenster die Lage der Kamerawippe zu (Pan = Azimut, Tilt = Höhe,
            aus MQTT „turret/t3/lage“) und veröffentlicht die Karte auf „turret/funk/karte“.
  bruecke   läuft auf dem Pi 5 (Leitstand): leitet „turret/funk/karte“ und
            „turret/physisch“ per WebSocket an die Oberfläche web/funk_overlay.html weiter.

Grundsatz: Der Sniffer liefert nur Zählwerte (Pakete, Signalstärke je Kanal und Fenster).
Es werden keine Adressen, Netznamen oder Inhalte empfangen oder gespeichert.

Beispiele:
  python3 funk_dienst.py --selbsttest
  python3 funk_dienst.py turm3 --seriell /dev/ttyACM0 --mqtt 192.168.50.10
  python3 funk_dienst.py bruecke --mqtt 127.0.0.1 --ws-port 8765
Abhängigkeiten: pip install pyserial paho-mqtt websockets
"""
import argparse
import json
import math
import sys
import threading
import time

AZ, EL, EL_MIN, EL_SCHRITT, KANAELE = 72, 7, -10.0, 10.0, 13
ALPHA = 0.3
RSSI_LEER = -128

THEMA_LAGE = "turret/t3/lage"        # {"t": ms (CLOCK_MONOTONIC, Pi Zero), "pan": Grad, "tilt": Grad}
THEMA_KARTE = "turret/funk/karte"    # gleiches JSON wie die v1-Nachricht {"type":"funk", …}
THEMA_PHYSISCH = "turret/physisch"   # {"type":"physisch","punkte":[[x,y,z],…],"ziele":[…]} (cm)


# ------------------------------------------------------------------ Rechenlogik (wie funk_logik.h)
def norm360(w):
    return w % 360.0


def diff180(a, b):
    d = norm360(b - a)
    return d - 360.0 if d > 180.0 else d


def mono_ms():
    return int(time.monotonic() * 1000)


class ZeitSync:
    """Versatz = Empfängeruhr − Senderuhr; kleinster Wert der letzten N Batches."""
    N = 16

    def __init__(self):
        self.werte = []

    def batch(self, t_send, t_empf):
        self.werte.append(t_empf - t_send)
        if len(self.werte) > self.N:
            self.werte.pop(0)

    def bereit(self):
        return bool(self.werte)

    def versatz(self):
        return min(self.werte)

    def zu_empfaenger(self, t_sender):
        return t_sender + self.versatz()


class LageHistorie:
    N = 512
    MAX_VORLAUF_MS = 200

    def __init__(self):
        self.p = []          # (t, az, el), zeitlich sortiert

    def eintragen(self, t, az, el):
        if self.p and t < self.p[-1][0]:
            return           # verspätete Nachricht ignorieren
        self.p.append((t, norm360(az), el))
        if len(self.p) > self.N:
            self.p.pop(0)

    def lage_bei(self, t):
        if not self.p or t < self.p[0][0]:
            return None
        if t >= self.p[-1][0]:
            return self.p[-1][1:] if t - self.p[-1][0] <= self.MAX_VORLAUF_MS else None
        lo, hi = 0, len(self.p) - 1          # binäre Suche: p[lo].t <= t < p[hi].t
        while hi - lo > 1:
            m = (lo + hi) // 2
            if self.p[m][0] <= t:
                lo = m
            else:
                hi = m
        (t0, a0, e0), (t1, a1, e1) = self.p[lo], self.p[hi]
        a = (t - t0) / (t1 - t0) if t1 != t0 else 0.0
        el = None if e0 is None or e1 is None else e0 + a * (e1 - e0)
        return norm360(a0 + a * diff180(a0, a1)), el


def az_index(az):
    return int(norm360(az) / (360.0 / AZ)) % AZ


def el_index(el):
    if el is None:
        return -1
    i = math.floor((el - EL_MIN) / EL_SCHRITT)
    return i if 0 <= i < EL else -1


class Zelle:
    __slots__ = ("rate", "rssi", "t", "gemessen")

    def __init__(self):
        self.rate, self.rssi, self.t, self.gemessen = 0.0, None, 0, False

    def aktual(self, rate, rssi, t):
        if not self.gemessen:
            self.rate, self.gemessen = rate, True
        else:
            self.rate += ALPHA * (rate - self.rate)
        if rssi != RSSI_LEER:
            self.rssi = rssi if self.rssi is None else self.rssi + ALPHA * (rssi - self.rssi)
        self.t = t


class Karte:
    def __init__(self):
        self.az = [Zelle() for _ in range(AZ)]
        self.azel = [[Zelle() for _ in range(AZ)] for _ in range(EL)]
        self.kanal = [Zelle() for _ in range(KANAELE)]

    def messung(self, f, lage, t):
        """f = (t, dauer, kanal, mgmt, data, rssi_mittel, rssi_max); lage = (az, el) oder None"""
        _, dauer, kanal, mgmt, data, rm, _ = f
        rate = (mgmt + data) * 1000.0 / dauer if dauer else 0.0
        if 1 <= kanal <= KANAELE:
            self.kanal[kanal - 1].aktual(rate, rm, t)
        if lage is None:
            return
        i = az_index(lage[0])
        self.az[i].aktual(rate, rm, t)
        e = el_index(lage[1])
        if e >= 0:
            self.azel[e][i].aktual(rate, rm, t)

    def json(self, jetzt, blick, neue, stat):
        def r(z):
            return round(z.rate) if z.gemessen else None

        def rs(z):
            return round(z.rssi) if z.gemessen and z.rssi is not None else None

        mit_el = any(z.gemessen for zeile in self.azel for z in zeile)
        return {
            "type": "funk", "t": jetzt,
            "az": [r(z) for z in self.az], "rs": [rs(z) for z in self.az],
            "alt": [(jetzt - z.t) // 1000 if z.gemessen else None for z in self.az],
            "el": [[r(z) for z in zeile] for zeile in self.azel] if mit_el else None,
            "kanal": [r(z) for z in self.kanal], "kr": [rs(z) for z in self.kanal],
            "blick": blick, "f": neue, "stat": stat,
        }


def fenster_pruefen(f):
    """Ein Fenster aus dem Sniffer: genau 7 ganze Zahlen in sinnvollen Bereichen."""
    if not isinstance(f, list) or len(f) != 7 or not all(isinstance(x, int) for x in f):
        return False
    t, dauer, kanal, mgmt, data, rm, rx = f
    return (0 <= t < 2**32 and 0 < dauer < 65536 and 1 <= kanal <= KANAELE
            and 0 <= mgmt < 65536 and 0 <= data < 65536 and -128 <= rm <= 127 and -128 <= rx <= 127)


class Verarbeitung:
    """Gemeinsamer Kern der Rolle turm3 (ohne Ein-/Ausgabe, damit testbar)."""

    def __init__(self):
        self.zeit, self.lagen, self.karte = ZeitSync(), LageHistorie(), Karte()
        self.neue, self.batches, self.verloren, self.abgelehnt = [], 0, 0, 0
        self.letzte_seq, self.blick = None, None
        self.sperre = threading.Lock()

    def lage(self, t, pan, tilt):
        with self.sperre:
            self.lagen.eintragen(t, pan, tilt)
            self.blick = [round(pan, 1), round(tilt, 1)]

    def zeile(self, text, t_empf):
        try:
            d = json.loads(text)
            seq, t_send, fenster = int(d["seq"]), int(d["t"]), d["f"]
            if not isinstance(fenster, list) or not all(fenster_pruefen(f) for f in fenster):
                raise ValueError
        except (ValueError, KeyError, TypeError):
            self.abgelehnt += 1
            return False
        with self.sperre:
            if self.letzte_seq is not None and seq > self.letzte_seq + 1:
                self.verloren += seq - self.letzte_seq - 1
            self.letzte_seq = seq
            self.batches += 1
            self.zeit.batch(t_send, t_empf)
            for f in fenster:
                t = self.zeit.zu_empfaenger(f[0] + f[1] // 2)
                lage = self.lagen.lage_bei(t)
                self.karte.messung(f, lage, t_empf)
                az, el = (round(lage[0], 1), None if lage[1] is None else round(lage[1], 1)) if lage else (None, None)
                leer = f[5] == RSSI_LEER
                self.neue.append([t, f[2], az, el, f[3], f[4], None if leer else f[5], None if leer else f[6], f[1]])
            del self.neue[:-200]
        return True

    def nachricht(self, jetzt):
        with self.sperre:
            stat = {"batches": self.batches, "verloren": self.verloren, "abgelehnt": self.abgelehnt,
                    "sync": self.zeit.bereit(), "richtung": bool(self.lagen.p)}
            m = self.karte.json(jetzt, self.blick, self.neue, stat)
            self.neue = []
        return m


# ------------------------------------------------------------------ Rollen
def mqtt_client(name):
    import paho.mqtt.client as mqtt
    try:
        return mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=name)
    except AttributeError:          # paho-mqtt 1.x
        return mqtt.Client(client_id=name)


def rolle_turm3(a):
    import serial
    v = Verarbeitung()
    c = mqtt_client("funk-turm3")

    def bei_nachricht(_c, _u, msg):
        try:
            d = json.loads(msg.payload)
            v.lage(int(d["t"]), float(d["pan"]), float(d["tilt"]))
        except (ValueError, KeyError, TypeError):
            pass

    c.on_message = bei_nachricht
    c.connect(a.mqtt, a.mqtt_port, 30)
    c.subscribe(THEMA_LAGE)
    c.loop_start()

    def senden():
        while True:
            time.sleep(1.0)
            c.publish(THEMA_KARTE, json.dumps(v.nachricht(mono_ms()), separators=(",", ":")))

    threading.Thread(target=senden, daemon=True).start()
    while True:
        try:
            with serial.Serial(a.seriell, 115200, timeout=2) as s:
                print("Sniffer verbunden:", a.seriell, flush=True)
                while True:
                    z = s.readline()
                    if z:
                        v.zeile(z.decode("ascii", "replace").strip(), mono_ms())
        except serial.SerialException as e:
            print("Sniffer nicht erreichbar:", e, "– neuer Versuch in 3 s", flush=True)
            time.sleep(3)


def rolle_bruecke(a):
    import asyncio
    from websockets.asyncio.server import serve, broadcast

    async def haupt():
        kunden = set()
        schleife = asyncio.get_running_loop()
        c = mqtt_client("funk-bruecke")

        def bei_nachricht(_c, _u, msg):
            text = msg.payload.decode("utf-8", "replace")
            schleife.call_soon_threadsafe(broadcast, set(kunden), text)

        c.on_message = bei_nachricht
        c.connect(a.mqtt, a.mqtt_port, 30)
        c.subscribe([(THEMA_KARTE, 0), (THEMA_PHYSISCH, 0)])
        c.loop_start()

        async def handler(ws):
            kunden.add(ws)
            try:
                async for _ in ws:      # Oberfläche sendet hier nichts Wichtiges
                    pass
            finally:
                kunden.discard(ws)

        async with serve(handler, a.ws_host, a.ws_port):
            print(f"WebSocket-Brücke auf ws://{a.ws_host}:{a.ws_port}", flush=True)
            await asyncio.Future()

    asyncio.run(haupt())


# ------------------------------------------------------------------ Selbsttest
def selbsttest():
    n = 0

    def pruef(b, text):
        nonlocal n
        n += 1
        if not b:
            raise AssertionError(text)

    pruef(abs(norm360(-10) - 350) < 1e-9 and abs(diff180(350, 10) - 20) < 1e-9, "Winkel")
    z = ZeitSync()
    for i, verz in enumerate([7, 3, 9, 1, 5]):
        z.batch(1000 + i * 500, 1000 + i * 500 + 5000 + verz)
    pruef(z.versatz() == 5001, "Zeitabgleich")
    h = LageHistorie()
    h.eintragen(1000, 350, 0)
    h.eintragen(1100, 10, 20)
    az, el = h.lage_bei(1050)
    pruef(abs(az) < 1e-6 or abs(az - 360) < 1e-6, "Interpolation über 0°")
    pruef(abs(el - 10) < 1e-6, "Höhe interpoliert")
    pruef(h.lage_bei(999) is None and h.lage_bei(1100 + 201) is None, "außerhalb")
    pruef(az_index(359.9) == 71 and el_index(-10) == 0 and el_index(60) == -1 and el_index(None) == -1, "Indizes")
    pruef(fenster_pruefen([0, 50, 6, 1, 2, -50, -40]) and not fenster_pruefen([0, 50, 14, 1, 2, -50, -40])
          and not fenster_pruefen([0, 50, 6, 1, 2, -50]) and not fenster_pruefen([0, 50, 6, 1.5, 2, -50, -40]), "Fensterprüfung")

    v = Verarbeitung()
    for t in range(0, 4001, 20):                    # Wippe: Pan 90°/s, Tilt 10°/s
        v.lage(t, t * 0.09, -10 + t * 0.01)
    zeile = json.dumps({"seq": 3, "t": 11500, "f": [[11000 + i * 50, 50, [1, 6, 11][i % 3], i, 2 * i, -40 - i, -35] for i in range(10)]})
    pruef(v.zeile(zeile, 1502), "Zeile angenommen")
    pruef(not v.zeile('{"seq":4,"t":1,"f":[[1,2,3]]}', 1600), "kaputte Zeile abgelehnt")
    pruef(not v.zeile("kein json", 1600), "kein JSON abgelehnt")
    zeile2 = json.dumps({"seq": 6, "t": 12000, "f": [[11500, 50, 6, 0, 0, RSSI_LEER, RSSI_LEER]]})
    pruef(v.zeile(zeile2, 2002), "zweite Zeile")
    m = v.nachricht(2100)
    pruef(m["stat"]["verloren"] == 2 and m["stat"]["abgelehnt"] == 2 and m["stat"]["batches"] == 2, "Statistik")
    pruef(m["f"][0][2] == round(1027 * 0.09, 1), "Azimut des ersten Fensters")
    pruef(m["el"] is not None, "Höhenkarte vorhanden")
    pruef(m["f"][-1][6] is None, "leeres Fenster ohne RSSI")
    json.dumps(m)                                    # muss serialisierbar sein
    pruef(v.nachricht(2200)["f"] == [], "neue Fenster werden geleert")
    print(f"Selbsttest: {n} Prüfungen bestanden")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("rolle", nargs="?", choices=["turm3", "bruecke"])
    p.add_argument("--selbsttest", action="store_true")
    p.add_argument("--seriell", default="/dev/ttyACM0")
    p.add_argument("--mqtt", default="192.168.50.10")
    p.add_argument("--mqtt-port", type=int, default=1883)
    p.add_argument("--ws-host", default="127.0.0.1")
    p.add_argument("--ws-port", type=int, default=8765)
    a = p.parse_args()
    if a.selbsttest:
        selbsttest()
    elif a.rolle == "turm3":
        rolle_turm3(a)
    elif a.rolle == "bruecke":
        rolle_bruecke(a)
    else:
        p.print_help()
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
