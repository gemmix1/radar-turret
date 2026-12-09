// Signal-Radar – Sniffer-Firmware (Seeed XIAO ESP32-C3 mit 2,4-GHz-Richtantenne)
//
// Aufgabe: Funkverkehr im 2,4-GHz-Band ZÄHLEN, nicht dekodieren.
// Pro Fenster (50 ms) auf einem Kanal: Anzahl Verwaltungs- und Datenpakete,
// mittlere und maximale Signalstärke. Paketinhalt, MAC-Adressen und SSIDs
// werden nie gelesen oder gespeichert (der Callback greift nur auf rx_ctrl.rssi zu).
//
// Modus 1 (v1): Ergebnisse per ESP-NOW (Rundruf) an das Haupt-ESP32 auf dessen AP-Kanal.
// Modus 2 (v2): Ergebnisse als JSON-Zeilen über USB an den Pi Zero (Turm 3).
// Umschalten in platformio.ini (env:v1 / env:v2).
#include <Arduino.h>
#include <WiFi.h>
#include <esp_wifi.h>
#include <esp_now.h>
#include "funk_logik.h"

#ifndef FUNK_MODUS
#define FUNK_MODUS 1
#endif

// ------------------------------------------------------------ Einstellungen
static const uint8_t  KANAELE[]     = {1, 6, 11};  // Hauptkanäle (überlappungsfrei); alle: 1…13
static const uint8_t  N_KANAELE     = sizeof(KANAELE);
static const uint16_t FENSTER_MS    = 50;          // Messzeit je Kanal
static const uint16_t SENDE_MS      = 500;         // Zusammenfassung senden alle …
static const uint8_t  AP_KANAL      = 1;           // v1: Kanal des Turret-Access-Points (muss passen!)
static const uint16_t INFO_MS       = 2000;        // Statuszeile auf USB (nur Modus 1)

// ------------------------------------------------------------ Zustand
static portMUX_TYPE sperre = portMUX_INITIALIZER_UNLOCKED;
static funk::Zaehler zaehler;                       // wird im WLAN-Callback beschrieben
static funk::Fenster puffer[funk::MAX_FENSTER];
static uint8_t  n_puffer = 0;
static uint8_t  kanal_idx = 0;
static uint32_t t_fenster = 0, t_senden = 0, t_info = 0;
static uint32_t seq = 0, verworfen = 0, gesamt_pakete = 0;

// Wird vom WLAN-Treiber für jedes empfangene Paket aufgerufen.
// Es wird NUR der Typ (vom Treiber) und die Signalstärke verwendet.
static void beiPaket(void* buf, wifi_promiscuous_pkt_type_t typ) {
  const wifi_promiscuous_pkt_t* p = static_cast<const wifi_promiscuous_pkt_t*>(buf);
  const int8_t rssi = p->rx_ctrl.rssi;
  portENTER_CRITICAL(&sperre);   // Callback läuft im WLAN-Task, nicht im Interrupt
  zaehler.paket(static_cast<uint8_t>(typ), rssi);
  portEXIT_CRITICAL(&sperre);
}

static void kanalSetzen(uint8_t k) { esp_wifi_set_channel(k, WIFI_SECOND_CHAN_NONE); }

static void fensterStarten(uint32_t t) {
  portENTER_CRITICAL(&sperre);
  zaehler.start(t, KANAELE[kanal_idx]);
  portEXIT_CRITICAL(&sperre);
  t_fenster = t;
}

static void fensterBeenden(uint32_t t) {
  portENTER_CRITICAL(&sperre);
  funk::Fenster f = zaehler.ende(t);
  portEXIT_CRITICAL(&sperre);
  gesamt_pakete += funk::pakete(f);
  if (n_puffer < funk::MAX_FENSTER) puffer[n_puffer++] = f;
  else verworfen++;  // sollte nicht passieren (SENDE_MS / FENSTER_MS < MAX_FENSTER)
}

