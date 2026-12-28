// EDM power supply link for ArduinoEDM: messages to the Pico, cut on/off, and gap control. No pin access, so it can be tested on a PC.
// Message format and limits: control/firmware/README.md in the EDM_Power project.
#pragma once
#include <stdint.h>

static const uint32_t PSU_HB_MS = 100, PSU_STAT_LOST_MS = 500, PSU_REPLY_MS = 200, PSU_ARM_MS = 1500;
static const uint8_t PSU_TRIES = 3;
static const uint32_t PSU_LOW_MS = 15;          // FEED_OK low this long and gap SHORT: back off
static const uint32_t PSU_LOW_ANY_MS = 200;     // FEED_OK low this long for any reason: back off
static const uint32_t PSU_SETTLE_MS = 100;      // after a retract, wait for the Pico to test the gap
static const uint8_t PSU_MAX_RETRACTS = 10;     // in a row, then give up
static const uint32_t PSU_RETRACT_MAX_MS = 3000;

enum PsuCutState { CUT_OFF, CUT_ARMING, CUT_ON };
enum PsuEnd { END_NONE, END_STOP, END_DEPTH, END_LIMIT, END_SHORT, END_PSU, END_LINK, END_MACHINE, END_FORCE, END_NO_START };
static const char *const PSU_CUT_NAME[] = {"OFF", "ARMING", "ON"};
static const char *const PSU_END_NAME[] = {"NONE", "STOP", "DEPTH", "LIMIT", "SHORT", "PSU", "LINK", "MACHINE", "FORCE", "NO_START"};
enum { W_STOP = 1, W_SET = 2, W_RESET = 4, W_START = 8 };

struct PsuStat {           // last STAT from the Pico
  char state[10], gap[6], fault[14], stop[10]; uint32_t mask;
  uint32_t dV, dA, ntcMv, pulses, open, spark, fast, shorted, delayNs;
};
struct PsuIn {
  uint32_t ms, us;
  bool feedOk, machineOk, atEnd, atDepth, overForce;   // machineOk = enabled, no fault, panel alive
  long pos;                // encoder ticks
  uint32_t lastStepUs; bool stepHigh;
};
struct PsuOut { bool sparkEn; int8_t move; double rate; };   // move: +1 feed, 0 hold, -1 retract

struct Psu {
  // settings from the panel
  bool haveSet; uint32_t onUs, offUs, dA, ch, ignUs;
  uint32_t targetPct; double feedRate, retractRate; long retractTicks;
  // cut
  PsuCutState cut; PsuEnd end; uint32_t cutMs; bool ended;
  bool low; uint32_t lowMs; bool retracting; long retractFrom; uint32_t retractMs, waitMs; bool waiting; uint8_t retracts; uint32_t okMs;
  double rate; uint32_t gapPct;
  // link
  PsuStat st; bool haveStat; uint32_t lastStat, lastHb, crcErrors;
  uint8_t want, pending, tries; uint32_t id, sentMs; char refused[40]; bool haveRefused;
  char rx[140]; uint8_t rxN; bool rxBad;
  char tx[128]; uint8_t txN, txAt;
};

static uint16_t psuCrc(const char *p, uint32_t n) {
  uint16_t c = 0;
  while (n--) { c ^= (uint8_t)*p++; for (int i = 0; i < 8; i++) c = (c & 1) ? (c >> 1) ^ 0xA001 : c >> 1; }
  return c;
}
static bool psuSame(const char *a, const char *b) { while (*a && *a == *b) a++, b++; return *a == *b; }
static void psuCopy(char *d, const char *s, uint32_t n) { while (--n && *s) *d++ = *s++; *d = 0; }
static bool psuNum(const char *s, uint32_t &v) {
  if (!*s) return false;
  v = 0; int n = 0;
  for (; *s; s++) { if (*s < '0' || *s > '9' || ++n > 9) return false; v = v * 10 + (uint32_t)(*s - '0'); }
  return true;
}
static bool psuLive(const Psu &p) {       // the Pico is making or testing pulses
  return psuSame(p.st.state, "PROBE") || psuSame(p.st.state, "RUN") || psuSame(p.st.state, "PAUSE");
}
static bool psuLinkOk(const Psu &p, uint32_t ms) { return p.haveStat && ms - p.lastStat <= PSU_STAT_LOST_MS; }

