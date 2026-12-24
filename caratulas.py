"""Buscador de iconos, logos y banners en SteamGridDB."""
import io, json, re, subprocess, threading, urllib.error, urllib.parse, urllib.request
from pathlib import Path
import pygame

BASE = Path.home() / ".config/nexo"
KEY_FILE = BASE / "steamgriddb.txt"
API = "https://www.steamgriddb.com/api/v2/"
PANES = ["Juego", "Iconos", "Logo", "Banner"]
SUFFIX = {"Iconos": "", "Logo": ".logo", "Banner": ".banner"}
EXT = (".png", ".jpg", ".jpeg", ".webp")

def download(url, key=None):
    headers = {"User-Agent": "Nexo/1.0"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    if not url.startswith("https://"):
        raise ValueError("dirección no válida")
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=20) as r:
        data = r.read(60_000_000)
    return data

def api(key, path, **params):
    query = "?" + urllib.parse.urlencode(params) if params else ""
    return json.loads(download(API + path + query, key))["data"]

def pages(key, path, **params):
    """Entrega página a página: la última es la que trae menos de 50."""
    seen = set()
    for page in range(100):
        batch = api(key, path, limit=50, page=page, **params)
        new = [i for i in batch if i["id"] not in seen]
        seen.update(i["id"] for i in new)
        if new:
            yield new
        if len(batch) < 50 or not new:
            return

def images(key, game_id, pane):
    base = {"types": "static,animated", "nsfw": "false", "humor": "false",
            "mimes": "image/png,image/jpeg,image/webp"}
    if pane in ("Logo", "Iconos"):
        base["mimes"] = "image/png,image/webp" if pane == "Logo" else "image/png"
    path = {"Iconos": "icons", "Logo": "logos", "Banner": "heroes"}[pane]
    for batch in pages(key, f"{path}/game/{game_id}", **base):
        yield batch

def search_games(key, term):
    found = api(key, "search/autocomplete/" + urllib.parse.quote(term, safe=""))
    return [g for g in found if not re.search(r"hentai|18\+|nsfw", g["name"], re.I)]

def animated_item(item):
    return item["thumb"].endswith(".webm")

