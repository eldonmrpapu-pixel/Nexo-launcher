"""Buscador de programas instalados y de juegos en el equipo para Añadir."""
import glob, os, shlex, threading
from pathlib import Path
import pygame

PANES = ["Programas instalados", "Juegos en mis carpetas"]
GAME_FILES = (".exe", ".appimage", ".sh", ".x86_64", ".x86")

def programs():
    found = {}
    for d in ("/usr/share/applications", "~/.local/share/applications", "/var/lib/flatpak/exports/share/applications",
              "~/.local/share/flatpak/exports/share/applications"):
        for f in glob.glob(os.path.expanduser(d) + "/*.desktop"):
            info, section = {}, ""
            for line in Path(f).read_text(errors="ignore").splitlines():
                if line.startswith("["):
                    section = line
                elif section == "[Desktop Entry]" and "=" in line:
                    k, v = line.split("=", 1)
                    info[k] = v
            if info.get("NoDisplay") == "true" or not info.get("Exec"):
                continue
            try:
                cmd = [a for a in shlex.split(info["Exec"]) if not a.startswith(("%", "@@"))]
            except ValueError:
                continue
            name = info.get("Name[es]") or info.get("Name") or Path(f).stem
            found[name] = shlex.join(cmd)
    return sorted(found.items(), key=lambda x: x[0].lower())

def walk_games(out):
    """Recorre tu carpeta personal (hasta 5 niveles), /opt y /usr/games."""
    seen = 0
    for root in (str(Path.home()), "/opt", "/usr/games"):
        for folder, dirs, files in os.walk(root):
            if folder[len(root):].count(os.sep) >= 5:
                dirs.clear()
            dirs[:] = [d for d in dirs if not d.startswith(".") and d != "node_modules"]
            for name in files:
                path = os.path.join(folder, name)
                if name.lower().endswith(GAME_FILES) or (os.access(path, os.X_OK) and "." not in name):
                    out.append((Path(name).stem, shlex.quote(path)))
            seen += len(files)
            if seen > 60000:
                return

class Buscador:
    def open_finder(self):
        self.view, self.pick, self.msg = "finder", 0, ""
        self.finder = {"pane": 0, "query": "", "lists": [programs(), []], "busy": True}
        finder = self.finder

        def work():
            walk_games(finder["lists"][1])
            finder["busy"] = False
        threading.Thread(target=work, daemon=True).start()

    def matches(self):
        words = self.finder["query"].lower().split()
        items = list(self.finder["lists"][self.finder["pane"]])
        return [i for i in items if all(w in (i[0] + " " + i[1]).lower() for w in words)]

    def draw_finder(self):
        (_, _, panel, fg, accent), _, _, _ = self.theme()
        w, h = self.screen.get_size()
        for i, name in enumerate(PANES):
            r = self.text(name, 28, accent if i == self.finder["pane"] else fg, (60 + i * 360, 30))
            self.hit(r, "pane", i)
        box = pygame.Rect(60, 85, w - 120, 46)
        pygame.draw.rect(self.screen, panel, box, border_radius=18)
        self.text("Buscar: " + self.finder["query"] + "_", 24, fg, (76, 93))
        items = self.matches()
        fit = max(1, (h - 230) // 58)
        self.pick = min(self.pick, max(0, len(items) - 1))
        first = max(0, self.pick - fit + 1)
        for i, (name, command) in enumerate(items[first:first + fit], first):
            row = pygame.Rect(60, 148 + (i - first) * 58, w - 120, 48)
            pygame.draw.rect(self.screen, panel, row, border_radius=14)
            self.hit(row, "pick", i)
            self.text(name[:60], 21, fg, (76, row.y + 3))
            self.text(command[:110], 14, accent, (76, row.y + 28))
            if i == self.pick:
                self.focus(row, 14, accent)
        wait = "   buscando archivos…" if self.finder["pane"] and self.finder["busy"] else ""
        self.text(f"{len(items)} resultados{wait}", 18, accent, (60, h - 75))
        self.text("Escribe para filtrar   Tab/RB pestaña   Enter/A elegir   Esc/B volver", 17, fg, (60, h - 40))

    def finder_input(self, e, key, button):
        finder, items = self.finder, self.matches()
        if e.type == pygame.TEXTINPUT:
            finder["query"] += e.text
            self.pick = 0
        elif key == pygame.K_BACKSPACE:
            finder["query"], self.pick = finder["query"][:-1], 0
        elif key == pygame.K_TAB or button == pygame.CONTROLLER_BUTTON_RIGHTSHOULDER:
            finder["pane"], self.pick = 1 - finder["pane"], 0
        elif items and (key == pygame.K_DOWN or button == pygame.CONTROLLER_BUTTON_DPAD_DOWN):
            self.pick = (self.pick + 1) % len(items)
        elif items and (key == pygame.K_UP or button == pygame.CONTROLLER_BUTTON_DPAD_UP):
            self.pick = (self.pick - 1) % len(items)
        elif items and (key == pygame.K_RETURN or button == pygame.CONTROLLER_BUTTON_A):
            name, command = items[self.pick]
            if not self.editing:
                self.form["Nombre"] = name
            self.form["Comando"] = command
            self.view, self.field, self.msg = "form", 0, ""
