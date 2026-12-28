// EDM pulse controller: all decisions, no hardware access, so the same code can be tested on a PC.
// The sketch (edm_pico.ino) reads the pins, calls edmTick(), and does what 'out' says.
#pragma once
#include <stdint.h>

// ---- limits (change here, then rerun the tests)
static const uint32_t ON_MIN_US = 2, ON_MAX_US = 2000, OFF_MIN_US = 2, OFF_MAX_US = 5000;
static const uint32_t IGN_MIN_US = 10, IGN_MAX_US = 500;
static const uint32_t SUPPLY_MAX_DA = 160;         // 16.0 A average: the most the 36 V supply (LRS-600N2-36, 16.6 A) may give. Change only with the supply
static const uint32_t MIN_CYCLE_NS = 20000;        // ignition board: no more than 50,000 pulses a second
static const uint32_t PIO_OFF_MAX_NS = 4000000;    // longest off-time one pulse word can hold
static const uint32_t ISET_SETTLE_US = 3000;       // current-setting filter on the add-on boards is 0.26 ms
static const uint32_t TRAIN_PULSES = 32, RETRAIN_PULSES = 4, RETRAIN_EVERY_US = 100000;
static const uint32_t SHORT_LIMIT = 4;             // short pulses in a row before pulsing stops
static const uint32_t FAST_STEP = 8, FAST_LIMIT = 64, STRETCH_MAX = 16;
static const uint32_t PAUSE_US = 5000, PROBE_EVERY_US = 2000, PROBE_GOOD = 3;
static const uint32_t STUCK_US = 10000000;         // give up after 10 s without a clear gap
static const uint32_t LINK_US = 500000, STATUS_US = 5000, ADC_US = 50000, RESULT_US = 20000;
static const uint32_t RESET_LOW_US = 50000, READY_WAIT_US = 5000000, BOOT_US = 500000, STAT_US = 100000;
static const int TEMP_HOT_MV = 760, TEMP_OPEN_MV = 3150;   // 10k NTC to 0 V, 7k15 (main board R934) to 3.3 V: 760 mV is about 64 C
static const int VSYS_MIN_MV = 4300, VSYS_MAX_MV = 5600;
static const uint32_t NEVER_FIRED = 0xFFFFFFFFu;

enum { SR_FAULTS = 0xFF, SR_READY = 0x100, SR_SHORT = 0x200, SR_TRIP = 0x400, SR_ZERO = 0xF000 };
enum EdmState { ST_LOCKED, ST_RESETTING, ST_READY, ST_PROBE, ST_RUN, ST_PAUSE };
enum EdmFault { F_NONE, F_POWER_UP, F_WATCHDOG, F_CLOCK, F_TRIP, F_READY_LOST, F_NO_READY, F_CHANNEL, F_HOT, F_NTC_OPEN,
                F_SUPPLY, F_STATUS, F_ADC, F_PULSE_ENGINE };
enum EdmStop { STOP_NONE, STOP_CMD, STOP_SPARK_EN, STOP_LINK, STOP_SHORT, STOP_FAULT };
static const char *const STATE_NAME[] = {"LOCKED", "RESETTING", "READY", "PROBE", "RUN", "PAUSE"};
static const char *const FAULT_NAME[] = {"NONE", "POWER_UP", "WATCHDOG", "CLOCK", "TRIP", "READY_LOST", "NO_READY", "CHANNEL", "HOT",
                                         "NTC_OPEN", "SUPPLY", "STATUS", "ADC", "PULSE_ENGINE"};
static const char *const STOP_NAME[] = {"NONE", "CMD", "SPARK_EN", "LINK", "SHORT", "FAULT"};

struct EdmIn {
  uint32_t now;            // microseconds, may wrap
  uint32_t sparkEn, trip;  // pins
  uint32_t srNew, sr;      // srNew = a new status word arrived
  uint32_t adcNew;         // new averages below
  int32_t vgapMv, igapMv, tempMv, vsysMv;
};
struct EdmOut {
  uint32_t arm;            // 1 = connect the pulse outputs (ARM_N low)
  uint32_t feedOk, resetLow, led;
  uint32_t isetPermille;   // current-setting duty
};
struct EdmSet { uint32_t onUs, offUs, dA, ch, ignUs; };

