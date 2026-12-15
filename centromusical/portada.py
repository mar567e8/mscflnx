# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Marco Acebes Luna
"""Portada en ASCII a color (medios bloques ▀ con colores de 24 bits)."""
import io
import sys
from tinytag import TinyTag, TinyTagException
from PIL import Image
from . import config as C


def _abrir_imagen(origen, nombre):
    try:
        with Image.open(origen) as imagen:
            return imagen.convert("RGB")
    except (OSError, ValueError) as e:
        print(f"Advertencia: no se pudo leer la portada {nombre}: {e}", file=sys.stderr)
        return None


def portada(p):
    im = None
    try:
        img = TinyTag.get(str(p), tags=True, duration=False, image=True).images.any
        if img: im = _abrir_imagen(io.BytesIO(img.data), f"incrustada en {p}")
    except (TinyTagException, OSError, ValueError, AttributeError) as e:
        print(f"Advertencia: no se pudo leer la portada incrustada en {p}: {e}", file=sys.stderr)
    if not im:
        for n in C.PORTADA_ARCHIVOS:
            ruta = p.parent / n
            if ruta.is_file():
                im = _abrir_imagen(ruta, ruta)
                if im: break
    w, h = C.PORTADA_ANCHO, C.PORTADA_ALTO_PX
    if not im: im = Image.new("RGB", (w, h), (60, 60, 60))
    im = im.resize((w, h))
    return ["".join("\x1b[38;2;%d;%d;%d;48;2;%d;%d;%dm▀" % (im.getpixel((x, y)) + im.getpixel((x, y + 1)))
                    for x in range(w)) + "\x1b[0m" for y in range(0, h, 2)]
