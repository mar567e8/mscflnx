# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Marco Acebes Luna
"""Lectura/escritura de datos (JSON) en la carpeta interna."""
import os
import json
import tempfile
from pathlib import Path
from . import config as C, spotify


def leer_json(p):
    p = Path(p)
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, UnicodeError, json.JSONDecodeError) as e:
        raise RuntimeError(f"No se pudo leer el archivo de datos {p}: {e}") from e
    if not isinstance(d, dict):
        raise RuntimeError(f"El archivo de datos {p} debe contener un objeto JSON.")
    return d


def guardar_json(p, d):
    p = Path(p)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=p.parent, prefix=f".{p.name}.", suffix=".tmp", delete=False
        ) as f:
            tmp = Path(f.name)
            json.dump(d, f, ensure_ascii=False)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, p)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def ruta_guardada(): return leer_json(C.CFG).get("ruta")


def guardar_ruta(root): guardar_json(C.CFG, {"ruta": str(root)})


def cargar_aprendizaje(ruta_spotify=None):
    d = leer_json(C.DB)
    if ruta_spotify:
        print("Leyendo historial de Spotify...")
        d["h"] = spotify.historial(Path(ruta_spotify).expanduser())
    h, u = d.get("h", {}), d.get("u", {})
    if not isinstance(h, dict) or not isinstance(u, dict):
        raise RuntimeError(f"El historial de aprendizaje {C.DB} tiene un formato no válido.")
    return h, u


def guardar_aprendizaje(H, U): guardar_json(C.DB, {"h": H, "u": U})


def cargar_listas():
    listas = leer_json(C.LST)
    for nombre, canciones in listas.items():
        if not nombre.strip() or not isinstance(canciones, list) or not all(isinstance(r, str) for r in canciones):
            raise RuntimeError(f"El archivo de listas {C.LST} tiene un formato no válido.")
    return listas


def guardar_listas(P): guardar_json(C.LST, P)


def cargar_recientes(root):
    """Carga las últimas 100 rutas reproducidas para la carpeta de música activa."""
    datos = leer_json(C.REC)
    if not datos:
        return []
    canciones = datos.get("tracks")
    if not isinstance(canciones, list) or not all(isinstance(ruta, str) for ruta in canciones):
        raise RuntimeError(f"El historial reciente {C.REC} tiene un formato no válido.")
    return canciones[:100] if datos.get("root") == str(root) else []


def guardar_recientes(root, canciones):
    guardar_json(C.REC, {"root": str(root), "tracks": canciones[:100]})


def cargar_preferencias():
    d = leer_json(C.PREF)
    modo = d.get("modo", "modular")
    modulos = d.get("modulos", {})
    if modo not in ("modular", "simple") or not isinstance(modulos, dict):
        raise RuntimeError(f"Las preferencias de interfaz {C.PREF} tienen un formato no válido.")
    resultado = {
        "modo": modo,
        "modulos": {"teclas": True, "cola": True, "recientes": True, "mpris": True},
    }
    for nombre in resultado["modulos"]:
        valor = modulos.get(nombre, True)
        if not isinstance(valor, bool):
            raise RuntimeError(f"La preferencia del módulo {nombre} debe ser verdadera o falsa.")
        resultado["modulos"][nombre] = valor
    return resultado


def guardar_preferencias(preferencias):
    guardar_json(C.PREF, preferencias)
