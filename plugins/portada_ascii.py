# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Marco Acebes Luna
"""Visualizador de portadas incrustadas o archivos cover/folder en ASCII a color."""
import io
import sys

from PIL import Image
from tinytag import TinyTag, TinyTagException

from centromusical import config as C

NOMBRE = "Portada"


def _abrir_imagen(origen, nombre):
    try:
        with Image.open(origen) as imagen:
            return imagen.convert("RGB")
    except (OSError, ValueError) as error:
        print(f"Advertencia: no se pudo leer la portada {nombre}: {error}", file=sys.stderr)
        return None


def render(cancion, contexto):
    """Convierte una portada en filas de bloques Unicode con color de 24 bits."""
    imagen = None
    try:
        portada = TinyTag.get(str(cancion["p"]), tags=True, duration=False, image=True).images.any
        if portada:
            imagen = _abrir_imagen(io.BytesIO(portada.data), f"incrustada en {cancion['p']}")
    except (TinyTagException, OSError, ValueError, AttributeError) as error:
        print(f"Advertencia: no se pudo leer la portada incrustada en {cancion['p']}: {error}", file=sys.stderr)
    if imagen is None:
        for nombre in C.PORTADA_ARCHIVOS:
            ruta = cancion["p"].parent / nombre
            if ruta.is_file():
                imagen = _abrir_imagen(ruta, ruta)
                if imagen is not None:
                    break

    ancho, alto = C.PORTADA_ANCHO, C.PORTADA_ALTO_PX
    if imagen is None:
        imagen = Image.new("RGB", (ancho, alto), (60, 60, 60))
    imagen = imagen.resize((ancho, alto))
    return [
        "".join(
            "\x1b[38;2;%d;%d;%d;48;2;%d;%d;%dm▀"
            % (imagen.getpixel((x, y)) + imagen.getpixel((x, y + 1)))
            for x in range(ancho)
        ) + "\x1b[0m"
        for y in range(0, alto, 2)
    ]