struct Edm {
  EdmState st; EdmFault fault; EdmStop stop; uint32_t faultMask;
  EdmSet set; bool haveSet;
  uint32_t boot, stT, lastSr, lastAdc, lastRx, lastResult, lastStat, lastTrain, runT;
  bool booted, link, haveSr, haveAdc;
  uint32_t badReady, badFault, badSr, badTemp, badVsys;
  uint32_t sr; int32_t vgapMv, igapMv, tempMv, vsysMv;
  // pulses in flight (never more than 2, so none of the results can be lost)
  uint32_t pushed, results; uint32_t pT[4]; uint8_t pKind[4]; uint32_t pOff[4];
  uint32_t notBefore; bool haveNotBefore, waitResult;
  uint32_t trainLeft, shortRun, fastRun, slowRun, stretch, good; bool shortSeen, gapBad;
  // counts since the last STAT line
  uint32_t nOpen, nSpark, nFast, nShort, delayNs;
  // text link
  char rx[100]; uint32_t rxN; bool rxBad;
  char tx[1024]; uint32_t txHead, txTail; uint32_t crcErrors;
};
enum { K_TRAIN = 1, K_PROBE = 2 };

static inline uint32_t since(uint32_t now, uint32_t t) { return now - t; }

// ---- text out: every line ends with a CRC-16/IBM of everything before the last comma
static uint16_t crc16(const char *p, uint32_t n) {
  uint16_t c = 0;
  while (n--) { c ^= (uint8_t)*p++; for (int i = 0; i < 8; i++) c = (c & 1) ? (c >> 1) ^ 0xA001 : c >> 1; }
  return c;
}
struct Line {
  char b[200]; uint32_t n;
  Line() : n(0) {}
  void c(char x) { if (n < sizeof b - 10) b[n++] = x; }
  void s(const char *p) { while (*p) c(*p++); }
  void u(uint32_t v) { char t[10]; int k = 0; do { t[k++] = '0' + v % 10; v /= 10; } while (v); while (k) c(t[--k]); }
  void i(int32_t v) { if (v < 0) { c('-'); u((uint32_t)-v); } else u((uint32_t)v); }
  void hex(uint32_t v, int d) { while (d--) c("0123456789ABCDEF"[(v >> (4 * d)) & 15]); }
  void fs(const char *p) { c(','); s(p); }
  void fu(uint32_t v) { c(','); u(v); }
  void fi(int32_t v) { c(','); i(v); }
};
static void sendLine(Edm &e, Line &l) {
  uint16_t k = crc16(l.b, l.n); l.c(','); l.hex(k, 4); l.c('\n');
  uint32_t used = e.txHead - e.txTail;
  if (used + l.n > sizeof e.tx) return;            // link stalled: drop the line, never wait
  for (uint32_t i = 0; i < l.n; i++) e.tx[(e.txHead + i) % sizeof e.tx] = l.b[i];
  e.txHead += l.n;
}
static int edmTxByte(Edm &e) { return e.txHead == e.txTail ? -1 : (uint8_t)e.tx[e.txTail++ % sizeof e.tx]; }

// ---- state changes
static bool pulsing(const Edm &e) { return e.st == ST_PROBE || e.st == ST_RUN || e.st == ST_PAUSE; }
static void go(Edm &e, EdmState s, uint32_t now) { e.st = s; e.stT = now; }
static void halt(Edm &e, EdmStop why, uint32_t now) { e.stop = why; go(e, ST_READY, now); }
static void lock(Edm &e, EdmFault f, uint32_t now) {
  if (e.st == ST_LOCKED && e.fault > F_POWER_UP) return;   // keep the first cause
  if (pulsing(e)) e.stop = STOP_FAULT;
  e.fault = f; go(e, ST_LOCKED, now);
}
static void clearPulses(Edm &e) {
  e.pushed = e.results = 0; e.waitResult = false; e.shortRun = e.fastRun = e.slowRun = e.good = 0; e.shortSeen = false; e.stretch = 1;
}
static void edmInit(Edm &e, uint32_t now, EdmFault bootFault) {
  uint8_t *p = (uint8_t *)&e; for (uint32_t i = 0; i < sizeof e; i++) p[i] = 0;
  e.st = ST_LOCKED; e.fault = bootFault; e.boot = e.stT = e.lastStat = e.lastSr = e.lastAdc = now; clearPulses(e);
}

