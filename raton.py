"""Uso de todas las pantallas con el ratón."""
import pygame

class Raton:
    hits, hotspots = [], []

    def hit(self, rect, action, index=None):
        self.hits.append((pygame.Rect(rect), action, index))

    def press(self, key):
        self.menu_input(pygame.event.Event(pygame.KEYDOWN, key=key, mod=0, button=None))

    def end_frame(self):
        """Se llama antes de mostrar cada cuadro."""
        if self.view != "home":
            fg, accent = self.theme()[0][3], self.theme()[0][4]
            w = self.screen.get_width()
            buttons = [("Volver", pygame.K_ESCAPE)]
            if self.view == "form":
                buttons.append(("Guardar", pygame.K_RETURN))
            if self.view == "loop":
                buttons += [("Guardar", pygame.K_RETURN), ("Probar", pygame.K_SPACE)]
            for i, (label, key) in enumerate(buttons):
                box = pygame.Rect(w - 150 - i * 140, 8, 128, 34)
                pygame.draw.rect(self.screen, accent, box, 2, border_radius=14)
                self.text(label, 18, fg, box.center, True)
                self.hit(box, "key", key)
        self.hotspots, self.hits = self.hits, []

    def mouse(self, e):
        """Devuelve True si el clic o la rueda ya se atendieron."""
        home = self.view == "home"
        if home and self.moving and (e.type == pygame.MOUSEWHEEL or getattr(e, "button", 0) == 1):
            return False  # el logo seleccionado recibe la rueda y el clic
        if e.type == pygame.MOUSEWHEEL:
            if home and self.logo_rect and self.logo_rect.collidepoint(pygame.mouse.get_pos()):
                return False
            if home:
                self.action("left" if e.y > 0 else "right")
            else:
                self.press(pygame.K_UP if e.y > 0 else pygame.K_DOWN)
            return True
        if e.type != pygame.MOUSEBUTTONDOWN or e.button not in (1, 3):
            return False
        if e.button == 3:
            if home:
                self.action("back")
            else:
                self.press(pygame.K_ESCAPE)
            return True
        if home and (self.menu is not None or (self.logo_rect and self.logo_rect.collidepoint(e.pos))):
            return False
        for rect, action, index in reversed(self.hotspots):
            if rect.collidepoint(e.pos):
                self.click(rect, action, index, e.pos)
                return True
        return not home

    def click(self, rect, action, index, pos):
        side = pygame.K_LEFT if pos[0] < rect.centerx else pygame.K_RIGHT
        if action == "profile":
            if index == "+":
                self.open_profiles()
                self.pick, self.typing = len(self.profiles()), ""
            elif index != self.profile:
                self.use_profile(index)
                self.sound("elegir")
        elif action == "key":
            self.press(index)
        elif action == "game":  # un clic selecciona, otro abre
            if self.sel == index and self.dock is None:
                self.action("play")
            else:
                self.sel, self.dock = index, None
                self.sound("mover")
        elif action == "pick":
            self.pick = index
            self.press(pygame.K_RETURN)
        elif action == "field":
            self.field = index
        elif action == "form":  # botones de imágenes y de buscador
            self.field = index
            self.press(pygame.K_RETURN)
        elif action == "row":  # filas de la pantalla de consola
            self.field = index
            name, label = self.console_rows()[index]
            if name in ("consola", "emulador") or label == "Núcleo":
                self.press(side)
            elif name in ("ok", "instalar"):
                self.press(pygame.K_RETURN)
        elif action == "remove":
            self.pick = index
            self.press(pygame.K_DELETE)
        elif action == "panel":
            self.pick = index
            self.press(side if self.PANEL[index] == "Volumen" else pygame.K_RETURN)
        elif action == "loop":
            self.field = index
            self.press(side)
        elif action == "pane":
            if self.view == "themes":
                self.pane, self.pick = index, 0
            elif self.view == "finder":
                self.finder["pane"], self.pick = index, 0
            elif self.view == "art" and self.art["id"]:
                self.art["pane"], self.pick = index, 0
                self.load_pane()
