# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Marco Acebes Luna
"""Descubrimiento de visualizadores incluidos y extensiones locales."""
import importlib.util
import sys
from pathlib import Path

from . import ecualizador, portada_ascii

_INCLUIDOS = {"__init__", "biblioteca", "ecualizador", "importar_favoritos", "paleta", "portada_ascii"}
_VISUALIZADORES = None


def descubrir(carpeta=None):
    """Devuelve visualizadores válidos; los plugins locales deben ser código de confianza."""
    global _VISUALIZADORES
    if carpeta is None and _VISUALIZADORES is not None:
        return list(_VISUALIZADORES)
    visualizadores = [portada_ascii, ecualizador]
    carpeta = Path(carpeta) if carpeta else Path(__file__).resolve().parent
    for archivo in sorted(carpeta.glob("*.py")):
        if archivo.stem in _INCLUIDOS or archivo.stem.startswith("_"):
            continue
        nombre_modulo = f"_centromusical_plugin_{archivo.stem}"
        try:
            spec = importlib.util.spec_from_file_location(nombre_modulo, archivo)
            if spec is None or spec.loader is None:
                raise ImportError("no se pudo crear el cargador del módulo")
            modulo = importlib.util.module_from_spec(spec)
            sys.modules[nombre_modulo] = modulo
            try:
                spec.loader.exec_module(modulo)
            except Exception:
                sys.modules.pop(nombre_modulo, None)
                raise
            if not isinstance(getattr(modulo, "NOMBRE", None), str) or not modulo.NOMBRE.strip():
                raise ValueError("falta un NOMBRE no vacío")
            if not callable(getattr(modulo, "render", None)):
                raise ValueError("falta la función render(cancion, contexto)")
            visualizadores.append(modulo)
        except Exception as error:
            print(f"Advertencia: no se pudo cargar el plugin {archivo}: {error}", file=sys.stderr)

    nombres = set()
    resultado = []
    for modulo in visualizadores:
        if modulo.NOMBRE in nombres:
            print(f"Advertencia: plugin duplicado ignorado: {modulo.NOMBRE}", file=sys.stderr)
            continue
        nombres.add(modulo.NOMBRE)
        resultado.append(modulo)
    if carpeta is None:
        _VISUALIZADORES = resultado
    return resultado
