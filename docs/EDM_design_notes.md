# EDM power supply: design notes

Brought over on 2026-12-28 from the claude.ai chat "EDM power supply design".
This is an organised
record of the design content, not a word-for-word transcript. Items under "Review
notes" at the end were added during the import and were not in the chat.

**Latest: main board Rev H (section 22), four add-on boards Rev C (sections 15, 20, 21), ignition and control boards Rev A. Later sections override earlier ones.**
**Rev D text below is the earlier single-project version.**

**Status: draft. The machining stage (sections 14-15) and protection (section 16) are drawn in KiCad as Rev D
and work in simulation with approximate models. Nothing is built, and some parts are not selected. Rev B (section 12) is unstable: do not build it.**

## 1. Requirement

- Single-phase, high-power sinker (spark erosion) EDM supply.
- Mains: 240 V, 15 A outlet (Australian GPO).
- KiCad 10.0.8 on Windows 11.

## 2. How the design evolved

| Step | Design | Outcome |
|---|---|---|
| 1 | 90 V bus, MOSFET channels, 3-10 ohm ballast resistors | Works, but about 1.3 kW of heat. Replaced. |
| 2 | Two supplies: 120 V ignition + 33 V machining, 0.15 ohm sharing resistors | Current direction, but the machining branch had no real current limit. |
| 3 | Same two supplies, with an active current source in each machining channel | **Current design.** |

## 3. Current design

### Power paths

- **Ignition:** 120 V, 3 A supply -> D1 (3 A fast) -> R1 (75 ohm) -> Q1 (200 V FET) -> ELECTRODE.
  Its only job is to break down the gap.
- **Machining:** 33 V, 60 A supply -> D2 (200 V, 60 A) -> MACH_BUS -> 8 identical channels -> ELECTRODE.
  Carries nearly all the power.
- **Return:** workpiece is on the common 0 V.
- **Handover:** when the gap fires, its voltage collapses. A comparator sees it fall below
  about 40 V, turns the machining channels on within about 1 us, then turns ignition off.
- **Gap sense:** R3 390k / R4 10k divider (120 V -> about 3 V, 33 V -> about 0.8 V).

![Block diagram](images/1-two-supply-block-diagram.png)

### Operating point

| Item | Value |
|---|---|
| Peak gap current | 40 A (8 channels x 5 A) |
| Maximum duty | 50% (20 A average) |
| Arc voltage | about 25 V |
| Gap power | about 500 W |
| Input power | about 0.7 kW |
| Mains draw | about 4 A |
| Machining transformer | about 1 kVA |
| Bulk capacitors, 33 V bus | 63-80 V rated |

The outlet allows about 12 A continuous (2.9 kW), so there is room to go higher later.
The chat estimated roughly 100 A peak or more.

### Machining channel (1 of 8, Rev A - replaced by Rev B in section 12)

![Machining channel](images/3-machining-channel-revA.png)

| Ref | Value | Connections / purpose |
|---|---|---|
| D2 | 200 V, 60 A | +33V -> MACH_BUS. Blocking diode, shared by all 8 channels |
| Q2 | 200 V FET, linear-mode rated | Drain MACH_BUS, source SN, gate from R5 |
| R2 | 0.1 ohm, 5 W | SN -> ELECTRODE. Current sense |
| U2 | Fast op-amp | + = REF, - = SN, supplies +12F and ELECTRODE |
| R5 | 10 ohm | U2 output -> Q2 gate |
| R6 | 10k | Q2 gate -> ELECTRODE pull-down |
| D3 | 150 V TVS | MACH_BUS -> SN. Drain-source clamp |
| U3 | Isolated DC-DC | +12V / 0V in, +12F / ELECTRODE out |
| U4 | Isolated command | EN = ON_1, SET = I_SET, OUT = REF |

- **Current setting:** I = REF / R2. REF = 0.5 V gives 5 A per channel. REF = 0 V is off.
- **Floating side:** U2, R5, R6 and the outputs of U3 and U4 use ELECTRODE as their 0 V.
- **Heat:** each FET drops about 6 V at 5 A, so about 30 W per channel at peak, or about
  120 W average over 8 channels at 50% duty. If the arc dips to about 18 V this roughly doubles.

### Why these ratings

- Q1/Q2 were first drawn as 100 V for Q2. During ignition the electrode is near 120 V and
  lifts Q2's drain through its body diode; when the gap fires Q2 sees about 95 V. So 200 V.
- D2 sees about 90 V in reverse for the same reason, so 200 V as well.
- D3 needs a stand-off just above 120 V, with its clamp voltage checked against the FET
  rating. If the margin is thin, use 250 V FETs.

### Known risks

- **dV/dt:** the floating side jumps between about 25 V and 120 V in nanoseconds. U3 and U4 need
  tens of kV/us common-mode transient immunity.
- **Loop speed:** the regulator must settle well inside the shortest on-time (about 2 us).
  The feedback capacitor and gate zener are not drawn yet.
- **Short pulses:** if the loop can't settle in time, finishing pulses need another method.
- **Safe operating area:** check the FET at the longest pulse and lowest arc voltage.

## 4. Control, sensing and protection requirements

- On-time about 2 us to 2 ms, off-time about 2 us to 5 ms, set independently, with a duty limiter.
- Servo on average gap voltage, targeting about 35-50% of open-circuit voltage.
- Classify each pulse as open, spark, arc or short, and measure ignition delay.
- If the gap stays below about 10-15 V for several pulses, extend off-time or retract the quill.
- Reversible polarity. Graphite or copper on steel normally runs electrode positive.
- Channels individually selectable, for current steps such as 5, 10, 20 and 40 A.
- Optional separate low-energy RC stage for finishing.
- Per-channel overcurrent, over-temperature, oil level and E-stop.

## 5. Mains side requirements

**The design is in section 32.** It uses ready-made isolated supplies, which already contain the rectifiers, soft-start and input fuses.

- Two isolated, rectified supplies. Nothing at the gap may be mains-referenced.
- Bulk capacitors, bridges on heatsinks, fuses on the mains input and DC buses.
- Soft-start: 10-20 ohm resistor or NTC in the primary, shorted by a contactor after 0.5-1 s.
- Bleeder resistors on the bulk capacitors.
- Frame earthed, RCD, interlocked E-stop that drops the bus, thermal cutouts on heatsink and transformer.
- Have a licensed electrician check mains wiring, transformer connection and earthing before first power-up.

The earlier figures of 2.5-3 kVA, 65-70 V secondary, 20,000 uF, 125-160 V capacitors and a
12 A slow-blow fuse were for the replaced 90 V design. **Resize them for 120 V / 33 V.**

## 6. Layout rules

- Keep the high-current loop (bus caps -> FET -> sense resistor -> gap -> return) short and wide,
  with film or electrolytic capacitors right at the switch bank.
- Electrode and work leads twisted or run as a close pair, 16-25 mm2 or more for 40 A.
- Separate the power, heat and control zones.
- Star ground for logic. No pulse return current through logic ground.

## 7. Operating safety

- Use proper EDM oil or a high-flash-point dielectric, with at least 40-50 mm over the work.
- Oil level sensor must kill the pulses. Keep an extinguisher nearby and don't run unattended.
- Treat the whole output stage as live.

## 8. Still to design

1. Done: mains side, with ready-made supplies instead of transformers (section 32).
2. Done: handover and gap-detect logic, drawn with draft pulse code (section 26).
3. Done: Q2 selected and simulated (section 15).
4. Ignition switch Q1's isolated gate drive and clamp.
5. Control board drawn (section 26). Still open: firmware, servo behaviour, adaptive off-time, polarity reversal, finishing mode.
6. Done: protection circuits (section 16).
7. Real part selection for everything.

The machining channel is drawn. Next candidates are the mains side and the handover logic.

## 9. KiCad tooling

- KiCad 10 only supports IPC plugins in the PCB editor, so Konnect has no schematic editor button.
- Schematic changes are file-based: close and reopen the sheet in KiCad afterwards.
- Konnect is installed at
  `C:\Users\gomond\OneDrive\Documents\KiCad\10.0\3rdparty\plugins\com_github_mixelpixx_konnect\bin\konnect.exe`.
  Registering it with Claude was suggested in the chat, but not confirmed as done.
- Preference from the chat drawings: one sheet at a time, net labels rather than long wires, then run ERC.

## 10. Review notes (added during import, not from the chat)

- **D3 against Q2 (fixed in Rev B).** A typical 150 V TVS clamps at around 200 V or more at rated pulse
  current, so it does not reliably protect a 200 V FET. 250 V FETs look like the better default.
  Confirm against real datasheets.
- **Off-state is not guaranteed (fixed in Rev B).** With REF = 0 V and no current, both U2 inputs sit at its
  negative rail, so op-amp offset could leave Q2 partly on. Add a positive shutdown or a small offset.
- **Polarity reversal isn't covered** by the current topology, which fixes the electrode positive.
- **33 V supply rating** is given as 60 A in the drawing, against 40 A peak and 20 A average in the
  sizing. Decide which one governs.

## 11. Superseded drawing

Kept for reference only. Q2 is under-rated at 100 V here and the machining branch has no current limit.

![Superseded stage](images/2-two-supply-stage-superseded.png)

## 12. Machining stage Rev B (drawn in KiCad, 2026-12-28 - unstable, see section 13)

Files: `EDM_Power.kicad_sch` (main sheet) uses `machining_channel.kicad_sch` eight times.
`EDM.kicad_sym` holds two generic symbols (op-amp, isolated DC-DC). Printable copy:
[EDM_Power_schematic_revB.pdf](EDM_Power_schematic_revB.pdf).

![Main sheet](images/4-main-sheet-revB.png)
![Machining channel](images/5-machining-channel-revB.png)

Channel parts are numbered by channel: Q102 is Q2 in channel 1, Q802 is Q2 in channel 8.