// ---- commands
static void reply(Edm &e, const char *id, const char *op, const char *code, const char *why) {
  Line l; l.s(code ? "ERR" : "ACK"); l.fs(id); l.fs(op); if (code) { l.fs(code); l.fs(why); } else l.fs("OK"); sendLine(e, l);
}
static bool same(const char *a, const char *b) { while (*a && *a == *b) a++, b++; return *a == *b; }
static bool num(const char *s, uint32_t &v) {
  if (!*s) return false; v = 0; int n = 0;
  for (; *s; s++) { if (*s < '0' || *s > '9' || ++n > 7) return false; v = v * 10 + (*s - '0'); }
  return true;
}
static void command(Edm &e, char **f, uint32_t n, uint32_t now) {
  const char *id = f[1], *op = f[2];
  if (same(op, "STOP")) { if (pulsing(e)) halt(e, STOP_CMD, now); reply(e, id, op, 0, 0); }
  else if (same(op, "SET")) {
    EdmSet s;
    if (n != 8 || !num(f[3], s.onUs) || !num(f[4], s.offUs) || !num(f[5], s.dA) || !num(f[6], s.ch) || !num(f[7], s.ignUs))
      return reply(e, id, op, "BAD_ARG", "on_us off_us amps_x10 channels ign_us");
    if (s.onUs < ON_MIN_US || s.onUs > ON_MAX_US || s.offUs < OFF_MIN_US || s.offUs > OFF_MAX_US || s.dA < 10 || s.dA > 50 ||
        s.ch < 1 || s.ch > 8 || s.ignUs < IGN_MIN_US || s.ignUs > IGN_MAX_US) return reply(e, id, op, "OUT_OF_RANGE", "setting refused");
    if (!e.haveSet || s.dA != e.set.dA || s.ch != e.set.ch) {   // new level: let the filter settle, then teach the channels
      e.trainLeft = TRAIN_PULSES;
      if (!e.haveSet || s.dA != e.set.dA) { e.notBefore = now + ISET_SETTLE_US; e.haveNotBefore = true; }
    }
    e.set = s; e.haveSet = true; reply(e, id, op, 0, 0);
  }
  else if (same(op, "START")) {
    if (e.st == ST_LOCKED || e.st == ST_RESETTING) return reply(e, id, op, "SAFETY_LOCKED", FAULT_NAME[e.fault]);
    if (e.st != ST_READY) return reply(e, id, op, "INVALID_STATE", "already running");
    if (!e.haveSet) return reply(e, id, op, "INVALID_STATE", "send SET first");
    if (since(now, e.boot) < BOOT_US && !e.booted) return reply(e, id, op, "INVALID_STATE", "starting up");
    if (!e.link) return reply(e, id, op, "INVALID_STATE", "no link");
    clearPulses(e); e.stop = STOP_NONE; e.trainLeft = TRAIN_PULSES; e.gapBad = false; e.runT = now; go(e, ST_PROBE, now);
    e.lastResult = now; reply(e, id, op, 0, 0);
  }
  else if (same(op, "RESET")) {
    if (e.st != ST_LOCKED && e.st != ST_READY) return reply(e, id, op, "INVALID_STATE", "stop first");
    if (since(now, e.boot) < BOOT_US && !e.booted) return reply(e, id, op, "INVALID_STATE", "starting up");
    if (e.fault == F_CLOCK) return reply(e, id, op, "SAFETY_LOCKED", "CLOCK");
    e.faultMask = 0; go(e, ST_RESETTING, now); reply(e, id, op, 0, 0);
  }
  else if (same(op, "GET_CFG")) {
    Line l; l.s("RSP"); l.fs(id); l.fs(op); l.fu(e.haveSet); l.fu(e.set.onUs); l.fu(e.set.offUs); l.fu(e.set.dA); l.fu(e.set.ch); l.fu(e.set.ignUs);
    sendLine(e, l);
  }
  else reply(e, id, op, "UNKNOWN_OP", "?");
}
static void edmRxByte(Edm &e, int ch, uint32_t now) {
  if (ch == '\r') return;
  if (ch != '\n') { if (ch < 32 || ch > 126 || e.rxN >= sizeof e.rx - 1) e.rxBad = true; else e.rx[e.rxN++] = (char)ch; return; }
  uint32_t n = e.rxN; bool bad = e.rxBad; e.rxN = 0; e.rxBad = false;
  if (!n && !bad) return;
  uint32_t cut = n; while (cut && e.rx[cut - 1] != ',') cut--;
  uint32_t want = 0; bool okHex = !bad && cut > 1 && n - cut == 4;
  for (uint32_t i = cut; okHex && i < n; i++) {
    char c = e.rx[i]; int v = c >= '0' && c <= '9' ? c - '0' : c >= 'A' && c <= 'F' ? c - 'A' + 10 : -1;
    if (v < 0) okHex = false; else want = want * 16 + (uint32_t)v;
  }
  if (!okHex || want != crc16(e.rx, cut - 1)) { e.crcErrors++; reply(e, "0", "?", "BAD_CRC", "line ignored"); return; }
  e.lastRx = now; e.link = true;
  e.rx[cut - 1] = 0; char *f[10]; uint32_t k = 0; f[k++] = e.rx;
  for (char *p = e.rx; *p; p++) if (*p == ',') { *p = 0; if (k < 10) f[k++] = p + 1; else k = 11; if (k > 10) break; }
  if (same(f[0], "HB")) return;                    // heartbeat: STAT is the answer
  if (!same(f[0], "CMD") || k < 3 || k > 10) { reply(e, "0", "?", "BAD_FORMAT", "CMD,id,op,..."); return; }
  if (same(f[2], "HB")) return;
  command(e, f, k, now);
}

