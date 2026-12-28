Tests for `control/firmware/edm_pico`. From this folder:

    clang --target=wasm32 -O2 -nostdlib -ffreestanding -Wl,--no-entry -Wl,--export-all -I../../control/firmware/edm_pico -o logic.wasm wrap.cpp
    node pico_firmware_check.mjs logic.wasm ../../control/firmware/edm_pico/edm_pulse.pio.h
    python pico_status_check.py ../../control/firmware/edm_pico/edm_pulse.pio.h
    python ../pico_pulse_check.py
