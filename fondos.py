"""Wallpapers ilustrados e iconos de Nexo, dibujados por código."""
import math, random
import pygame

# nombre: cielo arriba, cielo abajo, panel, acento, escena, color de la escena
W = {
    "noche": ("#0b1030", "#3a3f7a", "#1b2150", "#ffc857", "montes", "#2b2f66"),
    "amanecer": ("#3b2a63", "#ffb07c", "#3a2757", "#ffd27a", "montes", "#8a4f7d"),
    "atardecer": ("#2d1b4e", "#ff6f61", "#3b1f4a", "#ffb347", "mar", "#5a2a63"),
    "playa": ("#1673b8", "#9fe3ee", "#10405c", "#ffe08a", "playa", "#17a3b8"),
    "bosque": ("#0d2b33", "#6fb89a", "#12352f", "#b7f27c", "pinos", "#1f5a48"),
    "desierto": ("#6a3b6e", "#f6b26b", "#4a2a3f", "#ffd166", "dunas", "#d9804a"),
    "aurora": ("#030b1c", "#123a4a", "#0d2236", "#5dffc2", "aurora", "#0a1a2a"),
    "nevado": ("#27476e", "#b9d7ee", "#1c3354", "#8fe3ff", "nieve", "#6d8fb8"),
    "colinas": ("#2f7fc4", "#cdeefa", "#1d4a3a", "#ffe45e", "colinas", "#4f9d58"),
    "ciudad": ("#140c2e", "#7a3b7d", "#22143d", "#ff7ac6", "ciudad", "#1a1033"),
    "océano": ("#04263f", "#0f7c91", "#08334a", "#64f0ff", "olas", "#0b5a73"),
    "galaxia": ("#05030f", "#2a1656", "#1a1238", "#b39dff", "estrellas", "#3b2373"),
    "ondas": ("#1b1464", "#c2338a", "#2a1b5e", "#ffcf5c", "olas", "#5b2a9d"),
    "burbujas": ("#123c4a", "#2bb3a3", "#143f4c", "#fff275", "burbujas", "#8ff5e3"),
    "neon": ("#07010f", "#2a0a45", "#190a30", "#ff2bd6", "rejilla", "#00e5ff"),
    "sakura": ("#5b3a6e", "#ffc1d6", "#4a2a50", "#ffd1e3", "sakura", "#8d4f78"),
}
ICONS = {"Nexo": ("#12c2e9", "#6a3df0"), "Mando": ("#7a56ff", "#221454"), "Cohete": ("#ff7a59", "#8a1c5c"),
         "Estrella": ("#ffd452", "#f2793a"), "Montaña": ("#56ccf2", "#1b4f8a"), "Gema": ("#43e97b", "#0b6e69"),
         "Gato": ("#ff8fb1", "#7b3fa0"), "Rayo": ("#3a3d55", "#0d0e16")}

def themes():
    """Paleta de cada wallpaper, en el formato de temas de nexo.py."""
    return {n: [v[0], v[1], v[2], "#ffffff", v[3], "18", "nada", "S"] for n, v in W.items()}

def mix(a, b, t):
    return pygame.Color(a).lerp(pygame.Color(b), max(0, min(1, t)))

def gradient(w, h, top, bottom):
    two = pygame.Surface((1, 2), 0, 24)
    two.set_at((0, 0), pygame.Color(top))
    two.set_at((0, 1), pygame.Color(bottom))
    return pygame.transform.smoothscale(two, (w, h))

