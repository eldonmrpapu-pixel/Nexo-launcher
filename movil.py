"""Adaptaciones para Android: apps instaladas, pantalla táctil y teclado."""
import time
from pathlib import Path
import pygame

BASE = Path.home() / ".config/nexo"

def java(name):
    from jnius import autoclass
    return autoclass(name)

def activity():
    return java("org.kivy.android.PythonActivity").mActivity

def save_icon(info, manager, path):
    Bitmap = java("android.graphics.Bitmap")
    bitmap = Bitmap.createBitmap(256, 256, java("android.graphics.Bitmap$Config").ARGB_8888)
    drawable = info.loadIcon(manager)
    drawable.setBounds(0, 0, 256, 256)
    drawable.draw(java("android.graphics.Canvas")(bitmap))
    stream = java("java.io.FileOutputStream")(str(path))
    bitmap.compress(java("android.graphics.Bitmap$CompressFormat").PNG, 100, stream)
    stream.close()

def installed_apps():
    """(nombre, paquete, es_juego, icono) de cada app que se puede abrir."""
    Intent = java("android.content.Intent")
    query = Intent(Intent.ACTION_MAIN)
    query.addCategory(Intent.CATEGORY_LAUNCHER)
    manager = activity().getPackageManager()
    found = manager.queryIntentActivities(query, 0)
    folder = BASE / "apps"
    folder.mkdir(parents=True, exist_ok=True)
    for i in range(found.size()):
        info = found.get(i)
        app = info.activityInfo.applicationInfo
        package = str(app.packageName)
        if package == str(activity().getPackageName()):
            continue
        game = app.category == 0 or bool(app.flags & (1 << 25))
        icon = folder / (package + ".png")
        if not icon.is_file():
            try:
                save_icon(info, manager, icon)
            except Exception as err:  # un icono raro no debe cerrar Nexo
                print("icono", package, err)
        yield str(info.loadLabel(manager)), package, game, str(icon)

def clipboard():
    context = java("android.content.Context")
    clip = activity().getSystemService(context.CLIPBOARD_SERVICE).getPrimaryClip()
    return str(clip.getItemAt(0).coerceToText(activity())).strip() if clip else ""

class Running:
    """La app abierta: al volver a Nexo se da por cerrada."""
    def __init__(self):
        self.start = time.time()
    def poll(self):
        return 0 if time.time() - self.start > 2 else None

def apply(app):
    import ambiente, buscador, caratulas
    Nexo = app["Nexo"]
    cache = {}

    def apps():
        if not cache:
            cache["list"] = list(installed_apps())
        return cache["list"]

    def scan(cfg):
        added = cfg.get("apps", [])
        return [{"nombre": name, "comando": [package], "icono": icon}
                for name, package, game, icon in apps() if game or package in added]
    app["scan"] = scan
    app["DEFAULT"]["apps"] = []

    def launch(self, g):
        intent = activity().getPackageManager().getLaunchIntentForPackage(g["comando"][0])
        if intent is None:
            raise OSError("esa app ya no está instalada")
        activity().startActivity(intent)
        return Running()
    Nexo.launch = launch
    pygame.display.iconify = lambda: None
    app["Discord"].update = lambda self, game: None

    # solo lo que tiene sentido en un teléfono
    Nexo.BUTTONS = ["Añadir", "Editar", "Temas", "Tienda"]
    Nexo.TABS = ["Todos"]
    Nexo.appid = lambda self, g: ""
    app["PANES"][:] = ["Colores", "Diseños"]
    Nexo.capture_tick = lambda self, game: None
    ambiente.Ambiente.PANEL = ["Música", "Cambiar de perfil", "Salir de Nexo"]
    ambiente.run = lambda *cmd: ""

    old_press = Nexo.press_dock

    def press_dock(self):
        name, games = self.DOCK[self.dock], self.visible()
        if name == "Añadir":  # cualquier app, aunque no sea un juego
            self.open_finder()
        elif name == "Editar":  # carátula, logo y banner desde SteamGridDB
            if games:
                self.open_art(games[self.sel % len(games)]["nombre"])
        elif name == "Tienda":
            Intent, Uri = java("android.content.Intent"), java("android.net.Uri")
            activity().startActivity(Intent(Intent.ACTION_VIEW, Uri.parse("market://search?q=juegos")))
        else:
            old_press(self)
    Nexo.press_dock = press_dock

    buscador.PANES = ["Aplicaciones instaladas"]
    buscador.programs = lambda: sorted(((n, p) for n, p, _, _ in apps()), key=lambda x: x[0].lower())
    buscador.walk_games = lambda out: None

    def finder_input(self, e, key, button):
        items = self.matches()
        if key == pygame.K_RETURN and items:
            self.cfg.setdefault("apps", []).append(items[self.pick][1])
            app["save"](self.cfg)
            self.reload()
            self.view, self.msg = "home", "Añadido a la biblioteca"
        elif key != pygame.K_TAB:
            old_finder(self, e, key, button)
    old_finder = buscador.Buscador.finder_input
    buscador.Buscador.finder_input = finder_input

    old_art = caratulas.Caratulas.art_input

    def art_input(self, e, key, button):
        if not self.art["key"] and key == pygame.K_RETURN:
            text = clipboard()
            if len(text) == 32 and text.isalnum():
                caratulas.KEY_FILE.write_text(text)
                self.open_art(self.art["name"])
            else:
                self.msg = "Copia primero tu clave de SteamGridDB y toca aquí"
        else:
            old_art(self, e, key, button)
    caratulas.Caratulas.art_input = art_input

    old_draw_art = caratulas.Caratulas.draw_art

    def draw_art(self):
        if self.art["key"]:
            return old_draw_art(self)
        (_, _, panel, fg, accent), _, _, _ = self.theme()
        self.text("Clave de SteamGridDB", 34, fg, (60, 60))
        self.text("En steamgriddb.com: Preferences > API. Cópiala y vuelve aquí.", 22, fg, (60, 140))
        box = pygame.Rect(60, 220, 420, 70)
        pygame.draw.rect(self.screen, accent, box, border_radius=30)
        self.text("Pegar clave", 28, panel, box.center, True)
        self.hit(box, "key", pygame.K_RETURN)
        self.text(self.msg, 20, accent, (60, 320))
    caratulas.Caratulas.draw_art = draw_art

    touch(app, Nexo, ambiente)

