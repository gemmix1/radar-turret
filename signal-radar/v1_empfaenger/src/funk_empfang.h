// Signal-Radar – Empfangsteil für das Haupt-ESP32 (v1)
//
// In die v1-Haupt-Firmware übernehmen (Datei + lib/funk_logik), dann:
//   setup():   nach WiFi.softAP(…, kanal 1)          → funkEmpfangStarten();
//   Radar:     bei jedem Schritt der Antenne          → funkLage(millis(), weltwinkel, NAN);
//              (weltwinkel = Pan-Winkel + Radarwinkel, wie im Turret)
//   Kamera:    bei Änderung von Pan/Tilt              → funkBlick(pan, tilt);
//   loop():    etwa 1× pro Sekunde                    → if (funkLoop()) { String s; funkJson(s); ws.textAll(s); }
//
// Empfangen wird nur das Zählergebnis des Sniffers (keine Adressen, keine Inhalte).
#pragma once
#include <Arduino.h>
#include <esp_now.h>
#include <esp_arduino_version.h>
#include "funk_logik.h"

// Optional: nur Batches dieses Sniffers annehmen. Der Sniffer gibt seine MAC beim Start
// auf USB aus. Alles 0 = jeden Sniffer annehmen.
#ifndef FUNK_SNIFFER_MAC
#define FUNK_SNIFFER_MAC {0, 0, 0, 0, 0, 0}
#endif

namespace funkempfang {

struct Eingang {
  uint8_t  daten[250];
  uint8_t  len;
  uint32_t t_empf;
};

// Neue Fenster seit dem letzten funkJson() – für die Aufzeichnung im Browser
struct Neu {
  uint32_t t;        // Fenstermitte, Uhr des Haupt-ESP32
  funk::Fenster f;
  float az, el;      // NAN = unbekannt
};

static QueueHandle_t       schlange = nullptr;
static funk::ZeitSync      zeit;
static funk::LageHistorie  lagen;
static funk::Karte         karte;
static Neu                 neu[48];
static uint8_t             n_neu = 0;
static uint32_t            batches = 0, verloren = 0, abgelehnt = 0, letzte_seq = 0;
static bool                seq_gueltig = false;
static float               blick_pan = NAN, blick_tilt = NAN;
static const uint8_t       erlaubt[6] = FUNK_SNIFFER_MAC;

static bool absenderOk(const uint8_t* mac) {
  bool alle = true;
  for (int i = 0; i < 6; i++) alle &= (erlaubt[i] == 0);
  return alle || memcmp(mac, erlaubt, 6) == 0;
}

static void ablegen(const uint8_t* mac, const uint8_t* d, int len) {
  if (len <= 0 || len > 250 || !absenderOk(mac)) return;
  Eingang e;
  memcpy(e.daten, d, len);
  e.len = (uint8_t)len;
  e.t_empf = millis();
  xQueueSend(schlange, &e, 0);   // Callback läuft im WLAN-Task; bei voller Schlange verwerfen
}

#if ESP_ARDUINO_VERSION_MAJOR >= 3
static void beiEmpfang(const esp_now_recv_info_t* info, const uint8_t* d, int len) { ablegen(info->src_addr, d, len); }
#else
static void beiEmpfang(const uint8_t* mac, const uint8_t* d, int len) { ablegen(mac, d, len); }
#endif

}  // namespace funkempfang

// ------------------------------------------------------------ öffentliche Funktionen

inline bool funkEmpfangStarten() {
  using namespace funkempfang;
  schlange = xQueueCreate(8, sizeof(Eingang));
  if (!schlange) return false;
  if (esp_now_init() != ESP_OK) return false;
  return esp_now_register_recv_cb(beiEmpfang) == ESP_OK;
}

// Weltwinkel der Sniffer-Antenne (Grad) und Höhenwinkel (v1: NAN)
inline void funkLage(uint32_t t_ms, float az, float el) { funkempfang::lagen.eintragen(t_ms, az, el); }

// Blickrichtung der Kamera, damit die Oberfläche das Kamerabild überlagern kann
inline void funkBlick(float pan, float tilt) { funkempfang::blick_pan = pan; funkempfang::blick_tilt = tilt; }

