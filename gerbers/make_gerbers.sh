#!/bin/bash
# Remakes all four Gerber sets, checks them against the boards, then zips them. Run in Git Bash from the EDM_Power folder: bash gerbers/make_gerbers.sh
# Needs KiCad 10 and Chrome. Takes about 20 seconds. No zip is made for a board that fails.
K="/c/Program Files/KiCad/10.0/bin/kicad-cli.exe"; PY="/c/Program Files/KiCad/10.0/bin/python.exe"; C="/c/Program Files/Google/Chrome/Application/chrome.exe"
T=$(cygpath -m "$(mktemp -d)"); L=F.Cu,B.Cu,F.Mask,B.Mask,F.SilkS,B.SilkS,F.Paste,Edge.Cuts
one(){ b=$1; d=$2; w=$3; h=$4; mkdir -p gerbers/$d $T/ref/$d; rm -f gerbers/$d.zip
  "$K" pcb drc --schematic-parity --severity-error --exit-code-violations -o $T/$d.rpt $b.kicad_pcb >/dev/null 2>&1 || { echo "$d: DRC FAILED"; return; }
  "$K" pcb export gerbers -l $L --subtract-soldermask -o gerbers/$d/ $b.kicad_pcb >/dev/null 2>&1
  "$K" pcb export drill --format excellon --excellon-units mm --excellon-zeros-format decimal --excellon-separate-th -o gerbers/$d/ $b.kicad_pcb >/dev/null 2>&1
  "$K" pcb export svg --mode-multi -l $L --black-and-white --exclude-drawing-sheet --page-size-mode 2 --drill-shape-opt 0 -o $T/ref/$d $b.kicad_pcb >/dev/null 2>&1
  for s in $T/ref/$d/*.svg; do n=${s%.svg}; echo "<body style='margin:0;background:#fff'><img src='$(basename $s)' style='display:block;width:${w}px;height:${h}px'>" > $n.html
    "$C" --headless --disable-gpu --allow-file-access-from-files --user-data-dir=$T/chr_$d --hide-scrollbars --force-device-scale-factor=1 --window-size=$w,$h --screenshot=$n.png "file:///$n.html" >/dev/null 2>&1; done
  "$PY" gerbers/check_gerbers.py $b.kicad_pcb gerbers/$d $T/ref/$d > $T/$d.log 2>&1 && ( cd gerbers/$d; "$PY" -m zipfile -c ../$d.zip *.g* *.drl 2>/dev/null )
  grep "FAIL\|ALL OK\|PROBLEMS\|Error" $T/$d.log; }
one EDM_Power main_board 3200 2000 & one addon_2ch/addon_2ch addon_2ch_board 2000 2000 & one ignition/ignition ignition_board 2000 1600 & one control/control control_board 2000 1600 & wait
"$PY" gerbers/draw_previews.py $T >/dev/null 2>&1; ls -la gerbers/*.zip
