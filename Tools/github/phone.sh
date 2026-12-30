#!/bin/bash
# phone.sh [app] [device]: signs an app that GitHub built with this Mac's own certificate and profile, and puts it on the iPhone or iPad.
# Nothing personal is kept here: the profile is the newest one on this Mac for the app, and the certificate is the one it names.
# Xcode makes both when it builds the app for a device once. With a free Apple account they last seven days.
set -e
app=${1:-build/github.noindex/iphone/SevenWonders.app} device=$2
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
id=$(/usr/libexec/PlistBuddy -c "Print CFBundleIdentifier" "$app/Info.plist")
now=$(date -u +%Y-%m-%dT%H:%M:%SZ)

best="" until=""
while IFS= read -r -d '' p; do
    security cms -D -i "$p" > "$work/one.plist" 2> /dev/null || continue
    name=$(/usr/libexec/PlistBuddy -c "Print Entitlements:application-identifier" "$work/one.plist" 2> /dev/null) || continue
    ends=$(plutil -extract ExpirationDate raw "$work/one.plist")
    if [ "${name#*.}" = "$id" ] && [[ "$ends" > "$now" ]] && [[ "$ends" > "$until" ]]; then
        best=$p until=$ends
        cp "$work/one.plist" "$work/profile.plist"
    fi
done < <(find "$HOME/Library/Developer/Xcode/UserData/Provisioning Profiles" "$HOME/Library/MobileDevice/Provisioning Profiles" -name '*.mobileprovision' -print0 2> /dev/null)
if [ -z "$best" ]; then echo "This Mac has no valid profile for $id. Build the app for the device once with Xcode."; exit 1; fi

plutil -extract Entitlements xml1 -o "$work/rights.plist" "$work/profile.plist"
mine=$(security find-identity -v -p codesigning)
who=""
for i in 0 1 2 3 4 5 6 7 8 9; do
    plutil -extract "DeveloperCertificates.$i" raw "$work/profile.plist" 2> /dev/null | base64 -D > "$work/certificate" || break
    [ -s "$work/certificate" ] || break
    print=$(shasum "$work/certificate" | cut -d ' ' -f 1 | tr a-f A-F)
    if grep -q "$print" <<< "$mine"; then who=$print; break; fi
done
if [ -z "$who" ]; then echo "This Mac lacks the certificate that the profile names."; exit 1; fi

cp "$best" "$app/embedded.mobileprovision"
if [ -d "$app/Frameworks" ]; then find "$app/Frameworks" -maxdepth 1 -mindepth 1 -exec codesign --force --sign "$who" {} \;; fi
codesign --force --sign "$who" --entitlements "$work/rights.plist" "$app"
codesign --verify --strict "$app"
echo "signed, opens until $until"

if [ -z "$device" ]; then
    xcrun devicectl list devices --json-output "$work/devices.json" > /dev/null
    device=$(/usr/bin/python3 -c '
import json, sys
found = [d["identifier"] for d in json.load(open(sys.argv[1]))["result"]["devices"] if d.get("connectionProperties", {}).get("pairingState") == "paired" and d.get("hardwareProperties", {}).get("platform") == "iOS" and d["hardwareProperties"].get("reality") != "simulated"]
print(found[0] if len(found) == 1 else "")' "$work/devices.json")
fi
if [ -z "$device" ]; then echo "Name the device: xcrun devicectl list devices"; exit 1; fi
xcrun devicectl device install app --device "$device" "$app"