// Verarbeitet empfangene Batches. true = es gibt Neues für funkJson().
inline bool funkLoop() {
  using namespace funkempfang;
  bool neu_da = false;
  Eingang e;
  funk::Kopf k;
  funk::Fenster f[funk::MAX_FENSTER];
  while (schlange && xQueueReceive(schlange, &e, 0) == pdTRUE) {
    if (!funk::entpacken(e.daten, e.len, k, f, funk::MAX_FENSTER)) { abgelehnt++; continue; }
    if (seq_gueltig && k.seq != letzte_seq + 1) verloren += (k.seq - letzte_seq - 1);
    letzte_seq = k.seq;
    seq_gueltig = true;
    batches++;
    zeit.batch(k.t_send_ms, e.t_empf);
    for (uint8_t i = 0; i < k.anzahl; i++) {
      uint32_t t = zeit.zuEmpfaenger(f[i].t_ms + f[i].dauer_ms / 2);
      funk::Lage l;
      bool richtung = lagen.lage_bei(t, l);
      if (richtung) karte.messung(f[i], l, e.t_empf);
      else karte.nurKanal(f[i], e.t_empf);
      if (n_neu < sizeof(neu) / sizeof(neu[0])) neu[n_neu++] = Neu{t, f[i], richtung ? l.az : NAN, richtung ? l.el : NAN};
    }
    neu_da = true;
  }
  return neu_da;
}

namespace funkempfang {
static void zahl(String& s, float v, int nachkomma = 0) {
  if (isnan(v)) s += "null";
  else s += String(v, (unsigned int)nachkomma);
}
static void zelle(String& rate, String& rssi, String& alter, const funk::Karte::Zelle& z, uint32_t jetzt) {
  if (!z.gemessen) { rate += "null"; rssi += "null"; alter += "null"; return; }
  zahl(rate, z.rate);
  zahl(rssi, z.rssi);
  alter += String((jetzt - z.t_letzt) / 1000);
}
}  // namespace funkempfang

// JSON für die Oberfläche:
// {"type":"funk","t":…, "az":[72 Pakete/s], "rs":[72 dBm], "alt":[72 s],
//  "el":[[72×7 Pakete/s]] oder null, "kanal":[13], "kr":[13], "blick":[pan,tilt] oder null,
//  "f":[[t,kanal,az,el,mgmt,data,rssi_mittel,rssi_max,dauer],…], "stat":{…}}
inline void funkJson(String& s) {
  using namespace funkempfang;
  const uint32_t jetzt = millis();
  String a, r, al;
  a.reserve(500); r.reserve(400); al.reserve(300);
  for (int i = 0; i < funk::Karte::AZ; i++) {
    if (i) { a += ','; r += ','; al += ','; }
    zelle(a, r, al, karte.az(i), jetzt);
  }
  s.reserve(2600);
  s = "{\"type\":\"funk\",\"t\":";
  s += jetzt;
  s += ",\"az\":[" + a + "],\"rs\":[" + r + "],\"alt\":[" + al + "]";

  // Höhe nur, wenn schon eine 3D-Zelle gemessen wurde (v1 normalerweise nie)
  bool mit_el = false;
  for (int i = 0; i < funk::Karte::AZ && !mit_el; i++)
    for (int e = 0; e < funk::Karte::EL; e++) mit_el |= karte.azel(i, e).gemessen;
  if (mit_el) {
    s += ",\"el\":[";
    for (int e = 0; e < funk::Karte::EL; e++) {
      s += e ? ",[" : "[";
      for (int i = 0; i < funk::Karte::AZ; i++) {
        if (i) s += ',';
        const auto& z = karte.azel(i, e);
        if (z.gemessen) zahl(s, z.rate); else s += "null";
      }
      s += ']';
    }
    s += ']';
  } else {
    s += ",\"el\":null";
  }

  String kr, kk, ka;
  for (int k = 1; k <= funk::KANAL_MAX; k++) {
    if (k > 1) { kr += ','; kk += ','; ka += ','; }
    zelle(kr, kk, ka, karte.kanal(k), jetzt);
  }
  s += ",\"kanal\":[" + kr + "],\"kr\":[" + kk + "]";

  s += ",\"blick\":";
  if (isnan(blick_pan)) s += "null";
  else { s += '['; zahl(s, blick_pan, 1); s += ','; zahl(s, blick_tilt, 1); s += ']'; }

  s += ",\"f\":[";
  for (uint8_t i = 0; i < n_neu; i++) {
    const Neu& n = neu[i];
    if (i) s += ',';
    s += '['; s += (unsigned long)n.t; s += ','; s += (int)n.f.kanal; s += ',';
    zahl(s, n.az, 1); s += ','; zahl(s, n.el, 1); s += ',';
    s += (unsigned)n.f.n_mgmt; s += ','; s += (unsigned)n.f.n_data; s += ',';
    if (n.f.rssi_mittel == funk::RSSI_LEER) s += "null,null";
    else { s += (int)n.f.rssi_mittel; s += ','; s += (int)n.f.rssi_max; }
    s += ','; s += (unsigned)n.f.dauer_ms; s += ']';
  }
  n_neu = 0;
  s += "],\"stat\":{\"batches\":";
  s += batches;
  s += ",\"verloren\":"; s += verloren;
  s += ",\"abgelehnt\":"; s += abgelehnt;
  s += ",\"sync\":"; s += zeit.bereit() ? "true" : "false";
  s += ",\"richtung\":"; s += lagen.anzahl() ? "true" : "false";
  s += "}}";
}
