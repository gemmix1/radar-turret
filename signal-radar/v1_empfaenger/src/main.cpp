// Signal-Radar – Test-Empfänger für v1 (beliebiges ESP32-Board, z. B. das D1 R32)
//
// Zum Ausprobieren OHNE Turret: eigener Access-Point „FUNKTEST“, Oberfläche unter
// http://192.168.4.1 . Die Richtung der Sniffer-Antenne stellt man in der Oberfläche
// von Hand ein (Antenne drehen, Winkel nachstellen). Im fertigen Turret übernimmt
// die Haupt-Firmware funk_empfang.h und liefert den echten Radarwinkel.
//
// Hochladen:  pio run -t upload   und   pio run -t uploadfs   (Oberfläche aus ../web)
#include <Arduino.h>
#include <WiFi.h>
#include <LittleFS.h>
#include <AsyncTCP.h>
#include <ESPAsyncWebServer.h>
#include "funk_empfang.h"

static const char*   AP_NAME   = "FUNKTEST";
static const char*   AP_PASS   = "funk1234";   // mind. 8 Zeichen
static const uint8_t AP_KANAL  = 1;            // muss AP_KANAL im Sniffer entsprechen
static const uint16_t SENDE_MS = 1000;

static AsyncWebServer server(80);
static AsyncWebSocket ws("/ws");
static float hand_az = 0;                      // von der Oberfläche eingestellt
static uint32_t t_lage = 0, t_senden = 0;

// Erwartet {"type":"funkwinkel","az":123.4} – alles andere wird ignoriert
static void beiNachricht(AsyncWebSocketClient*, uint8_t* daten, size_t len) {
  char text[96];
  if (len >= sizeof text) return;
  memcpy(text, daten, len);
  text[len] = 0;
  if (!strstr(text, "\"funkwinkel\"")) return;
  const char* p = strstr(text, "\"az\":");
  if (!p) return;
  float w = atof(p + 5);
  if (w >= -360 && w <= 720) {
    hand_az = funk::norm360(w);
    funkBlick(hand_az, 0);
  }
}

static void wsEreignis(AsyncWebSocket*, AsyncWebSocketClient* c, AwsEventType typ, void* arg, uint8_t* d, size_t len) {
  if (typ != WS_EVT_DATA) return;
  AwsFrameInfo* info = static_cast<AwsFrameInfo*>(arg);
  if (info->final && info->index == 0 && info->len == len && info->opcode == WS_TEXT) beiNachricht(c, d, len);
}

void setup() {
  Serial.begin(115200);
  WiFi.mode(WIFI_AP);
  WiFi.softAP(AP_NAME, AP_PASS, AP_KANAL);
  Serial.printf("AP %s auf Kanal %u, IP %s\n", AP_NAME, AP_KANAL, WiFi.softAPIP().toString().c_str());

  if (!funkEmpfangStarten()) Serial.println("ESP-NOW-Empfang startet nicht!");
  if (!LittleFS.begin(true)) Serial.println("LittleFS fehlt – pio run -t uploadfs ausführen");

  ws.onEvent(wsEreignis);
  server.addHandler(&ws);
  server.serveStatic("/", LittleFS, "/").setDefaultFile("funk_overlay.html");
  server.begin();
  funkBlick(0, 0);
}

void loop() {
  const uint32_t jetzt = millis();
  if (jetzt - t_lage >= 20) {                  // Lage 50× pro Sekunde eintragen
    t_lage = jetzt;
    funkLage(jetzt, hand_az, NAN);
  }
  if (jetzt - t_senden >= SENDE_MS) {
    t_senden = jetzt;
    if (funkLoop() && ws.count()) {
      String s;
      funkJson(s);
      ws.textAll(s);
    }
    ws.cleanupClients(3);
  }
}
