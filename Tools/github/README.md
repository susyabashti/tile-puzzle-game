# Builds from GitHub

Every push that changes the game starts the workflow "App" (`.github/workflows/build.yml`). GitHub's Macs, free for public repositories, then

- build the Mac app and the app for iPhone and iPad with the Xcode of `XCODE` in the workflow,
- let the Mac app play one level of each wonder by itself, and fail if one of them goes wrong. On the default branch, for a release and in runs started by hand it plays all 49, which takes six minutes,
- draw pictures of the game and of every screen,
- keep the apps and the pictures for two weeks.

"Rules and physics" tests `Core` on Linux.

## Get the results

```
Tools/github/fetch.sh mac BRANCH         # "build/github.noindex/mac/Wonders Reborn.app"
Tools/github/fetch.sh iphone BRANCH      # build/github.noindex/iphone/SevenWonders.app, not signed
Tools/github/fetch.sh pictures BRANCH    # build/github.noindex/pictures
```

Instead of a branch it takes the number of a run. In a cloud environment this needs network access to `productionresultssa0.blob.core.windows.net` to `productionresultssa19.blob.core.windows.net`, where GitHub keeps the files.

The app for the phone has to be signed on a Mac that has the certificate and the profile. Neither belongs in this repository, which is public.

```
Tools/github/phone.sh                    # signs build/github.noindex/iphone/SevenWonders.app and installs it on the connected device
```

## Draw something else

One line for each folder of pictures, with the options that `App/Game/LaunchOptions.swift` lists:

```
gh api -X POST repos/susyabashti/tile-puzzle-game/actions/workflows/build.yml/dispatches -f ref=BRANCH \
  -f 'inputs[pictures]=crew --size 1728x1117 --level 10 --play --view crew --at 5,12
phone --phone --size 1284x2778 --screen play,strike'
```

## Good to know

- An account gets five Macs at once for all its repositories. A new push stops the run before it on the same branch. Don't push the same commit to two branches: it is built twice.
- If a run waits long for a machine, start it by hand with `-f 'inputs[machine]=macos-26'`. That kind has an older Xcode.
- The graphics chip of these Macs is a virtual one. Pictures are right, but frame rates say nothing about a real Mac or iPhone.
- Use only standard machines. Labels that end in `-large` or `-xlarge` cost money.

## Make a release

1. Write what is new into `Tools/github/release-notes.md`.
2. Start a run by hand. It plays all 49 levels.
3. If its Mac job passed, make a draft from exactly that app, with the number of the run:

```
gh api -X POST repos/susyabashti/tile-puzzle-game/actions/workflows/build.yml/dispatches -f ref=BRANCH \
  -f 'inputs[release]=v0.1' -f 'inputs[tested]=RUN'
```

Without `tested`, it builds and tests a new app first. Pushing a tag such as `v0.1` does the same. The draft is seen only by people who may write to this repository, until somebody presses Publish. That is also when GitHub makes the tag.

The app is not notarised by Apple, which needs a paid developer account, so macOS warns whoever downloads it. The notes say how to open it.