#if FUNK_MODUS == 1
static const uint8_t RUNDRUF[6] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};

static void sendenEspNow() {
  uint8_t buf[250];
  size_t len = funk::packen(puffer, n_puffer, seq++, millis(), buf, sizeof buf);
  n_puffer = 0;
  if (!len) return;
  kanalSetzen(AP_KANAL);                       // dort hört das Haupt-ESP32
  esp_err_t e = esp_now_send(RUNDRUF, buf, len);
  if (e != ESP_OK) verworfen++;
  delay(3);                                    // Zeit zum Aussenden, bevor der Kanal wechselt
}
#else
static void sendenSeriell() {
  // {"seq":12,"t":123456,"f":[[t,dauer,kanal,mgmt,data,rssi_mittel,rssi_max],…]}
  Serial.printf("{\"seq\":%lu,\"t\":%lu,\"f\":[", (unsigned long)seq++, (unsigned long)millis());
  for (uint8_t i = 0; i < n_puffer; i++) {
    const funk::Fenster& f = puffer[i];
    Serial.printf("%s[%lu,%u,%u,%u,%u,%d,%d]", i ? "," : "", (unsigned long)f.t_ms, f.dauer_ms,
                  f.kanal, f.n_mgmt, f.n_data, f.rssi_mittel, f.rssi_max);
  }
  Serial.print("]}\n");
  n_puffer = 0;
}
#endif

void setup() {
  Serial.begin(115200);
  delay(300);
  WiFi.mode(WIFI_STA);          // nur Empfänger, verbindet sich mit keinem Netz
  WiFi.disconnect();
  esp_wifi_set_ps(WIFI_PS_NONE);

  wifi_promiscuous_filter_t filter = {};
  filter.filter_mask = WIFI_PROMIS_FILTER_MASK_MGMT | WIFI_PROMIS_FILTER_MASK_DATA;
  esp_wifi_set_promiscuous_filter(&filter);
  esp_wifi_set_promiscuous_rx_cb(&beiPaket);
  esp_wifi_set_promiscuous(true);

#if FUNK_MODUS == 1
  if (esp_now_init() != ESP_OK) {
    Serial.println("ESP-NOW startet nicht – Neustart in 2 s");
    delay(2000);
    ESP.restart();
  }
  esp_now_peer_info_t peer = {};
  memcpy(peer.peer_addr, RUNDRUF, 6);
  peer.channel = 0;             // 0 = jeweils aktueller Kanal
  peer.ifidx = WIFI_IF_STA;
  peer.encrypt = false;
  esp_now_add_peer(&peer);
  Serial.printf("Signal-Radar Sniffer v1: Kanäle 1/6/11, Fenster %u ms, Ziel-Kanal %u\n", FENSTER_MS, AP_KANAL);
#endif

  Serial.printf("Sniffer-MAC (fuer FUNK_SNIFFER_MAC im Empfaenger): %s\n", WiFi.macAddress().c_str());
  kanal_idx = 0;
  kanalSetzen(KANAELE[0]);
  t_senden = t_info = millis();
  fensterStarten(millis());
}

void loop() {
  const uint32_t jetzt = millis();
  if (jetzt - t_fenster < FENSTER_MS) return;

  fensterBeenden(jetzt);

  if (jetzt - t_senden >= SENDE_MS && n_puffer) {
    t_senden = jetzt;
#if FUNK_MODUS == 1
    sendenEspNow();
#else
    sendenSeriell();
#endif
  }

  kanal_idx = (kanal_idx + 1) % N_KANAELE;
  kanalSetzen(KANAELE[kanal_idx]);
  fensterStarten(millis());

#if FUNK_MODUS == 1
  if (jetzt - t_info >= INFO_MS) {
    t_info = jetzt;
    Serial.printf("Pakete gesamt %lu, Batches %lu, verworfen %lu\n",
                  (unsigned long)gesamt_pakete, (unsigned long)seq, (unsigned long)verworfen);
  }
#endif
}
