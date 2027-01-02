# Wonders Reborn

A match-3 game for Macs with Apple silicon, iPads and iPhones, written in Swift and Metal. The project is still called SevenWonders, the first name of the game.

Match runes to break the tiles behind them. The broken tiles fall as blocks, and a crew of workers carries every block away and builds a wonder with it: the pyramid, the gardens, the temple, the statue, the mausoleum, the colossus and the lighthouse, in seven levels each.

## Build and play

You need macOS 15 or later, Xcode with the Metal toolchain, and an M-series Mac.

```
xcodebuild -project SevenWonders.xcodeproj -scheme SevenWonders -configuration Release -destination 'generic/platform=macOS' -derivedDataPath build build
open "build/Build/Products/Release/Wonders Reborn.app"
```

For an iPad or iPhone with iOS 18 or later, open the project in Xcode, choose your team under Signing, connect the device and press Run.

## What is where

| Folder | What it holds |
| --- | --- |
| `Core` | The rules, the physics, the workers and the building sites, as a Swift package that needs no Mac |
| `App` | The app: the renderer and its shaders, the interface, the sound. `App/Mac` is only for Macs, `App/Touch` only for iPads and iPhones |
| `Tools/github` | What GitHub runs to build, test and draw the game, and how to get the results |
| `Tools/logo` | A script that packs the logo into `App/Resources/Pictures/logo.ktx` |
| `Tools/wonders` | `models` holds the seven buildings, modelled in Blender, and `buildings.mjs` packs them into `App/Resources/Buildings.pack`. `pack.mjs` models their landscapes and writes `App/Resources/Wonders.pack` |

## Tests

`swift test -c release -Xswiftc -enable-testing --package-path Core` checks the rules and the physics.

The app can test itself: `--rehearse` plays all 49 levels to their end and reports what went wrong. `--frames <folder>` writes pictures, and `--bench` measures how long a frame takes. `App/Game/LaunchOptions.swift` lists every option.

GitHub does all of this on every push, so nobody has to build on their own Mac: see `Tools/github/README.md`.
