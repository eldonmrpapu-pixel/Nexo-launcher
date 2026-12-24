"""Perfiles, animación de inicio, transiciones, música y panel rápido de Nexo."""
import glob, json, math, re, shutil, subprocess, threading, time, urllib.request, wave
from pathlib import Path
import pygame
import fondos
import logros

BASE = Path.home() / ".config/nexo"
PERSONAL = {"tema": "noche", "diseno": "Clásico", "tamano": 220, "fondo": "", "minutos": {},
            "recientes": {}, "ocultos": [], "favoritos": [], "logos": {}, "bucles": {}, "musica": True, "ocultos_retro": []}
COLORS = ["#6a4fb3", "#1f8a70", "#c2559b", "#d0702a", "#2b5f8a", "#a63d57"]
MAIN = "Principal"
MAX_PROFILES = 5
AUDIO = (".ogg", ".mp3", ".wav", ".flac")

def song_path(name):
    stem = BASE / "musica_juegos" / name.replace("/", "_")
    return next((f"{stem}{e}" for e in AUDIO if Path(f"{stem}{e}").is_file()), "")

def read(path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {}

def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False))
    tmp.replace(path)

def save_profile(cfg):
    """Lo personal va al archivo del perfil; juegos y consolas son comunes."""
    name = cfg["_perfil"]
    shared = read(BASE / "config.json")
    shared.update({k: v for k, v in cfg.items() if k not in PERSONAL and k != "_perfil"})
    write(BASE / "config.json", shared)
    write(BASE / "perfiles" / f"{name}.json", {k: cfg[k] for k in PERSONAL if k in cfg})

def run(*cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=5,
                              env=dict(__import__("os").environ, LC_ALL="C.UTF-8")).stdout
    except (OSError, subprocess.SubprocessError):
        return ""

def make_music(path):
    """Bucle original y suave de 16 s: cuatro acordes con notas lentas."""
    rate, frames = 22050, bytearray()
    chords = [(220, 261.6, 329.6), (174.6, 220, 261.6), (261.6, 329.6, 392), (196, 246.9, 293.7)]
    for chord in chords:
        for i in range(rate * 4):
            t = i / rate
            env = min(1, t / .6, (4 - t) / .6)
            pad = sum(math.sin(2 * math.pi * f * t) for f in chord) / 3
            note = chord[int(t * 2) % 3] * 2
            bell = math.sin(2 * math.pi * note * t) * math.exp(-6 * (t % .5)) * min(1, (t % .5) * 60)
            frames += int((pad * .5 + bell * .25) * env * 9000).to_bytes(2, "little", signed=True)
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes(bytes(frames))

def paste():
    """Texto del portapapeles (Wayland o X11)."""
    for cmd in (("wl-paste", "-n"), ("xclip", "-o", "-selection", "clipboard"), ("xsel", "-ob")):
        text = run(*cmd).strip()
        if text:
            return text.splitlines()[0]
    try:
        data = pygame.scrap.get(pygame.SCRAP_TEXT)
        return data.decode(errors="ignore").strip("\x00 \n").split("\n")[0] if data else ""
    except pygame.error:
        return ""

def audio_type(data):
    """Reconoce el formato por su contenido, no por el nombre del enlace."""
    if data[:4] == b"OggS":
        return ".ogg"
    if data[:4] == b"fLaC":
        return ".flac"
    if data[:4] == b"RIFF" and data[8:12] == b"WAVE":
        return ".wav"
    if data[:3] == b"ID3" or (len(data) > 1 and data[0] == 0xFF and data[1] in (0xFB, 0xF3, 0xF2)):
        return ".mp3"
    return ""