def touch(app, Nexo, ambiente):
    """Lienzo de 720 de alto escalado al teléfono, toques, deslizar y botón Atrás."""
    state = {"scale": 1.0, "down": None, "nexo": None, "typing": False}

    def set_screen(self):
        w, h = pygame.display.set_mode((0, 0), pygame.FULLSCREEN).get_size()
        state["scale"], state["nexo"] = h / 720, self
        self.screen = app["opaque_canvas"]((round(w * 720 / h), 720))
    Nexo.set_screen = set_screen

    def show(self):
        window = pygame.display.get_surface()
        pygame.transform.smoothscale(self.screen.convert(window), window.get_size(), window)
        pygame.display.flip()
        typing = self.view in ("finder", "art") or (self.view == "profiles" and self.typing is not None)
        if typing != state["typing"]:
            state["typing"] = typing
            pygame.key.start_text_input() if typing else pygame.key.stop_text_input()
    ambiente.Ambiente.show = show

    real_get, real_pos = pygame.event.get, pygame.mouse.get_pos
    scaled = lambda pos: (int(pos[0] / state["scale"]), int(pos[1] / state["scale"]))
    pygame.mouse.get_pos = lambda: scaled(real_pos())
    Event = pygame.event.Event

    def get(*args, **kwargs):
        out, self = [], state["nexo"]
        for e in real_get(*args, **kwargs):
            if e.type == pygame.KEYDOWN and e.key == pygame.K_AC_BACK:
                key = pygame.K_BACKSPACE if self.view == "home" else pygame.K_ESCAPE
                out.append(Event(pygame.KEYDOWN, key=key, mod=0))
            elif e.type == pygame.MOUSEBUTTONDOWN:
                state["down"] = scaled(e.pos)
            elif e.type == pygame.MOUSEBUTTONUP and state["down"]:
                start, end, state["down"] = state["down"], scaled(e.pos), None
                dx, dy = end[0] - start[0], end[1] - start[1]
                logo = getattr(self, "logo_rect", None)
                if self.view == "home" and logo and logo.collidepoint(start) and abs(dx) + abs(dy) > 30:
                    self.cfg["logos"][self.logo[0]] = [end[0] / self.screen.get_width(), end[1] / 720,
                                                       logo.w / self.screen.get_width()]
                    app["save"](self.cfg)
                elif max(abs(dx), abs(dy)) > 60:  # deslizar
                    delta = dx if abs(dx) > abs(dy) else dy
                    out.append(Event(pygame.MOUSEWHEEL, x=0, y=1 if delta > 0 else -1))
                else:
                    out.append(Event(pygame.MOUSEBUTTONDOWN, pos=start, button=1))
            elif e.type != pygame.MOUSEMOTION:
                out.append(e)
        return out
    pygame.event.get = get

    old_text = Nexo.text

    def text(self, s, size, color, pos, center=False):
        if s.startswith(("Enter/A", "Tab/", "Flechas")):  # ayudas de teclado
            return pygame.Rect(pos, (0, 0))
        return old_text(self, s, size, color, pos, center)
    Nexo.text = text
