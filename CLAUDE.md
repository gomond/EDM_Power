This is an EDM power supply design

Read [docs/EDM_design_notes.md](docs/EDM_design_notes.md) before doing design work. It holds the
full design record, imported from an earlier claude.ai chat.

## Current design
- Single-phase sinker EDM supply on a 240 V, 15 A outlet.
- Two isolated supplies: 120 V ignition, 1.6 A peak (breaks down the gap) and 33 V machining (does the cutting).
- 8 machining channels x 5 A = 40 A peak, 50% maximum duty. Each channel is a linear-mode FET
  switched to a stored gate level that a slow loop trims from a 0.1 ohm sense resistor, floating on the ELECTRODE net.
- Electrode positive, workpiece on common 0 V.
- Keep it affordable (hobby project): prefer cheap common parts and what the user already owns, such as a CM200DY-12H IGBT module.
- Superseded, do not use: the 90 V bus with ballast resistors, and 100 V or 200 V FETs for Q2.

## Status
- Draft. Nothing is built, and parts marked TBD are not selected.
- Main board schematic (`EDM_Power.kicad_sch`) is at **Rev H**: protection (section 16), precharge and headers for four add-on boards (section 19), all parts chosen with footprints (section 22, `main_board_parts_list.csv`). Its own footprints are in `EDM.pretty`.
- Machining stage (section 14 of the design notes): drawn, ERC clean, stable in simulation with generic models.
  Rev B was unstable: do not reuse its op-amp loop.
- Q2 is **IRFP460PBF** in TO-247 (section 15): cheap and in stock, but not guaranteed for linear use, so it needs a bench test. **IXTH30N25L2** fits the same holes and is guaranteed. D5 stays 9.1 V. Do not use the old IXTP30N25L2.
- TRIP high = everything off, latched. The machining supply is now 36 V, to cover the IGBT cutoff's drop.
- Signals: OFF high = channel off. HOLD high = keep the stored gate level.
- Simulation scripts are in `simulation/` (KiCad's ngspice, generic part models).
- The channel exists only in `addon_2ch/machining_channel.kicad_sch`, used twice per board.
- READY high = boards charged and Q903 on. Channels are held off in hardware until then.
- Add-on board is at **Rev C** (Q102 and Q202 changed to TO-247): all parts chosen with footprints (section 20, `addon_2ch/addon_2ch_parts_list.csv`).
- Hand-solder shopping list: `addon_2ch/shopping_list_hand_solder.pdf`. The 0.1 ohm resistor is now Bourns MT5-0R1F1 (Ohmite discontinued).
- Isolated supply modules are 1 = -Vin, 2 = +Vin (never Traco TBA 1-1212**E**, which is reversed). Earlier revisions had this swapped: do not build from them.
- Add-on PCB is laid out (section 21): 100 x 100 mm, 2 layers, DRC clean. Keep `addon_2ch.kicad_dru`: it holds the high-voltage spacing rules.
- Main board PCB is laid out (section 23): 160 x 100 mm, 2 layers, DRC clean. Keep `EDM_Power.kicad_dru`. J3 and J4 pins are now confirmed by the control board.
- DRC can pass a poor layout: also look at the copper for cut planes.
- Decided: 8 channels as four identical 2-channel add-on boards plus a main board (section 17).
- Add-on board schematic: `addon_2ch/` (own KiCad project, section 18).
- After schematic edits, export the netlist and check the nets as well as running ERC: ERC misses crossed wires that aren't joined.
- Ignition board is at **Rev A** (sections 24 and 25): `ignition/`, simulated, PCB laid out (100 x 80 mm, 2 layers, DRC clean). Keep `ignition.kicad_dru`. It stops itself after the gap fires and outputs GAP_LOW.
- Control board is at **Rev A** (sections 26 to 28): `control/`, PCB laid out (100 x 80 mm, 2 layers, DRC clean). Keep `control.kicad_dru`: it holds the 3 mm Arduino isolation. Datasheets checked: U2 must be TLV1117LV33 (not AMS1117), U3 ISO6742**F**, 12 V supply 5 A. A Raspberry Pi Pico makes the pulses; the user's Arduino UNO R4 (ArduinoEDM) does motion.
- Pico firmware is at **Rev A** (section 29): `control/firmware/edm_pico/`, compiled and tested in simulation, never run on a Pico. After changing it, rerun the tests in `simulation/pico_firmware/`. 
- Arduino link is at **Rev A** (section 30): `control/firmware/arduino_link/`, applied on 2026-12-28 to the user's local `Documents/Arduino/ArduinoEDM`, pushed to `gomond/ArduinoEDM` on 2026-12-29. The user's own local edit `LIMIT_ACTIVE_LOW = false` was left uncommitted: GitHub still has true. Keep both copies the same. Tests are in `simulation/arduino_link/`. 
- The desktop panel (`edm_panel_qtpy` in that folder) has a Cut screen (section 31), pushed on 2026-12-29. Panel tests must not touch its saved settings in the registry: use `simulation/arduino_link/panel_check.py` as it is.
- Mains side is at **Rev A** (section 32): `mains/`, schematic only, not built, needs a licensed electrician. Ready-made Mean Well supplies, no transformers. PS1 is 36 V, **16 A average at most** (8 x 5 A at 40% on). The Pico enforces this (`SUPPLY_MAX_DA` in `edm_logic.h`); the panel's `cut_screen.py` has the same number for display: change both together. Earth only the WORK side, never 0 V or GND.
- Heatsinks and case are at **Rev B** (section 33): `case/case_layout.py` holds all positions and checks (rerun it after any change), not built. Channel heatsinks are **live and one per board**: never join two boards on one heatsink. D6's tab is ELECTRODE: insulate it.
- Heat limits: Pico 64 C, main board 70 C, SW3 85 C. R934 (7k15) sets the first two together with `TEMP_HOT_MV`: do not change R927, it also sets the short timer and safety loop.
- Gerbers for all four boards are in `gerbers/` (section 34), not ordered. After any board change run `bash gerbers/make_gerbers.sh`: it remakes, checks and zips them.
- JLCPCB assembly files (all four boards, small parts only) are in `gerbers/assembly/`: remake with `gerbers/make_assembly.py` after any board change. Main, ignition and control are not yet checked in JLCPCB's preview (orange dots = unproven packages); main R909 is left for hand soldering. The add-on board's part rotations were checked in JLCPCB's preview on 2026-12-29 (U105 and U205 needed turning and moving: the script now does it). Add-on board ordered: JLCPCB's production file and parts placement were checked on 2026-12-29 and both are right. Do not fetch from easyeda.com: its robots.txt bars Claude.
- Open issues are in sections 8, 10 and 14 to 34 of the design notes.

## Working in KiCad
- KiCad 10.0.8 on Windows 11. Schematic edits are file-based: the sheet must be closed in KiCad
  before editing and reopened afterwards. Back up first. The public GitHub copy is `gomond/EDM_Power`: push only when asked, and keep `EDM_Power-backups/` out of it.
- One sheet at a time, net labels instead of long wires, then run ERC.
- `PoofTHC.kicad_sch` is a plasma torch-height board, not part of this design.