def download_audio(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Nexo/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read(40_000_001)
    if len(data) > 40_000_000:
        raise ValueError("el audio pesa más de 40 MB")
    ext = audio_type(data)
    if not ext:
        raise ValueError("el enlace no es un archivo de audio directo (ogg, mp3, wav o flac)")
    return data, ext

class Ambiente:
    PANEL = ["Volumen", "Música", "Cambiar de perfil", "Suspender", "Apagar equipo", "Salir de Nexo"]

    def start_ambience(self):
        self.profile, self.typing, self.armed = MAIN, None, None
        self.old_frame, self.state, self.changed = None, None, 0
        self.profile_cache = (0, [])
        self.status, self.music, self.quit = {}, None, False
        self.songs, self.wanted, self.current, self.channel, self.since = {}, "", "", None, 0
        path = BASE / "sonidos/musica.wav"
        try:
            if not path.exists():
                make_music(path)
            self.music = pygame.mixer.Sound(str(path)).play(loops=-1)
            self.music.set_volume(.25)
        except (pygame.error, OSError, AttributeError):
            self.music = None

    def set_song(self, name, source):
        """Guarda (o quita) el tema de un juego. Lanza ValueError u OSError si falla."""
        if source.startswith(("https://", "http://")):
            youtube = re.match(r"https?://([\w-]+\.)*(youtube\.com|youtu\.be)/", source)

            def work():
                try:
                    import bucle
                    get = bucle.youtube_audio if youtube else download_audio
                    self.store_song(name, *get(source))
                    self.msg = "Música descargada. F4 en Editar para ajustar el bucle"
                except (OSError, ValueError) as err:
                    self.msg = f"No se pudo descargar: {err}"
            self.msg = "Descargando música…"
            threading.Thread(target=work, daemon=True).start()
            return
        data, ext = None, ""
        if source.lower() != "quitar":
            src = Path(source).expanduser()
            if src.suffix.lower() not in AUDIO:
                raise ValueError("Música: usa ogg, mp3, wav o flac")
            data, ext = src.read_bytes(), src.suffix.lower()
        self.store_song(name, data, ext)
        if self.channel:
            self.channel.stop()
            self.channel = None

    def store_song(self, name, data, ext):
        folder = BASE / "musica_juegos"
        folder.mkdir(parents=True, exist_ok=True)
        for old in AUDIO:
            (folder / (name + old)).unlink(missing_ok=True)
        if data is not None:
            (folder / (name + ext)).write_bytes(data)
        self.songs, self.wanted, self.current = {}, "", ""

    def load_song(self, path):
        points = self.cfg.get("bucles", {}).get(Path(path).stem)
        self.songs[path] = None  # cargando

        def work():
            try:
                sound = pygame.mixer.Sound(path)
                if points:
                    import bucle
                    sound = bucle.cut(sound, *points)
                self.songs[path] = sound
            except (pygame.error, OSError):
                self.songs[path] = False
                self.msg = "No se pudo reproducir la música de este juego"
        threading.Thread(target=work, daemon=True).start()

    def music_tick(self, playing):
        """El tema del juego seleccionado sustituye a la música del menú."""
        silent = bool(playing) or self.view == "loop" or not self.cfg.get("musica", True) or not pygame.key.get_focused()
        games = self.visible() if self.view == "home" else []
        path = song_path(games[self.sel % len(games)]["nombre"]) if games else ""
        if path != self.wanted:
            self.wanted, self.since = path, time.time()
        if self.channel and self.current != path:
            self.channel.fadeout(400)
            self.channel, self.current = None, ""
        if path and not self.channel and not silent and time.time() - self.since > .5:
            if path not in self.songs:
                self.load_song(path)
            elif self.songs[path]:
                self.channel = self.songs[path].play(loops=-1, fade_ms=700)
                self.current = path
                if self.channel:
                    self.channel.set_volume(.45)
        if self.channel:
            self.channel.pause() if silent else self.channel.unpause()
        if self.music:
            self.music.pause() if silent or self.channel else self.music.unpause()

    def splash(self):
        """Fondo de inicio: degradado y luces suaves con los colores del tema."""
        w, h = self.screen.get_size()
        key = ("splash", self.cfg["tema"], w, h)
        if key not in self.cache and self.cfg["tema"] in fondos.W:
            self.cache[key] = fondos.paint(self.cfg["tema"], w, h)
        if key not in self.cache:
            bg, bg2, panel, _, accent = self.theme()[0]
            two = pygame.Surface((1, 2), 0, 24)  # opaco: sin canal alfa
            two.set_at((0, 0), bg)
            two.set_at((0, 1), bg2)
            base = pygame.transform.smoothscale(two, (320, 180))
            for x, y, r, color, alpha in ((40, 160, 120, accent, 110), (290, 20, 100, accent, 80),
                                          (235, 175, 130, panel, 190), (70, 0, 90, panel, 160)):
                c = pygame.Color(color)
                light = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
                for radius in range(r, 0, -2):  # de fuera hacia dentro, cada vez más intenso
                    pygame.draw.circle(light, (c.r, c.g, c.b, int(alpha * (1 - radius / r))), (r, r), radius)
                base.blit(light, (x - r, y - r))
            full = pygame.transform.smoothscale(base, (w, h))
            rings = pygame.Surface((w, h), pygame.SRCALPHA)
            c = pygame.Color(accent)
            for i in range(4):
                pygame.draw.circle(rings, (c.r, c.g, c.b, 55 - i * 11), (int(w * .86), int(h * .8)), 90 + i * 70, 3)
                pygame.draw.circle(rings, (c.r, c.g, c.b, 45 - i * 9), (int(w * .1), int(h * .18)), 60 + i * 55, 2)
            full.blit(rings, (0, 0))
            self.cache[key] = full
        return self.cache[key]

    def boot(self):
        image = fondos.icon(self.cfg.get("icono", "Nexo"), 512)
        self.sound("elegir")
        start, clock = time.time(), pygame.time.Clock()
        while (t := (time.time() - start) / 1.8) < 1:
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    raise SystemExit
                if e.type in (pygame.KEYDOWN, pygame.CONTROLLERBUTTONDOWN, pygame.MOUSEBUTTONDOWN):
                    return
                if e.type == pygame.CONTROLLERDEVICEADDED:
                    pygame.event.post(e)
                    start -= .05
            w, h = self.screen.get_size()
            self.screen.blit(self.splash(), (0, 0))
            grow = 1 - (1 - min(1, t * 2)) ** 3
            alpha = int(255 * min(1, t * 3, (1 - t) * 4))
            layer = pygame.Surface((w, h), pygame.SRCALPHA)
            if image:
                side = max(1, int(h * .3 * (.6 + .4 * grow)))
                small = pygame.transform.smoothscale(image, (side, side))
                layer.blit(small, small.get_rect(center=(w // 2, int(h * .42))))
            name = pygame.font.SysFont("cantarell,dejavusans", h // 12, bold=True).render("Nexo launcher", True, self.theme()[0][3])
            layer.blit(name, name.get_rect(center=(w // 2, int(h * .68))))
            layer.set_alpha(alpha)
            self.screen.blit(layer, (0, 0))
            self.show()
            clock.tick(60)

    def present(self):
        """Fundido corto cuando cambia de pantalla, sección, consola o diseño."""
        self.end_frame()
        state = (self.view, self.tab, self.console, self.cfg["diseno"], self.profile)
        if state != self.state:  # la ventana aún muestra el cuadro anterior
            old = pygame.display.get_surface()
            self.old_frame = old.copy().convert(self.screen) if self.state and old else None
            self.state, self.changed = state, time.time()
        t = (time.time() - self.changed) / .18
        if t >= 1:
            self.old_frame = None
        elif self.old_frame and self.old_frame.get_size() == self.screen.get_size():
            self.old_frame.set_alpha(int(255 * (1 - t)))
            self.screen.blit(self.old_frame, (0, 0))
        self.show()

    def show(self):
        """Copia el lienzo a la ventana (y lo ajusta si cambió de tamaño)."""
        window = pygame.display.get_surface()
        if window is not self.screen:
            window.blit(self.screen, (0, 0))
        pygame.display.flip()
        if window.get_size() != self.screen.get_size():
            self.screen = pygame.Surface(window.get_size(), 0, 32, (0xff0000, 0xff00, 0xff, 0))

    # ---------- perfiles ----------
    def profiles(self):
        if time.time() - self.profile_cache[0] > 1:
            self.profile_cache = (time.time(), [MAIN] + sorted(Path(f).stem for f in glob.glob(str(BASE / "perfiles/*.json"))))
        return list(self.profile_cache[1])

    def open_profiles(self):
        names = self.profiles()
        self.view, self.typing, self.armed, self.msg = "profiles", None, None, ""
        self.pick = names.index(self.profile) if self.profile in names else 0

    def use_profile(self, name):
        cfg = self.load_config()
        if name != MAIN:
            cfg.update(json.loads(json.dumps(PERSONAL)))
            cfg.update(read(BASE / "perfiles" / f"{name}.json"))
            cfg["_perfil"] = name
        logros.ACCOUNTS = BASE / ("cuentas.json" if name == MAIN else f"cuentas_{name}.json")
        self.cfg, self.profile, self.view = cfg, name, "home"
        self.sel, self.scroll, self.console, self.dock = 0, 0.0, None, None
        self.reload()

    def initial(self, letter, size, center):
        """Centra la letra por lo que se ve, no por la caja de la fuente."""
        font = pygame.font.SysFont(self.theme()[3], size, bold=True)
        img = font.render(letter, True, (255, 255, 255))
        ink = img.get_bounding_rect()
        self.screen.blit(img, (center[0] - ink.centerx, center[1] - ink.centery))

    def clock_x(self):
        return self.screen.get_width() - (210 if self.layout()[3] == "der" else 130)

    def profile_slots(self):
        """Huecos de la barra superior: los perfiles y un + mientras quepan."""
        names = self.profiles()[:MAX_PROFILES]
        return names + (["+"] if len(names) < MAX_PROFILES else [])

    def draw_profile_bar(self, panel, fg, accent):
        slots = self.profile_slots()
        left = self.clock_x() - 14 - len(slots) * 46
        self.card(pygame.Rect(left - 12, 14, self.clock_x() - left + 112, 60), "#0c0e1a", 150, 30)
        self.text(time.strftime("%H:%M"), 26, (255, 255, 255), (self.clock_x() + 8, 24))
        self.text(time.strftime("%d/%m/%Y"), 13, accent, (self.clock_x() + 8, 54))
        for i, name in enumerate(slots):
            rect = pygame.Rect(left + i * 46, 24, 40, 40)
            pygame.draw.circle(self.screen, panel if name == "+" else COLORS[i % len(COLORS)], rect.center, 20)
            self.initial("+" if name == "+" else name[0].upper(), 22, rect.center)
            if name == self.profile:
                pygame.draw.circle(self.screen, accent, rect.center, 23, 3)
            if rect.collidepoint(pygame.mouse.get_pos()):
                self.text("Nuevo perfil" if name == "+" else name, 16, fg, (rect.centerx, rect.bottom + 14), True)
            self.hit(rect, "profile", name)

    def draw_profiles(self):
        (_, _, panel, fg, accent), _, _, _ = self.theme()
        w, h = self.screen.get_size()
        self.screen.blit(self.splash(), (0, 0))
        self.text("Nexo launcher", h // 11, fg, (w // 2, h // 7), True)
        self.text("¿Quién juega?", 30, accent, (w // 2, h * 27 // 100), True)
        names = self.profiles()
        if len(names) < MAX_PROFILES:
            names.append("+")
        side = min(150, (w - 100) // len(names) - 30)
        left = (w - len(names) * (side + 30) + 30) // 2
        for i, name in enumerate(names):
            rect = pygame.Rect(left + i * (side + 30), h // 2 - side // 2, side, side)
            pygame.draw.circle(self.screen, panel if name == "+" else COLORS[i % len(COLORS)], rect.center, side // 2)
            self.initial("+" if name == "+" else name[0].upper(), side // 2, rect.center)
            self.text("Nuevo" if name == "+" else name, 22, fg, (rect.centerx, rect.bottom + 30), True)
            self.hit(rect, "pick", i)
            if i == self.pick:
                self.focus(rect, side // 2, accent)  # anillo redondo y concéntrico
        if self.typing is not None:
            self.text(f"Nombre: {self.typing}_", 30, accent, (w // 2, h * 3 // 4), True)
        self.text(self.msg or "Flechas elegir   Enter/A entrar   Supr borrar perfil", 18, fg, (w // 2, h - 45), True)

    def profiles_input(self, e, key, button):
        names = self.profiles()
        if self.typing is not None:
            if e.type == pygame.TEXTINPUT:
                self.typing = re.sub(r"[^\w -]", "", self.typing + e.text)[:16]
            elif key == pygame.K_BACKSPACE:
                self.typing = self.typing[:-1]
            elif key == pygame.K_RETURN:
                name = self.typing.strip()
                if not name or name.lower() in [n.lower() for n in names]:
                    self.msg = "Escribe un nombre que no exista"
                    return
                write(BASE / "perfiles" / f"{name}.json", PERSONAL)
                self.profile_cache = (0, [])
                self.use_profile(name)
            return
        move = (key == pygame.K_RIGHT or button == pygame.CONTROLLER_BUTTON_DPAD_RIGHT) - (
            key == pygame.K_LEFT or button == pygame.CONTROLLER_BUTTON_DPAD_LEFT)
        if move:
            self.pick, self.armed = (self.pick + move) % (len(names) + (len(names) < MAX_PROFILES)), None
        elif key == pygame.K_RETURN or button == pygame.CONTROLLER_BUTTON_A:
            if self.pick < len(names):
                self.use_profile(names[self.pick])
            elif button is not None:  # sin teclado se crea con nombre automático
                name = f"Jugador {len(names) + 1}"
                write(BASE / "perfiles" / f"{name}.json", PERSONAL)
                self.profile_cache = (0, [])
                self.use_profile(name)
            else:
                self.typing = ""
        elif key == pygame.K_DELETE and 0 < self.pick < len(names):
            name = names[self.pick]
            if name == self.profile:
                self.msg = "No puedes borrar el perfil que estás usando"
            elif self.armed != name:
                self.armed, self.msg = name, f"Pulsa Supr otra vez para borrar a {name}"
            else:
                (BASE / "perfiles" / f"{name}.json").unlink(missing_ok=True)
                self.profile_cache = (0, [])
                self.armed, self.pick, self.msg = None, 0, "Perfil borrado"

    # ---------- panel rápido ----------
    def refresh_status(self):
        def work():
            volume = re.search(r"(\d+)%", run("pactl", "get-sink-volume", "@DEFAULT_SINK@"))
            battery = [Path(f).read_text().strip() for f in glob.glob("/sys/class/power_supply/BAT*/capacity")]
            wifi = [l.split(":") for l in run("nmcli", "-t", "-f", "active,signal,ssid", "dev", "wifi").splitlines()]
            net = next((f"{p[2]} ({p[1]}%)" for p in wifi if p[0] == "yes" and len(p) > 2), None)
            self.status = {"vol": volume[1] + "%" if volume else "no disponible",
                           "bat": battery[0] + "%" if battery else "sin batería",
                           "wifi": net or ("sin conexión wifi" if shutil.which("nmcli") else "no disponible")}
        threading.Thread(target=work, daemon=True).start()

    def open_panel(self):
        self.view, self.pick, self.armed, self.msg = "panel", 0, None, ""
        self.refresh_status()

    def draw_panel(self):
        (_, _, panel, fg, accent), _, _, _ = self.theme()
        w, h = self.screen.get_size()
        x, width = w - 500, 440
        self.text("Panel rápido", 40, fg, (x, 30))
        self.text(f"Batería: {self.status.get('bat', '…')}", 22, fg, (60, 110))
        self.text(f"Wifi: {self.status.get('wifi', '…')}", 22, fg, (60, 150))
        self.text(f"Perfil: {self.profile}", 22, fg, (60, 190))
        values = {"Volumen": f"‹ {self.status.get('vol', '…')} ›",
                  "Música": "sí" if self.cfg.get("musica", True) else "no"}
        for i, name in enumerate(self.PANEL):
            box = pygame.Rect(x, 100 + i * 66, width, 52)
            self.hit(box, "panel", i)
            pygame.draw.rect(self.screen, panel, box, border_radius=18)
            self.text(name + (f":  {values[name]}" if name in values else ""), 23, fg, (box.x + 20, box.y + 12))
            if i == self.pick:
                self.focus(box, 18, accent)
        self.text(self.msg or "Flechas elegir   Enter/A usar   Esc/B volver", 18, fg, (60, h - 45))

    def panel_input(self, key, button):
        move = (key == pygame.K_DOWN or button == pygame.CONTROLLER_BUTTON_DPAD_DOWN) - (
            key == pygame.K_UP or button == pygame.CONTROLLER_BUTTON_DPAD_UP)
        side = (key == pygame.K_RIGHT or button == pygame.CONTROLLER_BUTTON_DPAD_RIGHT) - (
            key == pygame.K_LEFT or button == pygame.CONTROLLER_BUTTON_DPAD_LEFT)
        if move:
            self.pick, self.armed, self.msg = (self.pick + move) % len(self.PANEL), None, ""
        name = self.PANEL[self.pick]
        enter = key == pygame.K_RETURN or button == pygame.CONTROLLER_BUTTON_A
        if name == "Volumen" and side:
            run("pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{'+' if side > 0 else '-'}5%")
            self.refresh_status()
        elif not enter:
            return
        elif name == "Música":
            self.cfg["musica"] = not self.cfg.get("musica", True)
            self.save_config(self.cfg)
        elif name == "Cambiar de perfil":
            self.open_profiles()
        elif name in ("Suspender", "Apagar equipo"):
            if self.armed != name:
                self.armed, self.msg = name, f"Pulsa otra vez para confirmar: {name.lower()}"
                return
            self.armed, self.view = None, "home"
            run("systemctl", "suspend" if name == "Suspender" else "poweroff")
        elif name == "Salir de Nexo":
            self.quit = True
