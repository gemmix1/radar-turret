#!/usr/bin/env python3
"""Durchgangstest v2: Sniffer (simuliert über ein Pseudo-Terminal) → funk_dienst turm3 → MQTT
→ funk_dienst bruecke → WebSocket. Braucht: pip install paho-mqtt websockets pyserial amqtt
Start: python3 test_v2_integration.py   (nutzt die Ports 18830 und 18765 auf 127.0.0.1)"""
import asyncio, json, os, pty, subprocess, sys, threading, time

HIER = os.path.dirname(os.path.abspath(__file__))
DIENST = os.path.join(HIER, "..", "v2_dienst", "funk_dienst.py")
PY = sys.executable


def main():
    prozesse = []
    try:
        cfg = os.path.join(HIER, "_broker.yaml")
        with open(cfg, "w") as f:
            f.write("listeners:\n  default:\n    type: tcp\n    bind: 127.0.0.1:18830\nauth:\n  allow-anonymous: true\n")
        prozesse.append(subprocess.Popen([os.path.join(os.path.dirname(PY), "amqtt"), "-c", cfg],
                                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        time.sleep(2)
        herr, knecht = pty.openpty()
        tty = os.ttyname(knecht)
        prozesse.append(subprocess.Popen([PY, DIENST, "bruecke", "--mqtt", "127.0.0.1", "--mqtt-port", "18830", "--ws-port", "18765"]))
        prozesse.append(subprocess.Popen([PY, DIENST, "turm3", "--seriell", tty, "--mqtt", "127.0.0.1", "--mqtt-port", "18830"]))
        time.sleep(2)

        import paho.mqtt.client as mqtt
        c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="test-lage")
        c.connect("127.0.0.1", 18830)
        c.loop_start()
        stopp = threading.Event()

        def lage_und_sniffer():
            seq, t0 = 0, int(time.monotonic() * 1000)
            while not stopp.is_set():
                jetzt = int(time.monotonic() * 1000)
                for k in range(10):          # Lage alle 20 ms: Pan 60°/s, Tilt schwenkt
                    t = jetzt + k * 20
                    c.publish("turret/t3/lage", json.dumps({"t": t, "pan": (t - t0) * 0.06 % 360, "tilt": 20 + 25 * ((t - t0) % 4000 > 2000)}))
                ts = jetzt - 500 + 7000      # Sniffer-Uhr 7 s voraus
                f = [[ts + i * 50, 50, [1, 6, 11][i % 3], 2 + i % 4, 5 * (i % 3), -50 - i, -42] for i in range(10)]
                os.write(herr, (json.dumps({"seq": seq, "t": ts + 500, "f": f}) + "\n").encode())
                seq += 1
                time.sleep(0.5)

        threading.Thread(target=lage_und_sniffer, daemon=True).start()

        async def empfangen():
            from websockets.asyncio.client import connect
            async with connect("ws://127.0.0.1:18765") as ws:
                letzte = None
                ende = time.time() + 8
                while time.time() < ende:
                    m = json.loads(await asyncio.wait_for(ws.recv(), 5))
                    if m.get("type") == "funk":
                        letzte = m
                return letzte

        m = asyncio.run(empfangen())
        stopp.set()
        assert m, "keine funk-Nachricht über die Brücke angekommen"
        belegt = sum(v is not None for v in m["az"])
        print("Batches", m["stat"]["batches"], "| Richtungen belegt", belegt, "| Höhe", m["el"] is not None,
              "| Kanal 6", m["kanal"][5], "| Blick", m["blick"])
        assert m["stat"]["batches"] >= 5 and m["stat"]["sync"] and m["stat"]["richtung"]
        assert belegt >= 5, "zu wenige Richtungen belegt"
        assert m["el"] is not None, "Höhenkarte fehlt"
        assert m["kanal"][5] is not None and m["blick"] is not None
        print("Durchgangstest v2 bestanden")
    finally:
        for p in prozesse:
            p.terminate()
        try:
            os.remove(os.path.join(HIER, "_broker.yaml"))
        except OSError:
            pass


if __name__ == "__main__":
    main()
