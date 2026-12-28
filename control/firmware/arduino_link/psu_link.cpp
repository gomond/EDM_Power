// Power supply link: pins, Serial1 and panel commands. Decisions are in psu_logic.h.
#include "edm_shared.h"
#include "psu_link.h"
#include "psu_logic.h"

static const int PSU_SPARK_EN_PIN = 12;    // high = sparks allowed. The control board also cuts the outputs with it
static const int PSU_FEED_OK_PIN = A3;     // high = safe to feed
static const unsigned long PSU_BYTE_US = 100;            // 115200 baud: 87 us a byte. Slower than that, so Serial1.write never waits
static const unsigned long PSU_PANEL_MS = 200;

static Psu psu;
static PsuOut psuOut;
static bool depthOn = false;
static long depthTicks = 0;

void psuSetup() {
  digitalWrite(PSU_SPARK_EN_PIN, LOW);
  pinMode(PSU_SPARK_EN_PIN, OUTPUT);
  digitalWrite(PSU_SPARK_EN_PIN, LOW);
  pinMode(PSU_FEED_OK_PIN, INPUT);
  Serial1.begin(115200);
  psuInit(psu, millis());
}

bool psuCutting() { return psu.cut != CUT_OFF; }

bool psuBlocksLetter(char cmd) {
  if (!psuCutting()) return false;
  return !(cmd == 's' || cmd == 'r' || cmd == 'x' || cmd == '\n' || cmd == '\r' || cmd == ' ');
}

static bool panelAlive() { return panelState.enabled && panelState.heartbeatSeen && !panelState.heartbeatTimedOut; }
static bool depthReached() { return depthOn && (edmFeedTowardLower ? encoderCount <= depthTicks : encoderCount >= depthTicks); }
static bool feedEndReached() {
  if (edmFeedTowardLower) return isLowerLimitActive() || encoderCount <= softLimitMinTicks() + POSITION_DEADBAND_TICKS;
  return isUpperLimitActive() || encoderCount >= softLimitMaxTicks() - POSITION_DEADBAND_TICKS;
}

static void holdAxis() {
  target = encoderCount;
  commandSpeedLimit = 0.0;
  lastMotionMs = millis();                 // a hold is not a stall
}

static void emitPsu() {
  Serial.print("PSU,"); Serial.print(millis());
  const char *s[] = {psuLinkOk(psu, millis()) ? psu.st.state : "NO_LINK", psu.st.gap, psu.st.fault};
  for (int i = 0; i < 3; i++) { Serial.print(","); Serial.print(s[i]); }
  Serial.print(","); Serial.print((unsigned long)psu.st.mask);
  Serial.print(","); Serial.print(PSU_CUT_NAME[psu.cut]);
  Serial.print(","); Serial.print(PSU_END_NAME[psu.end]);
  Serial.print(","); Serial.print(psu.st.dV / 10.0, 1);
  Serial.print(","); Serial.print(psu.st.dA / 10.0, 1);
  unsigned long v[] = {psu.gapPct, psu.st.open, psu.st.spark, psu.st.fast, psu.st.shorted};
  for (int i = 0; i < 5; i++) { Serial.print(","); Serial.print(v[i]); }
  Serial.print(","); Serial.print(psu.rate, 1);
  Serial.print(","); if (depthOn) Serial.print(ticksToMm(depthTicks), 3); else Serial.print("OFF");
  Serial.print(","); Serial.println((unsigned long)psu.crcErrors);
}

void psuService() {
  unsigned long nowMs = millis();
  for (int i = 0; i < 16 && Serial1.available() > 0; i++) psuRxByte(psu, Serial1.read(), nowMs);

  PsuIn in;
  in.ms = nowMs; in.us = micros();
  in.feedOk = digitalRead(PSU_FEED_OK_PIN) == HIGH;
  in.machineOk = isEnabled && !systemFault && !edmSimEnabled && !edmCycleComplete && panelAlive();
  in.atEnd = feedEndReached();
  in.atDepth = depthReached();
  in.overForce = homeJamCheckEnabled && edmLoadCellReady && loadCellDeltaAbs >= homeJamThresholdAbs;
  in.pos = encoderCount;
  in.lastStepUs = lastStepUs; in.stepHigh = stepPinHigh;
  psuTick(psu, in, psuOut);
  digitalWrite(PSU_SPARK_EN_PIN, psuOut.sparkEn ? HIGH : LOW);

  if (psu.cut != CUT_OFF) {
    if (psu.st.gap[0] == 'S' && psu.st.gap[1] == 'H') gapState = GAP_SHORT;
    else gapState = psu.st.gap[0] == 'S' ? GAP_SPARK : GAP_OPEN;
  }
  if (psu.ended) {
    psu.ended = false;
    isEnabled = false;
    holdAxis();
    stopPulses();
    if (psu.end == END_DEPTH) edmCycleComplete = true;
    Serial.print("EVT,0,PSU_CUT_END,"); Serial.print(psu.end == END_DEPTH || psu.end == END_STOP ? "INFO," : "WARN,");
    Serial.print(PSU_END_NAME[psu.end]); Serial.print(" fault="); Serial.println(psu.st.fault);
  }
  if (psu.haveRefused) {
    psu.haveRefused = false;
    Serial.print("EVT,0,PSU_REFUSED,WARN,"); Serial.println(psu.refused);
  }

  static unsigned long lastByteUs = 0;
  if (micros() - lastByteUs >= PSU_BYTE_US) {
    int c = psuTxByte(psu);
    if (c >= 0) { Serial1.write((uint8_t)c); lastByteUs = micros(); }
  }
  static unsigned long lastPanelMs = 0;
  if (panelState.enabled && nowMs - lastPanelMs >= PSU_PANEL_MS) { lastPanelMs = nowMs; emitPsu(); }
}

