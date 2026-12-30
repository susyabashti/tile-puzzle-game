#!/bin/bash
# pictures.sh <the app> <folder> [list]: draws pictures without a window.
# Every line of the list is the name of a folder and the options for the game, which App/Game/LaunchOptions.swift explains:
#   giza --size 3456x2234 --level 1 --play --at 2,12 --day 0.05,0.55,1
#   phone --phone --size 1284x2778 --screen play,strike
set -e
game="$1/Contents/MacOS/SevenWonders"
usual='play --size 1728x1117 --at 0.6,2,5,20 --day 0.05,0.3,0.55,0.75,1 --play
sideways --size 1366x1024 --screen all
upright --size 603x1311 --screen all'
while read -r name options; do
    if [ -z "$name" ]; then continue; fi
    if [[ ! $name =~ ^[A-Za-z0-9_-]+$ ]]; then echo "::error::$name cannot be the name of a folder"; exit 1; fi
    echo "=== $name $options"
    read -ra words <<< "$options"
    "$game" --frames "$2/$name" "${words[@]}" < /dev/null
done <<< "${3:-$usual}"
