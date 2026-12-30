#!/bin/bash
# rehearse.sh <the app> [levels]: lets the game play levels by itself, three at a time, and fails if one of them goes wrong. Without a list it plays all 49, in about six minutes.
game="$1/Contents/MacOS/SevenWonders"
levels=${2:-$(seq 49)}
notes=$(mktemp -d)
printf '%s\n' $levels | xargs -P 3 -I{} sh -c '"$0" --rehearse --level {} > "$1/{}" 2>&1' "$game" "$notes"
failed=0
for level in $levels; do
    grep -E "^level|fault: " "$notes/$level"
    if ! grep -q "every level can be played to its end" "$notes/$level"; then
        failed=1
        echo "::error::Level $level has faults"
        tail -5 "$notes/$level"
    fi
done
exit $failed
