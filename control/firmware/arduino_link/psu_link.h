// Power supply link: hooks called from ArduinoEDM (see ArduinoEDM.patch).
#pragma once
void psuSetup();                       // first thing in setup()
void psuService();                     // every loop(), after the panel heartbeat check
bool psuCutting();                     // a real cut owns the axis
void psuApplyServo();                  // instead of applyEdmGapControl() while cutting
bool psuHandlePanelOp(const char *id, const char *op, const char *const *arg, int argCount);
bool psuBlocksLetter(char cmd);        // single-letter commands refused during a cut
