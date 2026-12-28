# Arduino side of the power supply link (not yet run on hardware)

Adds real cutting to ArduinoEDM on the UNO R4 (Minima or WiFi). SIM mode with the load cell still works as before.

**Already added** to `Documents/Arduino/ArduinoEDM` on 2026-12-28. To add it to another copy: copy `psu_logic.h`, `psu_link.h` and `psu_link.cpp` into the ArduinoEDM folder, then in that folder run

```powershell
git apply "C:\Users\gomond\OneDrive\Documents\KiCad\EDM_Power\control\firmware\arduino_link\ArduinoEDM.patch"
```

Undo with `git apply -R` and the same path. Made against the files as they were on 2026-12-28.
Pins used: D0/D1 (Serial1), D12 (sparks allowed), A3 (safe to feed).

## New panel commands (sent like the others: `CMD,<id>,<op>,...`)

| Op | Values |
|---|---|
| `PSU_SET,on_us,off_us,amps_x10,channels,ign_us` | 2-2000, 2-5000, 10-50 per channel, 1-8, 10-500. Example `PSU_SET,50,100,50,4,200` = 50 us on, 100 us off, 4 x 5 A |
| `PSU_RESET` | Clears the supply's trip and charges it. Only for an operator's button. Allow up to 5 s |
| `PSU_CUT,1` / `PSU_CUT,0` | Start or stop. Needs homing, the panel heartbeat, SIM off, and the supply READY |
| `PSU_DEPTH,um` / `PSU_DEPTH,OFF` | Position where the cut finishes, in um from home. Good to about 0.02 mm (one scale tick) |
| `PSU_SERVO,target_pct,feed_sps,retract_sps,retract_um` | Default `30,40,400,94`. Higher target = wider gap. 40 steps/s = 0.1 mm/s |

The desktop panel's Cut screen sends all of these. Its Service command box can send them by hand, for example `PSU_SET,50,100,50,4,200`.

While cutting, MOVE, JOG, HOME, SIM, TARE and similar are refused. STOP, RESET and the letters `s` and `r` always work.

## New lines to the panel

`PSU,ms,state,gap,fault,channel_mask,cut,end,gap_V,gap_A,gap_pct,open%,spark%,fast%,short%,speed,depth_mm,crc_errors` every 200 ms.
gap_pct: 100 = gap too wide to spark, 0 = sparks at once or shorted. `cut` is OFF, ARMING or ON.

`EVT,0,PSU_CUT_END,level,reason fault=...` when a cut ends: STOP, DEPTH, LIMIT, SHORT, PSU, LINK, MACHINE (stop, alarm, panel lost), FORCE (load cell), NO_START.
`EVT,0,PSU_REFUSED,WARN,reason` if the Pico refuses something.

## First tests

1. No high voltage, control board and Pico connected: the panel's PSU line shows LOCKED, not NO_LINK.
2. Check D1 idles near 5 V, D12 is low, and A3 is low.
3. `PSU_CUT,1` must be refused until homed and READY.
4. With the main board powered at low current and water or oil in the tank, try a short on purpose before any real cut.
