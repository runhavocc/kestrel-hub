# SPDX-License-Identifier: GPL-3.0-or-later
"""Kestrel Hub window and tray. --smoke [png] opens, prints the live stats and exits."""
import ctypes, subprocess, sys, traceback
from pathlib import Path
import psutil
from PyQt6.QtCore import QProcess, QSize, Qt, QTimer
from PyQt6.QtGui import QIcon
from PyQt6.QtNetwork import QLocalServer, QLocalSocket
from PyQt6.QtWidgets import *
from suite_manager import APPS, HUB, NOWIN, Suite
import theme_manager


def button(text, slot, name=""):
    b = QPushButton(text, objectName=name)
    b.clicked.connect(lambda _=False: slot())
    return b


def label(text="", name=""):
    w = QLabel(text, objectName=name)
    w.setWordWrap(True)
    return w


class Window(QMainWindow):
    def __init__(self, suite):
        super().__init__()
        self.suite, self.quitting, self.cards, self.shown_clips, self.gpu_text = suite, False, {}, None, "GPU: reading"
        self.setWindowTitle("Kestrel Hub")
        self.icon = QIcon(str(HUB / "launcher.ico"))
        self.setWindowIcon(self.icon)
        self.resize(1180, 720)
        body = QWidget()
        self.setCentralWidget(body)
        page = QVBoxLayout(body)

        head = QHBoxLayout()
        head.addWidget(label("Kestrel Hub", "logo"), 1)
        for text, slot, name in (("Start Gaming Session", self.start_session, "primary"),
                                 ("End Session / Stop Background Tools", self.end_session, "danger"),
                                 ("Suite Paths", self.edit_paths, "")):
            head.addWidget(button(text, slot, name))
        page.addLayout(head)
        self.hardware = label(name="hardware")
        page.addWidget(self.hardware)

        grid = QGridLayout()
        extras = {"launcher": ("Launch Last Game", self.last_game), "clip": ("Open Latest Clip in KestrelCut", self.latest_clip),
                  "boost": ("Launch Optimizer (Admin)", lambda: self.run("boost", admin=True)),
                  "cut": ("New AI Video Project", lambda: self.new_project())}
        for i, key in enumerate(APPS):
            card = QFrame(objectName="card")
            box = QVBoxLayout(card)
            top = QHBoxLayout()
            icon, pill, thumb = QLabel(), QLabel(objectName="pill"), QLabel()
            top.addWidget(icon)
            top.addWidget(label(APPS[key][0], "cardTitle"), 1)
            top.addWidget(pill)
            box.addLayout(top)
            stats = label(name="muted")
            box.addWidget(stats)
            if key == "clip":
                box.addWidget(thumb)
            box.addStretch()
            box.addWidget(button(extras[key][0], extras[key][1], "primary"))
            row = QGridLayout()
            for n, (text, slot) in enumerate((("Launch", lambda k=key: self.run(k)),
                                              ("Focus Window", lambda k=key: self.safe(self.suite.focus, k)),
                                              ("Stop", lambda k=key: self.stop(k)),
                                              ("Open Folder", lambda k=key: self.safe(lambda: subprocess.Popen(
                                                  ["explorer", str(self.suite.paths[k])]))))):
                row.addWidget(button(text, slot), n // 2, n % 2)
            box.addLayout(row)
            grid.addWidget(card, 0, i)
            grid.setColumnStretch(i, 1)
            self.cards[key] = (icon, pill, stats, thumb)
        page.addLayout(grid, 1)

        page.addWidget(label("Recent clips", "cardTitle"))
        self.strip = QHBoxLayout()
        page.addLayout(self.strip)

        self.tray = QSystemTrayIcon(self.icon, self)
        menu = QMenu(self)
        menu.addAction("Open Kestrel Hub", self.reveal)
        menu.addAction("Start Gaming Session", self.start_session)
        menu.addAction("End Session", self.end_session)
        menu.addSeparator()
        for key, (name, *_) in APPS.items():
            sub = menu.addMenu(name)
            sub.addAction("Launch / Stop", lambda k=key: self.toggle(k))
            sub.addAction("Focus window", lambda k=key: self.safe(self.suite.focus, k))
        menu.addSeparator()
        menu.addAction("Quit Hub", self.quit)
        self.tray.setContextMenu(menu)
        self.tray.setToolTip("Kestrel Hub")
        self.tray.activated.connect(lambda why: why == QSystemTrayIcon.ActivationReason.Trigger and self.reveal())
        self.tray.show()

        self.smi = QProcess(self)
        self.smi.finished.connect(self.read_gpu)
        self.smi.errorOccurred.connect(lambda _: setattr(self, "gpu_text", "GPU: nvidia-smi not available"))
        psutil.cpu_percent(percpu=True)
        self.timer = QTimer(self, interval=2000)
        self.timer.timeout.connect(self.refresh)
        self.timer.start()
        self.refresh()
        self.theme = theme_manager.Theme(self, HUB)
        page.insertWidget(1, theme_manager.ThemeBar(self.theme))

    # ---- actions ----
    def safe(self, fn, *args):
        try:
            note = fn(*args)
            if isinstance(note, str):
                self.statusBar().showMessage(note, 6000)
        except Exception as e:
            QMessageBox.warning(self, "Kestrel Hub", str(e))

    def run(self, key, action="show", arg="", admin=False):
        self.safe(self.suite.launch, key, action, arg, admin)

    def stop(self, key):
        self.safe(self.suite.stop, key)

    def toggle(self, key):
        self.stop(key) if self.suite.running()[key] else self.run(key)

    def start_session(self):
        self.run("boost", "tray")
        self.run("clip", "tray")
        self.run("launcher")

    def end_session(self):
        self.stop("clip")
        self.stop("boost")

    def last_game(self):
        game = self.suite.last_game()
        if game:
            self.run("launcher", arg=game["id"])
        else:
            self.statusBar().showMessage("No game has been played from Kestrel Launcher yet", 6000)

    def latest_clip(self):
        clips = self.suite.clips()
        if clips:
            self.run("cut", "open", str(clips[0]))
        else:
            self.statusBar().showMessage("No clips yet. Save one in KestrelClip first.", 6000)

    def new_project(self):
        if self.suite.running()["cut"]:
            self.run("cut")
            self.statusBar().showMessage("KestrelCut is already open. Close it to start a blank project.", 8000)
        else:
            self.run("cut")

    def edit_paths(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Suite Paths")
        form, edits = QFormLayout(dialog), {}
        for key, (name, *_) in APPS.items():
            edits[key] = QLineEdit(str(self.suite.paths[key]), minimumWidth=360)
            row = QHBoxLayout()
            row.addWidget(edits[key])
            row.addWidget(button("Browse", lambda e=edits[key]: e.setText(
                QFileDialog.getExistingDirectory(dialog, "Choose folder", e.text()) or e.text())))
            form.addRow(name, row)
        ok = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        ok.accepted.connect(dialog.accept)
        ok.rejected.connect(dialog.reject)
        form.addRow(ok)
        if dialog.exec():
            self.safe(self.suite.save, {k: e.text().strip() for k, e in edits.items()})
            self.shown_clips = None
            self.refresh()

    # ---- live data ----
    def read_gpu(self):
        try:
            name, load, used, total, temp = bytes(self.smi.readAllStandardOutput()).decode().splitlines()[0].split(", ")
            self.gpu_text = f"{name}: {load}% load, {int(used) / 1024:.1f} / {int(total) / 1024:.1f} GB VRAM, {temp} °C"
        except (ValueError, IndexError):
            self.gpu_text = "GPU: no reading"

    def refresh(self):
        cores, ram = psutil.cpu_percent(percpu=True), psutil.virtual_memory()
        busy = sum(c > 50 for c in cores)
        self.hardware.setText(f"CPU {sum(cores) / len(cores):.0f}% ({busy} of {len(cores)} threads above 50%)     "
                              f"RAM {ram.used / 2**30:.1f} / {ram.total / 2**30:.1f} GB     {self.gpu_text}")
        self.hardware.setToolTip("\n".join(f"Thread {i}: {c:.0f}%" for i, c in enumerate(cores)))
        if self.smi.state() == QProcess.ProcessState.NotRunning:
            self.smi.start("nvidia-smi", ["--query-gpu=name,utilization.gpu,memory.used,memory.total,temperature.gpu",
                                          "--format=csv,noheader,nounits"])
        running = self.suite.running()
        for key, (icon, pill, stats, thumb) in self.cards.items():
            icon.setPixmap(QIcon(self.suite.icon(key)).pixmap(32, 32))
            on = bool(running[key])
            pill.setText("Running" if on else "Stopped")
            if pill.property("on") != on:
                pill.setProperty("on", on)
                pill.style().unpolish(pill)
                pill.style().polish(pill)
            try:
                stats.setText(self.suite.card(key, running[key]))
            except (OSError, TypeError, KeyError, ValueError) as e:
                stats.setText(f"Could not read stats: {e}")
        clips = self.suite.clips()
        stamp = [str(c) for c in clips[:4]]
        if stamp != self.shown_clips:
            self.shown_clips = stamp
            self.fill_strip(clips[:4])

    def fill_strip(self, clips):
        while self.strip.count():
            if widget := self.strip.takeAt(0).widget():
                widget.deleteLater()
        thumb = self.cards["clip"][3]
        thumb.clear()
        if not clips:
            self.strip.addWidget(label("No clips yet. Start a Gaming Session and press your save-clip hotkey.", "muted"))
            return
        thumb.setPixmap(QIcon(self.suite.thumbnail(clips[0])).pixmap(200, 112))
        for clip in clips:
            tile = QToolButton(objectName="pick")
            tile.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            tile.setIcon(QIcon(self.suite.thumbnail(clip)))
            tile.setIconSize(QSize(208, 117))
            tile.setText(clip.stem[:28])
            menu = QMenu(tile)
            menu.addAction("Preview / Compress for Discord", lambda p=str(clip): self.run("clip", "open", p))
            menu.addAction("Edit with AI Prompt", lambda p=str(clip): self.run("cut", "open", p))
            tile.setMenu(menu)
            tile.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
            self.strip.addWidget(tile)
        self.strip.addStretch()

    # ---- window ----
    def reveal(self):
        self.showNormal()
        self.activateWindow()

    def quit(self):
        self.quitting = True
        self.tray.hide()
        QApplication.quit()

    def closeEvent(self, event):
        if not self.quitting and QSystemTrayIcon.isSystemTrayAvailable():
            event.ignore()
            self.hide()
            self.tray.showMessage("Kestrel Hub", "Still running in the tray.", self.icon, 3000)

    def changeEvent(self, event):
        super().changeEvent(event)
        if self.isMinimized():
            QTimer.singleShot(0, self.hide)


def main():
    smoke = "--smoke" in sys.argv
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("KestrelHub")
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setStyleSheet((HUB / "styles.qss").read_text("utf-8"))
    errors = []

    def on_error(kind, value, tb):
        errors.append(value)
        text = "".join(traceback.format_exception(kind, value, tb))
        if sys.stderr:
            sys.stderr.write(text)
        (HUB / "error.log").write_text(text, "utf-8")
    sys.excepthook = on_error
    if not smoke:
        socket = QLocalSocket()
        socket.connectToServer("KestrelHub")
        if socket.waitForConnected(300):
            return 0
        server = QLocalServer(app)
        server.listen("KestrelHub")
    suite = Suite()
    window = Window(suite)
    if not smoke:
        server.newConnection.connect(window.reveal)
    window.show()
    if smoke:
        def check():
            running = suite.running()
            for key in APPS:
                print(key, "found" if suite.found(key) else "MISSING", "running" if running[key] else "stopped",
                      "|", suite.card(key, running[key]).replace("\n", "; "))
            print(window.hardware.text())
            if sys.argv[-1].endswith(".png"):
                window.grab().save(sys.argv[-1])
            print("errors:", errors)
            app.exit(1 if errors else 0)
        QTimer.singleShot(4000, check)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