// ---- pulses
static uint32_t settleNs(uint32_t ch) { return 2000 + 700 * ch; }     // time for the current to settle, 8 channels: 7.6 us
// Gives the next pulse for the pulse engine. The caller sends both words together.
// Shortest off-time that keeps channels x amps x on/(on+off) within SUPPLY_MAX_DA (rounded up; the pulse engine drops up to 64 ns)
static uint32_t supplyOffNs(uint32_t on, uint32_t ch, uint32_t dA) {
  uint32_t cycle = (uint32_t)(((uint64_t)on * ch * dA + SUPPLY_MAX_DA - 1) / SUPPLY_MAX_DA);
  return cycle > on ? cycle - on + 64 : 0;
}
static bool edmNextPulse(Edm &e, uint32_t now, uint32_t *w) {
  if (e.st != ST_PROBE && e.st != ST_RUN) return false;
  uint32_t flying = e.pushed - e.results;
  if (flying >= 2 || (e.waitResult && flying)) return false;
  if (e.haveNotBefore) { if ((int32_t)(now - e.notBefore) < 0) return false; e.haveNotBefore = false; }
  uint32_t k = e.pushed & 3, on, off, hold = 0, mask, ign; uint8_t kind = 0;
  if (e.st == ST_PROBE) {                          // ignition only, all channels off
    if (flying) return false;
    kind = K_PROBE; on = 6000; off = 100000; mask = 0xFF; ign = 50000; e.waitResult = true;
  } else {
    on = e.set.onUs * 1000; mask = 0xFFu & ~((1u << e.set.ch) - 1); ign = e.set.ignUs * 1000;
    uint32_t st = settleNs(e.set.ch);
    if (!e.trainLeft && since(now, e.lastTrain) > RETRAIN_EVERY_US) e.trainLeft = RETRAIN_PULSES;
    if (e.trainLeft) { kind = K_TRAIN; if (on < st + 8500) on = st + 8500; }
    if (on >= st + 2500) { hold = on - st - 500; if (hold > 16000) hold = 16000; }
    off = e.set.offUs * 1000 * e.stretch;
    if (off < on + 1000) off = on + 1000;                                   // never over 50% duty
    uint32_t least = supplyOffNs(on, e.set.ch, e.set.dA);
    if (off < least) off = least;                                           // never over the supply's average current
    if (2000 + on + off < MIN_CYCLE_NS) off = MIN_CYCLE_NS - 2000 - on;     // never over 50,000 a second
    e.waitResult = off > PIO_OFF_MAX_NS;
  }
  e.pOff[k] = off / 1000 + 1; if (off > PIO_OFF_MAX_NS) off = PIO_OFF_MAX_NS;
  uint32_t T = ign / 64;
  w[0] = T | ((on - hold) / 64) << 16; w[1] = mask | (hold / 64) << 8 | (off / 64) << 16;
  e.pT[k] = T; e.pKind[k] = kind; if (!flying) e.lastResult = now; e.pushed++;
  return true;
}
static void edmResult(Edm &e, uint32_t now, uint32_t r) {
  if (e.results == e.pushed) { if (pulsing(e)) lock(e, F_PULSE_ENGINE, now); return; }
  uint32_t k = e.results++ & 3, T = e.pT[k]; uint8_t kind = e.pKind[k]; e.lastResult = now;
  bool open = r == NEVER_FIRED;
  if (!open && r > T) { lock(e, F_PULSE_ENGINE, now); return; }
  bool fast = !open && r + 1 >= T;                 // conducting before the gap could charge
  if (!pulsing(e)) return;
  if (kind & K_PROBE) {
    e.notBefore = now + PROBE_EVERY_US; e.haveNotBefore = true; e.waitResult = false; e.shortSeen = false;
    if (fast) { e.good = 0; e.gapBad = true; }
    else if (++e.good >= PROBE_GOOD && e.st == ST_PROBE) { uint32_t s = e.stretch; clearPulses(e); e.stretch = s; e.gapBad = false; go(e, ST_RUN, now); }
    return;
  }
  if (e.pOff[k] * 1000 > PIO_OFF_MAX_NS) { e.notBefore = now + e.pOff[k]; e.haveNotBefore = true; }
  if (e.st != ST_RUN) return;
  bool shorted = e.shortSeen && !open; e.shortSeen = false;
  if (open) e.nOpen++; else if (shorted) e.nShort++; else if (fast) e.nFast++; else { e.nSpark++; e.delayNs += (T - r) * 64 / 16; }
  if (!open && !shorted && (kind & K_TRAIN) && e.trainLeft) { e.trainLeft--; e.lastTrain = now; }
  e.shortRun = shorted ? e.shortRun + 1 : 0;
  if (fast || shorted) {
    e.slowRun = 0; if (++e.fastRun % FAST_STEP == 0 && e.stretch < STRETCH_MAX) e.stretch *= 2;
  } else { e.fastRun = 0; if (++e.slowRun >= 64) { e.slowRun = 0; if (e.stretch > 1) e.stretch /= 2; } }
  if (e.shortRun >= SHORT_LIMIT || e.fastRun >= FAST_LIMIT) { e.gapBad = true; e.good = 0; go(e, ST_PAUSE, now); }
}

