# SPDX-License-Identifier: GPL-3.0-or-later
"""Runs a Kestrel app inside its own folder so the Hub can start it in the tray,
hand it a clip and ask it to quit, without editing the app.
usage: bridge.py <key> <app folder> <show|tray|open> <video> <launcher folder>"""
import atexit, os, sys, tempfile
from pathlib import Path

key, root, action, arg, launcher = sys.argv[1], Path(sys.argv[2]), *sys.argv[3:6]
sys.path.insert(0, str(root))
os.chdir(root)

from PyQt6.QtCore import QLockFile, QTimer
from PyQt6.QtWidgets import QApplication
import ui_main

TEMP = Path(tempfile.gettempdir()) / "kestrelhub"
TEMP.mkdir(exist_ok=True)
app = QApplication(sys.argv)
if (root / "styles.qss").exists():
    app.setStyleSheet((root / "styles.qss").read_text("utf-8"))

if key == "boost":
    from governor import Governor
    app.setQuitOnLastWindowClosed(False)
    lock = QLockFile(str(Path(tempfile.gettempdir()) / "kestrelboost.lock"))
    if not lock.tryLock(100):
        sys.exit(0)
    gov = Governor(library=Path(launcher) / "library.json")
    window = ui_main.Window(gov, lock)
    app.aboutToQuit.connect(gov.stop)
    atexit.register(gov.stop)
    gov.start()
else:
    app.setQuitOnLastWindowClosed(key == "cut")
    window = ui_main.Window()


def show():
    window.showNormal()
    window.raise_()
    window.activateWindow()


def open_video(path):
    show()
    if key == "cut":
        window.add_files([path])
    elif key == "clip":
        viewer = ui_main.Viewer(window, Path(path))
        viewer.exec()
        viewer.player.stop()


def start_buffer():
    if not window.rec.running:
        window.switch()


def poll():
    file = TEMP / f"{key}.cmd"
    try:
        command, _, value = file.read_text("utf-8").partition("|")
        file.unlink()
    except OSError:
        return
    if command == "quit":
        window.quit() if key == "clip" else app.quit() if key == "boost" else window.close()
    elif command == "open":
        open_video(value)
    else:
        show()


(TEMP / f"{key}.cmd").unlink(missing_ok=True)
(TEMP / f"{key}.pid").write_text(str(os.getpid()))
timer = QTimer(interval=500)
timer.timeout.connect(poll)
timer.start()
if action == "tray":
    if key == "clip":
        QTimer.singleShot(500, start_buffer)
elif action == "open":
    QTimer.singleShot(300, lambda: open_video(arg))
else:
    window.show()
sys.exit(app.exec())
