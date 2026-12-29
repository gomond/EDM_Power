# Gerbers for the four EDM boards (2026-12-29)

Upload one zip per board. All are 2 layers, 1.6 mm FR4, smallest track 0.25 mm, smallest drill 0.3 mm.

| Zip | Board | Size | Needed | Copper | Smallest gap |
|---|---|---|---|---|---|
| `addon_2ch_board.zip` | 2-channel add-on, Rev C | 100 x 100 mm | **4** (order 5) | 1 oz | about 0.15 mm |
| `main_board.zip` | Main, Rev H | 160 x 100 mm | 1 | **2 oz preferred** | about 0.18 mm |
| `ignition_board.zip` | Ignition, Rev A | 100 x 80 mm | 1 | 1 oz | 0.15 mm or more |
| `control_board.zip` | Control, Rev A | 100 x 80 mm | 1 | 1 oz | 0.15 mm or more |

- **Main board copper:** at 1 oz the narrowest copper may run 35-40 C warmer at full power, against about 12 C at 2 oz. Ask the maker to accept 0.18 mm gaps in 2 oz:
  JLCPCB's copper guide says 0.16 mm is the least, but other guides say 0.2 mm.
- On the maker's page, compare its picture with `*_preview.png` here: outline, holes, and text the right way round.
- The add-on board's upright transistor outlines run off the top edge. The maker trims the ink: this is expected.
- `F_Paste` is only for a solder stencil.

## Before ordering

- **Order and test the add-on board first**, before paying for the main board in 2 oz.
- Print each `docs/*_board_1to1.pdf` at 100% and lay the real parts on it. Fuse holder, 0.1 ohm resistor, SIP-4 modules, relays, M5 lugs and the Pico matter most.
- Test the CM200DY-12H. On the first add-on board, bench-test Q2 (IRFP460) with the gap shorted: its maker does not guarantee it for this use. IXTH30N25L2 fits the same holes and is guaranteed.

## Having the small parts fitted: add-on board

For JLCPCB: 69 small surface-mount parts, all on the front. You solder the other 19, including Q102, Q202, D2 and D6, which must be lined up with the heatsink first.

1. Upload `addon_2ch_board.zip`, turn on PCB Assembly, top side, and choose the smallest number of assembled boards offered.
2. Upload `assembly/addon_2ch_BOM_jlcpcb.csv` as the BOM and `assembly/addon_2ch_CPL_jlcpcb.csv` as the CPL.
3. All 69 parts should match. Look first at TS5A3159: only 158 were in stock on 2026-12-29. Do not accept a substitute for a chip without checking it.
4. **Compare the placement preview with `assembly/addon_2ch_pin1_check.png`: 20 parts, red dot = pin 1 (on D104, D105, D204, D205 it is the banded end).** All 20 matched in
   JLCPCB's preview on 2026-12-29, after U105 and U205 were turned and moved 0.64 mm. Check again in the placement picture JLCPCB sends after the order, before approving it.
5. If the page asks for edge rails, let JLCPCB add them: the nearest small part is 2.6 mm (centre) from the edge.

## Having the small parts fitted: main, ignition and control boards

Same steps, with these files from `assembly/`. **Not yet uploaded to JLCPCB**, so its preview has not been checked for these three boards.

| Board | Zip | BOM and CPL | Parts JLCPCB fits | You solder | "Extended" kinds (about A$3.78 each) |
|---|---|---|---|---|---|
| Main | `main_board.zip` | `main_BOM_jlcpcb.csv`, `main_CPL_jlcpcb.csv` | 77 of 31 kinds | 26 | 18 |
| Ignition | `ignition_board.zip` | `ignition_BOM_jlcpcb.csv`, `ignition_CPL_jlcpcb.csv` | 29 of 23 kinds | 15 | 11 |
| Control | `control_board.zip` | `control_BOM_jlcpcb.csv`, `control_CPL_jlcpcb.csv` | 52 of 18 kinds | 12 | 10 |

- **Main board R909 (1 milliohm shunt, Bourns CSS4J-4026R-1L00F) is left out:** JLCPCB had only 2. Buy it elsewhere and solder it. It sits on heavy copper, so it needs a big iron tip or hot air. The page may warn that R909 is missing: expected.
- Compare each preview with `*_pin1_check.png`. **Red dot = pin 1. Orange dot = pin 1 on a package never yet seen in JLCPCB's preview: check these first.** They are all on the control board: U2, D1, D2, RN1 to RN5.
  For RN1 to RN5 half a turn makes no difference, but the legs must sit on the pads.
- Do not accept substitutes for: control U2 (TI **TLV1117LV33**, C15578: a different maker sells one under the same name) and U3 (ISO6742**F**), main U904 and U907.
- Lowest stock on 2026-12-29: SN74AHC541DWR, 275.

## Remaking the assembly files

`make_assembly.py` remakes the files for all four boards. Run it after any change to a board.

## If a board changes

Run `bash gerbers/make_gerbers.sh` from the EDM_Power folder in Git Bash. Never send an old zip after editing a board.
