#!/bin/bash
# draw.sh <the app> <folder>: the same pictures from any build, with what they cost in memory and time
set -e
game="$1/Contents/MacOS/SevenWonders"; out=$2
$game --frames $out/giza --size 3456x2234 --level 1 --play --at 2,12 --day 0.05,0.55,1
$game --frames $out/rhodes --size 1728x1117 --level 38 --play --at 6,14 --day 0.3,0.75
$game --frames $out/crew --size 1728x1117 --level 10 --play --view crew --at 5,12 --day 0.55
$game --frames $out/screens --size 1728x1117 --screen all
$game --frames $out/olympia --size 3456x2234 --wonder 4 --screen stages,wonder-done
$game --record-sound $out/level10.wav 60 --level 10 | tail -1
$game --frames $out/upright --size 1206x2622 --screen play,strike,wonder-done