static void psuInit(Psu &p, uint32_t ms) {
  uint8_t *b = (uint8_t *)&p; for (uint32_t i = 0; i < sizeof p; i++) b[i] = 0;
  p.targetPct = 30; p.feedRate = 40; p.retractRate = 400; p.retractTicks = 5; p.lastHb = ms;
}

// ---- sending
static void txS(Psu &p, const char *s) { while (*s && p.txN < sizeof p.tx - 7) p.tx[p.txN++] = *s++; }
static void txU(Psu &p, uint32_t v) { char t[11]; int k = 10; t[k] = 0; do { t[--k] = (char)('0' + v % 10); v /= 10; } while (v); txS(p, t + k); }
static void txEnd(Psu &p) {
  uint16_t c = psuCrc(p.tx, p.txN); p.tx[p.txN++] = ',';
  for (int d = 12; d >= 0; d -= 4) p.tx[p.txN++] = "0123456789ABCDEF"[(c >> d) & 15];
  p.tx[p.txN++] = '\n';
}
static int psuTxByte(Psu &p) {
  if (p.txAt >= p.txN) { p.txAt = p.txN = 0; return -1; }
  return (uint8_t)p.tx[p.txAt++];
}
static void psuSendPending(Psu &p, uint32_t ms) {
  p.txN = p.txAt = 0; txS(p, "CMD,"); txU(p, p.id);
  switch (p.pending) {
    case W_STOP: txS(p, ",STOP"); break;
    case W_RESET: txS(p, ",RESET"); break;
    case W_START: txS(p, ",START"); break;
    case W_SET: { uint32_t v[5] = {p.onUs, p.offUs, p.dA, p.ch, p.ignUs}; txS(p, ",SET"); for (int i = 0; i < 5; i++) { txS(p, ","); txU(p, v[i]); } break; }
  }
  txEnd(p); p.sentMs = ms; p.tries++;
}

// ---- ending a cut: one place only
static void psuEnd(Psu &p, PsuEnd why) {
  if (p.cut == CUT_OFF) return;
  p.cut = CUT_OFF; p.end = why; p.ended = true; p.retracting = false; p.rate = 0;
  p.want = (uint8_t)((p.want & ~W_START) | W_STOP);
  if (p.pending == W_START || p.pending == W_SET) p.pending = 0;     // STOP goes out next
}
static void psuFailed(Psu &p, const char *why) {
  psuCopy(p.refused, why, sizeof p.refused); p.haveRefused = true;
  if (p.pending == W_START || (p.pending == W_SET && p.cut == CUT_ARMING)) { p.pending = 0; psuEnd(p, END_NO_START); }
  p.pending = 0;
}

