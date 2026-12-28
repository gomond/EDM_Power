Runs the whole patched ArduinoEDM sketch against the Pico firmware and a simulated electrode. In Git Bash, from this folder, with a patched copy of the sketch in `ArduinoEDM/`:

    bash build.sh ArduinoEDM a.wasm
    cp ../../control/firmware/edm_pico/edm_pulse.pio.h .      # and logic.wasm, built as in ../pico_firmware/README.md
    python run_all.py

To click through the desktop panel against the same simulated machine (real time, about 45 s), use the panel's own Python 3.12:

    python -B panel_check.py <ArduinoEDM>/edm_panel_qtpy <folder for screenshots>

It keeps its settings in a temporary file. Leave that in: the panel normally saves to the Windows registry, and a test must not change the user's Z zero.
