"""Galería de capturas por juego, con copia al portapapeles."""
import glob, os, shutil, subprocess, sys, threading, time
from pathlib import Path
import pygame

BASE = Path.home() / ".config/nexo/capturas"
IMG = (".png", ".jpg", ".jpeg")

def sources():
    """Carpetas donde el escritorio, Steam y RetroArch guardan capturas."""
    try:
        pictures = subprocess.run(["xdg-user-dir", "PICTURES"], capture_output=True, text=True).stdout.strip()
    except OSError:
        pictures = ""
    home = str(Path.home())
    pictures = pictures if pictures and pictures != home else home + "/Pictures"
    patterns = [pictures, pictures + "/*", home + "/.config/retroarch/screenshots",
                home + "/.local/share/Steam/userdata/*/760/remote/*/screenshots",
                home + "/.steam/steam/userdata/*/760/remote/*/screenshots"]
    return {d for p in patterns for d in glob.glob(p) if os.path.isdir(d)}

def collect(game, since):
    """Copia a la carpeta del juego las capturas hechas mientras se jugaba."""
    target = BASE / game.replace("/", "_")
    for folder in sources():
        for f in os.scandir(folder):
            if f.is_file() and f.name.lower().endswith(IMG) and f.stat().st_mtime >= since:
                if not (target / f.name).exists():
                    target.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(f.path, target / f.name)

