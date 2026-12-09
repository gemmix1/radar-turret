// Host-Tests für lib/funk_logik/funk_logik.h
// Bauen und starten:  g++ -std=c++17 -Wall -Wextra -I../lib/funk_logik test_funk_logik.cpp -o t && ./t
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <type_traits>
#include "funk_logik.h"

using namespace funk;

static int fehler = 0, tests = 0;
#define PRUEF(b) do { tests++; if (!(b)) { fehler++; std::printf("FEHLER %s:%d  %s\n", __FILE__, __LINE__, #b); } } while (0)
#define NAHE(a, b, tol) PRUEF(std::fabs((double)(a) - (double)(b)) <= (tol))

static void test_zaehler() {
  Zaehler z;
  z.start(1000, 6);
  z.paket(TYP_MGMT, -60);
  z.paket(TYP_DATA, -40);
  z.paket(TYP_DATA, -50);
  z.paket(TYP_CTRL, -10);   // wird ignoriert
  z.paket(TYP_MISC, -10);   // wird ignoriert
  Fenster f = z.ende(1050);
  PRUEF(f.t_ms == 1000 && f.dauer_ms == 50 && f.kanal == 6);
  PRUEF(f.n_mgmt == 1 && f.n_data == 2);
  PRUEF(f.rssi_mittel == -50);              // (-60-40-50)/3
  PRUEF(f.rssi_max == -40);
  NAHE(rate(f), 60.0, 1e-3);                // 3 Pakete in 50 ms

  z.start(2000, 1);
  Fenster leer = z.ende(2050);
  PRUEF(leer.n_mgmt == 0 && leer.n_data == 0);
  PRUEF(leer.rssi_mittel == RSSI_LEER && leer.rssi_max == RSSI_LEER);

  // Überlauf der Zeit (millis() nach ca. 49 Tagen)
  z.start(0xFFFFFFF0u, 11);
  Fenster ue = z.ende(0x00000020u);
  PRUEF(ue.dauer_ms == 0x30);
}

static void test_batch() {
  Fenster f[3] = {
    {100, 50, 1, 3, 7, -55, -41},
    {150, 50, 6, 0, 0, RSSI_LEER, RSSI_LEER},
    {0xFFFFFFFFu, 65535, 13, 65535, 1, -128, 127},
  };
  uint8_t buf[250];
  size_t n = packen(f, 3, 0xA1B2C3D4u, 999, buf, sizeof buf);
  PRUEF(n == KOPF_BYTES + 3 * FENSTER_BYTES);
  Kopf k{};
  Fenster g[MAX_FENSTER];
  PRUEF(entpacken(buf, n, k, g, MAX_FENSTER));
  PRUEF(k.anzahl == 3 && k.seq == 0xA1B2C3D4u && k.t_send_ms == 999);
  for (int i = 0; i < 3; i++) {
    PRUEF(g[i].t_ms == f[i].t_ms && g[i].dauer_ms == f[i].dauer_ms && g[i].kanal == f[i].kanal);
    PRUEF(g[i].n_mgmt == f[i].n_mgmt && g[i].n_data == f[i].n_data);
    PRUEF(g[i].rssi_mittel == f[i].rssi_mittel && g[i].rssi_max == f[i].rssi_max);
  }
  // volle Größe passt in ESP-NOW (250 Byte)
  Fenster voll[MAX_FENSTER];
  for (auto& x : voll) x = f[0];
  PRUEF(packen(voll, MAX_FENSTER, 1, 1, buf, 250) <= 250);
  PRUEF(packen(voll, MAX_FENSTER + 1, 1, 1, buf, 250) == 0);
  // kaputte Daten werden abgelehnt
  PRUEF(!entpacken(buf, 5, k, g, MAX_FENSTER));
  n = packen(f, 1, 1, 1, buf, sizeof buf);
  PRUEF(!entpacken(buf, n - 1, k, g, MAX_FENSTER));        // zu kurz
  buf[0] = 'X';
  PRUEF(!entpacken(buf, n, k, g, MAX_FENSTER));            // falsche Kennung
  buf[0] = 'F'; buf[KOPF_BYTES + 6] = 0;                    // Kanal 0
  PRUEF(!entpacken(buf, n, k, g, MAX_FENSTER));
  buf[KOPF_BYTES + 6] = 6; buf[2] = 9;                      // falsche Version
  PRUEF(!entpacken(buf, n, k, g, MAX_FENSTER));
}

static void test_datenschutz() {
  // Das Fenster darf keine Adressen oder Inhalte tragen: 7 Felder, nur Zahlen.
  PRUEF(sizeof(Fenster) <= 16);
  PRUEF(FENSTER_BYTES == 13);
  PRUEF(std::is_trivially_copyable<Fenster>::value);
}