def decode(source, side, limit):
    """Fotogramas de un WebP o PNG animado. Lista vacía si es una imagen fija."""
    from PIL import Image
    with Image.open(io.BytesIO(source) if isinstance(source, bytes) else source) as img:
        total = getattr(img, "n_frames", 1)
        if total < 2:
            return []
        step, frames = -(-total // limit), []
        for i in range(total):
            img.seek(i)
            img.load()
            length = img.info.get("duration") or 100
            if i % step:
                frames[-1][2] += length
                continue
            frame = img.convert("RGBA")
            frame.thumbnail((side, side))
            frames.append([frame.tobytes(), frame.size, length])
        return frames

class Caratulas:
    def open_art(self, name):
        BASE.mkdir(parents=True, exist_ok=True)
        if not KEY_FILE.exists():
            KEY_FILE.write_text("")
            KEY_FILE.chmod(0o600)
        key = KEY_FILE.read_text().strip()
        self.view, self.pick, self.msg = "art", 0, ""
        self.art = {"name": name, "key": key, "pane": 0, "games": [], "id": None,
                    "items": {}, "thumbs": {}, "busy": False, "status": ""}
        self.art["query"] = re.sub(r"[\(\[].*?[\)\]]", "", name).strip()
        if key:
            self.search_art()

    def search_art(self):
        term = self.art["query"].strip()
        if not term:
            return

        def job(a):
            a["games"] = search_games(a["key"], term)
            a["id"], a["items"] = None, {}
            self.pick = 1 if a["games"] else 0
            a["status"] = "Elige el juego correcto" if a["games"] else "Sin resultados: prueba otro nombre"
        self.art_job(job)

    def art_job(self, job):
        """Ejecuta una descarga sin congelar la ventana."""
        art = self.art
        art["busy"], art["status"] = True, "Cargando…"

        def work():
            try:
                job(art)
                if art["status"] == "Cargando…":
                    art["status"] = ""
            except urllib.error.HTTPError as err:
                art["status"] = "Clave no válida" if err.code == 401 else f"SteamGridDB respondió {err.code}"
            except (OSError, ValueError, KeyError, TypeError) as err:
                art["status"] = f"Error: {err}"
            art["busy"] = False
        threading.Thread(target=work, daemon=True).start()

    def load_pane(self):
        art = self.art
        pane = PANES[art["pane"]]
        if pane == "Juego" or not art["id"] or pane in art["items"]:
            return
        items = art["items"][pane] = []
        art["status"] = "Cargando…"
        game_id = art["id"]

        def work():
            try:
                for batch in images(art["key"], game_id, pane):
                    items.extend(batch)
                    art["status"] = f"{len(items)} resultados, cargando más…"
                moving = sum(map(animated_item, items))
                art["status"] = f"{len(items)} resultados, {moving} animados" if items else "No hay imágenes de este tipo"
            except (OSError, ValueError, KeyError, TypeError) as err:
                art["status"] = f"Error: {err}. Cambia de pestaña y vuelve para reintentar"
                if not items:
                    art["items"].pop(pane, None)
        threading.Thread(target=work, daemon=True).start()

    def fetch_thumb(self, art, url):
        """Descarga solo las miniaturas visibles, cuatro a la vez."""
        if url in art["thumbs"] or sum(v is None for v in art["thumbs"].values()) >= 4:
            return
        art["thumbs"][url] = None

        def work():
            try:
                art["thumbs"][url] = download(url)
            except (OSError, ValueError):
                art["thumbs"][url] = b""
        threading.Thread(target=work, daemon=True).start()

    def play(self, key, source, side, limit=45):
        """Devuelve (número, fotograma) actual, o None si es fija o aún carga."""
        state = self.cache.get(("anim", key, side))
        if state is None:
            state = self.cache[("anim", key, side)] = {"raw": None, "frames": None}

            def work():
                try:
                    state["raw"] = decode(source, side, limit)
                except ImportError:
                    self.msg, state["raw"] = "Para ver animaciones: sudo apt install python3-pil", []
                except (OSError, ValueError, EOFError, SyntaxError):
                    state["raw"] = []
            threading.Thread(target=work, daemon=True).start()
        if state["frames"] is None:
            if state["raw"] is None:
                return None
            state["frames"] = [(pygame.image.frombuffer(b, size, "RGBA").convert_alpha(), ms)
                               for b, size, ms in state["raw"]]
            state["raw"] = []
        frames = state["frames"]
        if not frames:
            return None
        now = pygame.time.get_ticks() % sum(ms for _, ms in frames)
        for i, (frame, ms) in enumerate(frames):
            now -= ms
            if now < 0:
                return i, frame

    def animated(self, name, suffix, side, limit=45):
        key = ("path", name, suffix)
        if key not in self.cache:
            stem = name.replace("/", "_") + suffix
            paths = (BASE / "covers" / (stem + e) for e in EXT)
            self.cache[key] = next((str(p) for p in paths if p.is_file()), "")
        path = self.cache[key]
        return self.play(path, path, side, limit) if path.endswith((".png", ".webp")) else None

    def apply_art(self, a, pane, item):  # conserva la animación
        url = item["url"]
        ext = Path(urllib.parse.urlparse(url).path).suffix.lower()
        if ext not in EXT:
            raise ValueError("formato no compatible")
        data = download(url)
        stem = a["name"].replace("/", "_") + SUFFIX[pane]
        folder = BASE / "covers"
        for old in EXT:
            (folder / (stem + old)).unlink(missing_ok=True)
        (folder / (stem + ext)).write_bytes(data)
        a["applied"] = True

    def auto_art(self):
        def job(a):
            done = []
            for pane in SUFFIX:
                items = next(images(a["key"], a["id"], pane), [])
                if items:
                    self.apply_art(a, pane, items[0])
                    done.append(pane.lower())
            a["status"] = "Aplicado: " + ", ".join(done) if done else "No hay imágenes"
        self.art_job(job)

    def draw_art(self):
        (_, _, panel, fg, accent), _, _, _ = self.theme()
        w, h = self.screen.get_size()
        art = self.art
        if art.pop("applied", False):
            self.cache = {}
        self.text(f"Imágenes para {art['name']}"[:50], 34, fg, (60, 24))
        if not art["key"]:
            for i, line in enumerate(("Necesitas una clave gratuita de SteamGridDB (solo una vez):",
                                      "1. Entra en steamgriddb.com, inicia sesión y abre Preferences > API.",
                                      "2. Pulsa Enter aquí y pega la clave en el archivo que se abre.",
                                      f"3. Guarda y vuelve a buscar.   ({KEY_FILE})")):
                self.text(line, 20, fg, (60, 120 + i * 40))
            self.text(self.msg or "Enter/A abrir archivo   Esc/B volver", 18, accent, (60, h - 45))
            return
        for i, name in enumerate(PANES):
            r = self.text(name, 26, accent if i == art["pane"] else fg, (60 + i * 150, 80))
            self.hit(r, "pane", i)
            if i == art["pane"]:
                pygame.draw.line(self.screen, accent, (r.x, r.bottom + 2), (r.right, r.bottom + 2), 4)
        pane = PANES[art["pane"]]
        if pane == "Juego":
            search = pygame.Rect(60, 126, w - 120, 40)
            pygame.draw.rect(self.screen, panel, search, border_radius=14)
            self.hit(search, "pick", 0)
            self.text("Buscar otro nombre: " + art["query"] + "_", 20, accent, (74, 132))
            if self.pick == 0:
                self.focus(search, 14, accent)
            fit = max(1, (h - 270) // 40)
            first = max(0, self.pick - fit)
            for i, game in enumerate(art["games"][first:first + fit], first + 1):
                box = pygame.Rect(60, 182 + (i - first - 1) * 40, w - 120, 34)
                self.hit(box, "pick", i)
                pygame.draw.rect(self.screen, panel, box, border_radius=12)
                self.text(game["name"][:70], 19, fg, (box.x + 14, box.y + 5))
                if i == self.pick:
                    self.focus(box, 12, accent)
        else:
            cw, ch = (w - 120) // 5, (h - 230) // 2
            items = art["items"].get(pane, [])
            first = max(0, self.pick // 5 - 1) * 5
            for i, item in enumerate(items[first:first + 10], first):
                n = i - first
                box = pygame.Rect(60 + n % 5 * cw, 135 + n // 5 * ch, cw - 18, ch - 18)
                self.hit(box, "pick", i)
                pygame.draw.rect(self.screen, panel, box, border_radius=18)
                moving = animated_item(item)
                url = item["url"] if moving else item["thumb"]
                self.fetch_thumb(art, url)
                data = art["thumbs"].get(url)
                key, img = ("thumb", url, box.size), None
                if data and key not in self.cache:
                    try:
                        self.cache[key] = pygame.image.load(io.BytesIO(data), Path(url).name).convert_alpha()
                    except pygame.error:
                        self.cache[key] = None
                img = self.cache.get(key)
                if moving and i == self.pick and data:
                    frame = self.play(url, data, 320, 30)
                    img = frame[1] if frame else img
                if img:
                    k = min((box.w - 8) / img.get_width(), (box.h - 8) / img.get_height())
                    small = pygame.transform.smoothscale(img, (int(img.get_width() * k), int(img.get_height() * k)))
                    self.screen.blit(small, small.get_rect(center=box.center))
                if moving:
                    self.text("ANIMADO", 13, accent, (box.x + 10, box.y + 6))
                if i == self.pick:
                    self.focus(box, 18, accent)
            if items:
                self.text(f"{self.pick + 1} de {len(items)}", 18, fg, (w - 200, 86))
        self.text(art["status"][:90], 19, accent, (60, h - 80))
        self.text("Tab/RB pestaña   Enter/A elegir   F5/Y poner todo automático   Esc/B volver", 17, fg, (60, h - 45))

    def art_input(self, e, key, button):
        art = self.art
        enter = key == pygame.K_RETURN or button == pygame.CONTROLLER_BUTTON_A
        if not art["key"]:
            if enter:
                try:
                    subprocess.Popen(["xdg-open", str(KEY_FILE)], start_new_session=True)
                    pygame.display.iconify()
                except OSError:
                    self.msg = "Abre el archivo a mano"
            return
        pane = PANES[art["pane"]]
        if pane == "Juego":
            if e.type == pygame.TEXTINPUT:
                art["query"], self.pick = art["query"] + e.text, 0
                return
            if key == pygame.K_BACKSPACE:
                art["query"], self.pick = art["query"][:-1], 0
                return
            if enter and self.pick == 0 and not art["busy"]:
                self.search_art()
                return
        items = [None] + art["games"] if pane == "Juego" else art["items"].get(pane, [])
        cols = 1 if pane == "Juego" else 5
        moves = {pygame.K_LEFT: -1, pygame.K_RIGHT: 1, pygame.K_UP: -cols, pygame.K_DOWN: cols}
        pad = {pygame.CONTROLLER_BUTTON_DPAD_LEFT: -1, pygame.CONTROLLER_BUTTON_DPAD_RIGHT: 1,
               pygame.CONTROLLER_BUTTON_DPAD_UP: -cols, pygame.CONTROLLER_BUTTON_DPAD_DOWN: cols}
        if items:
            self.pick = (self.pick + moves.get(key, pad.get(button, 0))) % len(items)
        if key == pygame.K_TAB or button == pygame.CONTROLLER_BUTTON_RIGHTSHOULDER:
            if art["id"]:
                art["pane"], self.pick, art["status"] = (art["pane"] + 1) % 4, 0, ""
                self.load_pane()
        elif (key == pygame.K_F5 or button == pygame.CONTROLLER_BUTTON_Y) and art["id"]:
            self.auto_art()
        elif enter and items and not art["busy"]:
            chosen = items[self.pick]
            if pane == "Juego":
                art["id"], art["items"], art["pane"], self.pick = chosen["id"], {}, 1, 0
                self.load_pane()
            else:
                def job(a):
                    self.apply_art(a, pane, chosen)
                    a["status"] = f"{pane} aplicado"
                self.art_job(job)