def copy_image(path):
    """Pone la imagen (no la ruta) en el portapapeles."""
    if sys.platform == "win32":
        script = ("Add-Type -AssemblyName System.Windows.Forms,System.Drawing;"
                  "[Windows.Forms.Clipboard]::SetImage([Drawing.Image]::FromFile('%s'))" % str(path).replace("'", "''"))
        return subprocess.run(["powershell", "-sta", "-NoProfile", "-Command", script]).returncode == 0
    if Path(path).suffix.lower() != ".png":
        png = Path("/tmp/nexo-copia.png")
        pygame.image.save(pygame.image.load(str(path)), str(png))
        path = png
    wayland = os.environ.get("WAYLAND_DISPLAY")
    cmd = ["wl-copy", "--type", "image/png"] if wayland else ["xclip", "-selection", "clipboard", "-t", "image/png"]
    try:
        with open(path, "rb") as f:  # sin capturar la salida: estas órdenes se quedan en segundo plano
            return subprocess.run(cmd, stdin=f, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False

class Capturas:
    session, last_scan = None, 0

    def capture_tick(self, game):
        now = time.time()
        if self.session and (self.session[0] != game or now - self.last_scan > 10):
            self.last_scan = now
            name, since = self.session

            def work():
                try:
                    collect(name, since)
                except OSError:
                    pass
            threading.Thread(target=work, daemon=True).start()
        if not self.session or self.session[0] != game:
            self.session, self.last_scan = (game, now) if game else None, now

    def open_shots(self):
        self.view, self.pick, self.msg = "shots", 0, ""
        self.shots = {"game": None, "full": None, "armed": False}

    def shot_list(self):
        game = self.shots["game"]
        if game is None:
            found = [(d.name, sorted((f for f in d.iterdir() if f.suffix.lower() in IMG), reverse=True))
                     for d in sorted(BASE.glob("*")) if d.is_dir()]
            return [(name, files[0], len(files)) for name, files in found if files]
        return [("", f, 0) for f in sorted((BASE / game).glob("*"), reverse=True) if f.suffix.lower() in IMG]

    def thumb(self, path, size):
        key = ("shot", str(path), size)
        if key not in self.cache:
            try:
                img = pygame.image.load(str(path))
                k = min(size[0] / img.get_width(), size[1] / img.get_height())
                self.cache[key] = pygame.transform.smoothscale(img.convert(), (int(img.get_width() * k), int(img.get_height() * k)))
            except (pygame.error, OSError, ValueError):
                self.cache[key] = None
        return self.cache[key]

    def draw_shots(self):
        (_, _, panel, fg, accent), _, _, _ = self.theme()
        w, h = self.screen.get_size()
        game, full = self.shots["game"], self.shots["full"]
        self.text(("Capturas" if game is None else game)[:40], 36, fg, (50, 30))
        items = self.shot_list()
        if game is not None and not full:
            back = pygame.Rect(w - 290, 8, 128, 34)
            self.card(back, panel, 255, 17)
            self.text("Atrás", 18, fg, back.center, True)
            self.hit(back, "key", pygame.K_BACKSPACE)
        if full:
            img = self.thumb(full, (w - 120, h - 230))
            if img:
                self.screen.blit(img, img.get_rect(center=(w // 2, (h - 80) // 2)))
            for i, label in enumerate(("Copiar imagen", "Borrar", "Cerrar")):
                box = pygame.Rect(w // 2 - 330 + i * 225, h - 120, 210, 48)
                self.card(box, accent if i == self.pick else panel, 255, 24)
                self.text(label, 21, panel if i == self.pick else fg, box.center, True)
                self.hit(box, "pick", i)
        elif not items:
            self.text("Todavía no hay capturas.", 28, fg, (50, 130))
            self.text("Haz capturas mientras juegas (Impr Pant, F12 en Steam, F8 en RetroArch).", 20, fg, (50, 180))
        else:
            cw, ch = (w - 80) // 4, (h - 170) // 3
            first = max(0, self.pick // 4 - 2) * 4
            for i, (name, path, count) in enumerate(items[first:first + 12], first):
                n = i - first
                box = pygame.Rect(40 + n % 4 * cw + 8, 90 + n // 4 * ch + 8, cw - 16, ch - 16)
                self.card(box, panel, 230)
                img = self.thumb(path, (box.w - 16, box.h - (40 if game is None else 16)))
                if img:
                    self.screen.blit(img, img.get_rect(center=(box.centerx, box.centery - (12 if game is None else 0))))
                if game is None:
                    self.text(f"{name[:18]} ({count})", 17, fg, (box.centerx, box.bottom - 16), True)
                self.hit(box, "pick", i)
                if i == self.pick:
                    self.focus(box, 18, accent)
        self.text(self.msg or "Enter/A abrir   Retroceso atrás   Esc/B salir", 18, accent, (w // 2, h - 34), True)

    def shots_input(self, e, key, button):
        state, items = self.shots, self.shot_list()
        enter = key == pygame.K_RETURN or button == pygame.CONTROLLER_BUTTON_A
        side = (key == pygame.K_RIGHT or button == pygame.CONTROLLER_BUTTON_DPAD_RIGHT) - (
            key == pygame.K_LEFT or button == pygame.CONTROLLER_BUTTON_DPAD_LEFT)
        down = (key == pygame.K_DOWN or button == pygame.CONTROLLER_BUTTON_DPAD_DOWN) - (
            key == pygame.K_UP or button == pygame.CONTROLLER_BUTTON_DPAD_UP)
        if e.type == pygame.DROPFILE and state["game"] and e.file.lower().endswith(IMG):
            shutil.copy2(e.file, BASE / state["game"])
        elif key == pygame.K_BACKSPACE:
            if state["full"]:
                state["full"], self.pick = None, 0
            else:
                state["game"], self.pick = None, 0
            self.msg = ""
        elif state["full"]:
            self.pick = (self.pick + side) % 3
            if self.pick != 1:
                state["armed"] = False
            if not enter:
                return
            if self.pick == 0:
                self.msg = ("Imagen copiada: pégala en tu chat con Ctrl+V" if copy_image(state["full"])
                            else "No se pudo copiar (instala wl-clipboard o xclip)")
            elif self.pick == 1 and not state["armed"]:
                state["armed"], self.msg = True, "Pulsa Borrar otra vez para confirmar"
            else:
                if self.pick == 1:
                    Path(state["full"]).unlink(missing_ok=True)
                state.update(full=None, armed=False)
                self.pick, self.msg = 0, ""
        elif items:
            self.pick = (self.pick + side + down * 4) % len(items)
            if enter and state["game"] is None:
                state["game"], self.pick = items[self.pick][0], 0
            elif enter:
                state["full"], self.pick, self.msg = items[self.pick][1], 0, ""
