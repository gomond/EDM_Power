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
- Print each `docs/*_board_1to1.pdf` at 100% and lay the real parts on it. Fuse holder, 15FR100E, SIP-4 modules, relays, M5 lugs and the Pico matter most.
- Test the CM200DY-12H. On the first add-on board, bench-test Q2 (IRFP460) with the gap shorted: its maker does not guarantee it for this use. IXTH30N25L2 fits the same holes and is guaranteed.

## If a board changes

Run `bash gerbers/make_gerbers.sh` from the EDM_Power folder in Git Bash. Never send an old zip after editing a board.
