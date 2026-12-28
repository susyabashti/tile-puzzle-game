#!/bin/bash
# fetch.sh <mac, iphone or pictures> <branch or number of a run> [folder]: gets what GitHub made last. Needs `gh`, signed in.
# The Mac's search leaves out folders whose names end in .noindex, so the apps in there are not offered beside the one in Applications.
set -e
what=$1 from=$2 to=${3:-build/github.noindex/$1}
actions=repos/susyabashti/tile-puzzle-game/actions
if [[ $from =~ ^[0-9]+$ ]]; then
    found=$(gh api "$actions/runs/$from/artifacts" --jq ".artifacts[] | select(.name == \"$what\" and (.expired | not)) | \"\(.id) \(.workflow_run.head_sha)\"")
else
    found=$(gh api "$actions/artifacts?name=$what&per_page=100" \
        --jq "[.artifacts[] | select(.workflow_run.head_branch == \"$from\" and (.expired | not))] | max_by(.created_at) // empty | \"\(.id) \(.workflow_run.head_sha)\"")
fi
if [ -z "$found" ]; then echo "GitHub has no $what of $from"; exit 1; fi
read -r id commit <<< "$found"
if [ -z "$3" ]; then
    rm -rf "$to"
elif [ -n "$(ls -A "$to" 2> /dev/null)" ]; then
    echo "$to is not empty"; exit 1
fi
mkdir -p "$to"
gh api "$actions/artifacts/$id/zip" > "$to/download"
unzip -q "$to/download" -d "$to" && rm "$to/download"
# The apps are packed once more inside, by ditto.
for app in "$to"/SevenWonders-*.zip; do
    if [ -f "$app" ]; then
        if command -v ditto > /dev/null; then ditto -x -k "$app" "$to"; else unzip -q "$app" -d "$to"; fi
        rm "$app"
    fi
done
echo "$what of commit ${commit:0:7} is in $to"
