<p align="center"><img src="logo.png" width="120" alt="Kestrel Hub logo"></p>

# Kestrel Hub

![100% Open Source](https://img.shields.io/badge/100%25-Open%20Source-22d3ee) ![License: GPL v3](https://img.shields.io/badge/License-GPL%20v3-blue) ![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776ab) ![Platform: Windows 11](https://img.shields.io/badge/Platform-Windows%2011-0078d4)

Command center for the Kestrel suite: launch, stop and theme every app from one window.

![Kestrel Hub screenshot](screenshot.png)

## Download (no Python needed)
Get the Windows 64-bit `.zip` from the [latest release](https://github.com/runhavocc/kestrel-hub/releases/latest) and extract it. Keep the Kestrel app folders side by side so they can find each other.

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
