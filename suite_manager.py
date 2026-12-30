# SPDX-License-Identifier: GPL-3.0-or-later
"""Find the Kestrel apps, read their files, and start / focus / stop them."""
import ctypes, hashlib, json, os, shutil, subprocess, sys, tempfile, time
from ctypes import wintypes
from pathlib import Path
import psutil

HUB = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent
TEMP = Path(tempfile.gettempdir()) / "kestrelhub"
TEMP.mkdir(exist_ok=True)
SETTINGS = HUB / "settings.json"
NOWIN = subprocess.CREATE_NO_WINDOW
APPS = {  # key: (name, folder, entry script)
    "launcher": ("Kestrel Launcher", "GameLauncher", "main.py"),
    "clip": ("KestrelClip", "KestrelClip", "ui_main.py"),
    "boost": ("KestrelBoost", "KestrelBoost", "main.py"),
    "cut": ("KestrelCut", "KestrelCut", "main.py"),
}

EXES = {"launcher": "KestrelLauncher.exe", "clip": "KestrelClip.exe", "boost": "KestrelBoost.exe",
        "cut": "KestrelCut.exe"}  # packaged builds


def ours(name):
    return name.lower().startswith("python") or name.lower() in {e.lower() for e in EXES.values()}


def read_json(path):
    try:
        data = json.loads(Path(path).read_text("utf-8-sig"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


class Suite:
    def __init__(self):
        self.load()

    def load(self):
        saved = read_json(SETTINGS)
        self.paths = {k: Path(saved.get(k) or HUB.parent / v[1]) for k, v in APPS.items()}
        if not saved.get("launcher") and not self.paths["launcher"].is_dir():
            self.paths["launcher"] = HUB.parent / "KestrelLauncher"

    def exe(self, key):
        path = self.paths[key] / EXES[key]
        return str(path) if path.is_file() else ""

    def save(self, paths):
        SETTINGS.write_text(json.dumps(paths, indent=2), "utf-8")
        self.load()

    def found(self, key):
        return bool(self.exe(key)) or (self.paths[key] / APPS[key][2]).is_file()

    def icon(self, key):
        return next((str(p) for n in ("icon.ico", "launcher.ico", "logo.png")
                     if (p := self.paths[key] / n).exists()), str(HUB / "launcher.ico"))

    def python(self, key):
        local = self.paths[key] / ".venv" / "Scripts" / "pythonw.exe"
        if local.exists():
            return str(local)
        if getattr(sys, "frozen", False):
            return shutil.which("pythonw") or "pythonw.exe"
        return str(Path(sys.executable).with_name("pythonw.exe"))

    def running(self):
        """{key: set of pids} for every suite app that is running."""
        out = {k: set() for k in APPS}
        roots = {os.path.normcase(str(p)): k for k, p in self.paths.items()}
        for p in psutil.process_iter(["name"]):
            name = p.info["name"] or ""
            if not ours(name):
                continue
            try:
                if not name.lower().startswith("python"):
                    key = roots.get(os.path.normcase(os.path.dirname(p.exe())))
                    if key and name.lower() == EXES[key].lower():
                        out[key].add(p.pid)
                    continue
                args = p.cmdline()
                bridge = next((i for i, a in enumerate(args) if a.endswith("bridge.py")), None)
                if bridge is not None:
                    out[args[bridge + 1]].add(p.pid)
                    continue
                script = next((a for a in args[1:] if a.endswith(".py")), None)
                if not script:
                    continue
                full = script if os.path.isabs(script) else os.path.join(p.cwd(), script)
                key = roots.get(os.path.normcase(os.path.dirname(full)))
                if key and os.path.basename(full) == APPS[key][2]:
                    out[key].add(p.pid)
            except (psutil.Error, OSError, IndexError, KeyError):
                pass
        # elevated processes hide their command line: fall back to pid files
        for key, file in (("boost", Path(tempfile.gettempdir()) / "kestrelboost.lock"),
                          *((k, TEMP / f"{k}.pid") for k in APPS)):
            try:
                pid = int(file.read_text().split()[0])
                if ours(psutil.Process(pid).name()):
                    out[key].add(pid)
            except (OSError, ValueError, IndexError, psutil.Error):
                pass
        return out

    def command(self, key, text):
        (TEMP / f"{key}.cmd").write_text(text, "utf-8")

    def bridged(self, key, pids):
        try:
            return int((TEMP / f"{key}.pid").read_text()) in pids
        except (OSError, ValueError):
            return False

    def launch(self, key, action="show", arg="", admin=False):
        """action: show | tray | open (arg = video path)."""
        if not self.found(key):
            raise FileNotFoundError(f"{APPS[key][0]} was not found in {self.paths[key]}. Fix it in Suite paths.")
        root, pids = self.paths[key], self.running()[key]
        if key == "launcher":
            extra = ["--play", arg] if arg else []
            program = [self.exe(key)] if self.exe(key) else [self.python(key), str(root / "main.py")]
            subprocess.Popen([*program, *extra], cwd=root)
            return
        if pids:
            if action == "tray":
                return
            if self.bridged(key, pids):
                ctypes.windll.user32.AllowSetForegroundWindow(-1)
                return self.command(key, f"{action}|{arg}")
            if action == "open":
                raise RuntimeError(f"{APPS[key][0]} was started outside the Hub. Close it, then try again.")
            return self.focus(key)
        program = [self.exe(key), "--bridge"] if self.exe(key) else [self.python(key), str(HUB / "bridge.py")]
        args = [*program, key, str(root), action, arg, str(self.paths["launcher"])]
        if admin:
            if ctypes.windll.shell32.ShellExecuteW(None, "runas", args[0],
                                                   subprocess.list2cmdline(args[1:]), str(root), 1) <= 32:
                raise RuntimeError("The administrator prompt was cancelled.")
        else:
            subprocess.Popen(args, cwd=root)

    def focus(self, key):
        pids = self.running()[key]
        if key == "launcher" or self.bridged(key, pids):
            return self.launch(key)
        u = ctypes.windll.user32

        def visit(hwnd, _):
            pid = wintypes.DWORD()
            u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value in pids and u.GetWindowTextLengthW(hwnd) and u.IsWindowVisible(hwnd):
                u.ShowWindow(hwnd, 9)
                u.SetForegroundWindow(hwnd)
            return True
        u.EnumWindows(ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)(visit), 0)

    def stop(self, key):
        """Returns a note for the status bar."""
        pids, name = self.running()[key], APPS[key][0]
        if not pids:
            return f"{name} is not running"
        if self.bridged(key, pids):
            self.command(key, "quit|")
            return f"Asked {name} to close"
        for pid in pids:
            try:
                proc = psutil.Process(pid)
                if key != "launcher":  # never take down running games
                    for child in proc.children(recursive=True):
                        child.terminate()
                proc.terminate()
            except psutil.NoSuchProcess:
                pass
            except psutil.AccessDenied:
                ctypes.windll.shell32.ShellExecuteW(None, "runas", "taskkill", f"/PID {pid} /T /F", None, 0)
        return f"Force-closed {name} (it was started outside the Hub)"

    # ---- live stats ----
    def games(self):
        return read_json(self.paths["launcher"] / "library.json").get("games", [])

    def last_game(self):
        return max((g for g in self.games() if g.get("last_played")), key=lambda g: g["last_played"], default=None)

    def clips(self):
        try:
            return sorted((self.paths["clip"] / "clips").glob("*.mp4"), key=lambda p: p.stat().st_mtime, reverse=True)
        except OSError:
            return []

    def thumbnail(self, clip):
        local = self.paths["clip"] / "bin" / "ffmpeg.exe"
        exe = str(local) if local.exists() else shutil.which("ffmpeg")
        tag = hashlib.sha1(f"{clip}{clip.stat().st_mtime}".encode()).hexdigest()[:16]
        out = TEMP / f"{tag}.jpg"
        if exe and not out.exists():
            try:
                subprocess.run([exe, "-y", "-i", str(clip), "-frames:v", "1", "-vf", "scale=320:-2", str(out)],
                               capture_output=True, timeout=10, creationflags=NOWIN)
            except (OSError, subprocess.TimeoutExpired):
                pass
        return str(out)

    def boost_stats(self, pids):
        rules = read_json(self.paths["boost"] / "rules.json")
        norm = lambda p: os.path.normcase(os.path.normpath(p))
        games = {norm(g["exe"]) for g in self.games() if str(g.get("exe", "")).lower().endswith(".exe")}
        games |= {norm(p) for p in rules.get("custom_games", [])}
        games -= {norm(p) for p in rules.get("disabled_games", [])}
        state = "Not guarding" if not pids else "Guarding" if rules.get("enabled", True) else "Running, boost off"
        return len(games), state

    def cut_stats(self):
        """(saved .kcut projects, KestrelCut exports) in the usual folders."""
        home = Path.home()
        folders = [self.paths["cut"], self.paths["cut"] / "projects", home / "Videos",
                   home / "Documents", home / "Desktop"]
        projects = {p for f in folders for p in f.glob("*.kcut")}
        exports = list((home / "Videos").glob("kestrelcut*.mp4"))
        return len(projects), len(exports)

    def card(self, key, pids):
        """Text lines for one status card."""
        if not self.found(key):
            return f"Not found in {self.paths[key]}"
        if key == "launcher":
            games = self.games()
            top = max(games, key=lambda g: (g.get("playtime", 0), g.get("launches", 0)), default=None)
            top = top if top and (top.get("playtime") or top.get("launches")) else None
            last = self.last_game()
            return (f"{len(games)} games\nMost played: {top['title'] if top else 'nothing yet'}\n"
                    f"Last played: {last['title'] if last else 'nothing yet'}")
        if key == "clip":
            clips = self.clips()
            size = sum(c.stat().st_size for c in clips) / 1e9
            return f"{len(clips)} clips, {size:.2f} GB\nLatest: {clips[0].name if clips else 'no clips yet'}"
        if key == "boost":
            count, state = self.boost_stats(pids)
            return f"{count} boosted games\n{state}"
        projects, exports = self.cut_stats()
        return f"{projects} saved projects\n{exports} exports in Videos"
