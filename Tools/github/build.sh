#!/bin/bash
# build.sh <macOS or iOS> <zip>: builds the game in build/ and packs the app. The one for iOS is not signed.
set -e
cd "$(dirname "$0")/../.."
if [ -d "$XCODE" ]; then export DEVELOPER_DIR=$XCODE; fi
xcodebuild -version
xcrun metal --version || xcodebuild -downloadComponent MetalToolchain
products=build/Build/Products/Release app="Wonders Reborn.app"
options=()
if [ "$1" = iOS ]; then
    products=$products-iphoneos app=SevenWonders.app
    options=(CODE_SIGNING_ALLOWED=NO)
fi
xcodebuild -project SevenWonders.xcodeproj -scheme SevenWonders -configuration Release -destination "generic/platform=$1" \
    -derivedDataPath build -quiet "${options[@]}" build
du -sh "$products/$app"
ditto -c -k --keepParent "$products/$app" "$2"  # keeps what a plain zip loses: links and what may be run