// ---- telemetry
static void sendStat(Edm &e, uint32_t now) {
  uint32_t n = e.nOpen + e.nSpark + e.nFast + e.nShort, d = n ? n : 1;
  const char *gap = !pulsing(e) ? "OFF" : (e.st != ST_RUN) ? (e.gapBad ? "SHORT" : "OPEN") : (e.nShort + e.nFast) * 2 > n ? "SHORT" : e.nOpen * 10 >= n * 7 ? "OPEN" : "SPARK";
  Line l; l.s("STAT"); l.fu(now / 1000); l.fs(STATE_NAME[e.st]); l.fs(gap); l.fs(FAULT_NAME[e.fault]); l.c(','); l.hex(e.faultMask, 2); l.fs(STOP_NAME[e.stop]);
  l.fi(e.vgapMv * 2 / 5); l.fi(e.igapMv / 2); l.fi(e.tempMv);        // gap 0.1 V, gap 0.1 A (both averages), NTC mV
  l.fu(n); l.fu(e.nOpen * 100 / d); l.fu(e.nSpark * 100 / d); l.fu(e.nFast * 100 / d); l.fu(e.nShort * 100 / d);
  l.fu(e.nSpark ? e.delayNs / e.nSpark * 16 : 0); l.fu(e.stretch); l.fu(e.crcErrors);
  sendLine(e, l); e.nOpen = e.nSpark = e.nFast = e.nShort = e.delayNs = 0;
}

