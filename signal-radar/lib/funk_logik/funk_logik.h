// Signal-Radar – gemeinsame Rechenlogik (Sniffer, v1-Empfänger, Host-Tests)
//
// Grundsatz: Es wird nur gezählt und gemessen, NICHT dekodiert.
// Ein Fenster enthält nur Zeit, Kanal, Anzahl Pakete je Typ und Signalstärke.
// Es gibt bewusst kein Feld für MAC-Adressen, SSIDs oder Nutzdaten.
//
// Reine C++-Datei ohne Arduino-Abhängigkeit, damit sie auf dem PC testbar ist.
#pragma once
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <math.h>

namespace funk {

// ---------------------------------------------------------------- Konstanten
static const int8_t   RSSI_LEER       = -128;  // Fenster ohne Pakete
static const uint8_t  BATCH_VERSION   = 1;
static const size_t   KOPF_BYTES      = 12;    // 'F','R', Version, Anzahl, Seq(4), t_send(4)
static const size_t   FENSTER_BYTES   = 13;    // siehe packen()
static const uint8_t  MAX_FENSTER     = 16;    // 12 + 16*13 = 220 Byte < 250 (ESP-NOW-Grenze)
static const uint8_t  KANAL_MAX       = 13;    // 2,4-GHz-Kanäle 1…13 (Europa)

// Pakettypen wie wifi_promiscuous_pkt_type_t im ESP-IDF (Wert kommt vom Treiber,
// der Inhalt des Pakets wird dafür nicht gelesen)
enum PaketTyp : uint8_t { TYP_MGMT = 0, TYP_CTRL = 1, TYP_DATA = 2, TYP_MISC = 3 };

// ---------------------------------------------------------------- Fenster
struct Fenster {
  uint32_t t_ms;        // Fensterbeginn (Uhr des Senders)
  uint16_t dauer_ms;
  uint8_t  kanal;       // 1…13
  uint16_t n_mgmt;      // Verwaltungspakete (z. B. Beacons von Routern)
  uint16_t n_data;      // Datenpakete (eigentlicher Verkehr)
  int8_t   rssi_mittel; // dBm, arithmetisches Mittel; RSSI_LEER = keine Pakete
  int8_t   rssi_max;    // dBm
};

inline uint32_t pakete(const Fenster& f) { return (uint32_t)f.n_mgmt + f.n_data; }

// Pakete pro Sekunde in einem Fenster
inline float rate(const Fenster& f) {
  return f.dauer_ms ? pakete(f) * 1000.0f / f.dauer_ms : 0.0f;
}

// ---------------------------------------------------------------- Zähler
// Sammelt die Pakete eines Fensters. paket() wird im WLAN-Callback aufgerufen
// (dort mit Sperre schützen), start()/ende() in der Hauptschleife.
class Zaehler {
 public:
  void start(uint32_t t_ms, uint8_t kanal) {
    f_ = Fenster{t_ms, 0, kanal, 0, 0, RSSI_LEER, RSSI_LEER};
    summe_ = 0;
    n_rssi_ = 0;
  }
  void paket(uint8_t typ, int8_t rssi) {
    if (typ == TYP_MGMT) { if (f_.n_mgmt < 0xFFFF) f_.n_mgmt++; }
    else if (typ == TYP_DATA) { if (f_.n_data < 0xFFFF) f_.n_data++; }
    else return;  // CTRL/MISC werden nicht gezählt
    summe_ += rssi;
    n_rssi_++;
    if (f_.rssi_max == RSSI_LEER || rssi > f_.rssi_max) f_.rssi_max = rssi;
  }
  Fenster ende(uint32_t t_ms) {
    Fenster r = f_;
    uint32_t d = t_ms - f_.t_ms;
    r.dauer_ms = d > 0xFFFF ? 0xFFFF : (uint16_t)d;
    if (n_rssi_) r.rssi_mittel = (int8_t)lroundf((float)summe_ / (float)n_rssi_);
    return r;
  }
 private:
  Fenster f_{};
  int32_t summe_ = 0;
  uint32_t n_rssi_ = 0;
};

// ---------------------------------------------------------------- Batch (Funkformat)
// Little Endian. Kopf: 'F','R', Version, Anzahl, Seq (u32), t_send (u32)
// Fenster: t (u32), dauer (u16), kanal (u8), n_mgmt (u16), n_data (u16), rssi_mittel (i8), rssi_max (i8)
struct Kopf {
  uint8_t  version;
  uint8_t  anzahl;
  uint32_t seq;
  uint32_t t_send_ms;
};

inline void schreib16(uint8_t* p, uint16_t v) { p[0] = v & 0xFF; p[1] = v >> 8; }
inline void schreib32(uint8_t* p, uint32_t v) { for (int i = 0; i < 4; i++) p[i] = (v >> (8 * i)) & 0xFF; }
inline uint16_t lies16(const uint8_t* p) { return (uint16_t)(p[0] | (p[1] << 8)); }
inline uint32_t lies32(const uint8_t* p) {
  return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

// Gibt die Anzahl geschriebener Bytes zurück (0 bei Fehler)
inline size_t packen(const Fenster* f, uint8_t n, uint32_t seq, uint32_t t_send,
                     uint8_t* buf, size_t kap) {
  if (n > MAX_FENSTER) return 0;
  size_t len = KOPF_BYTES + (size_t)n * FENSTER_BYTES;
  if (len > kap) return 0;
  buf[0] = 'F'; buf[1] = 'R'; buf[2] = BATCH_VERSION; buf[3] = n;
  schreib32(buf + 4, seq);
  schreib32(buf + 8, t_send);
  uint8_t* p = buf + KOPF_BYTES;
  for (uint8_t i = 0; i < n; i++, p += FENSTER_BYTES) {
    schreib32(p, f[i].t_ms);
    schreib16(p + 4, f[i].dauer_ms);
    p[6] = f[i].kanal;
    schreib16(p + 7, f[i].n_mgmt);
    schreib16(p + 9, f[i].n_data);
    p[11] = (uint8_t)f[i].rssi_mittel;
    p[12] = (uint8_t)f[i].rssi_max;
  }
  return len;
}

// Prüft Länge, Kennung und Version; schreibt höchstens max_n Fenster
inline bool entpacken(const uint8_t* buf, size_t len, Kopf& k, Fenster* out, uint8_t max_n) {
  if (len < KOPF_BYTES || buf[0] != 'F' || buf[1] != 'R' || buf[2] != BATCH_VERSION) return false;
  k.version = buf[2];
  k.anzahl = buf[3];
  k.seq = lies32(buf + 4);
  k.t_send_ms = lies32(buf + 8);
  if (k.anzahl > MAX_FENSTER || k.anzahl > max_n) return false;
  if (len != KOPF_BYTES + (size_t)k.anzahl * FENSTER_BYTES) return false;
  const uint8_t* p = buf + KOPF_BYTES;
  for (uint8_t i = 0; i < k.anzahl; i++, p += FENSTER_BYTES) {
    out[i].t_ms = lies32(p);
    out[i].dauer_ms = lies16(p + 4);
    out[i].kanal = p[6];
    out[i].n_mgmt = lies16(p + 7);
    out[i].n_data = lies16(p + 9);
    out[i].rssi_mittel = (int8_t)p[11];
    out[i].rssi_max = (int8_t)p[12];
    if (out[i].kanal < 1 || out[i].kanal > KANAL_MAX) return false;
  }
  return true;
}

// ---------------------------------------------------------------- Zeitabgleich
// Versatz = Empfängeruhr − Senderuhr. Funkverzögerung ist nur positiv, deshalb
// gilt der kleinste Versatz der letzten N Batches als bester Schätzwert.
class ZeitSync {
 public:
  static const int N = 16;
  void batch(uint32_t t_send_sender, uint32_t t_empf_empfaenger) {
    int32_t v = (int32_t)(t_empf_empfaenger - t_send_sender);  // überlaufsicher
    werte_[pos_] = v;
    pos_ = (pos_ + 1) % N;
    if (anzahl_ < N) anzahl_++;
  }
  bool bereit() const { return anzahl_ > 0; }
  int32_t versatz() const {
    int32_t m = werte_[0];
    for (int i = 1; i < anzahl_; i++) if (werte_[i] < m) m = werte_[i];
    return m;
  }
  uint32_t zuEmpfaenger(uint32_t t_sender) const { return t_sender + (uint32_t)versatz(); }
 private:
  int32_t werte_[N] = {0};
  int pos_ = 0;
  int anzahl_ = 0;
};

// ---------------------------------------------------------------- Winkel
// Winkel auf 0 … <360 bringen
inline float norm360(float w) {
  w = fmodf(w, 360.0f);
  if (w < 0) w += 360.0f;
  return w;
}
// Kürzeste Differenz b − a im Bereich −180 … +180
inline float diff180(float a, float b) {
  float d = norm360(b - a);
  return d > 180.0f ? d - 360.0f : d;
}

struct Lage {
  uint32_t t_ms;
  float az;    // Weltwinkel der Antenne, 0 … <360 (v1: Pan + Radar)
  float el;    // Höhenwinkel; NAN = unbekannt (v1)
};

// Ringpuffer der Antennenlage. eintragen() bei jeder Winkeländerung,
// lage_bei() liefert die interpolierte Lage zu einem Zeitpunkt.
class LageHistorie {
 public:
  static const int N = 256;
  void eintragen(uint32_t t_ms, float az, float el) {
    p_[kopf_] = Lage{t_ms, norm360(az), el};
    kopf_ = (kopf_ + 1) % N;
    if (anzahl_ < N) anzahl_++;
  }
  int anzahl() const { return anzahl_; }
  // false, wenn t außerhalb der gespeicherten Zeit liegt
  bool lage_bei(uint32_t t_ms, Lage& out) const {
    if (anzahl_ == 0) return false;
    // vom neuesten zum ältesten suchen
    for (int i = 0; i < anzahl_; i++) {
      const Lage& b = at(i);                     // neuer
      if ((int32_t)(t_ms - b.t_ms) >= 0) {
        if (i == 0) {                             // neuer als alles: nur kurz extrapolieren
          if ((int32_t)(t_ms - b.t_ms) > MAX_VORLAUF_MS) return false;
          out = b; out.t_ms = t_ms;
          return true;
        }
        const Lage& n = at(i - 1);                // nächstneuer Eintrag
        uint32_t span = n.t_ms - b.t_ms;
        float a = span ? (float)(t_ms - b.t_ms) / (float)span : 0.0f;
        out.t_ms = t_ms;
        out.az = norm360(b.az + a * diff180(b.az, n.az));
        out.el = (isnan(b.el) || isnan(n.el)) ? NAN : b.el + a * (n.el - b.el);
        return true;
      }
    }
    return false;                                 // älter als der Puffer
  }
  static const int32_t MAX_VORLAUF_MS = 200;
 private:
  const Lage& at(int i) const { return p_[(kopf_ - 1 - i + N) % N]; }  // 0 = neuester
  Lage p_[N]{};
  int kopf_ = 0;
  int anzahl_ = 0;
};

// ---------------------------------------------------------------- Karte
// Aktivität je Richtung (Azimut 5°-Sektoren, Höhe 10°-Ringe −10 … +60°)
// und je Kanal. Gleitender Mittelwert, damit das Bild ruhig bleibt.
class Karte {
 public:
  static const int AZ = 72;            // 5°
  static const int EL = 7;             // −10…0, 0…10, …, 50…60
  static constexpr float EL_MIN = -10.0f;
  static constexpr float EL_SCHRITT = 10.0f;
  static constexpr float ALPHA = 0.3f; // Glättung je Messung

  struct Zelle {
    float rate = 0;         // Pakete/s
    float rssi = NAN;       // dBm (Mittel)
    uint32_t t_letzt = 0;   // letzte Messung (Empfängeruhr)
    bool gemessen = false;
  };

  static int azIndex(float az) { return (int)(norm360(az) / (360.0f / AZ)) % AZ; }
  static int elIndex(float el) {
    if (isnan(el)) return -1;
    int i = (int)floorf((el - EL_MIN) / EL_SCHRITT);
    return (i < 0 || i >= EL) ? -1 : i;
  }

  void messung(const Fenster& f, const Lage& l, uint32_t t_empf) {
    float r = rate(f);
    int8_t rs = f.rssi_mittel;
    aktual(az_[azIndex(l.az)], r, rs, t_empf);
    int e = elIndex(l.el);
    if (e >= 0) aktual(azel_[azIndex(l.az)][e], r, rs, t_empf);
    if (f.kanal >= 1 && f.kanal <= KANAL_MAX) aktual(kanal_[f.kanal - 1], r, rs, t_empf);
  }
  // Wenn die Antennenrichtung (noch) unbekannt ist: nur die Kanalstatistik führen
  void nurKanal(const Fenster& f, uint32_t t_empf) {
    if (f.kanal >= 1 && f.kanal <= KANAL_MAX) aktual(kanal_[f.kanal - 1], rate(f), f.rssi_mittel, t_empf);
  }
  const Zelle& az(int i) const { return az_[i]; }
  const Zelle& azel(int i, int e) const { return azel_[i][e]; }
  const Zelle& kanal(int k) const { return kanal_[k - 1]; }  // k = 1…13

 private:
  static void aktual(Zelle& z, float r, int8_t rs, uint32_t t) {
    if (!z.gemessen) { z.rate = r; z.gemessen = true; }
    else z.rate += ALPHA * (r - z.rate);
    if (rs != RSSI_LEER) z.rssi = isnan(z.rssi) ? rs : z.rssi + ALPHA * (rs - z.rssi);
    z.t_letzt = t;
  }
  Zelle az_[AZ];
  Zelle azel_[AZ][EL];
  Zelle kanal_[KANAL_MAX];
};

}  // namespace funk
