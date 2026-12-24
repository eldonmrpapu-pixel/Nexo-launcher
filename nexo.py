#!/usr/bin/env python3
"""Nexo: lanzador de juegos estilo consola. Requiere: python3-pygame"""
import functools, glob, io, json, math, os, platform, re, shlex, shutil, urllib.request, zipfile, socket, struct, subprocess, sys, threading, time, wave
from pathlib import Path
import pygame
try:
    from pygame._sdl2 import controller
except ImportError:  # algunas compilaciones para Android no lo traen
    class controller:
        init = staticmethod(lambda: None)
        get_count = staticmethod(lambda: 0)
        Controller = staticmethod(lambda i: None)
import ambiente
import bucle
import capturas
import fondos
import vistas
import raton
import windows
import buscador
import caratulas
import logros

BASE = Path.home() / ".config/nexo"
CFG = BASE / "config.json"
COVERS = BASE / "covers"
IMG = (".png", ".jpg", ".jpeg", ".webp")

DEFAULT = {
    "tema": "noche", "tamano": 220, "fondo": "", "pantalla_completa": True,
    "temas": {  # fondo, panel, texto, acento
        "noche": ["#171a2b", "#262b45", "#eef0ff", "#ffb547"],
        "dia": ["#e9edf2", "#ffffff", "#1d2433", "#6b4ce6"],
        "bosque": ["#10251f", "#1c3b31", "#e8f5ee", "#7fe0a6"],
        "uva": ["#24122f", "#3b2150", "#f8eaff", "#ff7ac3"],
    },
    "juegos": [],   # {"nombre": "...", "comando": "...", "portada": "..."}
    "roms": [],     # {"carpeta": "~/roms/snes", "ext": [".sfc"], "comando": "retroarch -L NUCLEO {rom}"}
    "favoritos": [], "ocultos": [], "recientes": {}, "minutos": {}, "logos": {}, "bucles": {}, "ocultos_retro": [], "diseno": "Clásico", "icono": "Nexo", "discord_id": "1584757836066459698",
    "proton": {}, "proton_general": "",
}

S, R, M = "cantarell,dejavusans", "dejavuserif", "dejavusansmono"
THEMES = {n: v.split() for n, v in (l.split(":") for l in """
noche:#171a2b #2b2347 #262b45 #eef0ff #ffb547 10 nada S
dia:#f4f6fa #dfe4ee #ffffff #1d2433 #6b4ce6 18 nada S
bosque:#10251f #0a1612 #1c3b31 #e8f5ee #7fe0a6 10 nada S
uva:#24122f #4a1d55 #3b2150 #f8eaff #ff7ac3 28 puntos S
oceano:#06283d #1363a0 #0d4466 #e3f6ff #47e5ff 36 lineas S
atardecer:#3a1c5a #d1586b #4b2a63 #fff3e8 #ffd166 24 nada S
neon:#05010f #1a0636 #140a2a #e9faff #ff2bd6 4 rejilla M
terminal:#000000 #001800 #062406 #b6ffb6 #39ff14 0 lineas M
arcade:#12124a #000018 #23237a #ffffff #ffe600 0 estrellas M
galaxia:#03030c #1b1040 #191938 #f0eeff #9d8cff 40 estrellas S
pergamino:#efe3c2 #d8c391 #f8f0d8 #3b2a14 #9a3b1e 6 nada R
caramelo:#ffe3f1 #d9f1ff #ffffff #5a2a50 #ff4f9a 40 puntos S
carbon:#1e1e20 #101012 #2d2d31 #f2f2f2 #ff6b35 2 rejilla S
hielo:#eaf8ff #b9dcf2 #ffffff #12354d #0077b6 14 estrellas S
lava:#1a0503 #6b1307 #3a120c #ffece2 #ff7b00 8 puntos S
clasico:#c9ccb8 #aeb39a #dde0cc #1f2a1a #3f5c2e 0 rejilla M
""".strip().splitlines())}
FONTS = {"S": S, "R": R, "M": M}
THEMES.update({n: v.split() for n, v in (l.split(":") for l in """
menta:#dff7ee #bfe9dc #ffffff #143c33 #0f9d76 22 puntos S
vino:#2a0811 #5c1022 #42101c #ffe9ec #e8b04b 12 nada R
cyberpunk:#14001f #2b0a3d #221033 #fdfb8c #00f0ff 2 rejilla M
desierto:#f3d9a4 #d98e56 #fbeccb #4a2410 #b4451f 16 lineas S
medianoche:#000000 #0b1026 #121a36 #dbe4ff #4f7dff 30 estrellas S
""".strip().splitlines())})

# nombre: (modo, escala, posición o columnas, barra de botones, alineación)
LAYOUTS = {
    "Clásico": ("fila", 1, "bajo", "abajo", "izq"), "Arriba": ("fila", 1, "alto", "abajo", "izq"),
    "Centro": ("fila", 1, "medio", "abajo", "centro"), "Cine": ("fila", .65, "bajo", "abajo", "izq"),
    "Carrusel": ("carrusel", 1, "bajo", "abajo", "centro"), "Gigante": ("carrusel", 1.4, "medio", "abajo", "centro"),
    "Cuadrícula": ("grid", 1, 5, "abajo", "izq"), "Mosaico": ("grid", 1, 8, "abajo", "izq"),
    "Galería": ("grid", 1, 3, "abajo", "centro"), "Lista": ("lista", 1, "izq", "abajo", "centro"),
    "Lista derecha": ("lista", 1, "der", "abajo", "centro"), "Columna": ("columna", 1, "izq", "abajo", "centro"),
    "Columna derecha": ("columna", 1, "der", "abajo", "centro"), "Barra izquierda": ("fila", 1, "bajo", "izq", "izq"),
    "Barra arriba": ("fila", 1, "bajo", "arriba", "izq"), "Barra derecha": ("carrusel", 1, "medio", "der", "centro"),
}
PANES = ["Colores", "Diseños", "Iconos"]

TUTORIAL = """CÓMO HACER TU PROPIO TEMA PARA NEXO

1. En Nexo abre Temas y elige "+ Crear tema" (al final de Colores).
   Se crea un archivo mi_tema_N.json en esta carpeta.
2. Ábrelo con un editor de texto y cambia los valores:
   nombre        el nombre que se verá en la lista
   fondo, fondo2 colores de arriba y de abajo del fondo, como "#1a2b3c"
   panel         color de carátulas y botones
   texto         color de las letras
   acento        color de la selección
   redondeo      esquinas: 0 cuadradas, 40 muy redondas
   patron        nada, puntos, rejilla, lineas o estrellas
   fuente        sans, serif o mono
   imagen_fondo  nombre de una imagen guardada en esta carpeta, o ""
   diseno        un diseño de la pestaña Diseños (ej. "Lista"), o ""
3. Guarda, vuelve a abrir Temas y selecciona tu tema.

Si un juego tiene banner, el banner tapa los colores de fondo y la imagen.
Si el tema no aparece, revisa las comillas, las comas y los colores.
"""

THEMES.clear()
THEMES.update(fondos.themes())  # los temas son ahora wallpapers

def theme_folder():
    folder = BASE / "mis_temas"
    folder.mkdir(parents=True, exist_ok=True)
    if not (folder / "TUTORIAL.txt").exists():
        (folder / "TUTORIAL.txt").write_text(TUTORIAL)
    return folder


def load_config():
    COVERS.mkdir(parents=True, exist_ok=True)
    data = json.loads(json.dumps(DEFAULT))
    if CFG.exists():
        try:
            data.update(json.loads(CFG.read_text()))
        except (OSError, ValueError) as err:
            sys.exit(f"Error en {CFG}: {err}. Corrígelo y vuelve a abrir Nexo.")
    return data

def save(cfg):
    if cfg.get("_perfil"):
        return ambiente.save_profile(cfg)
    tmp = CFG.with_suffix(".tmp")
    tmp.write_text(json.dumps(cfg, indent=2, ensure_ascii=False))
    tmp.replace(CFG)

def desktop_games():
    dirs = ["/usr/share/applications", "~/.local/share/applications",
            "/var/lib/flatpak/exports/share/applications",
            "~/.local/share/flatpak/exports/share/applications"]
    for d in dirs:
        for f in glob.glob(os.path.expanduser(d) + "/*.desktop"):
            info, section = {}, ""
            for line in Path(f).read_text(errors="ignore").splitlines():
                if line.startswith("["):
                    section = line
                elif section == "[Desktop Entry]" and "=" in line:
                    k, v = line.split("=", 1)
                    info[k] = v
            if "Game" not in info.get("Categories", "").split(";") or info.get("NoDisplay") == "true":
                continue
            try:
                cmd = [a for a in shlex.split(info.get("Exec", "")) if not re.match(r"^(%\w|@@\w?)$", a)]
            except ValueError:
                continue
            if cmd:
                yield {"nombre": info.get("Name[es]") or info.get("Name", Path(f).stem),
                       "comando": cmd, "icono": info.get("Icon", ""),
                       "retro": "Emulator" in info.get("Categories", "").split(";")}

def steam_games():
    for root in ("~/.steam/steam", "~/.local/share/Steam"):
        for f in glob.glob(os.path.expanduser(root) + "/steamapps/appmanifest_*.acf"):
            t = Path(f).read_text(errors="ignore")
            appid = re.search(r'"appid"\s+"(\d+)"', t)
            name = re.search(r'"name"\s+"([^"]+)"', t)
            if appid and name and not re.match(r"(Proton|Steam)", name[1]):
                yield {"nombre": name[1], "comando": ["steam", f"steam://rungameid/{appid[1]}"]}

# consola: (extensiones, núcleos de RetroArch habituales)
CONSOLES = {
    "SNES": (".sfc .smc .zip", "snes9x bsnes"), "NES": (".nes .zip", "nestopia fceumm mesen"),
    "Nintendo 64": (".z64 .n64 .v64", "mupen64plus parallel"), "Game Boy": (".gb .zip", "gambatte mgba"),
    "Game Boy Color": (".gbc .zip", "gambatte mgba"), "Game Boy Advance": (".gba .zip", "mgba vba"),
    "Nintendo DS": (".nds", "melonds desmume"), "GameCube": (".iso .gcm .rvz", "dolphin"),
    "Mega Drive": (".md .gen .bin .zip", "genesis_plus_gx picodrive"), "Master System": (".sms .zip", "genesis_plus_gx"),
    "PlayStation": (".cue .chd .pbp .m3u", "swanstation pcsx mednafen_psx"), "PSP": (".iso .cso .pbp", "ppsspp"),
    "Dreamcast": (".cdi .gdi .chd", "flycast"), "Arcade": (".zip", "fbneo mame"),
    "Atari 2600": (".a26 .bin .zip", "stella"), "Game Gear": (".gg .zip", "genesis_plus_gx"),
    "TurboGrafx-16": (".pce .zip", "mednafen_pce"), "Sega Saturn": (".cue .chd", "mednafen_saturn"), "Otra": ("", ""),
}
EMULATORS = ["RetroArch", "RetroArch (Flatpak)", "Emulador externo"]

def find_cores(emulator):
    if emulator == EMULATORS[1]:
        patterns = ["~/.var/app/org.libretro.RetroArch/config/retroarch/cores/*.so"]
    else:
        patterns = ["/usr/lib/*/libretro/*.so", "/usr/lib/libretro/*.so", "~/.config/retroarch/cores/*.so"]
    return sorted(f for p in patterns for f in glob.glob(os.path.expanduser(p)))