// ---- receiving
static void psuLine(Psu &p, char **f, uint32_t n, uint32_t ms) {
  if (psuSame(f[0], "STAT") && n >= 18) {
    PsuStat s; uint32_t v[9]; static const uint8_t at[9] = {7, 8, 9, 10, 11, 12, 13, 14, 15};
    for (int i = 0; i < 9; i++) if (!psuNum(f[at[i]][0] == '-' ? "0" : f[at[i]], v[i])) return;
    psuCopy(s.state, f[2], sizeof s.state); psuCopy(s.gap, f[3], sizeof s.gap); psuCopy(s.fault, f[4], sizeof s.fault); psuCopy(s.stop, f[6], sizeof s.stop);
    s.mask = 0; for (const char *c = f[5]; *c; c++) s.mask = s.mask * 16 + (uint32_t)(*c <= '9' ? *c - '0' : *c - 'A' + 10);
    s.dV = v[0]; s.dA = v[1]; s.ntcMv = v[2]; s.pulses = v[3]; s.open = v[4]; s.spark = v[5]; s.fast = v[6]; s.shorted = v[7]; s.delayNs = v[8];
    p.st = s; p.haveStat = true; p.lastStat = ms;
    if (s.pulses) {        // 100% = never fires, 0% = fires at once or shorted
      uint32_t d = p.ignUs ? s.delayNs / (p.ignUs * 10) : 0; if (d > 100) d = 100;
      p.gapPct = s.open + s.spark * d / 100;
    }
    return;
  }
  if (n < 4) return;
  uint32_t id; if (!psuNum(f[1], id) || !p.pending || id != p.id) return;
  if (psuSame(f[0], "ACK")) p.pending = 0;
  else if (psuSame(f[0], "ERR")) {
    if (p.pending == W_START && n > 4 && psuSame(f[4], "already running")) p.pending = 0;   // our first try did arrive
    else psuFailed(p, n > 4 ? f[4] : f[3]);
  }
}
static void psuRxByte(Psu &p, int ch, uint32_t ms) {
  if (ch == '\r') return;
  if (ch != '\n') { if (ch < 32 || ch > 126 || p.rxN >= sizeof p.rx - 1) p.rxBad = true; else p.rx[p.rxN++] = (char)ch; return; }
  uint32_t n = p.rxN; bool bad = p.rxBad; p.rxN = 0; p.rxBad = false;
  if (!n && !bad) return;
  uint32_t c = 0; bool ok = !bad && n > 6 && p.rx[n - 5] == ',';
  for (uint32_t i = n - 4; ok && i < n; i++) {
    char x = p.rx[i]; int v = x >= '0' && x <= '9' ? x - '0' : x >= 'A' && x <= 'F' ? x - 'A' + 10 : -1;
    if (v < 0) ok = false; else c = c * 16 + (uint32_t)v;
  }
  if (!ok || c != psuCrc(p.rx, n - 5)) { p.crcErrors++; return; }
  p.rx[n - 5] = 0; char *f[20]; uint32_t k = 0; f[k++] = p.rx;
  for (char *q = p.rx; *q; q++) if (*q == ',') { *q = 0; if (k >= 20) return; f[k++] = q + 1; }
  psuLine(p, f, k, ms);
}

// ---- requests from the panel: 0 = accepted, else the reason
static const char *psuSet(Psu &p, uint32_t on, uint32_t off, uint32_t dA, uint32_t ch, uint32_t ign) {
  if (on < 2 || on > 2000) return "on 2-2000 us";
  if (off < 2 || off > 5000) return "off 2-5000 us";
  if (dA < 10 || dA > 50) return "amps x10 per channel 10-50";
  if (ch < 1 || ch > 8) return "channels 1-8";
  if (ign < 10 || ign > 500) return "ignition 10-500 us";
  p.onUs = on; p.offUs = off; p.dA = dA; p.ch = ch; p.ignUs = ign; p.haveSet = true; p.want |= W_SET;
  return 0;
}
static const char *psuReset(Psu &p, uint32_t ms) {
  if (p.cut != CUT_OFF) return "stop first";
  if (!psuLinkOk(p, ms)) return "no link to supply";
  if (!psuSame(p.st.state, "LOCKED") && !psuSame(p.st.state, "READY")) return "supply busy";
  p.want |= W_RESET; return 0;
}
static const char *psuCut(Psu &p, uint32_t ms) {
  if (p.cut != CUT_OFF) return "already cutting";
  if (!psuLinkOk(p, ms)) return "no link to supply";
  if (!p.haveSet) return "send PSU_SET first";
  if (!psuSame(p.st.state, "READY")) return "supply not ready";
  if (p.want || p.pending) return "supply busy";
  p.cut = CUT_ARMING; p.end = END_NONE; p.ended = false; p.cutMs = ms; p.want = W_SET | W_START;
  p.low = false; p.retracting = p.waiting = false; p.retracts = 0; p.rate = 0; p.gapPct = 0; p.okMs = ms;
  return 0;
}

