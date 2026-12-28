// lets the test (JavaScript) call the exact logic file that runs on the Pico
#include "edm_logic.h"
extern "C" void *memset(void *d, int c, __SIZE_TYPE__ n) { char *p = (char *)d; while (n--) *p++ = (char)c; return d; }
extern "C" void *memcpy(void *d, const void *s, __SIZE_TYPE__ n) { char *p = (char *)d; const char *q = (const char *)s; while (n--) *p++ = *q++; return d; }
static Edm e; static EdmIn in; static EdmOut out; static uint32_t w[2];
extern "C" {
void init(uint32_t now, int f) { edmInit(e, now, (EdmFault)f); }
void tick(uint32_t now, uint32_t sp, uint32_t tr, uint32_t sn, uint32_t sr, uint32_t an, int v, int i, int t, int vs) {
  in.now = now; in.sparkEn = sp; in.trip = tr; in.srNew = sn; in.sr = sr; in.adcNew = an; in.vgapMv = v; in.igapMv = i; in.tempMv = t; in.vsysMv = vs; edmTick(e, in, out); }
void rx(int c, uint32_t now) { edmRxByte(e, c, now); }
int tx() { return edmTxByte(e); }
int next(uint32_t now) { return edmNextPulse(e, now, w); }
uint32_t w0() { return w[0]; } uint32_t w1() { return w[1]; }
void result(uint32_t now, uint32_t r) { edmResult(e, now, r); }
int arm() { return out.arm; } int feed() { return out.feedOk; } int rst() { return out.resetLow; } int iset() { return out.isetPermille; }
int state() { return e.st; } int fault() { return e.fault; } int stopr() { return e.stop; } int stretch() { return e.stretch; } int train() { return e.trainLeft; }
}