def glow(s, x, y, r, color, alpha=150):
    light = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
    c = pygame.Color(color)
    for i in range(r, 0, -max(1, r // 30)):
        pygame.draw.circle(light, (c.r, c.g, c.b, int(alpha * (1 - i / r))), (r, r), i)
    s.blit(light, (x - r, y - r))

def ridge(s, base, rough, color, rng, snow=False):
    """Cordillera dentada entre los dos bordes."""
    w, h = s.get_size()
    xs = [i * w // 8 for i in range(9)]
    pts = [(x, int(h * (base + (rough if i % 2 else -rough) * rng.uniform(.4, 1)))) for i, x in enumerate(xs)]
    pygame.draw.polygon(s, color, pts + [(w, h), (0, h)])
    if snow:
        for i in range(2, 8, 2):
            x, y = pts[i]
            pygame.draw.polygon(s, (240, 247, 255), [(x, y), (x - w // 28, y + h // 14), (x - w // 80, y + h // 18),
                                                    (x + w // 70, y + h // 13), (x + w // 28, y + h // 15)])

def paint(name, w, h):
    top, bottom, _, accent, scene, color = W[name]
    rng = random.Random(name)  # siempre el mismo dibujo
    big = (max(w, 640), max(h, 360))
    W_, H = big
    s = gradient(W_, H, top, bottom).convert(32) if pygame.display.get_surface() else gradient(W_, H, top, bottom)
    d = pygame.draw

    def stars(n, limit):
        for _ in range(n):
            d.circle(s, mix(top, "#ffffff", rng.uniform(.4, 1)), (rng.randrange(W_), rng.randrange(int(H * limit))), rng.choice((1, 1, 2)))

    def sun(x, y, r, c="#fff3c4"):
        glow(s, int(W_ * x), int(H * y), int(H * r * 3.5), c, 130)
        d.circle(s, pygame.Color(c), (int(W_ * x), int(H * y)), int(H * r))

    if scene in ("montes", "nieve"):
        if name == "noche":
            stars(120, .5)
        sun(.76, .24, .07)
        for i, base in enumerate((.56, .68, .82)):
            ridge(s, base, .13 - i * .03, mix(mix(color, bottom, .45), "#070a18", i * .38), rng, scene == "nieve" and i == 0)
    elif scene in ("mar", "playa"):
        sun(.68, .5 if scene == "mar" else .2, .09, "#ffe29a")
        sea = int(H * .6)
        s.blit(gradient(W_, H - sea, color, mix(color, "#08081c", .65)), (0, sea))
        for _ in range(90):
            y = rng.randrange(sea + 4, H)
            x = int(W_ * .68 + rng.uniform(-1, 1) * (20 + (y - sea) * .5)) if rng.random() < .6 else rng.randrange(W_)
            d.line(s, mix(color, "#ffe9b0", rng.uniform(.3, .8)), (x, y), (x + rng.randrange(8, 40), y), 2)
        if scene == "playa":
            d.ellipse(s, pygame.Color("#f2d59b"), (-W_ // 3, int(H * .8), int(W_ * 1.1), H // 2))
            d.line(s, pygame.Color("#6b4a2f"), (W_ * .14, H * .92), (W_ * .18, H * .46), max(4, W_ // 110))
            for dx, dy in ((-.1, .04), (-.07, -.08), (.03, -.1), (.1, -.02), (.08, .08)):
                d.polygon(s, pygame.Color("#1f7a4d"), [(W_ * .18, H * .46), (W_ * (.18 + dx * .6), H * (.46 + dy - .03)),
                                                        (W_ * (.18 + dx), H * (.46 + dy + .03))])
    elif scene == "pinos":
        sun(.3, .24, .06, "#eaffd0")
        for i, base in enumerate((.62, .76, .92)):
            tone = mix(mix(color, bottom, .5), "#041510", i * .45)
            d.rect(s, tone, (0, int(H * base), W_, H))
            x = -20
            while x < W_ + 20:
                tall = H * rng.uniform(.1, .2) * (1 + i * .3)
                half = tall * .28
                d.polygon(s, tone, [(x, H * base - tall), (x - half, H * base + 4), (x + half, H * base + 4)])
                x += rng.randrange(14, 34)
    elif scene in ("dunas", "colinas"):
        sun(.74, .26, .08)
        for i, base in enumerate((.6, .72, .86)):
            tone = mix(color, bottom, .35) if i == 0 else mix(color, "#24140f" if scene == "dunas" else "#0d2a1a", i * .28)
            phase = rng.uniform(0, 6)
            pts = [(x, H * base + math.sin(x / W_ * (5 + i * 2) + phase) * H * .07) for x in range(0, W_ + 8, 8)]
            d.polygon(s, tone, pts + [(W_, H), (0, H)])
        if scene == "colinas":
            for x, y in ((.2, .18), (.45, .1), (.55, .25)):
                for k in range(4):
                    d.circle(s, (250, 253, 255), (int(W_ * x) + k * H // 18, int(H * y) - (k in (1, 2)) * H // 40), H // 24)
    elif scene == "aurora":
        stars(150, .75)
        layer = pygame.Surface(big, pygame.SRCALPHA)
        for band, c in enumerate(("#3dffb0", "#3fd0ff", "#a678ff")):
            for x in range(0, W_, 6):
                y = H * (.18 + band * .09) + math.sin(x / W_ * 7 + band * 2) * H * .09
                for k in range(12):
                    tone = pygame.Color(c)
                    d.rect(layer, (tone.r, tone.g, tone.b, int(46 * (1 - k / 12))), (x, int(y + k * H * .02), 6, int(H * .025)))
        s.blit(layer, (0, 0))
        ridge(s, .84, .1, pygame.Color(color), rng)
    elif scene == "ciudad":
        stars(70, .4)
        sun(.2, .2, .05, "#ffd9f4")
        for i, base in enumerate((.55, .7)):
            x = 0
            while x < W_:
                bw, bh = rng.randrange(W_ // 24, W_ // 11), int(H * rng.uniform(.12, .36))
                d.rect(s, mix(mix(color, bottom, .4), "#0a0618", i), (x, int(H * base) - bh + i * 20, bw, H))
                for wy in range(int(H * base) - bh + 10, int(H * base), 16):
                    for wx in range(x + 7, x + bw - 6, 12):
                        if rng.random() < .25:
                            d.rect(s, pygame.Color(rng.choice(("#ffd166", "#7ee8fa", "#ff9ecd"))), (wx, wy + i * 20, 4, 6))
                x += bw + 3
    elif scene == "olas":
        sun(.8, .2, .06)
        for i in range(6):
            base = H * (.4 + i * .11)
            pts = [(x, base + math.sin(x / W_ * 9 + i * 1.3) * H * .05) for x in range(0, W_ + 8, 8)]
            d.polygon(s, mix(mix(color, accent, .25 - i * .05), "#060818", i * .14), pts + [(W_, H), (0, H)])
    elif scene == "estrellas":
        for _ in range(9):
            glow(s, rng.randrange(W_), rng.randrange(H), rng.randrange(H // 6, H // 2), rng.choice((color, "#1d6f8a", "#8a2a7d")), 90)
        stars(320, 1)
        sun(.8, .3, .09, "#d7c6ff")
        d.ellipse(s, pygame.Color(accent), (W_ * .8 - H * .17, H * .27, H * .34, H * .07), 3)
    elif scene in ("burbujas", "sakura"):
        for _ in range(28):
            glow(s, rng.randrange(W_), rng.randrange(H), rng.randrange(H // 20, H // 6), color if scene == "burbujas" else "#ffffff", 120)
        if scene == "sakura":
            d.line(s, pygame.Color("#3d2233"), (W_, H * .12), (W_ * .6, H * .28), max(5, W_ // 90))
            for _ in range(130):
                x = rng.uniform(.6, 1) * W_
                y = H * (.28 - (x / W_ - .6) * .4) + rng.gauss(0, H * .06)
                d.circle(s, mix("#ffb3cf", "#ffffff", rng.random() * .6), (int(x), int(y)), rng.randrange(3, 8))
            for _ in range(60):
                d.ellipse(s, pygame.Color("#ffc4da"), (rng.randrange(W_), rng.randrange(H), 9, 5))
    else:  # rejilla neón
        sun(.5, .42, .18, "#ff5fa8")
        s.blit(gradient(W_, H - int(H * .6), "#16002b", "#050008"), (0, int(H * .6)))
        line = pygame.Color(color)
        for i in range(1, 9):
            y = H * .6 + H * .4 * (i / 8) ** 2
            d.line(s, line, (0, y), (W_, y), 2)
        for i in range(-10, 11):
            d.line(s, line, (W_ / 2 + i * W_ * .03, H * .6), (W_ / 2 + i * W_ * .16, H), 2)
    # sombra suave arriba y abajo para que las letras blancas se lean siempre
    shade = pygame.Surface((1, 100), pygame.SRCALPHA)
    for y in range(100):
        shade.set_at((0, y), (6, 6, 16, int(max(0, (22 - y) / 22) * 90 + max(0, (y - 40) / 60) * 150)))
    s.blit(pygame.transform.scale(shade, big), (0, 0))
    return s if big == (w, h) else pygame.transform.smoothscale(s, (w, h))

def icon(name, size):
    a, b = ICONS.get(name, ICONS["Nexo"])
    s = pygame.Surface((512, 512), pygame.SRCALPHA)
    d, white, gold = pygame.draw, (255, 255, 255), (255, 205, 80)
    s.blit(gradient(512, 512, a, b), (0, 0))
    if name in ("Mando",):
        d.rect(s, white, (70, 170, 372, 170), border_radius=85)
        for x in (130, 382):
            d.circle(s, white, (x, 320), 72)
        d.rect(s, pygame.Color(b), (130, 238, 100, 32), border_radius=8)
        d.rect(s, pygame.Color(b), (164, 204, 32, 100), border_radius=8)
        for p, c in (((340, 224), b), ((376, 254), a), ((340, 286), b), ((304, 254), b)):
            d.circle(s, pygame.Color(c), p, 19)
    elif name == "Cohete":
        d.ellipse(s, white, (186, 60, 140, 310))
        d.polygon(s, gold, [(196, 270), (120, 380), (212, 350)])
        d.polygon(s, gold, [(316, 270), (392, 380), (300, 350)])
        d.circle(s, pygame.Color(b), (256, 180), 42)
        d.polygon(s, gold, [(216, 372), (256, 470), (296, 372)])
    elif name == "Estrella":
        d.polygon(s, white, [(256 + math.sin(i * math.pi / 5) * (200 if i % 2 == 0 else 88),
                              270 - math.cos(i * math.pi / 5) * (200 if i % 2 == 0 else 88)) for i in range(10)])
    elif name == "Montaña":
        d.circle(s, gold, (366, 150), 54)
        d.polygon(s, white, [(40, 410), (206, 150), (372, 410)])
        d.polygon(s, pygame.Color("#cfe9ff"), [(210, 410), (340, 222), (472, 410)])
        d.polygon(s, pygame.Color(b), [(160, 222), (206, 150), (252, 222), (228, 210), (206, 236), (184, 210)])
    elif name == "Gema":
        d.polygon(s, white, [(150, 120), (362, 120), (450, 220), (256, 420), (62, 220)])
        for p in ((150, 120), (256, 120), (362, 120)):
            d.line(s, pygame.Color(a), p, (256, 420), 9)
        d.line(s, pygame.Color(a), (62, 220), (450, 220), 9)
    elif name == "Gato":
        d.polygon(s, white, [(96, 110), (206, 190), (112, 280)])
        d.polygon(s, white, [(416, 110), (306, 190), (400, 280)])
        d.ellipse(s, white, (96, 160, 320, 260))
        for x in (192, 320):
            d.ellipse(s, pygame.Color(b), (x - 22, 250, 44, 60))
        d.polygon(s, pygame.Color(a), [(236, 330), (276, 330), (256, 354)])
    elif name == "Rayo":
        d.polygon(s, gold, [(292, 50), (130, 290), (244, 290), (208, 462), (384, 214), (268, 214)])
    else:  # Nexo: tres nodos unidos formando una N
        pts = [(140, 370), (140, 150), (372, 362), (372, 142)]
        for p, q in zip(pts, pts[1:]):
            d.line(s, white, p, q, 50)
        for i, p in enumerate(pts):
            d.circle(s, white, p, 48)
            d.circle(s, gold if i in (0, 3) else pygame.Color(b), p, 24)
    mask = pygame.Surface((512, 512), pygame.SRCALPHA)
    d.rect(mask, white, (0, 0, 512, 512), border_radius=116)
    s.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    return pygame.transform.smoothscale(s, (size, size))
