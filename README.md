# Seven Wonders

A match-3 game for Macs with Apple silicon, written in Swift and Metal. The name is a working title.

Match runes to break the tiles behind them. The broken tiles fall as blocks, and a crew of workers carries every block away and builds a wonder with it: the pyramid, the gardens, the temple, the statue, the mausoleum, the colossus and the lighthouse, in seven levels each.

## Build and play

You need macOS 15 or later, Xcode with the Metal toolchain, and an M-series Mac.

```
xcodebuild -project SevenWonders.xcodeproj -scheme SevenWonders -configuration Release -derivedDataPath build build
open build/Build/Products/Release/SevenWonders.app
```

## What is where

| Folder | What it holds |
| --- | --- |
| `Core` | The rules, the physics, the workers and the building sites, as a Swift package that needs no Mac |
| `App` | The Mac app: the renderer and its shaders, the interface, the sound |
| `Tools/wonders` | Scripts that model the wonders and their landscapes and write `App/Resources/Wonders.pack` |

## Tests

`swift test -c release -Xswiftc -enable-testing --package-path Core` checks the rules and the physics.

The app can test itself: `--rehearse` plays all 49 levels to their end and reports what went wrong. `--frames <folder>` writes pictures, and `--bench` measures how long a frame takes. `App/Game/LaunchOptions.swift` lists every option.
