// Just enough of Arduino to run the ArduinoEDM sketch inside a test. Pins, time and serial text belong to the test.
#pragma once
#include <stdint.h>
#include <stddef.h>
typedef uint8_t byte;
enum { LOW = 0, HIGH = 1, INPUT = 0, OUTPUT = 1, INPUT_PULLUP = 2, RISING = 3, A0 = 14, A1, A2, A3 };
extern uint8_t hostPin[20], hostMode[20]; extern uint32_t hostUs; extern void (*hostIsr)();
void digitalWrite(int p, int v); inline int digitalRead(int p) { return hostPin[p]; } inline void pinMode(int p, int m) { hostMode[p] = (uint8_t)m; }
inline unsigned long micros() { return hostUs++; } inline unsigned long millis() { return (hostUs++) / 1000; }
inline void delay(unsigned long m) { hostUs += m * 1000; } inline void delayMicroseconds(unsigned u) { hostUs += u; }
inline int digitalPinToInterrupt(int p) { return p; } inline void attachInterrupt(int, void (*f)(), int) { hostIsr = f; }
inline void noInterrupts() {} inline void interrupts() {}
inline long labs(long v) { return v < 0 ? -v : v; } inline int abs(int v) { return v < 0 ? -v : v; } inline double fabs(double v) { return v < 0 ? -v : v; } inline float fabsf(float v) { return v < 0 ? -v : v; }
inline bool isnan(double v) { return v != v; } inline bool isinf(double v) { return v - v != 0 && v == v; }
inline char *putNum(char *b, double v, int d) { char *s = b; if (v < 0) { *b++ = '-'; v = -v; } double r = 0.5; for (int i = 0; i < d; i++) r /= 10; v += r; uint64_t n = (uint64_t)v; v -= (double)n; char t[24]; int k = 0; do t[k++] = (char)('0' + n % 10); while (n /= 10); while (k) *b++ = t[--k]; if (d) *b++ = '.'; while (d--) { v *= 10; int x = (int)v; *b++ = (char)('0' + x); v -= x; } *b = 0; return s; }
struct String {
  char b[320]; unsigned n;
  String() : n(0) { b[0] = 0; } String(const char *s) : n(0) { add(s); }
  String(int v) : n(0) { char t[40]; add(putNum(t, v, 0)); } String(long v) : n(0) { char t[40]; add(putNum(t, (double)v, 0)); } String(unsigned long v) : n(0) { char t[40]; add(putNum(t, (double)v, 0)); } String(double v, int d = 2) : n(0) { char t[40]; add(putNum(t, v, d)); }
  void add(const char *s) { while (*s && n < sizeof b - 1) b[n++] = *s++; b[n] = 0; }
  String &operator+=(const String &o) { add(o.b); return *this; } String &operator+=(const char *s) { add(s); return *this; } String &operator+=(char c) { char t[2] = {c, 0}; add(t); return *this; }
  void reserve(unsigned) {} unsigned length() const { return n; } const char *c_str() const { return b; }
  void trim() { unsigned i = 0; while (b[i] == ' ' || b[i] == '\r' || b[i] == '\t') i++; unsigned k = 0; while (b[i]) b[k++] = b[i++]; while (k && (b[k-1] == ' ' || b[k-1] == '\r')) k--; b[k] = 0; n = k; }
  void toUpperCase() { for (unsigned i = 0; i < n; i++) if (b[i] >= 'a' && b[i] <= 'z') b[i] -= 32; }
  int indexOf(char c, int from = 0) const { for (unsigned i = (unsigned)from; i < n; i++) if (b[i] == c) return (int)i; return -1; }
  String substring(int a, int e) const { String s; for (int i = a; i < e && i < (int)n; i++) s += b[i]; return s; } String substring(int a) const { return substring(a, (int)n); }
  float toFloat() const { return (float)num(); } long toInt() const { return (long)num(); }
  double num() const { const char *p = b; bool neg = *p == '-'; if (neg) p++; double v = 0, f = 1; bool dot = false; for (; (*p >= '0' && *p <= '9') || *p == '.'; p++) if (*p == '.') dot = true; else { v = v * 10 + (*p - '0'); if (dot) f *= 10; } return (neg ? -v : v) / f; }
  bool operator==(const char *s) const { unsigned i = 0; while (s[i] && s[i] == b[i]) i++; return s[i] == b[i]; } bool operator!=(const char *s) const { return !(*this == s); }
};
struct Port {
  uint8_t rx[4096], tx[16384]; uint32_t rh, rt, th, tt;
  void begin(long) {} int available() { return (int)(rh - rt); } int read() { return rh == rt ? -1 : rx[rt++ % sizeof rx]; } int peek() { return rh == rt ? -1 : rx[rt % sizeof rx]; }
  void put(int c) { if (rh - rt < sizeof rx) rx[rh++ % sizeof rx] = (uint8_t)c; }
  size_t write(uint8_t c) { if (th - tt < sizeof tx) tx[th++ % sizeof tx] = c; return 1; }
  String readStringUntil(char e) { String s; while (available()) { char c = (char)read(); if (c == e) break; s += c; } return s; }
  long parseInt() { return (long)parseFloat(); } float parseFloat() { String s; while (available() && (peek() == '-' || peek() == '.' || (peek() >= '0' && peek() <= '9'))) s += (char)read(); return s.toFloat(); }
  void print(const char *s) { while (*s) write((uint8_t)*s++); } void print(char c) { write((uint8_t)c); } void print(const String &s) { print(s.b); }
  void print(int v) { String s((long)v); print(s.b); } void print(unsigned v) { String s((unsigned long)v); print(s.b); } void print(long v) { String s(v); print(s.b); } void print(unsigned long v) { String s(v); print(s.b); } void print(double v, int d = 2) { String s(v, d); print(s.b); }
  void println() { print("\r\n"); } template <class T> void println(T v) { print(v); println(); } void println(double v, int d) { print(v, d); println(); }
};
extern Port Serial, Serial1;