# núcleo que se descarga del servidor oficial de libretro para cada consola
DOWNLOADS = {"SNES": "snes9x", "NES": "nestopia", "Nintendo 64": "mupen64plus_next", "Game Boy": "gambatte",
             "Game Boy Color": "gambatte", "Game Boy Advance": "mgba", "Nintendo DS": "melonds",
             "GameCube": "dolphin", "Mega Drive": "genesis_plus_gx", "Master System": "genesis_plus_gx",
             "PlayStation": "pcsx_rearmed", "PSP": "ppsspp", "Dreamcast": "flycast", "Arcade": "fbneo",
             "Atari 2600": "stella", "Game Gear": "genesis_plus_gx", "TurboGrafx-16": "mednafen_pce_fast",
             "Sega Saturn": "mednafen_saturn"}

def install_core(console, emulator):
    core, arch = DOWNLOADS.get(console), platform.machine()
    if not core:
        raise ValueError("no hay un núcleo predeterminado para «Otra»")
    if arch not in ("x86_64", "aarch64"):
        raise ValueError(f"no hay descarga automática para {arch}")
    base = "~/.var/app/org.libretro.RetroArch/config" if emulator == EMULATORS[1] else "~/.config"
    folder = Path(base).expanduser() / "retroarch/cores"
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{core}_libretro.so"
    url = f"https://buildbot.libretro.com/nightly/linux/{arch}/latest/{name}.zip"
    with urllib.request.urlopen(url, timeout=30) as r:
        archive = zipfile.ZipFile(io.BytesIO(r.read()))
    tmp = folder / (name + ".tmp")
    tmp.write_bytes(archive.read(name))  # solo se extrae el archivo esperado
    tmp.replace(folder / name)
    return str(folder / name)

def draw_pad(console, size, color):
    """Dibujo sencillo del control de cada consola."""
    key = ("pad", console, size, str(color))
    if key in ICON_CACHE:
        return ICON_CACHE[key]
    s = pygame.Surface((200, 200), pygame.SRCALPHA)
    c, hole, d = pygame.Color(color), (0, 0, 0, 0), pygame.draw

    def cross(x, y, k=1.0):
        d.rect(s, hole, (x - 18 * k, y - 6 * k, 36 * k, 12 * k))
        d.rect(s, hole, (x - 6 * k, y - 18 * k, 12 * k, 36 * k))

    def dots(*points, r=8):
        for point in points:
            d.circle(s, hole, point, r)

    if console in ("Game Boy", "Game Boy Color"):
        d.rect(s, c, (52, 10, 96, 180), border_radius=14, border_bottom_right_radius=40)
        d.rect(s, hole, (66, 26, 68, 62), border_radius=6)
        cross(78, 128, .8)
        dots((130, 118), (112, 134))
    elif console in ("Game Boy Advance", "PSP", "Game Gear"):
        d.rect(s, c, (6, 54, 188, 92), border_radius=40)
        d.rect(s, hole, (60, 68, 80, 62), border_radius=6)
        cross(34, 100, .8)
        dots((172, 90), (156, 110))
    elif console == "Nintendo DS":
        d.rect(s, c, (30, 8, 140, 88), border_radius=12)
        d.rect(s, c, (30, 102, 140, 90), border_radius=12)
        d.rect(s, hole, (58, 20, 84, 62))
        d.rect(s, hole, (64, 114, 72, 54))
        cross(47, 140, .6)
        dots((154, 130), (154, 152), r=6)
    elif console in ("Arcade", "Atari 2600"):
        d.rect(s, c, (12, 116, 176, 58), border_radius=14)
        d.rect(s, c, (54, 56, 14, 70))
        d.circle(s, c, (61, 50), 28)
        dots((110, 138), (138, 132), (166, 138), r=11)
    elif console in ("NES", "TurboGrafx-16"):
        d.rect(s, c, (8, 58, 184, 84), border_radius=8)
        cross(48, 100)
        d.rect(s, hole, (82, 108, 18, 8))
        d.rect(s, hole, (106, 108, 18, 8))
        dots((144, 108), (170, 108), r=11)
    elif console == "SNES":
        d.circle(s, c, (52, 100), 46)
        d.circle(s, c, (148, 100), 46)
        d.rect(s, c, (52, 62, 96, 66))
        cross(52, 100)
        dots((148, 78), (148, 122), (126, 100), (170, 100), r=10)
    elif console == "Nintendo 64":
        d.rect(s, c, (16, 52, 168, 66), border_radius=32)
        for x, bottom in ((16, 164), (80, 188), (144, 164)):
            d.rect(s, c, (x, 80, 40, bottom - 80), border_radius=20)
        cross(46, 82, .8)
        dots((100, 112), r=14)
        dots((140, 92), (158, 74), (172, 96))
    elif console in ("Mega Drive", "Master System"):
        d.ellipse(s, c, (6, 52, 188, 110))
        cross(52, 100)
        points = [(122, 118), (146, 104), (170, 92)]
        dots(*points[:3 if console == "Mega Drive" else 2], r=11)
    else:  # mando con dos empuñaduras
        d.rect(s, c, (30, 56, 140, 72), border_radius=34)
        for x in (48, 152):
            d.circle(s, c, (x, 128), 38)
        cross(52, 90, .8)
        dots((148, 72), (148, 108), (130, 90), (166, 90), r=7)
        dots((80, 120), (120, 120), r=15)
    ICON_CACHE[key] = pygame.transform.smoothscale(s, (size, size))
    return ICON_CACHE[key]

def rom_games(cfg):
    for r in cfg["roms"]:
        folder = Path(r["carpeta"]).expanduser()
        for f in sorted(folder.glob("*")) if folder.is_dir() else []:
            if f.suffix.lower() in r["ext"]:
                cmd = [os.path.expanduser(a).replace("{rom}", str(f)) for a in shlex.split(r["comando"])]
                yield {"nombre": f.stem, "comando": cmd, "retro": True, "consola": r.get("consola", "Otra")}

STEAM_ROOTS = ("~/.steam/steam", "~/.local/share/Steam", "~/.steam/debian-installation")

def find_protons():
    found = {}
    for root in map(os.path.expanduser, STEAM_ROOTS):
        libs = [root]
        vdf = Path(root) / "steamapps/libraryfolders.vdf"
        if vdf.is_file():
            libs += re.findall(r'"path"\s+"([^"]+)"', vdf.read_text(errors="ignore"))
        dirs = [f"{lib}/steamapps/common/Proton*" for lib in libs]
        for pattern in dirs + [f"{root}/compatibilitytools.d/*"]:
            for f in glob.glob(pattern + "/proton"):
                found[Path(f).parent.name] = os.path.realpath(f)
    return dict(sorted(found.items(), reverse=True))

def scan(cfg):
    games = {}
    manual = [dict(g, comando=shlex.split(g["comando"])) for g in cfg["juegos"]]
    for g in [*manual, *desktop_games(), *steam_games(), *rom_games(cfg)]:
        games.setdefault(g["nombre"], g)
    return list(games.values())

def find_image(g):
    safe = g["nombre"].replace("/", "_")
    paths = [g.get("portada", "")] + [str(COVERS / (safe + e)) for e in IMG]
    icon = g.get("icono", "")
    if icon:
        paths.append(icon)
        for pattern in ("/usr/share/icons/hicolor/*/apps/", "/usr/share/pixmaps/",
                        "/var/lib/flatpak/exports/share/icons/hicolor/*/apps/"):
            for ext in (".png", ".svg"):
                paths += sorted(glob.glob(pattern + icon + ext), reverse=True)
    for p in paths:
        p = os.path.expanduser(p)
        if os.path.isfile(p):
            try:
                return pygame.image.load(p).convert_alpha(), not p.startswith(("/usr", "/var"))
            except pygame.error:
                try:  # pygame no abre WebP animados: se usa el primer fotograma de Pillow
                    from PIL import Image
                    with Image.open(p) as anim:
                        frame = anim.convert("RGBA")
                    return pygame.image.frombuffer(frame.tobytes(), frame.size, "RGBA").convert_alpha(), True
                except (ImportError, OSError, ValueError):
                    pass
    return None, False

# nombre: notas (frecuencia en Hz, duración en segundos), volumen
SOUNDS = {"mover": ([(880, .045)], .25),
          "elegir": ([(660, .07), (990, .12)], .4),
          "atras": ([(590, .07), (390, .11)], .4)}

def load_sounds():
    folder, out = BASE / "sonidos", {}
    folder.mkdir(parents=True, exist_ok=True)
    for name, (notes, volume) in SOUNDS.items():
        path = folder / (name + ".wav")
        if not path.exists():
            frames = bytearray()
            for freq, secs in notes:
                n = int(44100 * secs)
                for i in range(n):
                    env = min(1, i / 200) * (1 - i / n) ** 2
                    x = 2 * math.pi * freq * i / 44100
                    v = (math.sin(x) + .25 * math.sin(2 * x)) / 1.25 * env * volume
                    frames += int(v * 32767).to_bytes(2, "little", signed=True)
            with wave.open(str(path), "wb") as f:
                f.setnchannels(1)
                f.setsampwidth(2)
                f.setframerate(44100)
                f.writeframes(bytes(frames))
        try:
            out[name] = pygame.mixer.Sound(str(path))
        except pygame.error:
            pass  # sin audio disponible, Nexo sigue en silencio
    return out

def opaque_canvas(size):
    return pygame.Surface(size, 0, 32, (0xff0000, 0xff00, 0xff, 0))

# 2. cada fuente se crea una sola vez
pygame.font.SysFont = functools.lru_cache(maxsize=None)(pygame.font.SysFont)
TEXTS = {}

class Discord:
    """Rich Presence por el socket local de Discord, sin dependencias."""

    def __init__(self, client_id):
        self.client_id, self.sock = str(client_id).strip(), None
        self.last, self.next_try, self.since = None, 0, int(time.time())

    def send(self, op, data):
        body = json.dumps(data).encode()
        self.sock.sendall(struct.pack("<II", op, len(body)) + body)
        head = self.read(8)
        op, size = struct.unpack("<II", head)
        reply = json.loads(self.read(size))
        if op == 2 or reply.get("evt") == "ERROR":
            print("Discord:", reply)
            raise OSError("Discord rechazó la petición")

    def read(self, size):
        data = b""
        while len(data) < size:
            part = self.sock.recv(size - len(data))
            if not part:
                raise OSError("Discord cerró la conexión")
            data += part
        return data

    def connect(self):
        base = os.environ.get("XDG_RUNTIME_DIR", "/tmp")
        for sub in ("", "app/com.discordapp.Discord", "snap.discord", ".flatpak/dev.vencord.Vesktop/xdg-run"):
            for i in range(10):
                path = os.path.join(base, sub, f"discord-ipc-{i}")
                if os.path.exists(path):
                    self.sock = socket.socket(socket.AF_UNIX)
                    self.sock.settimeout(.3)
                    self.sock.connect(path)
                    self.send(0, {"v": 1, "client_id": self.client_id})
                    return
        raise OSError("Discord no está abierto")

    def update(self, game):
        now = time.monotonic()
        if not self.client_id or now < self.next_try:
            return
        if self.sock and game == self.last:
            return
        try:
            if not self.sock:
                self.connect()
            if game != self.last:
                self.since = int(time.time())
            activity = {"details": (f"Jugando a {game}" if game else "Explorando la biblioteca")[:128],
                        "timestamps": {"start": self.since},
                        "assets": {"large_image": "nexo", "large_text": "Nexo launcher"}}
            self.send(1, {"cmd": "SET_ACTIVITY", "nonce": str(time.time()),
                          "args": {"pid": os.getpid(), "activity": activity}})
            self.last, self.next_try = game, now + 4  # Discord limita la frecuencia
        except (OSError, ValueError, struct.error):
            if self.sock:
                self.sock.close()
            self.sock, self.next_try = None, now + 15

