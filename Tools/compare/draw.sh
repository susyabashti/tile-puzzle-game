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
play --frames "$out/giza" --size 3456x2234 --level 1 --play --at 2,12 --day 0.05,0.55,1
play --frames "$out/rhodes" --size 1728x1117 --level 38 --play --at 6,14 --day 0.3,0.75
play --frames "$out/crew" --size 1728x1117 --level 10 --play --view crew --at 5,12 --day 0.55
play --frames "$out/screens" --size 1728x1117 --screen all
play --frames "$out/olympia" --size 3456x2234 --wonder 4 --screen stages,wonder-done
play --record-sound "$out/level10.wav" 60 --level 10 | tail -2
play --frames "$out/upright" --size 1206x2622 --screen play,strike,wonder-done
# as on a phone, by the light way of drawing, which the build before does not know
play --frames "$out/phone1" --phone --size 1284x2778 --level 1 --play --at 2,12 --day 0.05,0.55,1
play --frames "$out/phone38" --phone --size 1284x2778 --level 38 --play --at 14 --day 0.3