// ---- gap control
static void psuServo(Psu &p, const PsuIn &in, PsuOut &out) {
  if (p.retracting) {
    long d = in.pos - p.retractFrom; if (d < 0) d = -d;
    if (d >= p.retractTicks) { p.retracting = false; p.waiting = true; p.waitMs = in.ms; p.lowMs = in.ms; }
    else if (in.ms - p.retractMs > PSU_RETRACT_MAX_MS) { psuEnd(p, END_SHORT); return; }     // cannot move away
    else { out.move = -1; out.rate = p.retractRate; return; }
  }
  if (!in.feedOk) {
    if (!p.low) { p.low = true; p.lowMs = in.ms; }
    if (p.waiting) { if (in.ms - p.waitMs < PSU_SETTLE_MS) return; p.waiting = false; p.lowMs = in.ms - PSU_LOW_ANY_MS; }
    uint32_t t = in.ms - p.lowMs;
    if (t < PSU_LOW_MS || (t < PSU_LOW_ANY_MS && !psuSame(p.st.gap, "SHORT"))) return;
    if (p.retracts >= PSU_MAX_RETRACTS) { psuEnd(p, END_SHORT); return; }
    p.retracts++; p.retracting = true; p.retractFrom = in.pos; p.retractMs = in.ms; out.move = -1; out.rate = p.retractRate; return;
  }
  if (p.low) { p.low = false; p.okMs = in.ms; }
  p.waiting = false;
  if (p.retracts && in.ms - p.okMs > 1000) p.retracts = 0;
  // Hold the gap reading at the target: wider gap = higher reading = feed. Speed grows with the error.
  double t = p.targetPct, e = (double)p.gapPct - t; bool back = e < 0;
  double r = (back ? -e / t : e / (100.0 - t)) * p.feedRate;
  if (!psuSame(p.st.state, "RUN") || !p.st.pulses || (back && -e < t * 0.4) || (!back && e < t * 0.05)) r = 0;
  p.rate = back ? -r : r;
  if (r < 0.5) return;
  // The step generator cannot go below 20 steps/s, so space the single steps here.
  if (!in.stepHigh && in.us - in.lastStepUs < (uint32_t)(1000000.0 / r)) return;
  out.move = back ? -1 : 1; out.rate = r;
}

static void psuTick(Psu &p, const PsuIn &in, PsuOut &out) {
  out.move = 0; out.rate = 0;
  if (p.cut != CUT_OFF) {
    if (!in.machineOk) psuEnd(p, END_MACHINE);
    else if (in.overForce) psuEnd(p, END_FORCE);
    else if (!psuLinkOk(p, in.ms)) psuEnd(p, END_LINK);
    else if (in.atDepth) psuEnd(p, END_DEPTH);
    else if (in.atEnd) psuEnd(p, END_LIMIT);
    else if (p.cut == CUT_ARMING) {
      if (psuLive(p) && !p.want && !p.pending) { p.cut = CUT_ON; p.low = false; }
      else if (in.ms - p.cutMs > PSU_ARM_MS) psuEnd(p, END_NO_START);
    }
    else if (!psuLive(p)) psuEnd(p, psuSame(p.st.stop, "SHORT") ? END_SHORT : END_PSU);
    else psuServo(p, in, out);
  }
  if (p.cut == CUT_OFF) { out.move = 0; out.rate = 0; }
  out.sparkEn = p.cut != CUT_OFF;                 // also cuts the outputs in hardware
  // link: one message at a time, one command in flight
  if (p.txN) return;
  if (p.want & W_STOP) p.pending = 0;
  if (p.pending) {
    if (in.ms - p.sentMs >= PSU_REPLY_MS) {
      if (p.pending == W_RESET || p.tries >= PSU_TRIES) psuFailed(p, p.pending == W_RESET ? "no reply to RESET" : "no reply");   // RESET is never repeated by itself
      else { psuSendPending(p, in.ms); return; }
    }
  } else if (p.want) {
    for (uint8_t b = 1; b <= 8; b <<= 1) if (p.want & b) { p.want &= (uint8_t)~b; p.pending = b; p.tries = 0; p.id++; psuSendPending(p, in.ms); return; }
  }
  if (in.ms - p.lastHb >= PSU_HB_MS) { p.lastHb = in.ms; txS(p, "HB,"); txU(p, in.ms); txEnd(p); }
}
