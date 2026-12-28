# Pico firmware (Rev A, not yet run on hardware)

`edm_pico/` is an Arduino sketch for the Raspberry Pi Pico (RP2040, not Pico 2) on the control board.

- **Load it:** hold BOOTSEL, plug in USB, copy `edm_pico.uf2` to the drive that appears. Or open the sketch in the Arduino IDE,
  board "Raspberry Pi Pico" under *Arduino Mbed OS RP2040 Boards* (tested with 4.5.0), and upload. Do this with all supplies off.
- `edm_logic.h` = all decisions and limits. `edm_pico.ino` = pins. `edm_pulse.pio` = pulse timing. `edm_pulse.pio.h` is made from it:
  `pioasm -o c-sdk edm_pulse.pio edm_pulse.pio.h`.
- Never call `Serial1.begin()` in this sketch: its default pins are channels 1 and 2.

## Status light

| Light | Meaning |
|---|---|
| Fast blink | Locked: needs RESET |
| Slow blink | Ready, resetting, probing or paused |
| On | Sparking |

## Link to the Arduino (its Serial1, 115200 baud)

One line per message, ending in a comma, four capital hex digits of CRC-16/IBM (start 0, polynomial 0xA001) over everything
before that comma, and a newline. A line with a wrong CRC is ignored and answered with `BAD_CRC`.

| Arduino sends | Meaning |
|---|---|
| `HB,<ms>,<crc>` | Heartbeat. Any good line counts. **Pulses stop after 500 ms without one**, so send every 100 ms |
| `CMD,<id>,SET,on_us,off_us,amps_x10,channels,ign_us,<crc>` | 2-2000 us, 2-5000 us, 10-50 (1.0 to 5.0 A **per channel**), 1-8, ignition limit 10-500 us. The off-time is lengthened without a message when needed: 50% on at most, 20 us between sparks, and 16 A average for the 36 V supply (`SUPPLY_MAX_DA`) |
| `CMD,<id>,START,<crc>` / `STOP` | START needs READY, a SET, and SPARK_EN (D12) high |
| `CMD,<id>,RESET,<crc>` | Clears the trip latch and precharges. **Send only when the operator presses reset** |
| `CMD,<id>,GET_CFG,<crc>` | Replies `RSP,<id>,GET_CFG,have_set,on,off,amps_x10,channels,ign` |

Replies: `ACK,<id>,<op>,OK` or `ERR,<id>,<op>,<code>,<reason>`. Every 100 ms:

`STAT,ms,state,gap,fault,channel_mask_hex,stop_reason,gap_0.1V,gap_0.1A,ntc_mV,pulses,open%,spark%,fast%,short%,delay_ns,stretch,crc_errors`

- state: LOCKED, RESETTING, READY, PROBE, RUN, PAUSE. gap: OFF, OPEN, SPARK, SHORT.
- fault: NONE, POWER_UP, WATCHDOG, CLOCK, TRIP, READY_LOST, NO_READY, CHANNEL, HOT, NTC_OPEN, SUPPLY, STATUS, ADC, PULSE_ENGINE.
- stop_reason: NONE, CMD, SPARK_EN, LINK, SHORT, FAULT.
- "fast" = the gap conducted before it could charge: dirt, an arc, or a short.
- FEED_OK (A3) is quicker than STAT: low means do not feed. It is also low while probing, paused or stopped, so retract on gap = SHORT.

## Bench checks before any power supply is connected

1. Pico alone on USB: light blinks fast. That is right: it is locked.
2. Control board alone on its 12 V supply: measure ARM_N (GPIO11) at 3.3 V, and channels off, HOLD high, ignition low at the connectors.
3. With a scope and no power boards: check on-time, off-time, the 50% limit, and the 16 A limit (8 channels, 5 A, 200 us on, 200 us off must give at least 300 us off) at the main board connector, and that the outputs
   disconnect at once when D12 drops, TRIP rises, or the serial wire is pulled.
4. Touch the Pico's RUN pin to ground (this resets it) during pulsing: outputs must go to the off state.
