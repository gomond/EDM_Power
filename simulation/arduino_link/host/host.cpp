#include "Arduino.h"
uint8_t hostPin[20], hostMode[20]; uint32_t hostUs; void (*hostIsr)(); float hostGrams; Port Serial, Serial1; static long steps;
void digitalWrite(int p, int v) { if (p == 5 && v && !hostPin[5]) steps += hostPin[6] ? -1 : 1; hostPin[p] = (uint8_t)v; }   // DIR high = toward lower
extern "C" void *memset(void *d, int c, size_t n) { char *p = (char *)d; while (n--) *p++ = (char)c; return d; }
extern "C" void *memcpy(void *d, const void *s, size_t n) { char *p = (char *)d; const char *q = (const char *)s; while (n--) *p++ = *q++; return d; }
extern "C" void *memmove(void *d, const void *s, size_t n) { char *p = (char *)d; const char *q = (const char *)s; if (p < q) while (n--) *p++ = *q++; else while (n--) p[n] = q[n]; return d; }
extern "C" int __cxa_atexit(void (*)(void *), void *, void *) { return 0; }
void setup(); void loop(); extern volatile long encoderCount; extern bool isHomed, isEnabled, systemFault, edmSimEnabled; extern double output;
extern "C" void __wasm_call_ctors();
extern "C" {
void a_init(uint32_t us, long ticks) { __wasm_call_ctors(); hostUs = us; hostPin[7] = 1; setup(); isHomed = true; encoderCount = ticks; }
void a_loop(uint32_t us) { hostUs = us; loop(); }
void a_pin(int p, int v) { hostPin[p] = (uint8_t)v; } int a_get(int p) { return hostPin[p]; }
void a_grams(float g) { hostGrams = g; } void a_enc(long t) { encoderCount = t; } void a_home(int h) { isHomed = h; }
long a_steps() { return steps; } int a_en() { return isEnabled; } int a_fault() { return systemFault; } double a_out() { return output; }
void a_usb(int c) { Serial.put(c); } int a_usbtx() { return Serial.th == Serial.tt ? -1 : Serial.tx[Serial.tt++ % sizeof Serial.tx]; }
void a_ser(int c) { Serial1.put(c); } int a_sertx() { return Serial1.th == Serial1.tt ? -1 : Serial1.tx[Serial1.tt++ % sizeof Serial1.tx]; }
}
