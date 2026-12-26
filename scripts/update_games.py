#!/usr/bin/env python3
"""Mantiene assets/data/games.json al día con lo que se juega en OpenPak.

Lee https://openpak.org/status/live.json y, por cada juego de Switch que aparezca ahí:
  - si el juego ya está en games.json (por nombre) y le falta ese ID, se lo agrega;
  - si el juego no existe en games.json, agrega una entrada nueva con su nombre e ID.

Nunca borra ni modifica nada de lo que ya existe (íconos, descripciones, versiones...):
solo añade IDs y juegos nuevos.

Uso:  python scripts/update_games.py [ruta/a/live.json]
      (la ruta opcional es solo para probar sin red)
"""
import json
import sys
import urllib.request
from pathlib import Path

LIVE_URL = "https://openpak.org/status/live.json"
GAMES_PATH = Path(__file__).resolve().parent.parent / "assets" / "data" / "games.json"

# Apps que aparecen en live.json pero no son juegos. Agrega aquí lo que no quieras en la lista.
IGNORE_NAMES = {"youtube"}


def load_live():
    if len(sys.argv) > 1:
        return json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    req = urllib.request.Request(
        LIVE_URL,
        headers={"User-Agent": "OpenPakStatusOverlay-games-updater/1.0"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def fmt(game):
    # Mismo estilo que el archivo escrito a mano: { "clave": valor, "clave": valor }
    parts = [f'{json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}' for k, v in game.items()]
    return "{ " + ", ".join(parts) + " }"


def dump(data):
    # Un juego por línea, sin reformatear lo que ya existía.
    rows = ",\n".join("    " + fmt(g) for g in data["games"])
    return '{\n  "games": [\n' + rows + "\n  ]\n}\n"


def main():
    try:
        live = load_live()
    except Exception as e:  # sin red o JSON roto: no es un error del repo, solo se salta esta vuelta
        print(f"No se pudo leer live.json: {e}")
        return 0

    titles = live.get("Titles") or []
    raw = GAMES_PATH.read_bytes().decode("utf-8-sig")
    newline = "\r\n" if "\r\n" in raw else "\n"  # conservar el estilo del archivo
    data = json.loads(raw)
    games = data.setdefault("games", [])

    by_name = {g["name"].strip().lower(): g for g in games if g.get("name")}
    known_ids = {i.lower() for g in games for i in g.get("ids", [])}

    changed = False
    for t in titles:
        if t.get("Console") != "Switch":
            continue
        tid = str(t.get("ID") or "").lower()
        name = str(t.get("Name") or "").strip()
        if not tid or not name or tid in known_ids or name.lower() in IGNORE_NAMES:
            continue

        entry = by_name.get(name.lower())
        if entry is None:
            entry = {"name": name, "ids": [], "icon": ""}
            games.append(entry)
            by_name[name.lower()] = entry
        entry.setdefault("ids", []).append(tid)
        known_ids.add(tid)
        changed = True
        print(f"+ {name}: {tid}")

    if changed:
        GAMES_PATH.write_bytes(dump(data).replace("\n", newline).encode("utf-8"))
    else:
        print("Sin cambios.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
