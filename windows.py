"""Adaptaciones para Windows. En Linux este módulo no cambia nada."""
import glob, io, json, os, shlex, struct, subprocess, sys, urllib.request, zipfile
from pathlib import Path

WINDOWS = sys.platform == "win32"

def split(text, comments=False, posix=True):
    lex = shlex.shlex(text, posix=True)
    lex.whitespace_split, lex.commenters, lex.escape = True, "", ""  # conserva las \ de las rutas
    return list(lex)

def quote(text):
    return f'"{text}"'

def retroarch():
    places = [r"C:\RetroArch-Win64", r"C:\RetroArch", os.path.expandvars(r"%APPDATA%\RetroArch"),
              os.path.expandvars(r"%ProgramFiles(x86)%\Steam\steamapps\common\RetroArch")]
    return next((os.path.join(p, "retroarch.exe") for p in places
                 if os.path.isfile(os.path.join(p, "retroarch.exe"))), "retroarch")

def translate(cmd):
    """Cambia las órdenes de Linux por sus equivalentes de Windows."""
    if isinstance(cmd, str):
        return cmd
    cmd = [str(c) for c in cmd]
    if cmd[0] in ("steam", "xdg-open"):
        return ["cmd", "/c", "start", "", cmd[1]]
    if cmd[:2] == ["systemctl", "suspend"]:
        return ["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"]
    if cmd[:2] == ["systemctl", "poweroff"]:
        return ["shutdown", "/s", "/t", "0"]
    if cmd[0].lower().endswith((".lnk", ".url")):
        return ["cmd", "/c", "start", "/wait", "", cmd[0]]
    if cmd[0] == "retroarch":
        cmd[0] = retroarch()
    return cmd

def apply(app):
    """app son los globals() de nexo.py."""
    if not WINDOWS:
        return
    import ambiente, buscador
    shlex.split, shlex.quote = split, quote
    shlex.join = lambda parts: " ".join(map(quote, parts))

    read, write = Path.read_text, Path.write_text
    Path.read_text = lambda self, encoding="utf-8", errors=None: read(self, encoding, errors)
    Path.write_text = lambda self, data, encoding="utf-8", errors=None: write(self, data, encoding, errors)

    class Popen(subprocess.Popen):
        def __init__(self, args, *a, **k):
            args = translate(args)
            if isinstance(args, list) and os.path.isfile(args[0]) and not k.get("cwd"):
                k["cwd"] = os.path.dirname(args[0])
            super().__init__(args, *a, **k)
    subprocess.Popen = Popen
    original_run = subprocess.run

    def run(args, *a, **k):
        if args[0] == "xdg-user-dir":
            return subprocess.CompletedProcess(args, 0, str(Path.home() / "Pictures"), "")
        return original_run(args, *a, **k)
    subprocess.run = run

    # sin Proton: los .exe se abren directamente
    app["Nexo"].launch = lambda self, g: subprocess.Popen(list(g["comando"]))
    app["Nexo"].BUTTONS = [b for b in app["Nexo"].BUTTONS if b != "Configuración"]
    app["STEAM_ROOTS"] = (os.path.expandvars(r"%ProgramFiles(x86)%\Steam"),)
    old_steam = app["steam_games"]

    def steam_games():
        for root in app["STEAM_ROOTS"]:
            for f in glob.glob(root + "/steamapps/appmanifest_*.acf"):
                import re
                text = Path(f).read_text(errors="ignore")
                appid, name = re.search(r'"appid"\s+"(\d+)"', text), re.search(r'"name"\s+"([^"]+)"', text)
                if appid and name and not name[1].startswith(("Proton", "Steam")):
                    yield {"nombre": name[1], "comando": ["steam", f"steam://rungameid/{appid[1]}"]}
        yield from old_steam()
    app["steam_games"] = steam_games

    def cores_folder():
        exe = retroarch()
        return Path(exe).parent / "cores" if os.path.isfile(exe) else Path(os.path.expandvars(r"%APPDATA%\RetroArch\cores"))

    app["find_cores"] = lambda emulator: sorted(glob.glob(str(cores_folder() / "*.dll")))

    def install_core(console, emulator):
        core = app["DOWNLOADS"].get(console)
        if not core:
            raise ValueError("no hay un núcleo predeterminado para «Otra»")
        name, folder = f"{core}_libretro.dll", cores_folder()
        folder.mkdir(parents=True, exist_ok=True)
        url = f"https://buildbot.libretro.com/nightly/windows/x86_64/latest/{name}.zip"
        with urllib.request.urlopen(url, timeout=60) as r:
            (folder / name).write_bytes(zipfile.ZipFile(io.BytesIO(r.read())).read(name))
        return str(folder / name)
    app["install_core"] = install_core

    def programs():
        found = {}
        for base in (r"%APPDATA%", r"%PROGRAMDATA%"):
            menu = os.path.expandvars(base + r"\Microsoft\Windows\Start Menu\Programs")
            for f in glob.glob(menu + r"\**\*.lnk", recursive=True):
                found[Path(f).stem] = quote(f)
        return sorted(found.items(), key=lambda x: x[0].lower())
    buscador.programs = programs

    def walk_games(out):
        seen = 0
        for root in (str(Path.home()), r"C:\Games", r"D:\Games"):
            for folder, dirs, files in os.walk(root):
                if folder[len(root):].count(os.sep) >= 5:
                    dirs.clear()
                dirs[:] = [d for d in dirs if not d.startswith(".") and d != "AppData"]
                out.extend((Path(n).stem, quote(os.path.join(folder, n)))
                           for n in files if n.lower().endswith((".exe", ".bat")))
                seen += len(files)
                if seen > 60000:
                    return
    buscador.walk_games = walk_games

    # Discord usa en Windows una tubería con nombre en vez de un socket
    class Pipe:
        def __init__(self):
            for i in range(10):
                try:
                    self.file = open(rf"\\?\pipe\discord-ipc-{i}", "r+b", buffering=0)
                    return
                except OSError:
                    pass
            raise OSError("Discord no está abierto")
        def sendall(self, data): self.file.write(data)
        def recv(self, size): return self.file.read(size)
        def close(self): self.file.close()

    def connect(self):
        self.sock = Pipe()
        self.send(0, {"v": 1, "client_id": self.client_id})
    app["Discord"].connect = connect