**Changes from Rev A**
- Q2 is now 250 V and D3 is a 1.5KE160A (136 V stand-off, about 219 V clamp).
- The on/off command is inverted: **OFF high = channel off**, replacing ON_1. U4 (ISO7720) outputs
  go high if its input side loses power, so that failure turns the channel off.
- Q3 shorts REF to 0 V when off. R8 (100k) with R7 (1k) adds about 50 mV at U2's (-) input, so
  op-amp offset cannot leave Q2 partly on.
- I_SET is now a PWM signal, filtered on the floating side: V(IREF) = 5 V x duty x 300/2300.
  I = (V(REF) - 0.0495) / 0.099, so 5 A needs about 84% duty and 100% duty is limited to about 6 A.
- Added gate zener D4, feedback capacitor C5, 5 V floating regulator U5 and decoupling.
- C1 is on +33V, not MACH_BUS, because MACH_BUS rises to about 120 V during ignition.

**ERC:** 0 errors, 8 warnings. All 8 are "GND2 not connected to ground net" on U4, which is intended:
that side floats on ELECTRODE.

**Still open on this stage**
- Select Q2 (check linear-mode SOA), U2 (input range must include V-, enough output current for Q2's gate),
  U3 (high CMTI, low coupling capacitance), D2 and C1. No footprints are assigned.
- Replace the current loop: simulated and found unstable, see section 13.
- No overcurrent or fault feedback from the channels yet.
- J1 and J3 are temporary stand-ins for the mains side and control sheets.

## 13. Simulation of the machining channel (2026-12-28)

Run in KiCad's own ngspice, with the channel 1 netlist exported from the Rev B schematic. Scripts are in
`simulation/`. **The FET, op-amp, diodes and arc are generic models, not real parts**, so treat the
numbers as guidance. Two FETs were tried: "small" (about 2-3 nF) and "big" (about 9-12 nF).
Eight channels share one cable, so cable inductance counts eight times over for each channel.

![Rev B against the switched gate](images/6-simulation-revB-vs-switched-gate.png)

### Results

1. **Rev B's current loop is unstable.** With one channel on it swings by 4-10 A instead of holding 5 A.
   Cable inductance acts through Q2's gate-drain capacitance and adds a resonance near 0.5-1 MHz.
   A faster or stronger op-amp did not fix it. The only stable compensation found took about 13 us to rise.
2. **Rev B's off-state works.** The gate stays at 0.1 V with a 40 mV op-amp error. Without R8, 0.4 A leaks.
3. **Cable inductance limits the pulse edge.** Only about 8 V is left over to drive the current up:

   | Total loop inductance, 8 channels on | Time to 90% of 40 A |
   |---|---|
   | 0.25 uH | about 1.8 us |
   | 0.5 uH | about 3.2 us |
   | 1 uH | about 6 us |
   | 2 uH | about 12.6 us |

   One channel alone reaches 5 A in about 0.5-1 us. So short pulses suit few channels, not all eight.
4. **D3 needs help at turn-off.** At 2 us on / 2 us off it absorbs about 8 W per channel, too much for a
   1.5KE part. A freewheel diode from 0 V to ELECTRODE cuts that to under 1 W. Its cost is that cable
   current keeps flowing in the gap for about 1.6 us at 1 uH and 40 A.
5. **Q2 heat:** about 10-16 W average per channel at 50% duty. If the gap shorts and pulses continue, expect
   roughly 65-70 W per channel (estimate), so short detection must cut the pulses.

### Recommended change (idealised test; the real circuit is in section 14)

Switch the gate directly between 0 V and a stored level, and let a slow integrator trim that level from the
R2 current, sampling only late in the pulse. The cable resonance is then outside the loop.

- Stable in every case run: 1 and 8 channels, 0.1-2 uH, both FETs, and a gap shorting mid-pulse.
- Settles to about 4.9-5 A. Small FET peaks at 5.9 A for about 0.2 us; big FET peaks at 7.3-7.5 A for about 1 us.
  So choose a FET with **low gate-drain capacitance**.
- The integrator needs a hard upper clamp. When pulses are too short to reach 5 A it keeps raising the level,
  and the next long pulse could then overshoot. This case has not been simulated.
- Tested with ideal switching and sampling. The real driver and sample switch still have to be designed.

## 14. Machining stage Rev C (drawn and simulated, 2026-12-28)

Printable copy: [EDM_Power_schematic_revC.pdf](EDM_Power_schematic_revC.pdf). Rev B files are kept in
`EDM_Power-backups/revB-2026-12-28`.

![Main sheet](images/7-main-sheet-revC.png)
![Machining channel](images/8-machining-channel-revC.png)

### How a channel works

- **Gate switch:** U7 (TMUX6219) connects Q2's gate to VLVL (on) or ELECTRODE (off).
- **Slow trim:** U2 (OPA197) integrates the difference between IREF and the R2 voltage, and sets VLVL. U6 connects
  it only while HOLD is low. Between samples the level is stored.
- **Set current:** I = V(IREF) / 0.1 ohm, and V(IREF) = 5 V x duty x 300/2300. 5 A needs about 77% duty; 100% gives about 6.5 A.
- **Limits:** D5 (9.1 V, was 6.8 V) stops VLVL rising past about 9.6 V. Q4 limits a runaway to about 9 A cold, 7 A hot.
- **Turn-off:** D6 on the main sheet lets the cable current freewheel.

### Control signals (controller must provide)

| Signal | Meaning |
|---|---|
| OFF_1 to OFF_8 | High = channel off |
| HOLD (shared) | High = keep the stored level. Take low only late in the pulse, once current has settled, and high before OFF |
| ISET_PWM (shared) | Current setting |

- For pulses too short to reach full current, leave HOLD high.
- The level starts at zero at power-up, so the controller must run some longer pulses with HOLD going low
  before relying on short ones. Changing the current setting also needs a few pulses to settle.
- Channels that are off during a HOLD sample are protected by U8.
- If U4's input side loses power, OFF and HOLD go high (off). If the floating 5 V fails, U7 should open and R6 holds Q2 off.
  These two cases come from datasheets; they were not simulated.

### Simulation results (generic FET models and D5 = 6.8 V; section 15 has the chosen Q2)

![Rev C pulses](images/9-simulation-revC.png)

| Case (small FET) | Time to 90% | Peak | Settles to |
|---|---|---|---|
| 1 channel, 0.25 uH | 0.8 us | 6.1 A for 0.2 us | 5.0 A |
| 1 channel, 1 uH | 1.3 us | 5.7 A | 5.0 A |
| 8 channels, 0.25 uH | 2.1 us | 5.5 A each | 5.0 A each |
| 8 channels, 1 uH | 6.4 us | 5.3 A each | 5.0 A each |
| 2 us pulses, 1 channel, 0.25 uH | 0.8 us | 6.0 A | about 5 A |

- Stable in all 27 cases, including a gap short, arc dip, 3-5 V threshold spread, and hot limiter.
- The big FET peaks at 7.3 A for about 0.9 us, so low gate-drain capacitance still matters.
- Turn-off is about 0.2 us after OFF goes high. D3 absorbs about 3 uJ per pulse (about 0.8 W at 250 kHz).
- An ADG419 (about 45 ohm) was tried for U7 and overshot to 7.4 A. A low-resistance switch is needed.

### Still open

- Select U3, D2, D6 and C1 (Q2 is chosen, section 15). No footprints are assigned.
- U7 briefly carries more than its continuous current rating when charging the gate. Check against TI's guidance.
- Check TS5A3159 switch polarity and the ISO6741 enable pins against their datasheets. TMUX6219 was checked.
- Reversing polarity has to happen after D6.
- Q2 heat in a sustained short: the short-detection logic must cut the pulses.
- U4's return channel (OUTD) now carries the FAULT signal (section 16).

## 15. Q2 selection: IXTP30N25L2 (2026-12-28)

Littelfuse/IXYS Linear L2, TO-220, pins G-D-S, tab = drain. Values from datasheet DS100919B (Mouser copy):

| Item | Value |
|---|---|
| Ratings | 250 V, 30 A, 355 W, Tj 150 C max |
| RDS(on) | 140 mohm max at 25 C, about 2x when hot |
| Ciss / Coss / Crss at 25 V | 3200 / 430 / 130 pF typ. Crss is about 1000-1800 pF at 5-15 V (graph) |
| gfs | 11 S typ at 15 A, about 5.5 S at 5 A (graph) |
| Gate voltage for 5 A | about 6.4 V typ at 25 C (graph). VGS(th) 2.5-4.5 V |
| Thermal resistance | 0.35 C/W junction-case, 0.50 C/W case-sink (TO-220) |
| Guaranteed SOA | 214 W at 200 V, 1.07 A, 75 C case, 2 s |

- **SOA:** the DC curve at 75 C case allows about 7 A at 30 V. A shorted gap at 5 A is 150 W during the pulse, so it is inside
  even as DC. Limiter-level current (7-9 A) is inside for pulses, not for continuous DC.
- **D5 changed from 6.8 V to 9.1 V.** VLVL must reach Q2's gate voltage plus 0.5 V. With 6.8 V a high-threshold part
  stalled at 2.5 A in simulation.
- **Heatsink (superseded, see section 33: one per add-on board):** all eight tabs are MACH_BUS, so they can share one heatsink without insulators. It is then live at up to
  about 120 V: isolate it from the frame and guard it.
- **Heat above the heatsink temperature (0.85 C/W):** about 14 C at 16 W normal, 60 C at 71 W with the gap
  shorted at 50% duty (an earlier 44 W figure was wrong: it covered only half a shorted pulse). A runaway into a short is
  about 124 W (105 C rise), so protection must cut the pulses.
- **Alternatives:** IXTH30N25L2 is the same die in TO-247. IXTH44N25L2 has nearly twice the capacitance.
- **Rejected:** Mitsubishi CM200DY-12H IGBT module as Q2 (switching part, too slow). Possible use: cutoff for the 33 V supply.

Simulated with a model fitted by eye to the typical curves (`simulation/revC_Q2_cases.py`):

| Case | Time to 90% | Peak | Settles to |
|---|---|---|---|
| 1 channel, 0.25 uH | 1.0 us | 7.1 A | 5.0 A |
| 8 channels, 0.25 uH | 2.3 us | 5.9 A each | 5.0 A each |
| 8 channels, 1 uH | 6.9 us | 5.5 A each | about 5 A, 0.4 A ripple left |
| 1 channel, gap shorted, 0.25 uH | 1.1 us | 10.1 A | 5.2 A |
| 2 us pulses, 1 channel, 0.25 uH | 1.2 us | 6.8 A | still ringing, about 5-7 A |

Reaches 5 A for effective thresholds of 3.5 to 5.7 V (an assumed spread). Runaway settles at 7.1-8.8 A, with peaks to 16 A for a
short on the first pulse.

Still to confirm: small-quantity stock (DigiKey showed factory stock, 24 week lead time), and a bench test of one channel.

### Q2 changed to the IRFP460, TO-247 (add-on Rev C, 2026-12-29)

**Decided:** the add-on board now takes a TO-247, fitted with the IRFP460 first. The rest of section 15 above describes the earlier IXTP30N25L2.

Mouser Australia, AUD for 10: IXTP30N25L2 (TO-220) minimum order 300; IXTA30N25L2 (D2PAK) $156.70, in stock; IXTH30N25L2 (TO-247) $343.40, 20 days;
**IRFP460PBF (TO-247) $66.80, 8,821 in stock.**

- `simulation/irfp460_cases.py`: with a model fitted by eye to the Vishay 91237 graphs, the IRFP460 works in all 14 channel cases with no other part changed. Peaks are up to
  about 11% higher and it rings a little longer. Stuck full on, it settles at 8.8 A (IXTP 8.5 A) after an 18 A peak (IXTP 14 A). D5 can stay 9.1 V.
- Heat: 0.45 + 0.24 C/W against 0.85, so the chip runs cooler: about 126 C at the 70 C trip with the gap shorted (IXTP 136 C).
- Hot chip (RDS(on) doubled): still 5 A at a 25 V gap; 4.4 A at 28 V, rising slowly. On the real board supply all 17 cases behave as before; capacitor ripple within 0.2 A.
- **Weak point:** its safe-area graph stops at 10 ms and has no DC line, so repeated linear pulses are not guaranteed. The 10 ms line allows about 13 A at 28 V with an 85 C case,
  but average heating is continuous. Whole-chip hot-spot factor (VDS x dI/dT x Rth): 0.15 normal, 0.3 dirty arc, 0.6 shorted. 1 is runaway, and an uneven chip gets there sooner.
- **Bench test needed before building all four boards:** one channel, heatsink hot, gap shorted, longest pulses at 50% on. If it fails, fit IXTH30N25L2.
- The TO-247 footprint takes either the IRFP460 or the guaranteed IXTH30N25L2 (same pin order), so the choice can be made after a bench test.
- Buy Vishay IRFP460PBF from a main distributor only. Not the IRFP460A, LC, B or H: different chips.

## 16. Protection (Rev D, 2026-12-28)

Printable copy: [EDM_Power_schematic_revD.pdf](EDM_Power_schematic_revD.pdf). New sheet: `protection.kicad_sch`.
Rev C files are in `EDM_Power-backups/revC-2026-12-28`.

![Main sheet](images/10-main-sheet-revD.png)
![Protection sheet](images/11-protection-revD.png)

**Goal:** affordable. Uses cheap common parts, and the CM200DY-12H IGBT module already on hand as the cutoff switch.

**Any trip** sets one latch, which forces all channels off, opens Q903 (33 V line) and drops the mains contactor.
It works without the controller. It starts up tripped, needs RESET, and will not reset while the fault remains.

| Trip | Level | Time (calculated) |
|---|---|---|
| Total gap current | 80 A | sensed in 3-6 us, gap current gone by 23-41 us with 47 uF after the cutoff. **About 2.7 ms with four add-on boards** (section 18) |
| Channel average current (U9 in each channel, sent back through U4) | 3.1 A, 10 ms filter | 10-22 ms; under 1 ms for a shorted Q2 during an arc |
| Gap shorted (over 3 A and under 10 V) | averaged, 0.47 s filter | 0.2-0.6 s |
| Heatsink | 70 C (10k NTC; was 60 C, see section 33) | slow |
| Safety loop: E-stop, oil level, 85 C thermostat in series | open | relay drop-out time |
| Channel floating supply or 3.3 V supply lost | - | at once |

- Normal running does not trip: the channel average peaks at 2.75 A (2 ms on / 2 ms off). Eight channels into a shorted
  gap peak at 68 A.
- With the +/-5% 5 V regulator, 1% resistors and comparator offset, the channel trip is about 2.9-3.4 A.
- Signals SHORT, IGAP, VGAP, TEMP, TRIP and FAULT_1 to FAULT_8 go to the controller on J4. The controller should react to
  SHORT within a few pulses (longer off-time or retract). The hardware timer is only the backup.
- **The 33 V supply should now be about 35 V**, because the IGBT drops about 1.5-2 V.

**How it was checked:** trip levels from the netlist values (`simulation/protection_trips.py`), and the short timer with
channel waveforms (`simulation/protection_short_timer.py`, levels in `protection_levels.py`). Switch-off time was assumed to be
4 or 8 us. The logic, latch, E-stop loop and power-up were checked by reasoning and netlist, not simulated.
Three single-channel or shorted 200 us cases did not converge, so they have no result.

**Still open**
- Datasheets not read for: INA240A1, HCPL-3120, TLV7031, LM339/LM393, MCP130 and the CM200DY-12H. Confirm before ordering.
- Test the IGBT module, and measure its drop and switch-off time with a 15 V gate.
- F901 must be a DC fuse rated above 35 V. It is the only protection if MACH_BUS shorts straight to 0 V while Q903 stays on.
- The ignition stage must also be switched off by TRIP when it is drawn.
- Mains fuse, RCD, earthing, soft-start and bleeders belong to the mains side.
- R909 must be low inductance (under 1.5 nH), or fast edges add a false reading.

## 17. Board split (decided 2026-12-28)

**Decided:** 8 channels, built as four identical 2-channel add-on boards. Prototype PCBs come in batches of 5 or 10, so one
batch of 5 gives the 4 boards plus a spare. Build and test one board before filling the others.

**Both are now drawn: add-on board in section 18, main board in section 19. The original proposal was:**
- **Main board:** protection, control and status headers, output, and four add-on headers. Each header carries its own OFF and FAULT
  pair, so the add-on boards need no address jumpers.
- **Add-on board:** 2 channels, target 100 x 100 mm if it fits.
- **Signal cable, 10-way:** +12V, +3V3, 2 x GND, ISET_PWM, HOLD, OFF_A, OFF_B, FAULT_A, FAULT_B.
- **Power terminals:** +33V, 0V, ELECTRODE.
- Move D2, D6 and C1 onto each add-on board as smaller parts, to keep the fast current loop short. Needs simulating.
- Add pull-ups on OFF and HOLD on the add-on board, so an unplugged signal wire means off.
- In KiCad the add-on board needs its own project, because a project holds one PCB.

## 18. 2-channel add-on board Rev A (drawn 2026-12-28)

Own KiCad project: `addon_2ch/addon_2ch.kicad_pro`. Printable copy: [addon_2ch_schematic_revA.pdf](addon_2ch_schematic_revA.pdf).
93 parts. ERC: 0 errors, 2 expected GND2 warnings. Both channels have the same wiring and values as the tested Rev D channel.

![Add-on board](images/13-addon-2ch-revA.png)

- `addon_2ch/machining_channel.kicad_sch` is now the **only** copy of the channel. The Rev D one is in the backups.
- J1 ribbon: 1 +12V, 2 GND, 3 +3V3, 4 GND, 5 ISET_PWM, 6 HOLD, 7 OFF_A, 8 OFF_B, 9 FAULT_A, 10 FAULT_B.
- 0VP (power return) and GND (signal ground) are separate on this board and must meet only on the main board.
- F1 (10 A, at least 40 V DC) limits what a failed board can draw from the supply. It does not stop its own capacitors.

### Supply simulation (`simulation/addon_supply_cases.py`)

Assumed 1 uH shared supply lead, 0.3 uH per board, 0.5 uH gap cable.

- **Film capacitors alone fail:** with 8 channels at 20 us on / 20 us off the feed resonates, and current drops to about 1.4 A.
- 4.7 uF film + 3 x 330 uF holds the bus within 32.4-33.3 V, and pulses of 5 us and longer end at 4.7-5.1 A average.
- Ripple in C2-C4 together: up to 5.7 A across the values tried, 5.2 A with these values. So 2 A or more each.
- With all 8 channels on, 2 us pulses only reach about 2.5 A each (cable inductance). Use 1 or 2 channels for short pulses.

### Consequences for the main board

- **Slower fault clearing.** About 4 mF now sits after Q903. If a Q2 shorts while the gap is shorted, the capacitors feed about
  220 A at first, gone in about 2.7 ms, with about 1.3 J in R2. Expect a mark on the work.
- **Inrush.** Q903 closing onto 4 mF of empty capacitors could draw hundreds of amps. Solved by the precharge in section 19.
- D2, D6 and C1 moved off the main board (done in Rev E).

### Still open

- MBR20200CT datasheet not read: check its 200 V rating margin and surge rating (needs about 220 A for about 1 ms).
- Pick C1-C4 (ripple rating), F1, U3 and the connectors. Assign footprints and lay out, target 100 x 100 mm.

## 19. Main board Rev E, now Rev F (2026-12-28)

`EDM_Power.kicad_sch` is now the main board: protection, precharge and headers for four add-on boards.
Printable copy: [EDM_Power_schematic_revE.pdf](EDM_Power_schematic_revE.pdf). ERC: 0 errors, 0 warnings.
Rev D is in `EDM_Power-backups/revD-2026-12-28`.

![Main board](images/14-main-board-revE.png)
![Protection](images/15-protection-revE.png)

- J11-J14: ribbons to boards 1-4 (channels 1-2, 3-4, 5-6, 7-8). J21-J24: 1 = +33V, 2 = 0 V, 3 = ELECTRODE.
  Pin-for-pin match with the add-on board checked from both netlists.
- J4 (status) grew to 17 pins: READY is pin 15, GND is 16 and 17.

### Precharge

1. RESET closes K901 (mains contactor) and K902. K902 charges the boards through TH901, a 22 ohm PTC.
2. U910A waits until the boards are within about 4 V of the supply. U910B needs the supply above about 22 V.
3. Then PRE_OK goes high: Q903 closes, READY goes high, and U903D releases the channels.

- **Interlock:** the OFF gates now use OFF_ALL (= not PRE_OK) in place of TRIP_L. A trip drops RUN, which pulls PRE_OK low
  through R944, so a trip still turns every channel off. The added delay should be well under 1 us (reasoned, not simulated).
- R945 is 10k so that a READY wire shorted to 3.3 V cannot hold PRE_OK high.
- A shorted board shows up as READY never arriving. **Nothing trips on that by itself:** the controller should report a fault after 2 s.

Simulation (`simulation/precharge_cases.py`, behavioural parts, assumed PTC thermal model and supply impedance):

| Case | Result |
|---|---|
| 4 boards | Q903 closes 0.2 s after RESET, 77 A brief peak (94 A with a stiff supply) |
| 1 board / none | closes after 54 ms / 8 ms |
| Supply 30 V, 40 V, or 0.5 s to rise | works |
| Controller firing all the time | works, channels held off until READY |
| One board shorted, or leaking through 100 ohm | Q903 stays off, PTC limits itself (short: 0.04 A) |
| One board leaking through 220 ohm | Q903 closes: a leak this small is not detected |

### Still open

- Choose TH901: 22 ohm cold, 60 V or more, able to take 1.8 A peak and about 2.5 J without tripping.
- F901 must tolerate the brief 77-94 A peak (time-delay type) and be rated for the supply voltage in DC.
- +12 V supply: allow about 1.5 A (estimate).
- Footprints and layout. The main board needs heavy copper or bus wire for 40 A.

## 20. Add-on board parts chosen, Rev B (2026-12-28)

Shopping list: `addon_2ch/addon_2ch_parts_list.csv`. Each schematic part has its part number in the `Part` field and a KiCad footprint.
Every footprint's pads match the symbol's pins. Printable copies: [add-on Rev B](addon_2ch_schematic_revB.pdf),
[main board Rev F](EDM_Power_schematic_revF.pdf). Previous versions: `EDM_Power-backups/revE-addonA-2026-12-28`.

![Add-on Rev C](images/16-addon-2ch-revC.png)

**Rev C (2026-12-29):** Q102 and Q202 are now TO-247 (section 15). Nothing else changed: the netlist is identical. Print: [add-on Rev C](addon_2ch_schematic_revC.pdf).

**Error fixed:** the isolated supply symbol had pins 1 and 2 swapped. Real SIP-4 modules (Murata MEE1S, RECOM RO) are 1 = -Vin,
2 = +Vin, 3 = -Vout, 4 = +Vout. Corrected for U103/U203 and for U909 on the main board. Do not build from add-on Rev A or main Rev B-E.

| Part | Choice | Why |
|---|---|---|
| U103, U203 | B1212S-1WR3, or Murata MEE1S1212SC | About $1 at LCSC. Same pin order expected: check the sheet of the brand bought |
| R102, R202 | Bourns MT5-0R1F1, 0.1 ohm 5 W (was Ohmite 15FR100E, discontinued) | Metal element, to survive the 1.9 J fault pulse better than a small SMD part |
| D2, D6 | STPS20200CT, or MBR20200CT | onsemi lists its MBR20200CT as obsolete. Other makers still list it |
| C2-C4 | Panasonic EEU-FR1J471, 470 uF 63 V | 1.995 A ripple each, 27 mohm |
| C1 | WIMA MKS4D044705G00KSSD | 4.7 uF 100 V, 22.5 mm pitch |
| F1 | Littelfuse 0997010.WXN in Keystone 3568 | 10 A, 58 V DC |
| J2 | 3-way 5.08 mm screw terminal | Replaces J2 + J3. Same order as J21-J24: +33V, 0 V, ELECTRODE |

### Rerun with the 470 uF capacitors

- Pulses unchanged: 5.0 A settled, bus 32.4-33.3 V.
- Ripple per board is 5.4 A or less, except 6.4 A with 2 channels at 100 us (2.1 A each, 7% over the 105 C rating). Accepted because
  the board should run far cooler than 105 C. This depends on the assumed supply impedance.
- Precharge takes 0.28 s. Q903 peak is 89 A, or 106-113 A with a 40 V or very stiff supply. TH901 must absorb about 3.5 J.
- Shorted Q2 with the gap shorted: 222 A peak, gone in about 4 ms, 1.9 J in R102/R202.

### Pin checks

TS5A3159 (IN low = NC to COM), TLV7031 DBV and ISO6741 match the schematic, from web extracts of the TI datasheets.
ISO6741 without F is needed (default output high). Buy plain TLV7031DBVR, not the L or S pinout versions.

### Cost and still open

- About US$160 for four boards for the main parts, from web listings of unknown date. Q2 is about US$35 of that (AU$6.68 each for 10, converted roughly). Small parts, PCBs,
  heatsink, shipping and tax are extra.
- Q2 supply: solved by the IRFP460, common and in stock (section 15).
- STPS20200CT surge, 0.1 ohm resistor size and fuse fit: checked on paper, see the shopping list notes at the end.
- Main board parts: see section 22.

## 21. Add-on board layout (2026-12-28)

`addon_2ch/addon_2ch.kicad_pcb`: 100 x 100 mm, 2 layers, 92 parts, all on the front. DRC: 0 errors, everything connected, matches the
schematic. 8 warnings remain: the D2 and D6 outlines run off the board edge, which is intended.
**Rev C (2026-12-29):** Q102 and Q202 changed to TO-247, centred where they were, lead row 2.8 mm from the edge. Spacings measured again: unchanged.

![Board](images/17-addon-board-top.png)
![Front copper](images/18-addon-copper-front.png)
![Back copper](images/19-addon-copper-back.png)

- **Heatsink edge (top):** Q102, D2, D6, Q202 stand upright with tabs level with the board edge, on one flat heatsink.
  It is live (MACH_BUS). D6 needs an insulating pad and insulated screw. Keep the M3 screws at H1 and H2 off the heatsink.
- **Channels:** A on the left, B on the right, identical copper, 66 mm apart. Power parts are in the middle.
- **Back copper:** mostly one ELECTRODE plane, with the control ground below the isolation gap.
- **Isolation (measured separately from DRC):** control side to electrode side is 1.5 mm or more in tracks and pours. Inside parts it is
  0.79 mm at U103/U203 pins and 0.64 mm between the D2 and D6 pins, set by the parts. Clean the board well and coat it after testing.
  This is spacing for 120 V working voltage, **not mains-rated safety isolation**: the 35 V and 120 V supplies must be isolated from the mains.
- Spacing rules are in `addon_2ch.kicad_dru` and were proved by planting faults.
- Smallest features: 0.25 mm track, about 0.15 mm gap at U107 pins, 0.3 mm drill. Order 1.6 mm board, 1 oz copper or heavier.

### Before ordering boards

- Resistor, fuse and SIP-4 pin order: checked on paper, see the shopping list notes at the end.
- Bench-test the IRFP460 on the first board (section 15).
- Print [addon_2ch_board_1to1.pdf](addon_2ch_board_1to1.pdf) at 100% and lay the real parts on it.
- Not checked: heating of copper, and the effect of real track inductance on the simulated pulses. Build and test one board first.
- Gerber files: see section 34.

## 22. Main board parts chosen, Rev G (2026-12-28)

Shopping list: `main_board_parts_list.csv`. All 102 parts have a part number or plain description (`Part` field) and a footprint, and every
footprint's pads match the symbol's pins. ERC: 0 errors, 0 warnings. Printable copy: [Rev G](EDM_Power_schematic_revG.pdf).
Rev F is in `EDM_Power-backups/revF-before-parts-2026-12-28`.

![Protection Rev G](images/20-protection-revG.png)

| Part | Choice | Why |
|---|---|---|
| F901 | Littelfuse 142.5631.5402 (BF1), bolted to the board | 40 A, 58 V DC, interrupts 2000 A. Melting I2t is 6800 A2s, far above the brief 113 A precharge peak |
| R909 | Bourns CSS4J-4026R-1L00F | 1 mohm, 8 W, 4 terminals. Fits KiCad's BVR4026 footprint (same pad drawing) |
| TH901 | TDK B59215J0130A020 | 22 ohm, 400 V DC, safe if a board is shorted. 3.5 J warms it about 1.5 C. Replaces the discontinued B59105 |
| U908 | HCPL-3120-000E | Needs 15 to 30 V. Its output switches off below about 12 V |
| U909 | B1215S-1WR3 or MEE1S1215SC | Same family and pin order as the add-on's supplies |
| J1, J2, Q903 | M5 bolts and ring lugs | Cheapest sound connection for 40 A. Module G1 and E1 go to a small screw terminal |
| K901, K902 | Songle SRD-12VDC-SL-A | |

Footprints made for this board are in `EDM.pretty`: fuse, bolt terminals, IGBT wiring and PTC.

### Circuit changes from Rev F

- **C905 1 nF to 4.7 nF.** R909 is only specified below 3 nH, not the 1.5 nH asked for in section 16. Calculated: with 1 nF, a normal 40 A edge in 0.5 us
  would read as 65 A, close to the 80 A trip. With 4.7 nF there is no false peak, and a 222 A fault trips after about 3.3 us.
- **R946 2.7k added** across U909's output. A distributor table suggests a 7 mA minimum load, and U908 draws less. Underloaded, the 15 V
  could drift up towards the IGBT's 20 V gate limit.

### Confirmed from datasheets

U904 pin order (1 = RST, 2 = VDD, 3 = VSS) and 2.85-3.0 V trip, INA240A1D pin order and gain of 20, R909 pads, TH901 and F901 dimensions.
From web extracts only: HCPL-3120 levels, CM200DY-12H (2.1 V typical drop at 200 A, 20 nF gate, 600 nC).

### Cost and still open

- About US$15 for the six special parts, from web listings of unknown date. The rest are common parts, not priced. PCB, shipping and tax are extra.
- **Test the CM200DY-12H before ordering.** It will give off roughly 30-40 W at full load and needs its own heatsink.
- K902 switches 35 V DC. Its DC voltage rating was not confirmed: check the Songle sheet.
- K901 may carry the contactor's coil voltage. A 24 V coil avoids mains on this board. If the coil is 240 V, the layout needs mains spacing.
- B1215S and B1212S: check minimum load and pin order on the sheet of the brand bought.
- J3 and J4 are plain pin headers until the control board is designed.
- Layout: route Q903's gate-emitter return (small terminal) separately from its power bolt. The 40 A path needs heavy copper or bus wire.

## 23. Main board layout, Rev H (2026-12-28)

`EDM_Power.kicad_pcb`: 160 x 100 mm, 2 layers, 107 parts, all on the front. DRC: 0 errors, 0 warnings, everything connected, matches the
schematic. Printable: [schematic Rev H](EDM_Power_schematic_revH.pdf), [full-size board print](main_board_1to1.pdf).
Rev G and the blank board are in `EDM_Power-backups/revG-before-layout-2026-12-28`.

![Board](images/21-main-board-top.png)
![Front copper](images/22-main-copper-front.png)
![Back copper](images/23-main-copper-back.png)

**Schematic changes from Rev G:** C915 (100 nF beside U907, which had no decoupling of its own) and four M3 holes. Nothing else.

- **Power (top half):** 35 V in at J1, up through F901, out to the IGBT module at Q903 and back, then along to J21-J24. ELECTRODE runs along the
  top edge on both layers to J2. WORK returns through R909.
- **0 V:** one unbroken back plane. A slot keeps power 0 V and signal ground apart; they join only near R909 (right-hand end).
- **IGBT wiring:** heavy C and E wires on the M5 bolts, a twisted pair from module G1 and E1 to the small G and E pins.
  The gate terminal is now to the left of the C bolt (footprint changed since Rev G).
- **Spacing, measured separately from DRC:** ELECTRODE to signals and 0 V 1.5 mm, ELECTRODE to supply 1.1 mm, contactor contacts to everything
  else 3.0 mm, between the two contactor contacts 2.5 mm. Not enough for reinforced mains isolation: **use a 24 V contactor coil**.
- Spacing rules are in `EDM_Power.kicad_dru`, proved by planting faults. Keep that file.

### Before ordering

- **Copper weight:** estimated worst-case rise at 28 A RMS (8 channels, 50% duty, no help from the add-on capacitors) is about 35-40 C at the
  narrowest place with 1 oz, about 12 C with 2 oz. 2 oz is the safer choice: compare the price. Not simulated.
- The +12 V tracks (0.8 mm) pass through single vias. Fine for the estimated 1.5 A in total, but do not add loads.
- Print the board at 100% and lay the real parts on it: fuse, M5 lugs, relays, PTC.
- **Do not order until the control, ignition and mains sheets are drawn:** J3 and J4 are temporary headers and may change.
- Autorouted. Not built, and noise and heating are untested. Gerbers: section 34.

## 24. Ignition board, Rev A (2026-12-28)

Own KiCad project: `ignition/`. ERC clean, 0 pad mismatches. [PDF](ignition_schematic_revA.pdf), parts in `ignition/ignition_parts_list.csv`.
PCB: section 25. Replaces the ignition branch in section 3.

![Ignition](images/24-ignition-revA.png)

**Path:** 120 V -> F1 -> Q1 (IRF640N) -> 75R 50W off board -> D1 -> ELECTRODE. The resistor is now after the switch, so Q1's
driver does not see the fast voltage drop when the gap fires. Peak is 1.6 A into a short, about 1.3 A into an arc
(the older notes said 3 A, but 75 ohm at 120 V never gave that).

**How it works**

1. IGN high turns Q1 on. The gap reaches 90 V in about 0.5-1.5 us.
2. The gap fires. The comparator (falls at about 39 V, releases at about 44 V) raises GAP_LOW within 0.2 us.
3. The controller must then turn on the machining channels. The board turns Q1 off by itself about 3.5 us later (2.9-5.7 us simulated spread).
4. Q1 stays off until IGN goes low and high again.

TRIP turns Q1 off in about 0.4 us through its own transistor, without the logic chip. A broken IGN or TRIP wire also means off.

| Simulated (generic models, 22 cases) | Result |
|---|---|
| Heat in the resistor per pulse | 0.38 mJ normal, 0.56 mJ shorted gap |
| Q1 worst voltage | 136 V with a 135 V supply (200 V part) |
| 0.3-10 nF and 0.1-2 uH cable, 18-30 V arc, 100-135 V supply | one clean turn-on and turn-off each |
| Dirty gap, about 47 ohm | stays above the threshold, so ignition stays on and the resistor heats |

**Rules for the other sheets**

- **Control:** J1 is a 10-way ribbon: 1 +12V, 3 +3V3, 5 IGN, 7 TRIP, 9 GAP_LOW, evens GND. Wire TRIP straight from main board J4 pin 1, not through software.
  Ignore GAP_LOW for the first 2 us. Limit IGN time, and keep below about 50,000 pulses a second (resistor and F1 heating).
- **Mains:** the 120 V supply must stay under 135 V at the highest mains voltage with no load (the add-on clamps start at 136 V), and needs
  its own fuse. 1 A is enough.
- **Wiring:** J4 to the main board's ELECTRODE and power 0 V bolts. 0VP and GND meet only on the main board.
- **Resistor heatsink:** fit a normally closed 90 C thermostat in the E-stop loop (main board J901). It covers the dirty-gap case and a shorted Q1,
  which F1 may take over a minute to clear.
- Q1 needs a small clip-on heatsink if the gap cable is long. Its tab is live at 120 V.

**Open:** not built; IRF640N and comparator stock not checked; HC132 thresholds at 3.3 V are assumed; real breakdown noise is not modelled.

## 25. Ignition board layout, Rev A (2026-12-28)

`ignition/ignition.kicad_pcb`: 100 x 80 mm, 2 layers, 48 parts, all on the front. DRC: 0 errors, 0 warnings, everything connected, matches the
schematic. The schematic was not changed. Full-size print: [ignition_board_1to1.pdf](ignition_board_1to1.pdf).
Backup from before: `EDM_Power-backups/ignitionA-before-layout-2026-12-28`.

![Board](images/25-ignition-board-top.png)
![Front copper](images/26-ignition-copper-front.png)
![Back copper](images/27-ignition-copper-back.png)

- **Top half is live** (up to 120 V): supply in on the left, F1, Q1, resistor and electrode terminals on the right. The bottom half is logic.
  U1 and U2 bridge the gap between them.
- **R12 and R13 are live too**, in the lower half at the right edge, as is the back track along the right edge that feeds them.
- **0VP and GND** are separate back planes with a 0.9 mm gap, neither one cut. They must meet only on the main board.
- **Spacing:** 1.5 mm or more between 120 V, gate-drive, electrode and logic copper, measured separately from DRC. Closer only at component
  pins: 0.6 mm at Q1 (TO-220) and 0.75 mm at U2. This is not mains isolation: the 120 V supply must be isolated.
- Each spacing rule in `ignition/ignition.kicad_dru` was proved with a planted fault. Keep that file.

**Before ordering:** print at 100% and check the fuse clips, C1, C2 and terminals. 1 oz copper is enough (about 1.6 A peak). Use standoffs of 10 mm or more:
the back is live. Leave room behind Q1 for a clip-on heatsink, and do not let it touch anything (120 V).
Autorouted logic, hand-placed power copper. Not built. J1 matches no other board yet, so wait for the control board. Gerbers: section 34.

## 26. Control board, Rev A (2026-12-28)

`control/` is its own KiCad project: one sheet, 68 parts including 4 mounting holes, all with footprints. ERC: 0 errors, 0 warnings. Printable copy:
[control_schematic_revA.pdf](control_schematic_revA.pdf). Shopping list: `control/control_parts_list.csv`. PCB: section 27.

![Control board](images/28-control-schematic-revA.png)

**Who does what**

| Part | Job |
|---|---|
| Raspberry Pi Pico (RP2040) | Spark timing, handover from ignition to machining, gap voltage and current, short detection, status |
| Arduino UNO R4 (ArduinoEDM) | Motion, limits, feed and retract, talks to the touch panel as now |
| Main board protection | Trips on its own. Neither processor can block it |

**Connectors**

- J3, J4: same pins as main board J3, J4. J2: same pins as ignition J1. All 41 pins compared from the netlists; a planted IGN/TRIP swap was caught.
- So main J3 and J4 do not need to change electrically. TRIP is copper straight from J4.1 to J2.7.
- J1: 12 V DC in, isolated supply, 5 A (see section 28). The board makes +5V, +3V3 for all the logic, and passes +12V on.
- J5 to the Arduino, isolated: 1 = 5V, 2 = GND, 3 = D0, 4 = D1, 5 = D12, 6 = A3. On ToolChangerShield D12 is at J2.6.
  D0, D1 and A3 are not brought out there: solder to the header pins. The Arduino powers its side of the isolator.

| Arduino pin | Signal | Direction |
|---|---|---|
| D0 / D1 | Serial with the Pico | in / out |
| D12 | SPARK_EN, high = sparks allowed | out |
| A3 | FEED_OK, high = safe to feed, low = stop or retract | in |

**Fails safe (by design, not tested on hardware)**

- Two enables must both be low to connect the pulse outputs: SPK_OE_N (Arduino holds D12 high) and ARM_N (Pico drives it low).
- Arduino off, unplugged or in reset: D12 reads low, so all outputs release. Pico in reset: ARM_N is pulled high, same result.
- Released outputs rest at: channels off, HOLD high, ignition off, current setting zero. The pulls are on the boards they feed.
- Ignition ribbon unplugged: GAP_LOW reads low, so no machining current follows.

**Pulse program:** `control/firmware/edm_pico/edm_pulse.pio` (22 of 32 instructions). Checked with `simulation/pico_pulse_check.py`, my own
emulator of the Pico's pulse hardware with a simple gap model. It has not been through the real assembler or run on a Pico.

| Check | Result |
|---|---|
| Gap fires to channel command | 276 ns at worst, 170 ns of it an assumed comparator delay (target 1 us) |
| On-time asked 5 us / 20 us / 2 ms | 5.14 / 20.18 / 2000.22 us |
| HOLD | low for the time asked, high again 64 ns before the channels go off |
| Gap never fires | ignition stops after the set limit plus 2 us, no machining current |
| Gap already shorted | channels come on after 2.1 us. Firmware must react to SHORT |

**Firmware must do (none of it written yet)**

- Use the Pico's hardware watchdog: a software stop during a pulse could otherwise leave channels on. A watchdog reset releases everything.
  There is **no hardware on-time limit** on this board, so the duty limiter of section 4 is also firmware.
- Load both words of a pulse together. Keep 20 us or more between ignitions (the program can go faster than the ignition board allows).
- Off-time in one word reaches 4.19 ms. For up to 5 ms, delay the next pulse.
- Pull RESET_N low or leave it open, never drive it high, and only when the operator asks. Report a fault if READY takes over 2 s.
- Arduino: drop D12 on STOP, motion fault or lost panel link, and stop feeding when A3 is low.
- Panel: add on-time, off-time and current settings. The load-cell simulation is replaced by the measured gap voltage.

**Open:** not built. Prices and stock not checked. The datasheet questions are answered in section 28. Use an original Pico, not a Pico 2 (untested here).
The Pico's USB is not isolated from the EDM: use a laptop on battery. Total +12V current is still an estimate (about 1.5 A plus ignition).

## 27. Control board layout, Rev A (2026-12-28)

`control/control.kicad_pcb`: 100 x 80 mm, 2 layers, 68 parts, all on the front. DRC: 0 errors, 0 warnings, everything connected, matches the
schematic. Full-size print: [control_board_1to1.pdf](control_board_1to1.pdf). Backup from before: `EDM_Power-backups/controlA-before-layout-2026-12-28`.

![Board](images/29-control-board-top.png)
![Front copper](images/30-control-copper-front.png)
![Back copper](images/31-control-copper-back.png)

- **Schematic change:** the order of the gates inside U4 and U5, and the direction of RN1-RN3, were changed so the channel tracks run straight.
  The circuit does the same thing. The connector and Pico pins did not change, and the main and ignition boards still match (rechecked, 41 pins).
- **Arduino corner (bottom left)** is isolated: 3.00 mm to all other copper, measured separately from DRC. Keep metal standoffs and wires from bridging it.
  This separates grounds and noise. It is not mains isolation: the 12 V supply must do that.
- **12 V to main J3** runs in a wide pour (at least 2.8 mm). To the ignition board and U1 it is a 0.8 mm track.
- **Back is a ground plane**, cut only by short jumps and by the no-copper area that the Pico footprint asks for.
- Six planted faults (isolation front, back and signal, a short, a cut TRIP track, copper in the Pico keep-out) were all caught. Keep `control/control.kicad_dru`.
- The Pico's USB socket hangs over the top edge on purpose, so the "silkscreen clipped by board edge" check is switched off for this board.

**Before ordering:** print at 100%, lay the real parts on it (Pico, J1, J2, F1, U1), and use the part numbers in the parts list (section 28). Fit the Pico in
sockets. J3 and J4 are plain headers that can be plugged in backwards or one pin off: check pin 1 before power. 1 oz copper is enough. Autorouted.
Not built. Gerbers: section 34.

## 28. Control board datasheet check (2026-12-28)

| Question | Answer | Source |
|---|---|---|
| ISO6742F pins | Match the schematic. EN1, EN2 high = outputs on | TI SLLSFJ6G |
| ISO6742F with the Arduino off | Outputs default low, so sparks stop. **Order ISO6742FDWR**: without the F they default high | TI SLLSFJ6G, SFFS098 |
| ISO6742F input threshold | 0.7 x supply: 3.5 V on the Arduino side | TI SLLSFJ6G |
| SN74AHC541 pins and inputs | Pins match. Inputs take up to 5.5 V (7 V absolute maximum) whatever its supply, so a USB-powered Pico cannot harm it | TI SCLS261Q |
| R-78E5.0-0.5 | 1 = in, 2 = GND, 3 = out, 7-28 V in, 0.5 A. Matches | RECOM, 9/2025 |
| MF-RHT200 fuse | 16 V, holds 2.0 A at 23 C, 1.77 A at 40 C, 1.60 A at 50 C. Trips at 3.8 A. 5.1 mm leads fit the footprint | Bourns MF-RHT |
| Arduino D0/D1 | D0 = receive, D1 = transmit, `Serial1`, separate from USB, on both the Minima and WiFi | Arduino manuals |

**Changed**

- **U2 is now TLV1117LV33, not AMS1117-3.3.** The AMS1117 sheet asks for a 22 uF tantalum output capacitor, and it may oscillate with the
  ceramic ones used here. The TLV1117LV33 is made for ceramics and has the same pins (5.5 V maximum in; it gets 5 V). Do not swap it back.
- **12 V supply is now marked 5 A, not 3 A.** F1 needs 3.8 A to trip, so a 3 A supply might never blow it on a short or reversed connection.
- Values and labels only: all tracks and vias are identical to before. DRC, ERC and the 41 connector pins rechecked.

**Watch for**

- F1 margin is thin in a hot box. Loads come to about 1.3 A at worst by my estimate, against 1.60 A at 50 C. Measure the real current, and do not add a fan
  or other loads after F1.
- While its supply is still rising (below 2.25 V) the ISO6742F outputs are undefined. ARM_N still holds everything off, so firmware must not arm
  the Pico until the supplies have settled.
- A forum post claims the R4 uses 3.3 V on D0/D1, with no measurement. Arduino's documents say it is a 5 V board. Check once: D1 should idle near 5 V.

**Not read:** the Pico's own datasheet was too large to fetch. Its VSYS range (1.8-5.5 V) and diode feed came from secondary sources and agree with the drawing.
The transistor, diode, 74HC165 and connector pins rest on KiCad's libraries. Stock and prices are still unchecked.

## 29. Pico firmware Rev A (2026-12-28)

`control/firmware/edm_pico/` (Arduino sketch, compiled, **never run on a real Pico**). Serial messages, status light and bench checks: `control/firmware/README.md`.

| Event | What the Pico does |
|---|---|
| Power-up, watchdog restart | Outputs disconnected, waits for the operator's RESET. It never resets by itself |
| TRIP, SPARK_EN dropped, STOP | Disconnects the outputs in about 5 us in simulation (its loop time was assumed). SPARK_EN also cuts them in hardware |
| Channel fault, READY lost | Off in about 40 us, locked |
| Link silent 500 ms | Off, back to READY |
| Heatsink about 64 C (was 55 C, see section 33), NTC open, 5 V outside 4.3-5.6 V | Off within 60 ms, locked |
| 4 shorted pulses in a row (or 64 fast ones) | FEED_OK low from the first, stops pulsing, then probes with ignition only until 3 clear pulses. Gives up after 10 s |
| Repeated fast pulses | Off-time doubles every 8, up to x16, and recovers |
| Code hangs | At most two queued pulses finish, then off. The 50 ms watchdog restarts the chip |

- Limits held in the firmware: 50% duty, 2 ms on, 20 us between ignitions, and (added 2026-12-29) 16 A average, see section 32. Short on-times therefore run below 50% duty: 2 us on gives about 10%.
- After START or a change of current or channels, 32 longer pulses teach the channels their gate level. For on-times under about 10-17 us
  (1-8 channels) 4 longer pulses (11-16 us) repeat every 0.1 s. **These may mark a fine finish**; not known until cutting.
- **Hazard found:** Mbed OS prints crash reports on GPIO0/1, which are channels 1 and 2 here. The sketch blocks that and disconnects the outputs first.
- The SHORT signal needs over 3 A in the gap, so with 1 channel under 3 A only the slower "fast pulse" rule sees a short (64 pulses).

**Checked:** `simulation/pico_firmware/` runs the real decision code and the assembled pulse program against a simulated gap: 96 setting
combinations, 13 stop cases, a hang, shorts, noise on the link. 12 planted faults were all caught. The status reader was checked bit by bit against the netlist.
**Not checked:** the pin-level code in `edm_pico.ino` (only compiled), real loop speed, the watchdog, analogue readings, and real sparks.
The thresholds (4 shorts, 64 fast, x16) are first guesses to tune on the machine.

**Still needed:** the Arduino side (Serial1 link, D12, A3) and panel settings for on-time, off-time, current and channels.

## 30. Arduino link Rev A (2026-12-28)

`control/firmware/arduino_link/`: three new files and a small patch for the user's ArduinoEDM sketch. Applied on 2026-12-28 to the local folder `Documents/Arduino/ArduinoEDM`, on GitHub since 2026-12-29. The earlier files are in
`EDM_Power-backups/ArduinoEDM-before-link-2026-12-28`. **Never run on hardware.** Commands and first tests are in its README.

- **D12 is raised only during a cut**, and drops for STOP, a motion fault, servo alarm, limit switch, load cell force, lost panel (2 s), lost Pico (0.5 s), supply fault or finished depth.
  If the sketch itself freezes, D12 stays high and the Pico stops the sparks after 0.5 s without a heartbeat.
- **Gap control** uses the share of open pulses and the ignition delay from the Pico's report (10 times a second), and stops feeding at once when A3 drops.
  It controls speed, not position, because one scale tick (53 per mm, 19 um) is wider than a spark gap. Feed is limited to 0.1 mm/s by default.
- **Shorts:** backs off about 0.1 mm at a time, up to 10 times, then ends the cut. The sketch's own 10 mm SIM retract is not used.
- **Lost STOP fixed in the patch:** the sketch emptied its USB buffer after every panel line, so a STOP right behind a heartbeat was lost.
- **Not fixed, in SIM mode only:** a hold longer than 1.8 s can cause a false stall fault when feeding resumes. Real cuts avoid it.

**Checked:** the patched sketch compiles for Minima and WiFi. `simulation/arduino_link/` runs that whole sketch against the Pico code, over a simulated serial cable, with an electrode that moves, erodes and shorts.
14 planted faults were all caught. In that model the gap held at 42-45 um.
**Not checked:** the erosion model is a guess, so the servo numbers need tuning on the machine. Homing was not run in the test. Real loop speed, servo lag and flushing are not modelled.

**Panel:** see section 31.

## 31. Desktop panel Cut screen (2026-12-28)

![Cut screen during a simulated cut](images/32-panel-cut-screen.png)

Added to the local folder `Documents/Arduino/ArduinoEDM/edm_panel_qtpy` (on GitHub since 2026-12-29): `src/cut_screen.py`, `ui/cut_screen.ui`, and small changes to
`app_v2_fixed.py` and `edm_serial.py`. The earlier panel is in `EDM_Power-backups/edm_panel_qtpy-before-cut-screen-2026-12-28`. **Never used with the real machine.**

- START sends every value on the screen and asks for the cut only after all are accepted. Any STOP in between cancels it.
- STOP CUT and E-STOP are repeated until the controller reports the cut has ended.
- **Heartbeat now needs a live window.** It used to come from a background thread, so a frozen window would have kept a cut running. Now the machine stops within about 4 s.
- Jog, Home, Tare, Sim and feed direction are off during a cut: letting go of a jog button sends STOP. The Run tab's "Start EDM" box never did anything, and is now off with a pointer to the Cut tab.
- Finish depth is measured from the operator's Z zero, and its tick is never remembered between runs.

**Checked:** `simulation/arduino_link/panel_check.py` clicks through the real panel against the real sketch and Pico code in real time: 39 checks, and 7 planted faults caught.
**Not checked:** a real serial port. The gap voltage and current shown in the picture are fixed test values. The ESP32, Raspberry Pi and Mac panels do not have this screen.

## 32. Mains side, Rev A (2026-12-28)

Own KiCad project: `mains/` (schematic only: it is wired point to point in a case, no PCB). [PDF](mains_schematic_revA.pdf), parts in `mains/mains_parts_list.csv`.
ERC: 0 errors, 0 warnings. **Not built. A licensed electrician must check it before it is plugged in.**

![Mains side](images/33-mains-revA.png)

**Ready-made supplies instead of transformers.** A 1 kVA transformer was listed at AU$295 to 440, before rectifiers, capacitors and soft-start, and its output
would swing with the mains. The chosen 36 V supply was listed at US$66 (no Australian price found). The older LRS-600-36 was AU$141 to 157 there.

| Supply | Choice | Facts from its datasheet |
|---|---|---|
| 36 V machining | Mean Well LRS-600N2-36 | 16.6 A, up to twice that for 5 s if the average stays within rating. Adjusts 34.2-39.6 V. 115/230 V switch |
| 120 V ignition | LRS-50-48 + LRS-50-48 + LRS-50-24 in series | 1.1 A. All trimmers at maximum give 134.4 V, under the 135 V limit |
| 12 V control | LRS-75-12 | 6 A. Stays on whenever the RCBO is on |

**How it works**

- Plug -> RCBO (main switch, 30 mA) -> K1 -> the 36 V and 120 V supplies. RESET on the main board closes K1; any trip opens it.
- The E-stop has two contacts: one in the main board's stop loop, one straight in K1's coil, so a stuck relay on the main board cannot defeat it.
- R1 (0.1 ohm) and 3 x 10,000 uF even out the 40 A pulses. RT1 limits the switch-on surge through K1 to about 36 A (195 A without it).

**Rules**

- **Average current: 16 A at most.** Channels x amps x on/(on+off): 8 x 5 A up to 40% on, or 6 x 5 A at 50%. The Pico holds this by
  lengthening the off-time (`SUPPLY_MAX_DA` in `edm_logic.h`), so 8 x 5 A at 200 us on gets at least 300 us off. Without it PS1 would shut down
  after 5 s and need about 4 minutes off. It works from the settings, not from a measured current. The Cut screen shows the longer off-time and the reason; it has its own copy of the number (`SUPPLY_MAX_DA` in `cut_screen.py`). A later NSP-1000-36 (27.8 A, AU$489 or more) in current limiting mode gives the full 40 A at 50%: raise `SUPPLY_MAX_DA` in both files then, and only then.
- **Earth only the WORK side.** WORK reaches 0 V through the 1 mohm shunt R909. A second earth on 0 V or GND bypasses it and the overcurrent trip reads low.
  A mains-powered computer on the Pico's USB would do this too.
- 0V_IGN, 0V and GND meet on the main board only.
- J1 leads: 6 mm2 twisted pair, at least 1 m each way. This holds a dead short to about 1950 A (estimate); F901 can break 2000 A.

| Checked by calculation or simple simulation (`simulation/mains_bus_cases.py`) | Result |
|---|---|
| 40 A pulses, 50 us to 2 ms, 40% on | boards stay above 32.4 V, PS1 never reaches its 33 A limit |
| Ripple in C1-C3 together | 15 A at 2 ms pulses, 3-9 A at 200 us and shorter. 5 A or more each |
| Worst mains current, everything at full rating | 10 A |
| Earth leakage, datasheet maximums added | 5 mA |
| Discharge | below 5 V in about 20 s |
| One 120 V supply failing high | up to 140 V until it shuts itself off. Q1 is 200 V, but the add-on clamps start at 136 V |

Connections were checked pin by pin, and each plug against the other boards' own netlists (`simulation/mains_netlist_check.py`; three swapped-wire faults were caught).

**Firmware changed:** the supplies need about 1.5 s to start, so READY arrives after about 1.7 s. The Pico gave up at 2 s, which was too tight: it now waits 5 s.
`edm_pico.uf2` was rebuilt and all Pico and Arduino link tests pass. The panel's message was changed to match.

**Open**

- PS1's behaviour with pulsed load is from its datasheet, not tested. Try it early with a dummy load.
- RT1 (energy rating), capacitors (ripple rating) and the RCBO model were not checked against datasheets. K1's coil, contacts and 3 mm gap were.
- Series connection of the LRS-50s is usual practice with D1-D3, but its datasheet text does not mention it. Ask Mean Well or the seller.
- Main heatsink, case layout and fans: see section 33. Prices are from web listings and may be old.

## 33. Heatsinks and case layout, Rev B (2026-12-29)

Drawings: [case_layout_revB.pdf](case_layout_revB.pdf) (two A3 sheets). Parts: `case/case_parts_list.csv`. Plate holes: `case/case_drill_plate.csv`.
`case/case_layout.py` holds every position, checks the fits and makes the drawings (HTML: print to PDF from a browser). **Nothing is built or measured.**

![Case layout](images/34-case-layout.png)
![Heatsink module](images/35-heatsink-module.png)

**Heatsinks:** three Altronics H0545 (300 x 75 x 49 mm, flat back, 0.37 C/W, AU$34.95 each), one above the other in an air tunnel with two 120 mm fans.

| Row, bottom to top | Carries | Electrically |
|---|---|---|
| A, B (each cut in half) | one add-on board per half | **Live, up to 120 V.** Nylon spacers, 6 mm + 1 mm plastic to the plate |
| C (whole) | IGBT module, R1, 75 ohm ignition resistor | Earthed. All three have insulated bases |

- **Why cut them:** section 15 said all eight tabs can share one heatsink. That was before the board split: each add-on board now has its own MACH_BUS
  behind its own F1 and D2. A shared heatsink would join them, and a failed board could draw through its neighbours' fuses.
- **D6 must be insulated:** its tab is ELECTRODE.
- **Clamp bar, not screws through the tabs:** the capacitors block a screwdriver to D2 and D6. One bar per board, two M3 screws, with a heel strip so it does not rock.
- **Rev B, for the TO-247s:** their bodies reach 25 mm above the board, so the heel strip is now 46 mm long and sits between them. D2 and D6 are 0.5 mm thinner: put an extra 0.5 mm
  of silicone on their fronts, or the bar will not press them. Holes in heatsink and plate are unchanged.
- **NTC (J903) needs its own 1000 V pad and a nylon screw**, as it sits on a live heatsink and connects to the logic.

**Temperatures** (`simulation/heatsink_cases.py`: calculated, about +/-30%; base thickness, fan curve and filter losses are assumed):

| Case | Room | NTC | Q2 chip | Row C |
|---|---|---|---|---|
| 8 x 5 A, 40% on, normal gap (125 W in the boards) | 25 C | 46 C | 58 C | 44 C |
| Same | 35 C | 56 C | 68 C | 54 C |
| 6 x 5 A, 50% on, normal gap | 25 C | 51 C | 66 C | 43 C |
| 8 x 5 A, 40% on, dirty gap (18 V) that never clears (237 W) | 25 C | 65 C: stops | 89 C | 49 C |

**Heat limits, raised by about 10 C on 2026-12-29** so that the supply can run on hot days:

| Limit | Was | Now | Set by |
|---|---|---|---|
| Pico stops the cut | 55 C | 64 C (63 to 65 C) | main board R934 with `TEMP_HOT_MV` = 760 mV |
| Main board trip | 60 C | 70 C (68 to 72 C) | main board R934 |
| Thermostat SW3 | 75 C | 85 C (+/-5 C) | the part bought |

- **One resistor moved both sensor limits:** R934 is now 7k15, was 10k. R927 was left alone, because its reference also sets the gap-short timer and the safety loop level.
  The Pico code is unchanged. A board built with 10k by mistake stops at the old, lower limits, so it fails safe.
- Full power (8 x 5 A, 40%) now runs in rooms up to about 42 C, or 37 C if the cooling is 30% worse than calculated. 6 x 5 A at 50%: 37 C, or 31 C.
  A dirty gap that never clears still stops the cut in a room above about 22 C.
- Q2 chip at the 70 C trip: about 94 C on a dirty gap and 125 C with the gap shorted (maximum 150 C).
- At SW3's 85 C with the gap shorted all the time, the chip would be at about 140 C, so only about 10 C is left. SW3 is only the backup if the sensor, the Pico and the short timer have all failed.
- Heatsinks can now reach 70 C: hot enough to burn, as well as live.
- A gap shorted without end would overheat Q2 (about 170 to 180 C). The Pico's short rule and the main board's 0.2-0.6 s timer must stop it, as designed.
- One fan failing is not detected directly: the temperature limits catch it.

**Case:** steel enclosure 600 x 600 x 250 mm with a 549 x 549 mm plate (Nonstone FT606025, about AU$307). It is the largest single cost here: a second-hand steel cabinet of
that size does as well. 4U rack cases were AU$259-279 and too cramped. Fan holes end its IP66 rating.

- Air goes in at the bottom (three filtered fans) and out at the top (six 50 mm holes with mesh, under a drip cover) and the upper right wall. Keep 100 mm clear below and above.
- Third fan: supplies and mains parts, about 105 W, air rises about 4 C.
- Mains parts are on the right, behind a plastic panel. CB1 and its box are outside on the right wall, so it can be reached with the door shut.
- A plastic cover marked LIVE 120 V goes over boards 1-4. Door locked with a tool.
- Power wires from main J21-J24 to the boards: twisted, equal, 300 mm or less. The coiled 1 m + 1 m pair between C1-C3 and J1 must stay (section 32).
- Work and electrode cables leave on the left, beside main J2.

**Checked by the script:** no parts overlap, live parts 10 mm or more from earthed ones, 8.5 mm between boards, straight tool path to the clamp screws, plate holes not hidden. Thirteen planted faults were all caught.

**Before buying or cutting**

- Measure: heatsink base thickness and fin positions, the CM200DY-12H (sources disagree: 94 x 48 or 108 x 62 mm; 110 x 64 mm is allowed), R1 and 75 ohm resistor sizes.
- The 230 mm from plate to door and the bottom opening are worked out from the drawing of the 200 mm deep case. Ask the seller for the FT606025 drawing.
- Sizes of K1, RT1, terminals, C1-C3 and the resistors are allowances, not from drawings.
- Test one board on its half heatsink with a fan first, and compare the temperature with the table.
- Ask the electrician to look at the layout too: earth bonds to plate, door and heatsink C, and mains separation.

## 34. Gerbers for all boards (2026-12-29)

One zip per board in `gerbers/`, with previews. Order details: [gerbers/README.md](../gerbers/README.md). **Nothing has been ordered or built.**

- Before export, DRC and schematic match were run again on all four: no errors. The add-on board gives 16 warnings, all ink outlines of the upright transistors crossing the board edge.
- `gerbers/check_gerbers.py` redraws every Gerber with its own reader and compares it with KiCad's picture of the layer (0.05 mm pixels), plus every pad and hole. All match.
  Seven of eight planted faults were caught. The eighth removed one point of a pour outline and changed nothing visible. Of 48 tracks removed one at a time,
  29 were caught and 19 were under solid copper. None was wrongly passed.
- This proves the files match the boards, not that the circuits work.
- Smallest gap on the main board is 0.18 mm: ask the maker before choosing 2 oz copper.

### Assembly files for the add-on board (2026-12-29)

`gerbers/assembly/`: BOM and CPL for JLCPCB, 69 surface-mount parts of 23 kinds, plus a pin 1 picture. How to use them: `gerbers/README.md`.

- Checked: references, values and positions agree with the schematic and KiCad's own export. Stock numbers, sizes and values were read from a JLCPCB parts index on 2026-12-29, about US$22 of parts per board.
- 10 of the 23 kinds are "extended" parts there, with a fee each: both zeners, 10uF, TS5A3159, TMUX6219, 74LVC1G32, OPA197, ISO6741, TLV7031, L78L05.
- D104, D105 and their twins are 350 mW versions (R+O). Neither should carry more than a few mA.
- **Uploaded to JLCPCB for a quote on 2026-12-29, not ordered.** All 23 kinds matched the intended stock numbers. All 20 parts with a pin 1 were compared with the pin 1 picture in its preview.
  Found and fixed: U105 and U205 (SOT-89) were half a turn out and 0.64 mm too far from their leg pads. The script now corrects both. The preview is a guide: JLCPCB's own placement picture after ordering is the final check.
- Quote: 5 bare boards, 2 of them assembled, Economic, lead-free HASL: A$122.51 before shipping (parts A$60.99, extended part fees A$37.83, setup and stencil A$14.98, bare boards A$6.66).
- Set "Confirm Production file" and "Confirm Parts Placement" to Yes, each with "Do not confirm automatically" ticked: without the tick JLCPCB goes ahead after 48 and 72 hours. The page forgets some settings after sign-in.

### Assembly files for the main, ignition and control boards (2026-12-29)

Same script and folder. Main 77 parts, ignition 29, control 52. **Not uploaded, quoted or ordered.**

- Checked: every reference and value agrees with the schematic, every position with KiCad's own export, and stock numbers, values and sizes were read from JLCPCB's live parts pages.
- R909 is left for hand soldering: only 2 in stock.
- Different maker, same type: LM339DR2G and LM393DR2G (onsemi, not TI), 10k7 is Yageo. C905 is 4.7 nF Fenghua.
- Not confirmed: rotation of SOT-223 (U2), SMA (D2), SMB (D1) and the 4x0603 arrays (RN1-RN5), all on the control board. The table values used were wrong once before (SOT-89), so check them in JLCPCB's preview.
  The SOIC and SOT-23 rotations were right on the add-on board.

### JLCPCB production file for the add-on board (checked 2026-12-29)

File `addon_2ch_board_Y14.zip` compared with our Gerbers: the copy JLCPCB received is identical, and its adjusted version is good to confirm.

- Copper on both sides matches within 0.025 mm: same separate copper areas (143 front, 67 back), none joined, split or lost. All 268 holes are there. Part holes are drilled 0.13 to 0.17 mm larger to allow for plating.
- JLCPCB added two 1.15 mm holes in opposite corners (1.56, 98.44) and (98.44, 1.56) mm, for holding the board in assembly. They are 3.7 mm or more from any copper.
- Mask is held back at the board edge and transistor outlines are trimmed there. Both are normal.
- This covers the bare board only. The parts placement picture is a separate check.

### JLCPCB parts placement for the add-on board (checked 2026-12-29)

Seen in JLCPCB's viewer after its engineer's adjustments. Good to approve.

- All 69 parts have the stock numbers in our BOM, all on the top side, none left out.
- All 20 parts with a pin 1 match `addon_2ch_pin1_check.png`, and the legs sit on their pads.
- The engineer revised U105, U205, U106, U206, U108 and U208. The page does not say what changed; all six are right as now shown.

### Shopping list for the 19 hand-soldered parts of the add-on board (2026-12-29)

`addon_2ch/shopping_list_hand_solder.pdf` (to print) and `.csv`: element14 Australia codes, stock and prices seen that day.
About A$87 for one board, A$166 for two, with GST, before delivery. Nothing bought yet. Reference list checked against the board: 19 here plus 69 from JLCPCB, none missing or doubled.

- **R102, R202:** the Ohmite 15FR100E is discontinued. Use Bourns MT5-0R1F1: 22.6 x 8.5 mm body, 1.0 mm leads (sizes from a web extract), fits the 1.2 mm holes at 30.48 mm. The schematic still names the Ohmite.
- **U103, U203:** Traco TBA 1-1212 datasheet read: 1 = -Vin, 2 = +Vin, 3 = -Vout, 4 = +Vout, as on the board. **TBA 1-1212E has pins 1 and 2 reversed: never use it.**
- **C1:** KEMET R60EN4470AA30K, 26.5 x 8.5 mm. Parts 12 mm thick leave only about 0.2 mm to C2 and C3.
- **D2, D6:** 180 A for 10 ms per diode (MBR20200CT 150 A), two diodes in parallel, against about 220 A for a few ms. Enough if they share reasonably evenly.
- **F1:** Keystone's listing names the Littelfuse 297/997 family. No DC voltage rating for the holder was found.
