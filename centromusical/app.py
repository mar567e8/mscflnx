# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Marco Acebes Luna
"""Punto de entrada: argumentos, carga de datos y bucle principal."""
import sys
import random
import argparse
from pathlib import Path
from . import config as C, almacen, aprendizaje, biblioteca, menus, reproductor, terminal


def main():
    ap = argparse.ArgumentParser(prog="musica", description="Centro Musical")
    ap.add_argument("ruta", nargs="?", help="carpeta de música (absoluta o relativa); se recuerda")
    ap.add_argument("-s", "--spotify", help="zip o carpeta con zips del historial de Spotify (sustituye al anterior)")
    ap.add_argument("-r", "--rescan", action="store_true", help="releer las etiquetas de todos los archivos")
    ar = ap.parse_args()
    try:
        C.DATOS.mkdir(parents=True, exist_ok=True)
        ruta = ar.ruta or almacen.ruta_guardada()
    except (OSError, RuntimeError) as e:
        sys.exit(f"No se pudo cargar la configuración: {e}")
    if not ruta: sys.exit("Indica la carpeta de música: ./musica.sh RUTA")
    root = Path(ruta).expanduser().resolve()
    if not root.is_dir(): sys.exit(f"No existe la carpeta: {root}")
    try:
        almacen.guardar_ruta(root)
        L = biblioteca.escanear(root, ar.rescan)
    except (OSError, RuntimeError) as e:
        sys.exit(f"No se pudo analizar la biblioteca: {e}")
    if not L: sys.exit(f"No hay música en {root}")
    try:
        H, U = almacen.cargar_aprendizaje(ar.spotify)
        P = almacen.cargar_listas()
    except (OSError, RuntimeError, ValueError) as e:
        sys.exit(f"No se pudieron cargar los datos: {e}")
    pool, ult, nxt, cola = L, None, None, []
    terminal.iniciar()
    try:
        while True:
            if nxt: x, nxt = nxt, None
            elif cola: x = cola.pop(0)
            else:
                x = random.choices(pool, [aprendizaje.peso(i, H, U) for i in pool])[0]
                if x is ult and len(pool) > 1: continue
            ult = x
            r = reproductor.reproducir(x, U, P)
            if r == "salir": break
            if r == "biblioteca":
                terminal.limpiar()
                n2, p2, c2 = terminal.fuera(lambda: menus.biblioteca(L, H, U, P))
                nxt = n2
                if p2: pool = p2
                if n2 or p2 or c2: cola = list(c2) if c2 else []
    finally:
        terminal.restaurar()
        almacen.guardar_aprendizaje(H, U)
