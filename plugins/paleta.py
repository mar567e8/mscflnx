# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Marco Acebes Luna
"""Colores deterministas para identificar canciones entre sesiones."""
import colorsys
import hashlib


def color_cancion(cancion):
    """Asigna un color RGB estable a partir de la ruta relativa de la canción."""
    clave = str(cancion.get("r") or cancion.get("p") or cancion.get("t", ""))
    digest = hashlib.sha256(clave.encode("utf-8", errors="replace")).digest()
    tono = int.from_bytes(digest[:4], "big") / 0xFFFFFFFF
    return tuple(round(componente * 255) for componente in colorsys.hsv_to_rgb(tono, 0.72, 1.0))


def colorizar(texto, color):
    r, g, b = color
    return f"\x1b[38;2;{r};{g};{b}m{texto}\x1b[0m"
