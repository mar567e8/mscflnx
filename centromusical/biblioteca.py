# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Marco Acebes Luna
"""Escanea la carpeta de música y mantiene un índice (caché) de etiquetas."""
import sys
import math
from tinytag import TinyTag
from . import config as C, almacen


def escanear(root, forzar=False):
    """Devuelve la lista de canciones: dict(p=ruta, r=ruta relativa, t=título, a=artista, g=género)."""
    try:
        old = almacen.leer_json(C.IDX)
    except RuntimeError as e:
        print(f"Advertencia: se reconstruirá el índice de música: {e}", file=sys.stderr)
        old = {}
    old = old.get("f", {}) if old.get("root") == str(root) and not forzar else {}
    nuevo, L = {}, []
    for p in sorted(root.rglob("*")):
        if p.suffix.lower() not in C.EXT: continue
        rel, st = str(p.relative_to(root)), p.stat()
        e = old.get(rel)
        if not e or e["m"] != st.st_mtime or e["s"] != st.st_size:
            try:
                t = TinyTag.get(str(p), duration=False)
                e = dict(t=t.title or p.stem, a=t.artist or "?", g=t.genre or "?")
            except Exception:
                e = dict(t=p.stem, a="?", g="?")
            e.update(m=st.st_mtime, s=st.st_size)
        nuevo[rel] = e
        L.append(dict(p=p, r=rel, t=e["t"], a=e["a"], g=e["g"]))
    almacen.guardar_json(C.IDX, {"root": str(root), "f": nuevo})
    return L


def duracion(cancion):
    """Calcula la duración solo al reproducir la canción, sin ralentizar el escaneo inicial."""
    if "d" not in cancion:
        try:
            valor = TinyTag.get(str(cancion["p"]), tags=False, duration=True).duration
        except Exception as e:
            print(f"Advertencia: no se pudo leer la duración de {cancion['p']}: {e}", file=sys.stderr)
            valor = 0
        valor = float(valor or 0)
        cancion["d"] = valor if math.isfinite(valor) and valor > 0 else 0.0
    return cancion["d"]
