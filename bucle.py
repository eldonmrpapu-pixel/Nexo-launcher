"""Audio de YouTube (con yt-dlp) y editor de bucle para la música de cada juego."""
import array, shutil, subprocess, tempfile, threading
from pathlib import Path
import pygame
import ambiente

def youtube_audio(url):
    """Devuelve (datos, extensión). Necesita yt-dlp y ffmpeg."""
    if not (shutil.which("yt-dlp") and shutil.which("ffmpeg")):
        raise ValueError("instala las herramientas: sudo apt install yt-dlp ffmpeg")
    with tempfile.TemporaryDirectory() as tmp:
        cmd = ["yt-dlp", "-x", "--audio-format", "vorbis", "--no-playlist", "--max-filesize", "80M",
               "-o", f"{tmp}/audio.%(ext)s", "--", url]
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        except subprocess.TimeoutExpired:
            raise ValueError("la descarga tardó demasiado")
        out = Path(tmp) / "audio.ogg"
        if not out.is_file():
            log = ambiente.BASE / "descarga.log"
            log.write_text(result.stderr)
            print(result.stderr)
            lines = result.stderr.strip().splitlines()
            raise ValueError(lines[-1][:90] if lines else "yt-dlp no descargó nada")
        return out.read_bytes(), ".ogg"

def cut(sound, start, end):
    """Recorta un sonido entre dos segundos."""
    freq, size, channels = pygame.mixer.get_init()
    frame = abs(size) // 8 * channels
    a, b = int(start * freq) * frame, int(end * freq) * frame
    part = sound.get_raw()[a:b]
    return pygame.mixer.Sound(buffer=part) if part else sound

class Bucle:
    def open_loop(self, name):
        path = ambiente.song_path(name)
        if not path:
            self.msg = "Primero guarda la música de este juego"
            return
        self.view, self.msg, self.field = "loop", "", 0
        self.loop = {"name": name, "sound": None, "peaks": [], "points": None, "error": ""}
        loop, saved = self.loop, self.cfg.get("bucles", {}).get(name.replace("/", "_"))

        def work():
            try:
                sound = pygame.mixer.Sound(path)
                length = sound.get_length()
                samples = array.array("h", sound.get_raw())
                step = max(1, len(samples) // 300)
                loop["peaks"] = [max(map(abs, samples[i:i + step:40] or [0])) / 32768
                                 for i in range(0, len(samples), step)]
                loop["points"] = [min(saved[0], length), min(saved[1], length)] if saved else [0.0, length]
                loop["length"], loop["sound"] = length, sound
            except (pygame.error, OSError, ValueError) as err:
                loop["error"] = f"No se pudo abrir el audio: {err}"
        threading.Thread(target=work, daemon=True).start()

    def draw_loop(self):
        (_, _, panel, fg, accent), _, _, _ = self.theme()
        w, h = self.screen.get_size()
        loop = self.loop
        self.text(f"Bucle de {loop['name']}"[:50], 36, fg, (60, 30))
        if not loop["sound"]:
            self.text(loop["error"] or "Cargando audio…", 24, fg, (60, 120))
            return
        start, end = loop["points"]
        area = pygame.Rect(60, 110, w - 120, 200)
        pygame.draw.rect(self.screen, panel, area, border_radius=18)
        for i, peak in enumerate(loop["peaks"]):
            x = area.x + 10 + i * (area.w - 20) // len(loop["peaks"])
            inside = start <= i / len(loop["peaks"]) * loop["length"] <= end
            half = max(1, int(peak * 90))
            pygame.draw.line(self.screen, accent if inside else fg, (x, area.centery - half), (x, area.centery + half), 2)
        for i, (label, value) in enumerate((("Inicio del bucle", start), ("Fin del bucle", end))):
            box = pygame.Rect(60, 340 + i * 70, 460, 52)
            self.hit(box, "loop", i)
            pygame.draw.rect(self.screen, panel, box, border_radius=18)
            self.text(f"{label}:  ‹ {int(value // 60)}:{value % 60:04.1f} ›", 24, fg, (box.x + 20, box.y + 12))
            if i == self.field:
                self.focus(box, 18, accent)
        self.text(self.msg or f"Duración total: {loop['length']:.1f} s", 20, accent, (60, h - 85))
        self.text("Izq/Der 1 s (Mayús 0,1 s)   Arriba/Abajo cambiar   Espacio probar unión   Enter guardar   Esc volver",
                  16, fg, (60, h - 45))

    def loop_input(self, e, key):
        loop = self.loop
        if not loop["sound"]:
            return
        points, length = loop["points"], loop["length"]
        if key in (pygame.K_UP, pygame.K_DOWN):
            self.field = 1 - self.field
        elif key in (pygame.K_LEFT, pygame.K_RIGHT):
            step = (0.1 if e.mod & pygame.KMOD_SHIFT else 1.0) * (1 if key == pygame.K_RIGHT else -1)
            low, high = (0, points[1] - 1) if self.field == 0 else (points[0] + 1, length)
            points[self.field] = max(low, min(high, points[self.field] + step))
            self.msg = ""
        elif key == pygame.K_SPACE:  # los últimos 3 s seguidos de los primeros 3 s
            if loop.get("preview"):
                loop["preview"].stop()
            tail = cut(loop["sound"], max(points[0], points[1] - 3), points[1])
            head = cut(loop["sound"], points[0], min(points[1], points[0] + 3))
            channel = loop["preview"] = tail.play()
            if channel:
                channel.queue(head)
            self.msg = "Escuchando el salto del final al principio"
        elif key == pygame.K_RETURN:
            self.cfg.setdefault("bucles", {})[loop["name"].replace("/", "_")] = points
            self.save_config(self.cfg)
            self.songs, self.current, self.wanted = {}, "", ""
            if self.channel:
                self.channel.stop()
                self.channel = None
            self.view, self.msg = "home", "Bucle guardado"
