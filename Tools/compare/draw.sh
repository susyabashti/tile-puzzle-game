#!/bin/bash
# draw.sh <the app> <folder>: the same pictures from any build, with what they cost in memory and time
set -e
game="$1/Contents/MacOS/SevenWonders"; out=$2
mkdir -p "$out"
dice="$(cd "$out" && pwd)/dice.dylib"
xcrun clang -dynamiclib -o "$dice" "$(dirname "$0")/dice.c"
play() {
    # the system takes DYLD_ variables away from its own programs, so the last one before the game sets it
    if /usr/bin/time -l /usr/bin/env DYLD_INSERT_LIBRARIES="$dice" "$game" "$@" 2> "$out/log"; then
        awk '/peak memory footprint/ { printf "most memory at any time: %d MB\n", $1 / 1048576 }' "$out/log"
    else
        cat "$out/log"
        echo "once more, without loaded dice"
        "$game" "$@"
    fi
}
for w in 1 2 3 4 5 6 7; do  # every wonder when it is finished, as Macs, tablets and phones draw it
    play --frames "$out/mac$w" --size 3456x2234 --wonder $w --screen wonder-done --hour 0.3
    play --frames "$out/tablet$w" --tablet --size 2048x2732 --wonder $w --screen wonder-done --hour 0.3
    play --frames "$out/phone$w" --phone --size 1284x2778 --wonder $w --screen wonder-done --hour 0.3
done
play --frames "$out/level21" --size 3456x2234 --level 21 --play --at 2,12 --day 0.3
play --frames "$out/level38" --size 1728x1117 --level 38 --play --at 6,14 --day 0.3,0.75
play --frames "$out/crew" --size 1728x1117 --level 10 --play --view crew --at 5,12 --day 0.55
play --frames "$out/screens" --size 1728x1117 --screen all
play --record-sound "$out/level10.wav" 60 --level 10 | tail -2