ICON_CACHE = {}

def draw_icon(name, size, color):
    """Iconos propios de la barra, dibujados a 200 px y reducidos para suavizar."""
    key = (name, size, str(color))
    if key in ICON_CACHE:
        return ICON_CACHE[key]
    s = pygame.Surface((200, 200), pygame.SRCALPHA)
    c, hole = pygame.Color(color), (0, 0, 0, 0)
    d = pygame.draw
    if name == "Consolas":  # mando retro
        d.rect(s, c, (14, 58, 172, 92), border_radius=44)
        d.rect(s, hole, (48, 96, 48, 16))
        d.rect(s, hole, (64, 80, 16, 48))
        d.circle(s, hole, (132, 114), 12)
        d.circle(s, hole, (154, 92), 12)
    elif name == "Añadir":
        d.rect(s, c, (86, 30, 28, 140), border_radius=14)
        d.rect(s, c, (30, 86, 140, 28), border_radius=14)
    elif name == "Editar":  # lápiz
        d.polygon(s, c, [(56, 112), (132, 36), (164, 68), (88, 144)])
        d.polygon(s, c, [(48, 124), (76, 152), (32, 168)])
        d.polygon(s, c, [(142, 26), (156, 14), (186, 44), (174, 58)])
    elif name == "Temas":  # paleta
        d.ellipse(s, c, (18, 28, 164, 144))
        for pos in ((60, 74), (102, 58), (144, 78), (62, 122)):
            d.circle(s, hole, pos, 15)
        d.circle(s, hole, (140, 136), 28)
    elif name == "Logros":  # trofeo
        d.rect(s, c, (58, 28, 84, 80), border_bottom_left_radius=42, border_bottom_right_radius=42)
        for x in (28, 124):
            d.ellipse(s, c, (x, 40, 48, 52), 11)
        d.rect(s, c, (90, 100, 20, 46))
        d.rect(s, c, (58, 144, 84, 24), border_radius=8)
    elif name == "Configuración":  # engranaje
        for i in range(8):
            a = i * math.pi / 4
            d.line(s, c, (100, 100), (100 + 82 * math.cos(a), 100 + 82 * math.sin(a)), 30)
        d.circle(s, c, (100, 100), 62)
        d.circle(s, hole, (100, 100), 28)
    elif name == "Tienda":  # bolsa
        d.ellipse(s, c, (64, 18, 72, 90), 14)
        d.rect(s, c, (32, 68, 136, 112), border_radius=18)
    elif name == "Capturas":  # cámara
        d.rect(s, c, (66, 36, 68, 40), border_radius=10)
        d.rect(s, c, (18, 58, 164, 116), border_radius=22)
        d.circle(s, hole, (100, 116), 40)
        d.circle(s, c, (100, 116), 24)
    else:  # apagar
        d.circle(s, c, (100, 110), 70, 22)
        d.rect(s, hole, (74, 20, 52, 80))
        d.rect(s, c, (88, 18, 24, 92), border_radius=12)
    ICON_CACHE[key] = pygame.transform.smoothscale(s, (size, size))
    return ICON_CACHE[key]

CARD_COLORS = {"SNES": "#6a4fb3", "NES": "#a63d57", "Nintendo 64": "#1f8a70", "Game Boy": "#5d7a3a",
               "Game Boy Color": "#c2559b", "Game Boy Advance": "#4b5bc4", "Nintendo DS": "#3b7f9e",
               "GameCube": "#5b3f99", "Mega Drive": "#2b5f8a", "Master System": "#8a4b2b",
               "PlayStation": "#56606e", "PSP": "#27304a", "Dreamcast": "#d0702a", "Arcade": "#b8892b",
               "Atari 2600": "#7a3b1f", "Game Gear": "#2f7d7a", "TurboGrafx-16": "#c2482f", "Sega Saturn": "#394a7a"}

