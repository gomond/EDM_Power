# build.sh <sketch dir> <out.wasm>
d=$1; o=$2; { echo '#include <Arduino.h>'; cat "$d/ArduinoEDM.ino"; } > "$o.ino.cpp"
clang --target=wasm32 -O2 -nostdlib -ffreestanding -fno-exceptions -fno-rtti -std=c++17 -w -Ihost -I"$d" -Wl,--no-entry -Wl,--export-all -Wl,-z,stack-size=262144 -o "$o" "$o.ino.cpp" "$d"/*.cpp host/host.cpp