// ---- call this all the time
static void edmTick(Edm &e, const EdmIn &in, EdmOut &out) {
  uint32_t now = in.now;
  if (!e.booted && since(now, e.boot) >= BOOT_US) e.booted = true;
  if (in.srNew) {
    e.sr = in.sr; e.haveSr = true; e.lastSr = now;
    if (in.sr & SR_SHORT) e.shortSeen = true;
    e.badSr = (in.sr & SR_ZERO) ? e.badSr + 1 : 0;
    e.badReady = (in.sr & SR_READY) ? 0 : e.badReady + 1;
    e.badFault = (in.sr & SR_FAULTS) ? e.badFault + 1 : 0;
  }
  if (in.adcNew) {
    e.vgapMv = in.vgapMv; e.igapMv = in.igapMv; e.tempMv = in.tempMv; e.vsysMv = in.vsysMv; e.haveAdc = true; e.lastAdc = now;
    e.badTemp = (in.tempMv < TEMP_HOT_MV || in.tempMv > TEMP_OPEN_MV) ? e.badTemp + 1 : 0;
    e.badVsys = (in.vsysMv < VSYS_MIN_MV || in.vsysMv > VSYS_MAX_MV) ? e.badVsys + 1 : 0;
  }
  if (e.link && since(now, e.lastRx) > LINK_US) e.link = false;
  bool srOk = e.haveSr && since(now, e.lastSr) <= STATUS_US, adcOk = e.haveAdc && since(now, e.lastAdc) <= ADC_US;
  bool trip = in.trip || (e.sr & SR_TRIP);

  // things that must be right whenever the power side is on
  if (e.st == ST_READY || pulsing(e)) {
    if (trip) { e.faultMask = e.sr & SR_FAULTS; lock(e, F_TRIP, now); }
    else if (!srOk || e.badSr >= 2) lock(e, F_STATUS, now);
    else if (e.badFault >= 2) { e.faultMask = e.sr & SR_FAULTS; lock(e, F_CHANNEL, now); }
    else if (e.badReady >= 2) lock(e, F_READY_LOST, now);
    else if (!adcOk) lock(e, F_ADC, now);
    else if (e.badTemp >= 3) lock(e, e.tempMv > TEMP_OPEN_MV ? F_NTC_OPEN : F_HOT, now);
    else if (e.badVsys >= 3) lock(e, F_SUPPLY, now);
  }
  if (pulsing(e)) {
    if (!in.sparkEn) halt(e, STOP_SPARK_EN, now);
    else if (!e.link) halt(e, STOP_LINK, now);
    else if (e.pushed != e.results && since(now, e.lastResult) > RESULT_US) lock(e, F_PULSE_ENGINE, now);
    else if (e.st == ST_PAUSE && since(now, e.stT) > PAUSE_US && e.pushed == e.results) { e.haveNotBefore = false; e.waitResult = false; e.good = 0; go(e, ST_PROBE, now); }
    if (e.st == ST_RUN && !e.gapBad && e.shortRun == 0 && e.fastRun == 0) e.runT = now;
    if (pulsing(e) && since(now, e.runT) > STUCK_US) halt(e, STOP_SHORT, now);
  }
  if (e.st == ST_RESETTING) {
    uint32_t t = since(now, e.stT);
    if (t > RESET_LOW_US + READY_WAIT_US) { e.fault = F_NONE; lock(e, trip ? F_TRIP : F_NO_READY, now); }
    else if (t > RESET_LOW_US + 20000 && !trip && srOk && !e.badSr && (e.sr & SR_READY) && adcOk) { e.fault = F_NONE; go(e, ST_READY, now); }
  }
  if (since(now, e.lastStat) >= STAT_US) { e.lastStat = now; sendStat(e, now); }

  out.arm = pulsing(e);
  out.feedOk = e.st == ST_RUN && e.shortRun == 0 && e.fastRun < FAST_STEP;
  out.resetLow = e.st == ST_RESETTING && since(now, e.stT) < RESET_LOW_US;
  uint32_t ms = now / 1000;
  out.led = e.st == ST_LOCKED ? (ms / 100) & 1 : e.st == ST_RUN ? 1 : (ms / 500) & 1;
  uint32_t d = e.set.dA * 1533 / 100; out.isetPermille = (e.haveSet && e.st != ST_LOCKED) ? d : 0;   // 5.0 A = 76.7%
}