void psuApplyServo() {
  if (psuOut.move == 0) { holdAxis(); return; }
  // Far target: the speed is set by commandSpeedLimit, because one encoder tick (about 19 um) is wider than a spark gap.
  long far = 2 * SPEED_RAMP_TICKS;
  bool towardLower = (psuOut.move > 0) == edmFeedTowardLower;
  target = encoderCount + (towardLower ? -far : far);
  commandSpeedLimit = psuOut.rate < MIN_STEP_RATE ? MIN_STEP_RATE : psuOut.rate;
}

// ---- panel commands. arg[0] is the first value after the op
bool psuHandlePanelOp(const char *id, const char *op, const char *const *arg, int n) {
  bool mine = op[0] == 'P' && op[1] == 'S' && op[2] == 'U' && op[3] == '_';
  if (!mine) {
    if (!psuCutting() || psuSame(op, "STOP") || psuSame(op, "RESET") || psuSame(op, "CYCLE_DONE") || psuSame(op, "GET_STATUS") || psuSame(op, "GET_CFG")) return false;
    sendPanelErrCmd(id, op, "INVALID_STATE", "cutting: send STOP first");
    return true;
  }
  uint32_t v[5]; const char *why = 0, *code = "INVALID_STATE";
  if (psuSame(op, "PSU_SET")) {
    bool ok = n >= 5;
    for (int i = 0; ok && i < 5; i++) ok = psuNum(arg[i], v[i]);
    if (!ok) { code = "BAD_ARG"; why = "need on_us,off_us,amps_x10,channels,ign_us"; }
    else { code = "OUT_OF_RANGE"; why = psuSet(psu, v[0], v[1], v[2], v[3], v[4]); }
  } else if (psuSame(op, "PSU_SERVO")) {
    bool ok = n >= 4;
    for (int i = 0; ok && i < 4; i++) ok = psuNum(arg[i], v[i]);
    if (!ok) { code = "BAD_ARG"; why = "need target_pct,feed_sps,retract_sps,retract_um"; }
    else if (v[0] < 10 || v[0] > 80 || v[1] < 1 || v[1] > 400 || v[2] < 20 || v[2] > 4000 || v[3] < 40 || v[3] > 5000) {
      code = "OUT_OF_RANGE"; why = "10-80, 1-400, 20-4000, 40-5000";
    } else {
      psu.targetPct = v[0]; psu.feedRate = v[1]; psu.retractRate = v[2]; psu.retractTicks = labs(mmToTicks(v[3] / 1000.0f));
      if (psu.retractTicks < 2) psu.retractTicks = 2;
    }
  } else if (psuSame(op, "PSU_DEPTH")) {
    if (n < 1 || !arg[0][0]) { code = "BAD_ARG"; why = "need depth in um, or OFF"; }
    else if (psuSame(arg[0], "OFF")) depthOn = false;
    else if (!psuNum(arg[0], v[0])) { code = "BAD_ARG"; why = "need depth in um, or OFF"; }
    else if (v[0] > (uint32_t)(SOFT_LIMIT_MAX_MM * 1000.0f)) { code = "OUT_OF_RANGE"; why = "beyond soft limit"; }
    else { depthTicks = mmToTicks(v[0] / 1000.0f); depthOn = true; }
  } else if (psuSame(op, "PSU_RESET")) {
    why = psuReset(psu, millis());
  } else if (psuSame(op, "PSU_CUT")) {
    if (n >= 1 && psuSame(arg[0], "0")) { psuEnd(psu, END_STOP); }
    else if (n < 1 || !psuSame(arg[0], "1")) { code = "BAD_ARG"; why = "need 0 or 1"; }
    else if (!panelAlive()) why = "panel heartbeat needed";
    else if (edmSimEnabled) why = "turn SIM off first";
    else if (!isHomed) { code = "NOT_HOMED"; why = "home first"; }
    else if (depthReached()) why = "already at depth";
    else if (feedEndReached()) why = "at travel limit";
    else if ((why = psuCut(psu, millis())) == 0) {
      edmCycleComplete = false;
      edmShortRetractActive = edmShortPauseActive = false;
      isEnabled = true;
      holdAxis();
      lastEncoderForStall = encoderCount;
      motionCommandStartedMs = millis();
    }
  } else { code = "UNKNOWN_OP"; why = "unsupported op"; }
  if (why) sendPanelErrCmd(id, op, code, why); else sendPanelAckCmd(id, op);
  return true;
}
