#!/bin/bash
# rehearse.sh <the app>: lets the game play all 49 levels by itself, three at a time, and fails if one of them goes wrong
game="$1/Contents/MacOS/SevenWonders"
notes=$(mktemp -d)
seq 49 | xargs -P 3 -I{} sh -c '"$0" --rehearse --level {} > "$1/{}" 2>&1' "$game" "$notes"
failed=0
for level in $(seq 49); do
    grep -E "^level|fault: " "$notes/$level"
    if ! grep -q "every level can be played to its end" "$notes/$level"; then
        failed=1
        echo "::error::Level $level has faults"
        tail -5 "$notes/$level"
    fi
done
exit $failed
