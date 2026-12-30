# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point of the packaged .exe. --bridge is used by Kestrel Hub, --selfcheck by release builds."""
import os
import sys

for stream in ("stdout", "stderr"):  # windowed builds have none, and libraries still write to them
    if getattr(sys, stream) is None:
        setattr(sys, stream, open(os.devnull, "w"))


def selfcheck(report, modules):
    import json
    from PyQt6.QtWidgets import QApplication, QMainWindow, QWidget
    import live_bg
    app, errors, shaders = QApplication(sys.argv), [], 0
    window, body = QMainWindow(), QWidget()
    window.setCentralWidget(body)
    background = live_bg.LiveBackgroundWidget(body, errors.append)
    window.show()
    for name in live_bg.SCENES:
        background.set_source(name)
        app.processEvents()
        background.grabFramebuffer()
        shaders += bool(background.programs.get(name))
    for module in modules:
        try:
            __import__(module)
        except Exception as e:
            errors.append(f"{module}: {e!r}")
    with open(report, "w", encoding="utf-8") as f:
        json.dump({"shaders": shaders, "errors": errors}, f)


if sys.argv[1:2] == ["--selfcheck"]:
    selfcheck(sys.argv[2], sys.argv[3:])
else:
    from ui_main import main
    sys.exit(main())
