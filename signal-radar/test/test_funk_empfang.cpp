// Host-Test für v1_empfaenger/src/funk_empfang.h (mit Arduino-Ersatz in test/mock)
// Gibt das JSON aus; test_alle.sh prüft es mit Python.
#include "Arduino.h"
#include "funk_empfang.h"

int main() {
  if (!funkEmpfangStarten()) return 2;
  const uint8_t mac[6] = {1, 2, 3, 4, 5, 6};
  // Antenne dreht mit 90°/s ab t = 0 (Empfängeruhr)
  for (uint32_t t = 0; t <= 4000; t += 20) funkLage(t, t * 0.09f, NAN);
  funkBlick(12.5f, -3.0f);
  // Sniffer-Uhr läuft 10000 ms hinter dem Empfänger; 2 Batches à 10 Fenster
  uint32_t seq = 7;
  for (int b = 0; b < 2; b++) {
    funk::Fenster f[10];
    for (int i = 0; i < 10; i++) {
      uint32_t ts = 10000u + 1000u + b * 500u + i * 50u;   // Senderuhr
      uint8_t k = (uint8_t)(i % 3 == 0 ? 1 : i % 3 == 1 ? 6 : 11);
      f[i] = funk::Fenster{ts, 50, k, (uint16_t)(i + 1), (uint16_t)(2 * i), (int8_t)(i == 4 ? funk::RSSI_LEER : -40 - i), (int8_t)(i == 4 ? funk::RSSI_LEER : -35)};
      if (i == 4) { f[i].n_mgmt = 0; f[i].n_data = 0; }
    }
    uint8_t buf[250];
    size_t n = funk::packen(f, 10, seq + (b ? 2 : 0), 10000u + 1500u + b * 500u, buf, sizeof buf);   // seq 7, 9 → 1 verloren
    mock_millis() = 1500 + b * 500 + 2;   // 2 ms Funkverzögerung
    mock_cb()(mac, buf, (int)n);
  }
  uint8_t kaputt[5] = {'F', 'R', 1, 0, 0};
  mock_cb()(mac, kaputt, 5);
  mock_millis() = 2100;
  if (!funkLoop()) return 3;
  String s;
  funkJson(s);
  std::printf("%s\n", s.c_str());
  return 0;
}
