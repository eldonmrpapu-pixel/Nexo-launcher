"""Pantallas de temas, edición y selección de consola."""
import pygame
import fondos

G = {}  # globales de nexo.py
MAKERS = [("Nintendo", ["NES", "SNES", "Nintendo 64", "GameCube", "Game Boy", "Game Boy Color", "Game Boy Advance", "Nintendo DS"]),
          ("Sony", ["PlayStation", "PSP"]),
          ("Sega", ["Master System", "Mega Drive", "Game Gear", "Sega Saturn", "Dreamcast"]),
          ("Otras", ["Atari 2600", "TurboGrafx-16", "Arcade", "Otra"])]
ORDER = [c for _, names in MAKERS for c in names]
WHITE = (255, 255, 255)

class Vistas:
    def card(self, rect, color, alpha=255, radius=18):
        key = ("card", rect.size, str(color), alpha, radius)
        if key not in self.cache:
            layer = self.cache[key] = pygame.Surface(rect.size, pygame.SRCALPHA)
            c = pygame.Color(color)
            pygame.draw.rect(layer, (c.r, c.g, c.b, alpha), layer.get_rect(), border_radius=radius)
        self.screen.blit(self.cache[key], rect)

    def segmented(self, names, active, y):
        """Pestañas en forma de píldora, centradas."""
        (_, _, panel, fg, accent), _, _, _ = self.theme()
        width = 180
        left = (self.screen.get_width() - width * len(names)) // 2
        self.card(pygame.Rect(left - 6, y - 6, width * len(names) + 12, 52), panel, 235, 26)
        for i, name in enumerate(names):
            box = pygame.Rect(left + i * width, y, width, 40)
            if i == active:
                pygame.draw.rect(self.screen, accent, box, border_radius=20)
            self.text(name, 22, panel if i == active else fg, box.center, True)
            self.hit(box, "pane", i)

    def draw_themes(self):
        (_, _, panel, fg, accent), _, _, _ = self.theme()
        w, h = self.screen.get_size()
        self.segmented(G["PANES"], self.pane, 26)
        items = self.pane_items()
        cols, rows = (4, 4) if self.pane else (6, 4)
        area = pygame.Rect(40, 90, w - 80, h - 140)
        self.card(area, panel, 90, 26)
        cw, ch = (area.w - 20) // cols, (area.h - 20) // rows
        first = max(0, self.pick // cols - rows + 1)
        for i, name in enumerate(items):
            row = i // cols - first
            if not 0 <= row < rows:
                continue
            box = pygame.Rect(area.x + 18 + i % cols * cw, area.y + 16 + row * ch, cw - 16, ch - 14)
            art = pygame.Rect(box.x, box.y, box.w, box.h - 28)
            self.hit(box, "pick", i)
            if self.pane == 2:
                self.card(art, panel, 220)
                key = ("app-icon", name, art.h)
                if key not in self.cache:
                    self.cache[key] = fondos.icon(name, art.h - 14)
                self.screen.blit(self.cache[key], self.cache[key].get_rect(center=art.center))
                current = name == self.cfg["icono"]
            elif self.pane:
                self.card(art, self.theme()[0][0])
                self.mockup(G["LAYOUTS"][name], art.inflate(-16, -14), fg, accent)
                current = name == self.cfg["diseno"]
            elif name in fondos.W:
                key = ("wall", name, art.size)
                if key not in self.cache:
                    thumb = fondos.paint(name, *art.size).convert_alpha()
                    mask = pygame.Surface(art.size, pygame.SRCALPHA)
                    pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(), border_radius=18)
                    thumb.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
                    self.cache[key] = thumb
                self.screen.blit(self.cache[key], art)
                current = name == self.cfg["tema"]
            elif name in self.themes:
                (bg, bg2, tpanel, tfg, tacc), _, _, _ = self.theme(name)
                self.card(art, bg)
                self.card(pygame.Rect(art.x, art.centery, art.w, art.h - art.h // 2), bg2)
                side = art.h // 3
                for k in range(3):
                    tile = pygame.Rect(art.x + 14 + k * (side + 8), art.centery - side // 2, side, side)
                    pygame.draw.rect(self.screen, tacc if k == 0 else tpanel, tile, border_radius=side // 4)
                    pygame.draw.circle(self.screen, tfg, (art.x + 18 + k * 12, art.bottom - 10), 3)
                current = name == self.cfg["tema"]
            else:
                self.card(art, panel)
                self.text("+", art.h // 2, accent, art.center, True)
                current = False
            if current:
                pygame.draw.circle(self.screen, accent, (art.right - 16, art.y + 16), 10)
                pygame.draw.lines(self.screen, panel, False, [(art.right - 21, art.y + 16), (art.right - 17, art.y + 20), (art.right - 11, art.y + 12)], 3)
            self.text(name.lstrip("+ ")[:16].capitalize(), 17, accent if i == self.pick else fg, (art.centerx, art.bottom + 14), True)
            if i == self.pick:
                self.focus(art, 18, accent)
        self.text(self.msg or self.broken or "Tab/RB cambiar pestaña   Enter/A aplicar   Esc/B volver", 16, fg, (w // 2, h - 26), True)

    def mockup(self, layout, box, fg, accent):
        """Miniatura de cómo queda un diseño."""
        mode, scale, pos, dock, _ = layout
        u = max(6, box.h // 4)
        def block(x, y, bw, bh, active=False):
            pygame.draw.rect(self.screen, accent if active else fg, (x, y, bw, bh), border_radius=min(bw, bh) // 4)
        if mode in ("fila", "carrusel"):
            y = box.y + {"alto": 4, "medio": u, "bajo": int(1.7 * u)}[pos]
            side = int(u * min(1.35, scale))
            for i in range(4):
                extra = 6 if mode == "carrusel" and i == 1 else 0
                block(box.x + 12 + i * (side + 9), y - extra // 2, side + extra, side + extra, i == 1)
        elif mode == "grid":
            side = min((box.w - 24) // pos - 4, u)
            for i in range(pos * 2):
                block(box.x + 12 + i % pos * (side + 4), box.y + 4 + i // pos * (side + 4), side, side, i == 0)
        else:
            x = box.x + 10 if pos == "izq" else box.right - box.w // 3 - 10
            for i in range(3):
                block(x, box.y + 4 + i * u, box.w // 3 if mode == "lista" else u - 3, u - 5, i == 0)
        for i in range(5):
            if dock in ("abajo", "arriba"):
                block(box.centerx - 36 + i * 16, box.bottom - 7 if dock == "abajo" else box.y - 4, 8, 8)
            else:
                block(box.x - 3 if dock == "izq" else box.right - 5, box.y + 4 + i * 13, 8, 8)

    def draw_form(self):
        (_, _, panel, fg, accent), _, _, _ = self.theme()
        w, h = self.screen.get_size()
        name = self.editing or self.form["Nombre"].strip()
        self.text(("Editar " + self.editing) if self.editing else "Añadir juego", 36, fg, (50, 30))
        side = pygame.Rect(50, 95, 260, h - 150)
        self.card(side, panel, 210, 26)
        for suffix, label, rect in (("", "Portada", pygame.Rect(90, 115, 180, 180)),
                                    (".logo", "Logo", pygame.Rect(75, 335, 210, 90)),
                                    (".banner", "Banner", pygame.Rect(75, 465, 210, max(60, h - 545)))):
            key = ("prev", name, suffix, rect.size)
            if key not in self.cache:
                img = G["find_image"]({"nombre": name.replace("/", "_") + suffix})[0] if name else None
                if img:
                    k = min(rect.w / img.get_width(), rect.h / img.get_height())
                    img = pygame.transform.smoothscale(img, (max(1, int(img.get_width() * k)), max(1, int(img.get_height() * k))))
                self.cache[key] = img
            if self.cache[key]:
                self.screen.blit(self.cache[key], self.cache[key].get_rect(center=rect.center))
            else:
                pygame.draw.rect(self.screen, fg, rect, 1, border_radius=18)
                self.text("Sin " + label.lower(), 16, fg, rect.center, True)
        for i, (key, value) in enumerate(self.form.items()):
            box = pygame.Rect(335, 95 + i * 62, w - 385, 52)
            self.card(box, panel, 235, 16)
            self.text(key, 18, accent, (box.x + 18, box.y + 14))
            self.text(value[-(box.w - 160) // 11:], 20, fg, (box.x + 130, box.y + 13))
            self.hit(box, "field", i)
            if i == self.field:
                self.focus(box, 16, accent)
        half = (w - 385 - 14) // 2
        for i, label in enumerate(("Buscar imágenes (F2)", "Buscar juego (F3)")):
            box = pygame.Rect(335 + i * (half + 14), 95 + len(self.form) * 62 + 8, half, 50)
            self.card(box, accent, 255, 25)
            self.text(label, 20, panel, box.center, True)
            self.hit(box, "form", len(self.form) + i)
            if self.field == len(self.form) + i:
                self.focus(box, 25, accent)
        self.text(self.msg[:80] or "Arrastra archivos al campo marcado · F4: bucle de música", 17, accent, (335, 95 + len(self.form) * 62 + 72))
        self.text("Tab/flechas cambiar campo   Enter guardar   Esc cancelar", 16, fg, (50, h - 34))

    def picker_rows(self):
        return [(maker, [c for c in names if c in G["CONSOLES"]]) for maker, names in MAKERS]

    def draw_picker(self):
        (_, _, panel, fg, accent), _, _, _ = self.theme()
        w, h = self.screen.get_size()
        self.text("¿Qué consola vas a añadir?", 32, fg, (40, 18))
        height = (h - 100) // 4
        size = min(height - 16, (w - 230) // 8 - 10)
        index = 0
        for row, (maker, names) in enumerate(self.picker_rows()):
            y = 62 + row * height
            self.card(pygame.Rect(30, y, w - 60, height - 8), panel, 170, 24)
            self.text(maker, 24, accent, (50, y + (height - 8) // 2 - 14))
            for col, name in enumerate(names):
                rect = pygame.Rect(180 + col * (size + 10), y + (height - 8 - size) // 2, size, size)
                short = {"Game Boy Color": "GB Color", "Game Boy Advance": "GB Advance", "TurboGrafx-16": "Turbo-16",
                         "Master System": "Master S.", "Nintendo 64": "N64"}.get(name, name)
                self.draw_card({"nombre": short, "consola": name}, rect)
                self.hit(rect, "pick", index)
                if index == self.pick:
                    self.focus(rect, int(size * .22), accent)
                index += 1
        self.text("Flechas elegir   Enter/A añadir   Esc/B volver", 16, fg, (w // 2, h - 20), True)

    def picker_input(self, key, button):
        rows = [names for _, names in self.picker_rows()]
        flat = [c for names in rows for c in names]
        row, start = 0, 0
        while self.pick >= start + len(rows[row]):
            start, row = start + len(rows[row]), row + 1
        side = (key == pygame.K_RIGHT or button == pygame.CONTROLLER_BUTTON_DPAD_RIGHT) - (
            key == pygame.K_LEFT or button == pygame.CONTROLLER_BUTTON_DPAD_LEFT)
        down = (key == pygame.K_DOWN or button == pygame.CONTROLLER_BUTTON_DPAD_DOWN) - (
            key == pygame.K_UP or button == pygame.CONTROLLER_BUTTON_DPAD_UP)
        if down:
            target = (row + down) % len(rows)
            self.pick = sum(map(len, rows[:target])) + min(self.pick - start, len(rows[target]) - 1)
        elif side:
            self.pick = (self.pick + side) % len(flat)
        elif key == pygame.K_RETURN or button == pygame.CONTROLLER_BUTTON_A:
            name, data = flat[self.pick], G["CONSOLES"]
            self.edit_console(len(self.cfg["roms"]))
            self.data.update(consola=name, ext=data[name][0], carpeta=str(G["Path"].home() / "Juegos/retro" / name))
            self.pick_core()