static void test_zeitsync() {
  ZeitSync s;
  PRUEF(!s.bereit());
  // Empfängeruhr = Senderuhr + 5000, Funkverzögerung 1…9 ms
  int verz[] = {7, 3, 9, 1, 5, 8};
  for (int i = 0; i < 6; i++) s.batch(1000 + i * 500, 1000 + i * 500 + 5000 + verz[i]);
  PRUEF(s.bereit());
  PRUEF(s.versatz() == 5001);
  PRUEF(s.zuEmpfaenger(2000) == 7001);
  // negativer Versatz und Überlauf
  ZeitSync u;
  u.batch(0xFFFFFF00u, 0x00000010u);   // Empfänger ist 0x110 voraus
  PRUEF(u.versatz() == 0x110);
  ZeitSync v;
  v.batch(10000, 4000);
  PRUEF(v.versatz() == -6000);
  PRUEF(v.zuEmpfaenger(10500) == 4500);
  // nach N Werten fällt ein alter Minimalwert heraus
  ZeitSync w;
  w.batch(0, 100);
  for (int i = 0; i < ZeitSync::N; i++) w.batch(0, 200);
  PRUEF(w.versatz() == 200);
}

static void test_winkel() {
  NAHE(norm360(-10), 350, 1e-4);
  NAHE(norm360(725), 5, 1e-4);
  NAHE(diff180(350, 10), 20, 1e-4);
  NAHE(diff180(10, 350), -20, 1e-4);
  NAHE(diff180(0, 180), 180, 1e-4);

  LageHistorie h;
  Lage l;
  PRUEF(!h.lage_bei(0, l));
  h.eintragen(1000, 350, NAN);
  h.eintragen(1100, 10, NAN);           // über 0° hinweg
  PRUEF(h.lage_bei(1050, l));
  NAHE(l.az, 0, 1e-3);
  PRUEF(std::isnan(l.el));
  PRUEF(h.lage_bei(1100, l));
  NAHE(l.az, 10, 1e-3);
  PRUEF(h.lage_bei(1150, l));           // kurz nach dem letzten Eintrag
  NAHE(l.az, 10, 1e-3);
  PRUEF(!h.lage_bei(1100 + LageHistorie::MAX_VORLAUF_MS + 1, l));
  PRUEF(!h.lage_bei(999, l));           // vor dem Puffer
  PRUEF(h.lage_bei(1000, l));
  NAHE(l.az, 350, 1e-3);

  // mit Höhe (v2)
  LageHistorie h2;
  h2.eintragen(0, 90, 0);
  h2.eintragen(100, 100, 20);
  PRUEF(h2.lage_bei(25, l));
  NAHE(l.az, 92.5, 1e-3);
  NAHE(l.el, 5, 1e-3);

  // Ringpuffer läuft über: älteste Einträge verschwinden
  LageHistorie h3;
  for (int i = 0; i < LageHistorie::N + 10; i++) h3.eintragen(i * 10, (float)i, NAN);
  PRUEF(h3.anzahl() == LageHistorie::N);
  PRUEF(!h3.lage_bei(50, l));
  PRUEF(h3.lage_bei((LageHistorie::N + 9) * 10 - 5, l));
  NAHE(l.az, norm360(LageHistorie::N + 8.5f), 1e-3);
}

static void test_karte() {
  PRUEF(Karte::azIndex(0) == 0);
  PRUEF(Karte::azIndex(4.99f) == 0);
  PRUEF(Karte::azIndex(5) == 1);
  PRUEF(Karte::azIndex(359.9f) == 71);
  PRUEF(Karte::azIndex(-1) == 71);
  PRUEF(Karte::elIndex(NAN) == -1);
  PRUEF(Karte::elIndex(-10) == 0);
  PRUEF(Karte::elIndex(-11) == -1);
  PRUEF(Karte::elIndex(59.9f) == 6);
  PRUEF(Karte::elIndex(60) == -1);

  Karte k;
  Fenster f{0, 100, 6, 5, 5, -50, -40};      // 100 Pakete/s
  k.messung(f, Lage{0, 42, NAN}, 1234);
  const Karte::Zelle& z = k.az(Karte::azIndex(42));
  PRUEF(z.gemessen);
  NAHE(z.rate, 100, 1e-3);
  NAHE(z.rssi, -50, 1e-3);
  PRUEF(z.t_letzt == 1234);
  PRUEF(!k.azel(Karte::azIndex(42), 0).gemessen);   // ohne Höhe keine 3D-Zelle
  PRUEF(k.kanal(6).gemessen);
  // Glättung
  Fenster g{0, 100, 6, 0, 0, RSSI_LEER, RSSI_LEER};
  k.messung(g, Lage{0, 42, NAN}, 1300);
  NAHE(k.az(Karte::azIndex(42)).rate, 100 * (1 - Karte::ALPHA), 1e-3);
  NAHE(k.az(Karte::azIndex(42)).rssi, -50, 1e-3);    // leeres Fenster ändert RSSI nicht
  // mit Höhe
  k.messung(f, Lage{0, 200, 15}, 1400);
  PRUEF(k.azel(Karte::azIndex(200), Karte::elIndex(15)).gemessen);
  // ohne Richtung: nur Kanal
  Karte k2;
  Fenster h{0, 50, 11, 1, 0, -70, -70};
  k2.nurKanal(h, 5);
  PRUEF(k2.kanal(11).gemessen);
  NAHE(k2.kanal(11).rate, 20, 1e-3);
  bool irgendeinAz = false;
  for (int i = 0; i < Karte::AZ; i++) irgendeinAz |= k2.az(i).gemessen;
  PRUEF(!irgendeinAz);
}

int main() {
  test_zaehler();
  test_batch();
  test_datenschutz();
  test_zeitsync();
  test_winkel();
  test_karte();
  std::printf("%d Prüfungen, %d Fehler\n", tests, fehler);
  return fehler ? 1 : 0;
}