class Nexo(ambiente.Ambiente, caratulas.Caratulas, buscador.Buscador, bucle.Bucle, raton.Raton, vistas.Vistas, capturas.Capturas):
    load_config, save_config = staticmethod(load_config), staticmethod(save)

    TABS = ["Todos", "Retro"]
    BUTTONS = ["Consolas", "Añadir", "Editar", "Temas", "Logros", "Configuración", "Tienda", "Capturas", "Suspender"]

    @property
    def DOCK(self):
        hidden = ("Logros", "Tienda") if self.tab == 1 else ("Logros", "Consolas")
        return [b for b in self.BUTTONS if b not in hidden]

    def __init__(self):
        self.cfg = load_config()
        pygame.mixer.pre_init(44100, -16, 1, 512)
        pygame.init()
        self.sounds = load_sounds()
        controller.init()
        pygame.display.set_caption("Nexo")
        pygame.display.set_icon(fondos.icon(self.cfg["icono"], 128))
        self.discord = Discord(self.cfg["discord_id"] or DEFAULT["discord_id"])
        self.steam_game, self.steam_since = None, 0
        self.rpc_thread = None
        self.pads = [controller.Controller(i) for i in range(controller.get_count())]
        self.set_screen()
        self.tab, self.sel, self.scroll, self.stick = 0, 0, 0.0, 0
        self.proc, self.msg = None, ""
        self.view, self.form, self.pick = "home", {}, 0
        self.menu, self.menu_button, self.menu_rects = None, None, []
        self.logo, self.logo_rect, self.moving, self.drag = None, None, False, None
        self.installing = False
        self.console = None
        self.pane = 0
        self.load_themes()
        self.dock, self.dock_rects, self.confirm = None, [], False
        self.reload()

    def set_screen(self):
        full = self.cfg["pantalla_completa"]
        window = pygame.display.set_mode((0, 0) if full else (1280, 720),
                                         pygame.FULLSCREEN if full else pygame.RESIZABLE)
        self.screen = opaque_canvas(window.get_size())

    def reload(self):
        self.games, self.cache = scan(self.cfg), {}
        self.shelves = [list(rom_games({"roms": [r]})) for r in self.cfg["roms"]]

    def visible(self):
        c = self.cfg
        out = [g for g in self.games if g["nombre"] not in c["ocultos"]]
        if self.tab == 1:
            return self.retro_items(out)
        return sorted(out, key=lambda g: g["nombre"].lower())

    def retro_items(self, visible):
        roms, hidden = self.cfg["roms"], self.cfg.get("ocultos_retro", [])
        if self.console is not None and self.console < len(roms):
            games = [g for g in self.shelves[self.console] if g["nombre"] not in hidden]
            if games:
                return games
            return [{"nombre": "Instalar juego", "card": True, "add": "game", "info": "Arrastra tu ROM a la ventana"}]
        cards = [{"nombre": r.get("consola", "Otra"), "card": True, "index": i, "consola": r.get("consola", "Otra"),
                  "info": f"{len(self.shelves[i])} juegos instalados"} for i, r in enumerate(roms)]
        if cards:
            return cards
        return [{"nombre": "Añadir consola", "card": True, "add": "console", "info": "Crea tu biblioteca retro"}]

    def open_card(self, g):
        if g.get("add") == "console":
            self.open_picker()
        elif g.get("add") == "game":
            self.msg = "Arrastra el archivo de tu juego a esta ventana"
        else:
            self.console, self.sel, self.scroll = g["index"], 0, 0.0

    def install_game(self, path):
        games = self.visible()
        index = self.console
        if index is None and games:
            index = games[self.sel % len(games)].get("index")
        if index is None:
            self.msg = "Entra en una consola antes de instalar un juego"
            return
        entry, source = self.cfg["roms"][index], Path(path)
        target = Path(entry["carpeta"]).expanduser() / source.name
        if source.suffix.lower() not in entry["ext"]:
            self.msg = f"Esta consola usa: {' '.join(entry['ext'])}"
        elif target.exists():
            self.msg = "Ese juego ya está instalado"
        else:
            try:
                shutil.copy2(source, target)
            except OSError as err:
                self.msg = f"No se pudo instalar: {err}"
                return
            self.reload()
            self.msg = f"Instalado: {source.stem}"

    def draw_card(self, g, rect):
        color = CARD_COLORS.get(g.get("consola"), "#3d4466")
        white, radius = (255, 255, 255), int(rect.w * .22)
        pygame.draw.rect(self.screen, color, rect, border_radius=radius)
        if g.get("add"):
            icon = draw_icon("Añadir", int(rect.w * .5), white)
        else:
            icon = draw_pad(g["consola"], int(rect.w * .68), white)
        self.screen.blit(icon, icon.get_rect(center=(rect.centerx, rect.y + rect.h * .42)))
        size = max(11, rect.w // 11)
        self.text(g["nombre"], size, white, (rect.centerx, rect.y + rect.h * .82), True)

    def text(self, s, size, color, pos, center=False):
        font = pygame.font.SysFont(self.theme()[3], size, bold=size > 30)
        key = (font, s, str(color))
        if key not in TEXTS:
            if len(TEXTS) > 800:
                TEXTS.clear()
            TEXTS[key] = font.render(s, True, color)
        img = TEXTS[key]
        rect = img.get_rect(**{"center" if center else "topleft": pos})
        self.screen.blit(img, rect)
        return rect

    def tile(self, g, rect, panel, fg):
        name = g["nombre"]
        if g.get("card"):
            return self.draw_card(g, rect)
        if name not in self.cache:
            self.cache[name] = find_image(g)
        img, cover = self.cache[name]
        frame = self.animated(name, "", 320)
        if frame:
            img, cover = frame[1], True
        key = ("tile", name, rect.size, str(panel), str(fg), self.cfg["tema"], frame and frame[0])
        if key not in self.cache:
            box = pygame.Surface(rect.size, pygame.SRCALPHA)
            box.fill(panel)
            if img:
                # las portadas llenan la carátula; los iconos quedan centrados
                fill = cover and .7 < img.get_width() / img.get_height() < 1.4  # las muy anchas no se recortan
                k = (max if fill else min)(rect.w / img.get_width(), rect.h / img.get_height()) * (1 if fill else .9 if cover else .6)
                small = pygame.transform.smoothscale(img, (max(1, int(img.get_width() * k)), max(1, int(img.get_height() * k))))
                box.blit(small, small.get_rect(center=(rect.w // 2, rect.h // 2)))
            elif g.get("consola"):
                pad = draw_pad(g["consola"], int(rect.w * .68), fg)
                box.blit(pad, pad.get_rect(center=(rect.w // 2, int(rect.h * .42))))
                font = pygame.font.SysFont(self.theme()[3], max(12, rect.w // 10), bold=True)
                label = font.render(g["consola"], True, fg)
                box.blit(label, label.get_rect(center=(rect.w // 2, int(rect.h * .82))))
            else:
                font = pygame.font.SysFont(self.theme()[3], rect.w // 3, bold=True)
                letters = font.render(name[:2].title(), True, fg)
                box.blit(letters, letters.get_rect(center=(rect.w // 2, rect.h // 2)))
            mask = pygame.Surface(rect.size, pygame.SRCALPHA)
            pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(), border_radius=int(rect.w * .22))
            box.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
            self.cache[key] = box
        self.screen.blit(self.cache[key], rect)

    def theme(self, name=None):
        v = self.themes.get(name or self.cfg["tema"], THEMES["noche"])
        return v[:5], int(v[5]), v[6], FONTS[v[7]]

    def background(self, w, h):
        key = ("bg", self.cfg["tema"], w, h)
        if key not in self.cache and self.cfg["tema"] in fondos.W:
            self.cache[key] = fondos.paint(self.cfg["tema"], w, h)
        if key not in self.cache:
            (bg, bg2, panel, _, _), _, pattern, _ = self.theme()
            two = pygame.Surface((1, 2))
            two.set_at((0, 0), bg)
            two.set_at((0, 1), bg2)
            surf = pygame.transform.smoothscale(two, (w, h))
            for x in range(0, w, 48):
                if pattern == "rejilla":
                    pygame.draw.line(surf, panel, (x, 0), (x, h))
            for y in range(0, h, 48):
                if pattern in ("rejilla", "lineas"):
                    pygame.draw.line(surf, panel, (0, y), (w, y))
                if pattern == "puntos":
                    for x in range(0, w, 48):
                        pygame.draw.circle(surf, panel, (x + 24, y + 24), 4)
            if pattern == "estrellas":
                for i in range(160):
                    pygame.draw.circle(surf, panel, ((i * 787) % w, (i * 431) % h), 1 + i % 3)
            image = self.extras.get(self.cfg["tema"], ("", ""))[0]
            if image:
                try:
                    img = pygame.image.load(str(theme_folder() / image)).convert()
                    surf.blit(pygame.transform.smoothscale(img, (w, h)), (0, 0))
                except (pygame.error, OSError):
                    self.msg = "No se pudo abrir la imagen del tema"
            self.cache[key] = surf
        self.screen.blit(self.cache[key], (0, 0))

    def banner(self, name, w, h):
        frame = self.animated(name, ".banner", 960, 30)
        key = ("banner", name, w, h, frame and frame[0])
        if key not in self.cache:
            img = frame[1] if frame else find_image({"nombre": name.replace("/", "_") + ".banner"})[0]
            if img:
                def cover(src, size):
                    k = max(size[0] / src.get_width(), size[1] / src.get_height())
                    big = pygame.transform.smoothscale(src, (int(src.get_width() * k) + 1, int(src.get_height() * k) + 1))
                    out = pygame.Surface(size, pygame.SRCALPHA)
                    out.blit(big, big.get_rect(center=(size[0] // 2, size[1] // 2)))
                    return out

                def gradient(size, color, alpha):
                    column = pygame.Surface((1, size[1]), pygame.SRCALPHA)
                    for y in range(size[1]):
                        t = max(0, min(1, alpha(y / size[1])))
                        column.set_at((0, y), (*color, int(255 * t * t * (3 - 2 * t))))
                    return pygame.transform.scale(column, size)

                # desenfoque suave: reducir y ampliar por pasos evita los cuadros
                blurred = ("blur", name, w, h)  # el desenfoque se calcula una sola vez
                if blurred not in self.cache:
                    back = cover(img, (w // 4, h // 4))
                    for d in (2, 4, 8, 4, 2, 1):
                        back = pygame.transform.smoothscale(back, (max(1, w // 4 // d), max(1, h // 4 // d)))
                    self.cache[blurred] = pygame.transform.smoothscale(back, (w, h))
                back = self.cache[blurred].copy()
                top = cover(img, (w, min(int(h * .75), int(w * img.get_height() / img.get_width() * 1.15))))
                top.blit(gradient(top.get_size(), (255, 255, 255), lambda t: (1 - t) / .5), (0, 0),
                         special_flags=pygame.BLEND_RGBA_MULT)
                back.blit(top, (0, 0))
                back.blit(gradient((w, h), (8, 10, 18), lambda t: (t - .15) / .85 * .9), (0, 0))
                img = back
            self.cache[key] = img
        return self.cache[key]

    def open_form(self, g=None):
        name = g["nombre"] if g else ""
        self.view, self.field, self.editing, self.msg = "form", 2 if g else 0, name, ""
        self.form = {"Nombre": name, "Comando": "", "Portada": "", "Logo": "", "Banner": "", "Música": ""}

    def save_form(self):
        f = {k: v.strip() for k, v in self.form.items()}
        name = self.editing or f["Nombre"]
        try:
            if not name or (not self.editing and not shlex.split(f["Comando"])):
                raise ValueError("faltan el nombre o el comando")
            shlex.split(f["Comando"])
            safe = name.replace("/", "_")
            if f["Música"]:
                self.set_song(safe, f["Música"])
            for key, suffix in (("Portada", ""), ("Logo", ".logo"), ("Banner", ".banner")):
                if f[key]:
                    src = Path(f[key]).expanduser()
                    if src.suffix.lower() not in IMG:
                        raise ValueError(f"{key}: usa png, jpg o webp")
                    data = src.read_bytes()
                    for ext in IMG:
                        (COVERS / (safe + suffix + ext)).unlink(missing_ok=True)
                    (COVERS / (safe + suffix + src.suffix.lower())).write_bytes(data)
        except (ValueError, OSError) as err:
            self.msg = f"No se guardó: {err}"
            return
        if f["Comando"]:
            others = [j for j in self.cfg["juegos"] if j["nombre"] != name]
            self.cfg["juegos"] = others + [{"nombre": name, "comando": f["Comando"]}]
        save(self.cfg)
        self.reload()
        note = self.msg if f["Música"].startswith("http") else "Juego guardado"
        if f["Música"].startswith("http"):  # te quedas aquí para ver cómo va la descarga
            self.editing, self.form["Nombre"], self.form["Música"] = name, name, ""
            return
        self.view, self.msg = "home", note

    def load_themes(self):
        self.themes, self.extras, self.broken = dict(THEMES), {}, ""
        for f in sorted(theme_folder().glob("*.json")):
            try:
                d = json.loads(f.read_text())
                colors = [d[k] for k in ("fondo", "fondo2", "panel", "texto", "acento")]
                for color in colors:
                    pygame.Color(color)
                name = str(d.get("nombre") or f.stem)
                if name in THEMES:
                    name += " (mío)"
                font = {"serif": "R", "mono": "M"}.get(d.get("fuente"), "S")
                radius = max(0, min(40, int(d.get("redondeo", 10))))
                self.themes[name] = colors + [str(radius), d.get("patron", "nada"), font]
                self.extras[name] = (str(d.get("imagen_fondo", "")), d.get("diseno", ""))
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                self.broken = f"Error en {f.name}: revisa el archivo"

    def create_theme(self):
        folder, n = theme_folder(), 1
        while (folder / f"mi_tema_{n}.json").exists():
            n += 1
        (bg, bg2, panel, fg, accent), radius, pattern, _ = self.theme()
        data = {"nombre": f"Mi tema {n}", "fondo": bg, "fondo2": bg2, "panel": panel, "texto": fg,
                "acento": accent, "redondeo": radius, "patron": pattern, "fuente": "sans",
                "imagen_fondo": "", "diseno": ""}
        (folder / f"mi_tema_{n}.json").write_text(json.dumps(data, indent=2, ensure_ascii=False))
        self.load_themes()
        self.msg = f"Creado mi_tema_{n}.json. Lee TUTORIAL.txt en la carpeta"
        try:
            subprocess.Popen(["xdg-open", str(folder)], start_new_session=True)
            pygame.display.iconify()
        except OSError:
            self.msg = f"Creado en {folder}"

    def pane_items(self):
        if self.pane == 2:
            return list(fondos.ICONS)
        return list(LAYOUTS) if self.pane else [*self.themes, "+ Crear tema"]

    def menu_input(self, e):
        key = getattr(e, "key", None)
        button = getattr(e, "button", None) if e.type == pygame.CONTROLLERBUTTONDOWN else None
        pad = pygame.CONTROLLER_BUTTON_DPAD_UP, pygame.CONTROLLER_BUTTON_DPAD_DOWN
        pad += pygame.CONTROLLER_BUTTON_DPAD_LEFT, pygame.CONTROLLER_BUTTON_DPAD_RIGHT
        arrows = [pygame.K_UP, pygame.K_DOWN, pygame.K_TAB]
        if self.view != "form":
            arrows += [pygame.K_LEFT, pygame.K_RIGHT]
        if key == pygame.K_ESCAPE or button == pygame.CONTROLLER_BUTTON_B:
            self.sound("atras")
        elif key in arrows or button in pad:
            self.sound("mover")
        elif key == pygame.K_RETURN or button == pygame.CONTROLLER_BUTTON_A:
            self.sound("elegir")
        if key == pygame.K_ESCAPE or button == pygame.CONTROLLER_BUTTON_B:
            self.view, self.msg = "home", ""
        elif self.view == "profiles":
            self.profiles_input(e, key, button)
        elif self.view == "panel":
            self.panel_input(key, button)
        elif self.view == "picker":
            self.picker_input(key, button)
        elif self.view in ("consoles", "console"):
            self.consoles_input(e, key, button)
        elif self.view == "logros":
            self.achievements_input(key, button)
        elif self.view == "settings":
            self.settings_input(key, button)
        elif self.view == "themes":
            cols = 4 if self.pane else 6
            moves = {pygame.K_LEFT: -1, pygame.K_RIGHT: 1, pygame.K_UP: -cols, pygame.K_DOWN: cols}
            pad = {pygame.CONTROLLER_BUTTON_DPAD_LEFT: -1, pygame.CONTROLLER_BUTTON_DPAD_RIGHT: 1,
                   pygame.CONTROLLER_BUTTON_DPAD_UP: -cols, pygame.CONTROLLER_BUTTON_DPAD_DOWN: cols}
            items = self.pane_items()
            self.pick = (self.pick + moves.get(key, pad.get(button, 0))) % len(items)
            if key == pygame.K_TAB or button == pygame.CONTROLLER_BUTTON_RIGHTSHOULDER:
                self.pane, self.pick, self.msg = (self.pane + 1) % 3, 0, ""
            elif key == pygame.K_RETURN or button == pygame.CONTROLLER_BUTTON_A:
                name = items[self.pick]
                if self.pane == 2:
                    self.set_app_icon(name)
                elif self.pane:
                    self.cfg["diseno"], self.view, self.scroll = name, "home", 0.0
                elif name not in self.themes:
                    self.create_theme()
                else:
                    self.cfg["tema"], self.view = name, "home"
                    layout = self.extras.get(name, ("", ""))[1]
                    if layout in LAYOUTS:
                        self.cfg["diseno"] = layout
                save(self.cfg)
        elif self.view == "art":
            self.art_input(e, key, button)
        elif self.view == "loop":
            self.loop_input(e, key)
        elif self.view == "form" and key == pygame.K_F4:
            self.open_loop(self.editing or self.form["Nombre"].strip())
        elif self.view == "shots":
            self.shots_input(e, key, button)
        elif self.view == "finder":
            self.finder_input(e, key, button)
        elif key == pygame.K_F3 or (self.field == len(self.form) + 1 and key in (pygame.K_RETURN, None)
                                    and (key or button == pygame.CONTROLLER_BUTTON_A)):
            self.open_finder()
        elif self.field == len(self.form) + 1 and key in (pygame.K_TAB, pygame.K_DOWN, pygame.K_UP):
            self.field = (self.field + (-1 if key == pygame.K_UP else 1)) % (len(self.form) + 2)
        elif self.field == len(self.form) + 1:
            pass
        elif key == pygame.K_F2 or self.field == len(self.form):
            name = self.editing or self.form["Nombre"].strip()
            if key in (pygame.K_TAB, pygame.K_DOWN, pygame.K_UP):
                self.field = (self.field + (-1 if key == pygame.K_UP else 1)) % (len(self.form) + 2)
            elif key in (pygame.K_F2, pygame.K_RETURN) or button == pygame.CONTROLLER_BUTTON_A:
                if name:
                    self.open_art(name)
                else:
                    self.msg = "Escribe primero el nombre del juego"
        else:
            current = list(self.form)[self.field]
            locked = current == "Nombre" and self.editing
            if e.type == pygame.TEXTINPUT and not locked:
                self.form[current] += e.text
            elif e.type == pygame.DROPFILE and not locked:
                if current == "Comando":
                    self.form[current] = shlex.quote(e.file)
                elif current == "Nombre":
                    self.form[current] = Path(e.file).stem
                else:
                    self.form[current] = e.file
            elif key == pygame.K_v and e.mod & pygame.KMOD_CTRL and not locked:
                text = ambiente.paste()
                if text:
                    self.form[current] = text
                    self.msg = ""
                else:
                    self.msg = "No pude leer el portapapeles (instala wl-clipboard o xclip)"
            elif key == pygame.K_BACKSPACE and not locked:
                self.form[current] = self.form[current][:-1]
            elif key in (pygame.K_TAB, pygame.K_DOWN, pygame.K_UP):
                self.field = (self.field + (-1 if key == pygame.K_UP else 1)) % (len(self.form) + 2)
            elif key == pygame.K_RETURN:
                self.save_form()

    def launch(self, g):
        cmd, env, cwd = list(g["comando"]), None, None
        name = g["nombre"]
        if cmd[0].lower().endswith(".exe"):
            proton = self.cfg["proton"].get(name, self.cfg["proton_general"])
            if not os.path.isfile(proton):
                raise OSError("es un .exe: elige un Proton en Configuración")
            root = next((r for r in map(os.path.expanduser, STEAM_ROOTS) if os.path.isdir(r)), "")
            prefix = BASE / "prefijos" / name.replace("/", "_")
            prefix.mkdir(parents=True, exist_ok=True)
            env = dict(os.environ, STEAM_COMPAT_DATA_PATH=str(prefix), STEAM_COMPAT_CLIENT_INSTALL_PATH=root)
            cwd = os.path.dirname(os.path.abspath(cmd[0]))
            cmd = [proton, "run", *cmd]
        return subprocess.Popen(cmd, env=env, cwd=cwd, start_new_session=True)

    def draw_settings(self):
        (_, _, panel, fg, accent), radius, _, _ = self.theme()
        w, h = self.screen.get_size()
        g = self.target
        self.text("Configuración", 40, fg, (60, 30))
        if not g:
            self.text("Primero selecciona un juego. Esc vuelve.", 22, fg, (60, 110))
            return
        name, appid = g["nombre"], self.appid(g)
        self.text(f"Proton para {name}"[:60], 26, accent, (60, 90))
        if appid:
            options = ["Abrir sus propiedades en Steam (pestaña Compatibilidad)"]
        else:
            current = self.cfg["proton"].get(name)
            general = self.cfg["proton_general"]
            options = []
            for label, path in self.options:
                mark = "  [este juego]" if path == current else ""
                mark += "  [general]" if path and path == general else ""
                options.append(label + mark)
        rows = max(1, (h - 260) // 52)
        first = max(0, self.pick - rows + 1)
        for row, label in enumerate(options[first:first + rows]):
            box = pygame.Rect(60, 140 + row * 52, w - 120, 44)
            self.hit(box, "pick", first + row)
            pygame.draw.rect(self.screen, panel, box, border_radius=min(radius, 16))
            if first + row == self.pick:
                pygame.draw.rect(self.screen, accent, box, 3, border_radius=min(radius, 16))
            self.text(label, 22, fg, (76, box.y + 9))
        note = "Proton solo sirve para juegos de Windows (.exe)."
        if not appid and len(self.options) == 1:
            note = "No encontré Proton. Instálalo desde Steam o en compatibilitytools.d."
        self.text(self.msg or note, 20, fg, (60, h - 90))
        self.text("Enter/A elegir   G/Y usar como general   Esc/B volver", 20, fg, (60, h - 50))

    def appid(self, g):
        m = re.search(r"steam://rungameid/(\d+)", " ".join(g["comando"]))
        return m[1] if m else ""

    def open_settings(self):
        games = self.visible()
        self.target = games[self.sel % len(games)] if games else None
        self.options = [("Sin Proton propio (usa el general)", None), *find_protons().items()]
        self.view, self.pick, self.msg = "settings", 0, ""

    def settings_input(self, key, button):
        if not self.target:
            return
        steam = self.appid(self.target)
        n = 1 if steam else len(self.options)
        if key == pygame.K_DOWN or button == pygame.CONTROLLER_BUTTON_DPAD_DOWN:
            self.pick = (self.pick + 1) % n
        elif key == pygame.K_UP or button == pygame.CONTROLLER_BUTTON_DPAD_UP:
            self.pick = (self.pick - 1) % n
        elif key == pygame.K_RETURN or button == pygame.CONTROLLER_BUTTON_A:
            if steam:
                try:
                    subprocess.Popen(["steam", f"steam://gameproperties/{steam}"], start_new_session=True)
                    pygame.display.iconify()
                except OSError as err:
                    self.msg = f"No se pudo abrir Steam: {err}"
                return
            path = self.options[self.pick][1]
            if path:
                self.cfg["proton"][self.target["nombre"]] = path
            else:
                self.cfg["proton"].pop(self.target["nombre"], None)
            save(self.cfg)
            self.msg = "Guardado"
        elif not steam and (key == pygame.K_g or button == pygame.CONTROLLER_BUTTON_Y):
            self.cfg["proton_general"] = self.options[self.pick][1] or ""
            save(self.cfg)
            self.msg = "Proton general guardado"

    def open_achievements(self):
        games = self.visible()
        if not games:
            return
        g = games[self.sel % len(games)]
        name = g["nombre"]
        self.view, self.pick, self.msg = "logros", 0, ""
        self.ach_game, self.ach = g, None
        args = (g,)

        def work():
            data = logros.sync(*args)
            if self.ach_game is g:
                self.ach = data
        threading.Thread(target=work, daemon=True).start()

    def draw_achievements(self):
        (_, _, panel, fg, accent), radius, _, _ = self.theme()
        w, h = self.screen.get_size()
        self.text(f"Logros de {self.ach_game['nombre']}"[:50], 36, fg, (60, 30))
        if not self.ach:
            self.text("Sincronizando…", 26, fg, (60, 120))
            return
        items = self.ach["items"]
        done = sum(i["ok"] for i in items)
        self.text(f"{self.ach['fuente']}   {done} de {len(items)}", 22, accent, (60, 85))
        pygame.draw.rect(self.screen, panel, (60, 118, w - 120, 10), border_radius=5)
        pygame.draw.rect(self.screen, accent, (60, 118, (w - 120) * done // max(1, len(items)), 10), border_radius=5)
        rows = max(1, (h - 240) // 66)
        first = max(0, self.pick - rows + 1)
        for row, item in enumerate(items[first:first + rows]):
            box = pygame.Rect(60, 140 + row * 66, w - 120, 58)
            pygame.draw.rect(self.screen, panel, box, border_radius=min(radius, 14))
            if first + row == self.pick:
                pygame.draw.rect(self.screen, accent, box, 3, border_radius=min(radius, 14))
            pygame.draw.circle(self.screen, accent if item["ok"] else fg, (box.x + 28, box.centery), 12, 0 if item["ok"] else 2)
            self.text(item["nombre"][:70], 21, fg, (box.x + 56, box.y + 5))
            self.text(item["desc"][:100], 16, fg, (box.x + 56, box.y + 32))
        self.text(self.ach["nota"][:110], 17, accent, (60, h - 80))
        self.text("Flechas moverse   Esc/B volver", 18, fg, (60, h - 45))

    def achievements_input(self, key, button):
        if not self.ach or not self.ach["items"]:
            return
        items = self.ach["items"]
        if key == pygame.K_DOWN or button == pygame.CONTROLLER_BUTTON_DPAD_DOWN:
            self.pick = (self.pick + 1) % len(items)
        elif key == pygame.K_UP or button == pygame.CONTROLLER_BUTTON_DPAD_UP:
            self.pick = (self.pick - 1) % len(items)

    def focus(self, rect, radius, accent):
        pulse = round((math.sin(time.time() * 4) + 1) * 6) / 12
        color = pygame.Color(accent).lerp((255, 255, 255), pulse * .7)
        ring = rect.inflate(14, 14)
        key = ("glow", ring.size, radius, tuple(color))
        glow = self.cache.get(key)
        if glow is None:
            glow = self.cache[key] = pygame.Surface((ring.w + 16, ring.h + 16), pygame.SRCALPHA)
            for i in range(8, 0, -2):
                pygame.draw.rect(glow, (color.r, color.g, color.b, int((10 - i) * (6 + 8 * pulse))),
                                 pygame.Rect(8 - i, 8 - i, ring.w + 2 * i, ring.h + 2 * i), 3, border_radius=radius + 7 + i)
        self.screen.blit(glow, (ring.x - 8, ring.y - 8))
        pygame.draw.rect(self.screen, color, ring, 4, border_radius=radius + 7)

    def logo_rect_for(self, name, logo, default):
        w, h = self.screen.get_size()
        place = self.cfg["logos"].get(name)
        if not place:
            return default
        cx, cy, size = place
        width = max(40, int(size * w))
        rect = pygame.Rect(0, 0, width, max(1, width * logo.get_height() // logo.get_width()))
        rect.center = (int(cx * w), int(cy * h))
        return rect

    def draw_logo(self, accent):
        self.logo_rect = None
        if not self.logo:
            return
        name, logo, default = self.logo
        self.logo_rect = self.logo_rect_for(name, logo, default)
        frame = self.animated(name, ".logo", 700)
        if frame:
            logo = frame[1]
        key = ("logo-size", name, frame and frame[0], self.logo_rect.size)
        if key not in self.cache:
            self.cache[key] = pygame.transform.smoothscale(logo, self.logo_rect.size)
        self.screen.blit(self.cache[key], self.logo_rect)
        if self.moving:
            self.focus(self.logo_rect, 8, accent)
            pygame.draw.circle(self.screen, accent, self.logo_rect.bottomright, 13)
            pygame.draw.circle(self.screen, (255, 255, 255), self.logo_rect.bottomright, 13, 3)
            self.text("Arrastra para mover · rueda, +/- o la esquina para el tamaño · Enter listo",
                      16, (255, 255, 255), (self.screen.get_width() // 2, 82), True)

    def place_logo(self, center=None, grow=1.0):
        w, h = self.screen.get_size()
        rect = self.logo_rect
        cx, cy = center or rect.center
        width = max(60, min(w, int(rect.w * grow) + (1 if grow > 1 else 0)))
        place = [max(0, min(1, cx / w)), max(0, min(1, cy / h)), width / w]
        self.cfg["logos"][self.logo[0]] = place
        self.logo_rect = self.logo_rect_for(*self.logo)

    def logo_event(self, e):
        """Arrastrar, rueda, tecla M o Start. Devuelve True si consumió el evento."""
        rect = self.logo_rect
        if self.drag:
            if e.type == pygame.MOUSEMOTION and self.drag == "size":
                width = max(60, min(self.screen.get_width(), 2 * (e.pos[0] - rect.centerx)))
                self.place_logo(grow=width / rect.w)
            elif e.type == pygame.MOUSEMOTION:
                self.place_logo((e.pos[0] - self.drag[0], e.pos[1] - self.drag[1]))
            elif e.type == pygame.MOUSEBUTTONUP:
                self.drag = None
                save(self.cfg)
            return True
        if not rect or self.menu is not None:
            self.moving = False
            return False
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            corner = self.moving and math.dist(e.pos, rect.bottomright) <= 18
            if corner or rect.collidepoint(e.pos):
                self.moving = True
                self.drag = "size" if corner else (e.pos[0] - rect.centerx, e.pos[1] - rect.centery)
                return True
            self.moving = False  # clic fuera: deja de estar seleccionado
            return False
        if e.type == pygame.MOUSEWHEEL and (self.moving or rect.collidepoint(pygame.mouse.get_pos())):
            self.place_logo(grow=1.08 if e.y > 0 else .92)
            save(self.cfg)
            return True
        key = e.key if e.type == pygame.KEYDOWN else None
        button = e.button if e.type == pygame.CONTROLLERBUTTONDOWN else None
        if key == pygame.K_m or button == pygame.CONTROLLER_BUTTON_START:
            self.moving = not self.moving
            self.sound("elegir" if self.moving else "atras")
            return True
        if not self.moving or (key is None and button is None):
            return False
        step = self.screen.get_width() // 80
        moves = {pygame.K_LEFT: (-1, 0), pygame.K_RIGHT: (1, 0), pygame.K_UP: (0, -1), pygame.K_DOWN: (0, 1)}
        pad = {pygame.CONTROLLER_BUTTON_DPAD_LEFT: (-1, 0), pygame.CONTROLLER_BUTTON_DPAD_RIGHT: (1, 0),
               pygame.CONTROLLER_BUTTON_DPAD_UP: (0, -1), pygame.CONTROLLER_BUTTON_DPAD_DOWN: (0, 1)}
        move = moves.get(key) or pad.get(button)
        if move:
            self.place_logo((rect.centerx + move[0] * step, rect.centery + move[1] * step))
            self.sound("mover")
        elif key in (pygame.K_PLUS, pygame.K_KP_PLUS, pygame.K_EQUALS) or button == pygame.CONTROLLER_BUTTON_RIGHTSHOULDER:
            self.place_logo(grow=1.08)
        elif key in (pygame.K_MINUS, pygame.K_KP_MINUS) or button == pygame.CONTROLLER_BUTTON_LEFTSHOULDER:
            self.place_logo(grow=.92)
        elif key == pygame.K_DELETE or button == pygame.CONTROLLER_BUTTON_Y:
            self.cfg["logos"].pop(self.logo[0], None)
        elif key in (pygame.K_RETURN, pygame.K_ESCAPE) or button in (pygame.CONTROLLER_BUTTON_A, pygame.CONTROLLER_BUTTON_B):
            self.moving = False
            self.sound("atras")
        save(self.cfg)
        return True

    def set_app_icon(self, name):
        """Cambia el icono de la ventana y, en Linux, el del menú de aplicaciones."""
        self.cfg["icono"], self.msg = name, f"Icono «{name}» aplicado"
        pygame.display.set_icon(fondos.icon(name, 128))
        try:
            folder = Path.home() / ".local/share/icons/hicolor/512x512/apps"
            folder.mkdir(parents=True, exist_ok=True)
            pygame.image.save(fondos.icon(name, 512), str(folder / "nexo.png"))
        except (OSError, pygame.error):
            self.msg += " solo en la ventana"

    def open_picker(self):
        self.view, self.pick, self.msg = "picker", 0, ""

    def open_consoles(self, msg=""):
        self.view, self.pick, self.msg, self.console = "consoles", 0, msg, None

    def edit_console(self, index):
        old = self.cfg["roms"][index] if index < len(self.cfg["roms"]) else {}
        emulator = old.get("emulador", EMULATORS[2] if old else EMULATORS[0])
        self.index, self.view, self.field, self.msg = index, "console", 0, ""
        self.data = {"consola": old.get("consola", "Otra" if old else "SNES"), "carpeta": old.get("carpeta", ""),
                     "emulador": emulator, "objetivo": old.get("objetivo", old.get("comando", "")),
                     "ext": " ".join(old.get("ext", CONSOLES["SNES"][0].split()))}
        if not old:
            self.pick_core()

    def pick_core(self):
        d = self.data
        d["objetivo"] = ""
        if d["emulador"] != EMULATORS[2]:
            cores = find_cores(d["emulador"])
            hints = CONSOLES.get(d["consola"], ("", ""))[1].split()
            d["objetivo"] = next((c for h in hints for c in cores if Path(c).name.startswith(h)), "")

    def console_rows(self):
        last = "Programa" if self.data["emulador"] == EMULATORS[2] else "Núcleo"
        return [("consola", "Consola"), ("carpeta", "Carpeta de ROMs"), ("emulador", "Emulador"),
                ("objetivo", last), ("ext", "Extensiones"), ("ok", "Guardar")] + (
                    [("instalar", "Descargar e instalar núcleo")] if last == "Núcleo" else [])

    def draw_list(self, title, rows, selected, help_, icons=()):
        (_, _, panel, fg, accent), radius, _, _ = self.theme()
        w, h = self.screen.get_size()
        self.text(title, 40, fg, (60, 30))
        fit = max(1, (h - 210) // 62)
        first = max(0, selected - fit + 1)
        for i, label in enumerate(rows[first:first + fit]):
            box = pygame.Rect(60, 100 + i * 62, w - 120, 48)
            self.hit(box, "row" if self.view == "console" else "pick", first + i)
            pygame.draw.rect(self.screen, panel, box, border_radius=max(10, min(radius, 16)))
            if first + i == selected:
                self.focus(box, max(10, min(radius, 16)), accent)
            indent = 16
            if first + i < len(icons):
                pad = draw_pad(icons[first + i], 46, fg)
                self.screen.blit(pad, pad.get_rect(midleft=(box.x + 10, box.centery)))
                indent = 70
            self.text(label[:(w - 200) // 11], 22, fg, (box.x + indent, box.y + 11))
            if first + i < len(icons):
                remove = self.text("Quitar", 18, accent, (box.right - 80, box.y + 13))
                self.hit(remove.inflate(16, 12), "remove", first + i)
        self.text(self.msg[:100], 19, accent, (60, h - 85))
        self.text(help_, 17, fg, (60, h - 45))

    def draw_consoles(self):
        rows = [f"{r.get('consola', 'Otra')}   {r['carpeta']}" for r in self.cfg["roms"]]
        self.draw_list("Consolas", rows + ["+ Añadir consola"], self.pick,
                       "Enter/A abrir   Supr/Y quitar de Nexo (no borra ROMs)   Esc/B volver",
                       [r.get("consola", "Otra") for r in self.cfg["roms"]])

    def draw_console(self):
        rows = []
        for key, label in self.console_rows():
            value = self.data.get(key, "")
            if key == "objetivo" and self.data["emulador"] != EMULATORS[2]:
                value = Path(value).name if value else "no instalado: usa «Descargar e instalar núcleo»"
            if key in ("consola", "emulador") or (key == "objetivo" and label == "Núcleo"):
                value = f"‹ {value} ›"
            rows.append(label if key in ("ok", "instalar") else f"{label}:   {value}")
        self.draw_list("Añadir consola", rows, self.field,
                       "Flechas elegir y cambiar   Escribe o arrastra carpeta/programa   Enter guardar")

    def save_console(self):
        d = self.data
        folder, target = d["carpeta"].strip(), d["objetivo"].strip()
        ext = ["." + e.lstrip(".").lower() for e in d["ext"].replace(",", " ").split()]
        try:
            if folder == str(Path.home() / "Juegos/retro" / d["consola"]):
                try:
                    Path(folder).mkdir(parents=True, exist_ok=True)
                except OSError as err:
                    raise ValueError(err)
            if not folder or not Path(folder).expanduser().is_dir():
                raise ValueError("la carpeta de ROMs no existe")
            if not ext:
                raise ValueError("escribe las extensiones, por ejemplo .sfc")
            if d["emulador"] == EMULATORS[2]:
                args = shlex.split(target)
                if not args or not (shutil.which(os.path.expanduser(args[0]))):
                    raise ValueError("no encuentro ese programa")
                command = target if "{rom}" in target else target + " {rom}"
            else:
                if not target:
                    raise ValueError("falta un núcleo de RetroArch")
                base = ["retroarch"] if d["emulador"] == EMULATORS[0] else ["flatpak", "run", "org.libretro.RetroArch"]
                command = shlex.join(base + ["-L", target]) + " {rom}"
        except ValueError as err:
            self.msg = f"No se guardó: {err}"
            return
        entry = dict(d, carpeta=folder, objetivo=target, ext=ext, comando=command)
        self.cfg["roms"][self.index:self.index + 1] = [entry]
        save(self.cfg)
        self.reload()
        found = len(list(rom_games({"roms": [entry]})))
        self.open_consoles(f"Guardado: {found} juegos encontrados")

    def start_install(self):
        d = self.data
        console, emulator = d["consola"], d["emulador"]
        if self.installing:
            return
        self.installing, self.msg = True, "Descargando núcleo…"

        def work():
            try:
                path = install_core(console, emulator)
                if (d["consola"], d["emulador"]) == (console, emulator):
                    d["objetivo"] = path
                self.msg = "Núcleo instalado. Ahora elige Guardar"
                if emulator == EMULATORS[0] and not shutil.which("retroarch"):
                    self.msg += ". Falta RetroArch: sudo apt install retroarch"
            except (OSError, ValueError, KeyError, zipfile.BadZipFile) as err:
                self.msg = f"No se pudo instalar: {err}"
            self.installing = False
        threading.Thread(target=work, daemon=True).start()

    def consoles_input(self, e, key, button):
        up = key == pygame.K_UP or button == pygame.CONTROLLER_BUTTON_DPAD_UP
        down = key in (pygame.K_DOWN, pygame.K_TAB) or button == pygame.CONTROLLER_BUTTON_DPAD_DOWN
        enter = key == pygame.K_RETURN or button == pygame.CONTROLLER_BUTTON_A
        side = (key == pygame.K_RIGHT or button == pygame.CONTROLLER_BUTTON_DPAD_RIGHT) - (
            key == pygame.K_LEFT or button == pygame.CONTROLLER_BUTTON_DPAD_LEFT)
        if self.view == "consoles":
            total = len(self.cfg["roms"]) + 1
            self.pick = (self.pick + down - up) % total
            if enter and self.pick == total - 1:
                self.open_picker()
            elif enter:
                self.edit_console(self.pick)
            elif (key == pygame.K_DELETE or button == pygame.CONTROLLER_BUTTON_Y) and self.pick < total - 1:
                self.cfg["roms"].pop(self.pick)
                save(self.cfg)
                self.reload()
                self.msg = "Consola quitada"
            return
        d, rows = self.data, self.console_rows()
        self.field = (self.field + down - up) % len(rows)
        name, label = rows[self.field]
        typed = name in ("carpeta", "ext") or (name == "objetivo" and label == "Programa")
        if enter and name == "instalar":
            self.start_install()
        elif enter:
            self.save_console()
        elif side and name in ("consola", "emulador"):
            options = list(CONSOLES) if name == "consola" else EMULATORS
            d[name] = options[(options.index(d[name]) + side) % len(options)] if d[name] in options else options[0]
            if name == "consola":
                d["ext"] = CONSOLES[d[name]][0]
            self.pick_core()
        elif side and label == "Núcleo":
            cores = find_cores(d["emulador"])
            if cores:
                d[name] = cores[(cores.index(d[name]) + side) % len(cores)] if d[name] in cores else cores[0]
        elif typed and e.type == pygame.TEXTINPUT:
            d[name] += e.text
        elif typed and key == pygame.K_BACKSPACE:
            d[name] = d[name][:-1]
        elif e.type == pygame.DROPFILE and typed and name != "ext":
            d[name] = shlex.quote(e.file) if name == "objetivo" else e.file

    def press_dock(self):
        name = self.DOCK[self.dock]
        games = self.visible()
        card = games[self.sel % len(games)] if games else {}
        if card.get("card") and name in ("Editar", "Configuración", "Logros"):
            if name == "Editar" and "index" in card:
                self.edit_console(card["index"])
            else:
                self.msg = "Primero selecciona un juego"
            return
        if name == "Añadir":
            self.open_form()
        elif name == "Editar":
            if games:
                self.open_form(games[self.sel % len(games)])
        elif name == "Configuración":
            self.open_settings()
        elif name == "Perfiles":
            self.open_profiles()
        elif name == "Consolas":
            self.open_consoles()
        elif name == "Logros":
            self.open_achievements()
        elif name == "Capturas":
            self.open_shots()
        elif name == "Temas":
            self.action("theme")
        elif name == "Suspender" and not self.confirm:
            self.confirm, self.msg = True, "Pulsa otra vez para suspender el equipo"
        else:
            try:
                if name == "Tienda":
                    cmd = ["steam", "steam://store"]
                elif name == "Capturas":
                    folder = subprocess.run(["xdg-user-dir", "PICTURES"], capture_output=True, text=True)
                    cmd = ["xdg-open", folder.stdout.strip() or str(Path.home())]
                else:
                    cmd, self.confirm = ["systemctl", "suspend"], False
                subprocess.Popen(cmd, start_new_session=True)
                if name != "Suspender":
                    pygame.display.iconify()
            except OSError as err:
                self.msg = f"No se pudo abrir {name.lower()}: {err}"

    def layout(self):
        return LAYOUTS.get(self.cfg["diseno"], LAYOUTS["Clásico"])

    def draw_dock(self, fg, panel, accent):
        w, h = self.screen.get_size()
        where = self.layout()[3]
        self.dock_rects = []
        n = len(self.DOCK)
        if where == "abajo":
            span = (n - 1) * min(140, (w - 90) // n) + min(140, (w - 90) // n)
            self.card(pygame.Rect((w - span) // 2 - 8, h - 172, span + 16, 112), "#0c0e1a", 150, 40)
        elif where in ("izq", "der"):
            self.card(pygame.Rect(36 if where == "izq" else w - 104, 90, 68, (n - 1) * ((h - 200) // n) + 70), "#0c0e1a", 150, 34)
        for i, name in enumerate(self.DOCK):
            if where == "abajo":
                center, size = (w // 2 + int((i - (len(self.DOCK) - 1) / 2) * min(140, (w - 90) // len(self.DOCK))), h - 125), 68
            elif where == "arriba":
                end = self.clock_x() - 30 - len(self.profile_slots()) * 46
                step = min(80, (end - 250) // len(self.DOCK))
                center, size = (int((250 + end) / 2 + (i - (len(self.DOCK) - 1) / 2) * step), 46), min(48, step - 4)
            else:
                center, size = (70 if where == "izq" else w - 70, 125 + i * ((h - 200) // len(self.DOCK))), min(52, (h - 200) // len(self.DOCK) - 6)
            rect = pygame.Rect(0, 0, size, size)
            rect.center = center
            active = i == self.dock
            pygame.draw.rect(self.screen, panel, rect, border_radius=int(size * .22))
            if active:
                self.focus(rect, int(size * .22), accent)
            if name == "Perfiles":  # avatar del perfil en uso
                names = self.profiles()
                index = names.index(self.profile) if self.profile in names else 0
                pygame.draw.circle(self.screen, ambiente.COLORS[index % len(ambiente.COLORS)], center, int(size * .38))
                self.initial(self.profile[0].upper(), int(size * .42), center)
            else:
                icon = draw_icon(name, int(size * .66), accent if active else fg)
                self.screen.blit(icon, icon.get_rect(center=center))
            if where == "abajo" or active:
                x = max(70, min(w - 70, center[0]))
                self.text(self.profile[:12] if name == "Perfiles" else name, 17 if w >= 1150 else 13, accent if active else fg, (x, rect.bottom + 14), True)
            self.dock_rects.append(rect)

    def title(self, g, box, align, fg, accent):
        name = g["nombre"]
        key = ("logo", name)
        if key not in self.cache:
            self.cache[key] = find_image({"nombre": name.replace("/", "_") + ".logo"})[0]
        logo = self.cache[key]
        if logo:
            k = min(box.w * .8 / logo.get_width(), min(160, max(30, box.h - 34)) / logo.get_height())
            img = pygame.Surface((int(logo.get_width() * k), int(logo.get_height() * k)), pygame.SRCALPHA)
        else:
            size = 48
            while True:
                img = pygame.font.SysFont(self.theme()[3], size, bold=True).render(name, True, fg)
                if img.get_width() <= box.w or size <= 20:
                    break
                size -= 4
        minutes = pygame.font.SysFont(self.theme()[3], 22).render(
            g.get("info") or f"{self.cfg['minutos'].get(name, 0):.0f} minutos jugados", True, accent)
        top = box.bottom - img.get_height() - 34
        for surf, y in ((img, top), (minutes, box.bottom - 28)):
            x = box.centerx - surf.get_width() // 2 if align == "centro" else box.x
            if logo and surf is img:
                self.logo = (name, logo, pygame.Rect((x, y), img.get_size()))
            self.screen.blit(surf, (x, y))

    def draw_games(self, games, fg, panel, accent):
        w, h = self.screen.get_size()
        mode, scale, pos, dock, align = self.layout()
        area = pygame.Rect(60, 95, w - 120, h - 95 - (175 if dock == "abajo" else 60))
        if dock == "izq":
            area.x, area.w = 150, w - 210
        elif dock == "der":
            area.w = w - 210
        self.sel %= len(games)
        self.scroll += (self.sel - self.scroll) * .25
        chosen = games[self.sel]
        base = self.cfg["tamano"]
        radius = self.theme()[1]

        def put(i, rect):
            if not self.screen.get_rect().colliderect(rect):
                return
            self.hit(rect, "game", i)
            self.card(rect.move(0, 10), "#000000", 90, int(rect.w * .22))
            self.tile(games[i], rect, panel, fg)
            if i == self.sel and self.dock is None:
                self.focus(rect, int(rect.w * .22), accent)

        if mode in ("fila", "carrusel"):
            size = int(min(base * scale, area.h * .6))
            y = {"alto": area.y + 15, "medio": area.centery - size // 2 + 45, "bajo": area.bottom - size - 8}[pos]
            if pos == "alto":
                box = pygame.Rect(area.x, y + size + 15, area.w, min(200, area.bottom - y - size - 15))
            else:
                box = pygame.Rect(area.x, area.y, area.w, y - area.y - 14)
            self.title(chosen, box, align, fg, accent)
            small = int(size / 1.25) if mode == "carrusel" else size
            step = small + 24
            self.screen.set_clip((area.x - 18, 0, area.w + 36, h))
            for i in range(len(games)):
                if mode == "carrusel":
                    side = size if i == self.sel else small
                    gap = (size - small) // 2 + 6
                    shift = 0 if i == self.sel else gap if i > self.sel else -gap
                    rect = pygame.Rect(0, 0, side, side)
                    rect.center = (area.centerx + int((i - self.scroll) * step) + shift, y + size // 2)
                else:
                    rect = pygame.Rect(area.x + int((i - self.scroll) * step), y, size, size)
                put(i, rect)
        elif mode == "grid":
            self.title(chosen, pygame.Rect(area.x, area.y, area.w, 100), align, fg, accent)
            size = int(min((area.w - 20 * (pos - 1)) // pos, area.h - 130) * min(1, base / 220))
            rows = max(1, (area.h - 115) // (size + 20))
            first = max(0, self.sel // pos - rows + 1)
            left = area.x + (area.w - pos * (size + 20) + 20) // 2
            for i in range(first * pos, min(len(games), (first + rows) * pos)):
                put(i, pygame.Rect(left + i % pos * (size + 20), area.y + 115 + (i // pos - first) * (size + 20), size, size))
        else:
            size = int(min(base * .8, area.h // 3.7))
            width = 400 if mode == "lista" else size
            x = area.x if pos == "izq" else area.right - width
            other = pygame.Rect(x + width + 40 if pos == "izq" else area.x, area.y, area.w - width - 40, area.h // 2)
            self.title(chosen, other, align, fg, accent)
            step = 54 if mode == "lista" else size + 18
            visible = max(1, area.h // step)
            first = max(0, min(self.sel - visible // 2, len(games) - visible))
            for i in range(first, min(len(games), first + visible)):
                y = area.y + 8 + (i - first) * step
                if mode == "columna":
                    put(i, pygame.Rect(x, y, size, size))
                    continue
                active = i == self.sel and self.dock is None
                self.hit((x, y, width, 46), "game", i)
                pygame.draw.rect(self.screen, accent if active else panel, (x, y, width, 46), border_radius=min(radius, 20))
                self.text(games[i]["nombre"][:28], 22, panel if active else fg, (x + 16, y + 9))
                if active:
                    self.focus(pygame.Rect(x, y, width, 46), min(radius, 20), accent)
        self.screen.set_clip(None)

    def draw_sections(self, panel, fg, accent):
        radius = min(self.theme()[1], 22)
        box = pygame.Rect(48, 20, 190, 52)
        pygame.draw.rect(self.screen, panel, box, border_radius=radius)
        pygame.draw.rect(self.screen, accent, box, 2, border_radius=radius)
        self.text(self.TABS[self.tab], 26, fg, (box.x + 22, box.y + 11))
        arrow = pygame.Rect(box.right - 46, box.y + 8, 36, 36)
        pygame.draw.rect(self.screen, accent, arrow, border_radius=min(radius, 18))
        x, y = arrow.center
        d = -5 if self.menu is not None else 5
        pygame.draw.polygon(self.screen, panel, [(x - 8, y - d), (x + 8, y - d), (x, y + d)])
        self.menu_button, self.menu_rects = box, []
        if self.menu is None:
            return
        drop = pygame.Rect(box.x, box.bottom + 8, box.w, len(self.TABS) * 46 + 12)
        pygame.draw.rect(self.screen, panel, drop, border_radius=radius)
        for i, name in enumerate(self.TABS):
            item = pygame.Rect(drop.x + 6, drop.y + 6 + i * 46, drop.w - 12, 46)
            if i == self.menu:
                pygame.draw.rect(self.screen, accent, item, border_radius=min(radius, 14))
            self.text(name, 24, panel if i == self.menu else fg, (item.x + 16, item.y + 9))
            self.menu_rects.append(item)

    def choose(self, i):
        self.tab, self.sel, self.scroll, self.menu, self.dock = i, 0, 0.0, None, None
        self.console = None

    def draw(self):
        c = self.cfg
        (_, _, panel, fg, accent), _, _, _ = self.theme()
        w, h = self.screen.get_size()
        self.background(w, h)
        if self.view != "home":
            self.dock_rects = []
            {"form": self.draw_form, "themes": self.draw_themes, "settings": self.draw_settings, "logros": self.draw_achievements,
             "picker": self.draw_picker, "profiles": self.draw_profiles, "art": self.draw_art, "finder": self.draw_finder, "shots": self.draw_shots, "loop": self.draw_loop, "panel": self.draw_panel, "consoles": self.draw_consoles, "console": self.draw_console}[self.view]()
            return self.present()
        if c["fondo"]:
            if self.cache.get(("fondo", w, h)) is None:
                try:
                    img = pygame.image.load(os.path.expanduser(c["fondo"])).convert()
                    img = pygame.transform.smoothscale(img, (w, h))
                    img.set_alpha(90)
                    self.cache[("fondo", w, h)] = img
                except (pygame.error, FileNotFoundError):
                    self.msg, c["fondo"] = "No se pudo abrir el fondo", ""
            if c["fondo"]:
                self.screen.blit(self.cache[("fondo", w, h)], (0, 0))
        self.logo = None
        shown = self.visible()
        art = self.banner(shown[self.sel % len(shown)]["nombre"], w, h) if shown else None
        if art:
            self.screen.blit(art, (0, 0))
            fg = (255, 255, 255)
            color = pygame.Color(panel)
            if color.r + color.g + color.b > 300:
                panel = (32, 36, 52)
        games = self.visible()
        if games:
            self.draw_games(games, fg, panel, accent)
        else:
            self.text("No hay juegos retro todavía" if self.tab else "Aquí no hay juegos todavía", 40, fg, (60, h * .35))
            self.text("Baja hasta el botón Consolas para añadir tus ROMs" if self.tab else "Arrastra un ejecutable a la ventana o usa Añadir", 24, fg, (60, h * .35 + 60))
        self.draw_dock(fg, panel, accent)
        help_ = "Enter/A jugar   Tab/RB sección   T/X temas   +/- tamaño   H ocultar   M mover logo   P panel   R buscar   F11 ventana   Esc salir"
        self.text(self.msg or help_, 15 if w >= 1150 else 13, fg, (60, h - 40))
        self.draw_logo(accent)
        self.draw_sections(panel, fg, accent)
        self.draw_profile_bar(panel, fg, accent)
        self.present()

    def sound(self, name):
        if name in self.sounds:
            self.sounds[name].play()

    def navigate(self, a, count):
        mode, _, cols, dock, _ = self.layout()
        step = -1 if a in ("left", "up") else 1
        horizontal = a in ("left", "right")
        if self.dock is not None:
            if horizontal == (dock in ("abajo", "arriba")):
                self.dock = (self.dock + step) % len(self.DOCK)
            else:
                self.dock = None
            return
        if mode in ("fila", "carrusel"):
            if horizontal: self.sel += step
            else: self.dock = 0
        elif mode == "grid":
            target = self.sel + step * (1 if horizontal else cols)
            if 0 <= target < count:
                self.sel = target
            elif not horizontal and a == ("up" if dock == "arriba" else "down"):
                self.dock = 0
        elif horizontal:
            self.dock = 0
        else:
            self.sel += step

    def action(self, a):
        if self.menu is not None:
            self.sound("mover" if a in ("up", "down") else "elegir" if a == "play" else "atras")
        elif a in ("left", "right", "up", "down"):
            self.sound("mover")
        elif a in ("play", "tab", "theme"):
            self.sound("elegir")
        c, games = self.cfg, self.visible()
        g = games[self.sel % len(games)] if games else None
        self.msg = ""
        if a != "play": self.confirm = False
        if self.menu is not None:
            if a in ("up", "down"): self.menu = (self.menu + 1) % len(self.TABS)
            elif a == "play": self.choose(self.menu)
            else: self.menu = None
            return
        if a == "back":
            if self.tab == 1 and self.console is not None:
                self.sel, self.console, self.scroll = self.console, None, 0.0
                self.sound("atras")
            return
        if g and g.get("card"):
            if a == "play" and self.dock is None:
                return self.open_card(g)
            if a == "hide":
                return
        if a in ("left", "right", "up", "down"):
            self.navigate(a, len(games))
        elif self.dock is not None and a == "play": return self.press_dock()
        elif a == "tab": self.menu = self.tab
        elif a == "theme":
            self.load_themes()
            self.cache, self.pane, names = {}, 0, list(self.themes)
            self.view, self.pick = "themes", names.index(c["tema"]) if c["tema"] in names else 0
        elif a in ("bigger", "smaller"):
            c["tamano"] = max(120, min(360, c["tamano"] + (20 if a == "bigger" else -20)))
        elif a == "full":
            c["pantalla_completa"] = not c["pantalla_completa"]
            self.set_screen()
        elif a == "rescan": self.reload()
        elif a == "hide" and g:
            c.setdefault("ocultos_retro" if self.tab == 1 else "ocultos", []).append(g["nombre"])
            self.msg = "Juego oculto en esta sección. Mayús+H recupera los ocultos"
        elif a == "play" and g:
            try:
                self.proc = self.launch(g)
                # Steam abre el juego aparte: recordamos cuál es para Discord
                self.steam_game = g["nombre"] if self.appid(g) else None
                self.steam_since = time.time()
                self.playing, self.start = g["nombre"], time.time()
                c["recientes"][g["nombre"]] = self.start
                pygame.display.iconify()
            except OSError as err:
                self.msg = f"No se pudo abrir: {err}"
        save(c)

    def drop(self, path):
        if self.tab == 1 and not path.lower().endswith(IMG):
            return self.install_game(path)
        games = self.visible()
        if games and games[self.sel % len(games)].get("card"):
            self.msg = "Entra en la consola y selecciona un juego"
            return
        if path.lower().endswith(IMG) and games:
            games[self.sel % len(games)]["portada"] = path
            name = games[self.sel % len(games)]["nombre"].replace("/", "_")
            (COVERS / (name + Path(path).suffix.lower())).write_bytes(Path(path).read_bytes())
            self.msg = "Portada cambiada"
        elif os.access(path, os.X_OK) and os.path.isfile(path):
            self.cfg["juegos"].append({"nombre": Path(path).stem, "comando": shlex.quote(path)})
            save(self.cfg)
            self.msg = "Juego añadido"
        else:
            self.msg = "Suelta una imagen o un archivo con permiso de ejecución"
        self.reload()

    def run(self):
        self.start_ambience()
        self.boot()
        self.open_profiles()
        keys = {pygame.K_LEFT: "left", pygame.K_RIGHT: "right", pygame.K_UP: "up",
                pygame.K_DOWN: "down", pygame.K_BACKSPACE: "back", pygame.K_RETURN: "play",
                pygame.K_TAB: "tab", pygame.K_t: "theme", pygame.K_h: "hide",
                pygame.K_r: "rescan", pygame.K_F11: "full", pygame.K_PLUS: "bigger",
                pygame.K_KP_PLUS: "bigger", pygame.K_MINUS: "smaller", pygame.K_KP_MINUS: "smaller"}
        buttons = {pygame.CONTROLLER_BUTTON_B: "back", pygame.CONTROLLER_BUTTON_DPAD_UP: "up", pygame.CONTROLLER_BUTTON_DPAD_DOWN: "down",
                   pygame.CONTROLLER_BUTTON_DPAD_LEFT: "left", pygame.CONTROLLER_BUTTON_DPAD_RIGHT: "right",
                   pygame.CONTROLLER_BUTTON_A: "play", pygame.CONTROLLER_BUTTON_X: "theme", pygame.CONTROLLER_BUTTON_RIGHTSHOULDER: "tab"}
        clock = pygame.time.Clock()
        while True:
            if self.proc and self.proc.poll() is not None:
                m = self.cfg["minutos"]
                m[self.playing] = m.get(self.playing, 0) + (time.time() - self.start) / 60
                self.proc = None
                save(self.cfg)
            game = self.playing if self.proc else self.steam_game
            d = self.discord
            if (game != d.last or not d.sock) and time.monotonic() >= d.next_try and not (
                    self.rpc_thread and self.rpc_thread.is_alive()):
                self.rpc_thread = threading.Thread(target=d.update, args=(game,), daemon=True)
                self.rpc_thread.start()
            for e in pygame.event.get():
                if e.type == pygame.WINDOWFOCUSGAINED and time.time() - self.steam_since > 20:
                    self.steam_game = None
                if e.type == pygame.QUIT:
                    return
                if e.type == pygame.CONTROLLERDEVICEADDED:
                    self.pads.append(controller.Controller(e.device_index))
                if self.proc:
                    continue  # no reaccionar mientras se juega
                if self.mouse(e):
                    continue
                if self.view != "home":
                    if e.type in (pygame.KEYDOWN, pygame.CONTROLLERBUTTONDOWN, pygame.TEXTINPUT, pygame.DROPFILE):
                        self.menu_input(e)
                    continue
                if (e.type == pygame.KEYDOWN and e.key == pygame.K_p) or (
                        e.type == pygame.CONTROLLERBUTTONDOWN and e.button == pygame.CONTROLLER_BUTTON_BACK):
                    self.open_panel()
                    continue
                if self.logo_event(e):
                    continue
                if e.type == pygame.KEYDOWN:
                    if e.key == pygame.K_h and e.mod & pygame.KMOD_SHIFT:
                        self.cfg["ocultos_retro" if self.tab == 1 else "ocultos"] = []
                        save(self.cfg)
                        self.msg = "Juegos recuperados"
                        continue
                    if e.key == pygame.K_ESCAPE and self.menu is not None:
                        self.menu = None
                        self.sound("atras")
                        continue
                    if e.key == pygame.K_ESCAPE and self.tab == 1 and self.console is not None:
                        self.action("back")
                        continue
                    if e.key == pygame.K_ESCAPE:
                        return
                    if e.key in keys:
                        self.action(keys[e.key])
                elif e.type == pygame.CONTROLLERBUTTONDOWN and e.button in buttons:
                    self.action(buttons[e.button])
                elif e.type == pygame.CONTROLLERAXISMOTION and e.axis == pygame.CONTROLLER_AXIS_LEFTX:
                    d = (e.value > 20000) - (e.value < -20000)
                    if d and d != self.stick:
                        self.action("right" if d > 0 else "left")
                    self.stick = d
                elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                    if self.menu_button and self.menu_button.collidepoint(e.pos):
                        self.sound("elegir" if self.menu is None else "atras")
                        self.menu = self.tab if self.menu is None else None
                        continue
                    if self.menu is not None:
                        for i, rect in enumerate(self.menu_rects):
                            if rect.collidepoint(e.pos):
                                self.sound("elegir")
                                self.choose(i)
                        self.menu = None
                        continue
                    for i, rect in enumerate(self.dock_rects):
                        if rect.collidepoint(e.pos):
                            if self.dock != i:
                                self.confirm = False
                            self.dock = i
                            self.sound("elegir")
                            self.press_dock()
                elif e.type == pygame.DROPFILE:
                    self.drop(e.file)
            if not self.proc:
                self.draw()
            self.music_tick(self.proc or self.steam_game)
            self.capture_tick(self.playing if self.proc else self.steam_game)
            if self.quit:
                return
            clock.tick(10 if self.proc else 60 if pygame.key.get_focused() else 20)

vistas.G = globals()
windows.apply(globals())

if __name__ == "__main__":
    Nexo().run()
