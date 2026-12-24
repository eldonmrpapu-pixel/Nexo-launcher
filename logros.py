"""Logros de RetroAchievements para Nexo."""
import json, os, re, urllib.error, urllib.parse, urllib.request
from pathlib import Path

BASE = Path.home() / ".config/nexo"
ACCOUNTS = BASE / "cuentas.json"   # Nexo solo lo lee; aquí van tus claves
TEMPLATE = {"ra_usuario": "", "ra_clave_web": "", "ra_ids": {}}
RA = "https://retroachievements.org/API/"

def fetch(url, **params):
    req = urllib.request.Request(url + "?" + urllib.parse.urlencode(params), headers={"User-Agent": "Nexo/1.0"})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.load(r)

def accounts():
    if not ACCOUNTS.exists():
        BASE.mkdir(parents=True, exist_ok=True)
        ACCOUNTS.write_text(json.dumps(TEMPLATE, indent=2))
        ACCOUNTS.chmod(0o600)
    return dict(TEMPLATE, **json.loads(ACCOUNTS.read_text()))

def plain(name):
    return re.sub(r"[^a-z0-9]", "", re.sub(r"[\(\[].*?[\)\]]", "", name.lower()))

def from_retro(acc, name):
    auth = {"u": acc["ra_usuario"], "y": acc["ra_clave_web"]}
    game_id = acc["ra_ids"].get(name)
    if not game_id:
        played = fetch(RA + "API_GetUserCompletionProgress.php", c=500, **auth)["Results"]
        game_id = next((g["GameID"] for g in played if plain(g["Title"]) == plain(name)), None)
    if not game_id:
        raise ValueError("No lo encontré en tus juegos de RA. Juega una vez o añade su ID en ra_ids")
    data = fetch(RA + "API_GetGameInfoAndUserProgress.php", g=game_id, **auth)
    return [{"nombre": a["Title"], "desc": a.get("Description", ""), "ok": bool(a.get("DateEarned"))}
            for a in (data.get("Achievements") or {}).values()]

def cache_file(name):
    folder = BASE / "logros"
    folder.mkdir(parents=True, exist_ok=True)
    return folder / (name.replace("/", "_") + ".json")

def load(name):
    try:
        return json.loads(cache_file(name).read_text())
    except (OSError, ValueError):
        return {}

def save(name, data):
    cache_file(name).write_text(json.dumps(data, indent=2, ensure_ascii=False))

def sync(game):
    """Devuelve {"fuente", "items", "nota"}. Si falla la red, conserva lo guardado."""
    name, old = game["nombre"], load(game["nombre"])
    try:
        acc = accounts()
        if not game.get("retro"):
            raise ValueError("Los logros son solo para juegos retro")
        if not (acc["ra_usuario"] and acc["ra_clave_web"]):
            raise ValueError("Falta tu cuenta de RetroAchievements en cuentas.json")
        data = {"fuente": "RetroAchievements", "items": from_retro(acc, name), "nota": ""}
        save(name, data)
        return data
    except (OSError, ValueError, KeyError, TypeError) as err:
        # no se muestra la URL del error para no enseñar la clave
        note = f"HTTP {err.code}: revisa usuario y clave" if isinstance(err, urllib.error.HTTPError) else str(err)
        cached = old if old.get("fuente") == "RetroAchievements" else {"fuente": "RetroAchievements", "items": []}
        return dict(cached, nota=note)
