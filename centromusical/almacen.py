# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Marco Acebes Luna
"""Lectura/escritura de datos (JSON) en la carpeta interna."""
import json
from pathlib import Path
from . import config as C, spotify


def leer_json(p):
    try: return json.loads(Path(p).read_text())
    except Exception: return {}


def guardar_json(p, d): Path(p).write_text(json.dumps(d))


def ruta_guardada(): return leer_json(C.CFG).get("ruta")


def guardar_ruta(root): guardar_json(C.CFG, {"ruta": str(root)})


def cargar_aprendizaje(ruta_spotify=None):
    d = leer_json(C.DB)
    if ruta_spotify:
        print("Leyendo historial de Spotify...")
        d["h"] = spotify.historial(Path(ruta_spotify).expanduser())
    return d.get("h", {}), d.get("u", {})


def guardar_aprendizaje(H, U): guardar_json(C.DB, {"h": H, "u": U})


def cargar_listas(): return leer_json(C.LST)


def guardar_listas(P): guardar_json(C.LST, P)
