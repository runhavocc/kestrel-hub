<p align="center"><img src="logo.png" width="120" alt="Kestrel Hub logo"></p>

# Kestrel Hub

![100% Open Source](https://img.shields.io/badge/100%25-Open%20Source-22d3ee) ![License: GPL v3](https://img.shields.io/badge/License-GPL%20v3-blue) ![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776ab) ![Platform: Windows 11](https://img.shields.io/badge/Platform-Windows%2011-0078d4) ![Downloads](https://img.shields.io/github/downloads/runhavocc/kestrel-hub/total?color=22d3ee&label=Downloads)

Command center for the Kestrel suite: launch, stop and theme every app from one window.

<p align="center"><img src="demo.gif" width="960" alt="Kestrel Hub demo"></p>

**[Download Windows 64-bit `.exe` (No Python Required)](https://github.com/runhavocc/kestrel-hub/releases/latest)**

Extract the zip. To link the suite apps, extract every zip into the same parent folder. The build is unsigned, so SmartScreen may warn: choose **More info**, then **Run anyway**.

![Kestrel Hub screenshot](screenshot.png)

## Install from source
Requires Windows 11, Python 3.10+.

    git clone https://github.com/runhavocc/kestrel-hub.git KestrelHub
    cd KestrelHub
    pip install -r requirements.txt
    launch.bat

Keep the folder name `KestrelHub`: the suite apps find each other as sibling folders.

Windows 11 command center for Kestrel Launcher, KestrelClip, KestrelBoost and KestrelCut.

## Behaviour
- Apps started from the Hub run through `bridge.py`, so they can open in the tray, take a clip and close cleanly.
- Apps started some other way are force-closed by Stop. A force-closed KestrelBoost restores the power plan on its next start.
- `python ui_main.py --smoke` checks detection and stats. Close the window to the tray; quit from the tray menu.

License: GPL-3.0-or-later.

## FAQ

### Why does Windows SmartScreen warn on the `.exe`?

The builds are unsigned. Code-signing certificates typically cost $100-300+ a year, and this is a free open-source project. SmartScreen warns about unsigned or little-known downloads; choose **More info**, then **Run anyway**. The full Python source code is in this repository, so you can read it or run the app from source instead.

## Why This vs. Paid/Bloated Apps

| | Kestrel Hub | Typical paid or account-based suite dashboard |
|---|---|---|
| Price | Free | Free tier or paid |
| Account | None | Often required |
| Telemetry | None | Common |
| Source code | Public, GPL v3 | Usually closed |
| Works with | The Kestrel apps only | Their vendor's own products |

The right-hand column describes common patterns, not any particular product.

## Part of the Kestrel Suite

| App | What it does | Windows build |
|---|---|---|
| [**Kestrel Launcher**](https://github.com/runhavocc/kestrel-launcher) | Game library that finds installed games and tracks playtime | [Download](https://github.com/runhavocc/kestrel-launcher/releases/latest) |
| [**Kestrel Hub**](https://github.com/runhavocc/kestrel-hub) | One window to launch, stop and theme the suite | [Download](https://github.com/runhavocc/kestrel-hub/releases/latest) |
| [**KestrelClip**](https://github.com/runhavocc/kestrel-clip) | Instant replay with FFmpeg and NVENC | [Download](https://github.com/runhavocc/kestrel-clip/releases/latest) |
| [**KestrelBoost**](https://github.com/runhavocc/kestrel-boost) | Process priority, power plan and RAM tool for gaming | [Download](https://github.com/runhavocc/kestrel-boost/releases/latest) |
| [**KestrelCut**](https://github.com/runhavocc/kestrel-cut) | Local AI prompt video editor | [Download](https://github.com/runhavocc/kestrel-cut/releases/latest) |
