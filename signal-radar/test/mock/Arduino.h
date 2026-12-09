// Minimaler Arduino-Ersatz für Host-Tests (nur was funk_empfang.h braucht)
#pragma once
#include <cstdint>
#include <cstring>
#include <cmath>
#include <string>
#include <deque>
#include <vector>
#include <cstdio>
using std::isnan;

inline uint32_t& mock_millis() { static uint32_t t = 0; return t; }
inline uint32_t millis() { return mock_millis(); }

class String {
 public:
  String() {}
  String(const char* c) : s_(c) {}
  String(float v, unsigned int n) { char b[48]; std::snprintf(b, sizeof b, "%.*f", (int)n, (double)v); s_ = b; }
  String(unsigned long v) { s_ = std::to_string(v); }
  String(uint32_t v, int) = delete;
  void reserve(size_t n) { s_.reserve(n); }
  String& operator=(const char* c) { s_ = c; return *this; }
  String& operator+=(const String& o) { s_ += o.s_; return *this; }
  String& operator+=(const char* c) { s_ += c; return *this; }
  String& operator+=(char c) { s_ += c; return *this; }
  String& operator+=(unsigned char v) { s_ += std::to_string((unsigned)v); return *this; }
  String& operator+=(int v) { s_ += std::to_string(v); return *this; }
  String& operator+=(unsigned v) { s_ += std::to_string(v); return *this; }
  String& operator+=(long v) { s_ += std::to_string(v); return *this; }
  String& operator+=(unsigned long v) { s_ += std::to_string(v); return *this; }
  friend String operator+(const String& a, const String& b) { String r = a; r += b; return r; }
  friend String operator+(const String& a, const char* b) { String r = a; r += b; return r; }
  friend String operator+(const char* a, const String& b) { String r(a); r += b; return r; }
  const char* c_str() const { return s_.c_str(); }
 private:
  std::string s_;
};

// FreeRTOS-Schlange
typedef void* QueueHandle_t;
struct MockQueue { size_t sz; size_t max; std::deque<std::vector<uint8_t>> q; };
#define pdTRUE 1
#define pdFALSE 0
inline QueueHandle_t xQueueCreate(size_t n, size_t sz) { return new MockQueue{sz, n, {}}; }
inline int xQueueSend(QueueHandle_t h, const void* d, int) {
  auto* m = (MockQueue*)h;
  if (m->q.size() >= m->max) return pdFALSE;
  m->q.emplace_back((const uint8_t*)d, (const uint8_t*)d + m->sz);
  return pdTRUE;
}
inline int xQueueReceive(QueueHandle_t h, void* d, int) {
  auto* m = (MockQueue*)h;
  if (m->q.empty()) return pdFALSE;
  std::memcpy(d, m->q.front().data(), m->sz);
  m->q.pop_front();
  return pdTRUE;
}
