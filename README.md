# EDM power supply

A pulse power supply for a small sinker EDM (spark erosion) machine, designed in KiCad 10.

> **DANGER: this is an untested draft. Nothing here has been built or measured.**
> It uses 240 V mains, and the electrode, channel boards and their heatsinks are live at up to 120 V DC. Large capacitors stay charged after switch-off.
> These can kill. The mains side must be checked by a licensed electrician. Simulated and calculated results are not proof that it is safe or that it works.
> Use anything here at your own risk.

![Case layout](docs/images/34-case-layout.png)

## What it is

- 120 V ignition supply to start each spark, and a 36 V machining supply to do the cutting.
- 8 machining channels of up to 5 A: 40 A peak, 16 A average at most.
- A main board, four identical 2-channel add-on boards, an ignition board and a control board.
- A Raspberry Pi Pico makes the pulses. An Arduino UNO R4 running [ArduinoEDM](https://github.com/gomond/ArduinoEDM) moves the electrode.

## Where things are

| Folder | Contents |
|---|---|
| `EDM_Power.kicad_pro` | Main board: protection, precharge, connections |
| `addon_2ch/` | 2-channel add-on board (four are needed) |
| `ignition/` | 120 V ignition board |
| `control/` | Control board, Pico firmware and the Arduino link |
| `mains/` | Mains side: schematic only |
| `case/` | Heatsinks and case |
| `gerbers/` | Board files, [with order notes](gerbers/README.md) |
| `simulation/` | Simulations and firmware tests |
| `docs/` | Printable schematics, full-size board prints, and the [design notes](docs/EDM_design_notes.md) |

Parts lists are the `*_parts_list.csv` files in each folder.

## Status, December 2026

Schematics and boards pass KiCad's checks, and the firmware passes its tests in simulation. No board has been ordered. Known open issues are in the design notes, which also keep
superseded versions for the record: later sections override earlier ones.

## Licence

Copyright (C) 2026 gomond. Licensed under the [GNU General Public License v3.0](LICENSE): you may use, change and share this,
as long as you share your versions under the same licence. It comes with **no warranty of any kind**.

Designed with help from Claude (Anthropic).
