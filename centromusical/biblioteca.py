# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Marco Acebes Luna
"""Escanea la carpeta de música y mantiene un índice (caché) de etiquetas."""
import sys
import math
from tinytag import TinyTag, TinyTagException
from . import config as C, almacen


def escanear(root, forzar=False):
    """Devuelve la lista de canciones: dict(p=ruta, r=ruta relativa, t=título, a=artista, g=género)."""
    try:
        old = almacen.leer_json(C.IDX)
    except RuntimeError as e:
        print(f"Advertencia: se reconstruirá el índice de música: {e}", file=sys.stderr)
        old = {}
    if old.get("root") == str(root) and not forzar:
        indice = old.get("f", {})
        if isinstance(indice, dict):
            old = indice
        else:
            print("Advertencia: se reconstruirá el índice de música: formato interno no válido.", file=sys.stderr)
            old = {}
    else:
        old = {}
    nuevo, L = {}, []
    for p in sorted(root.rglob("*")):
        if p.suffix.lower() not in C.EXT:
            continue
        rel = str(p.relative_to(root))
        try:
            st = p.stat()
        except OSError as e:
            print(f"Advertencia: se omitió {p}: no se pudo consultar el archivo: {e}", file=sys.stderr)
            continue
        e = old.get(rel)
        valida = (
            isinstance(e, dict)
            and e.get("m") == st.st_mtime
            and e.get("s") == st.st_size
            and all(isinstance(e.get(k), str) for k in ("t", "a", "g"))
        )
        if not valida:
            try:
                t = TinyTag.get(str(p), duration=False)
                e = dict(t=t.title or p.stem, a=t.artist or "?", g=t.genre or "?")
            except (TinyTagException, OSError, ValueError) as err:
                print(f"Advertencia: no se pudieron leer las etiquetas de {p}: {err}", file=sys.stderr)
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
        except (TinyTagException, OSError, ValueError) as e:
            print(f"Advertencia: no se pudo leer la duración de {cancion['p']}: {e}", file=sys.stderr)
            valor = 0
        valor = float(valor or 0)
        cancion["d"] = valor if math.isfinite(valor) and valor > 0 else 0.0
    return cancion["d"]
