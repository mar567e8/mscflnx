# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Marco Acebes Luna
"""Compatibilidad: el visualizador de portada ahora vive en plugins/."""
from plugins.portada_ascii import NOMBRE, render


def portada(ruta):
    """Devuelve las filas de la portada ASCII para código que usa la API anterior."""
    from pathlib import Path

    return render({"p": Path(ruta)}, {})
