# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Marco Acebes Luna
"""Punto de entrada: argumentos, carga de datos y bucle principal."""
import sys
import random
import argparse
from collections import deque
from pathlib import Path
from . import config as C, almacen, aprendizaje, audio, biblioteca, menus, reproductor, terminal


def completar_cola(cola, pool, H, U, anterior=None):
    while len(cola) < 3 and pool:
        previa = cola[-1] if cola else anterior
        opciones = [x for x in pool if x["r"] != previa["r"]] if previa and len(pool) > 1 else pool
        x = random.choices(opciones, [aprendizaje.peso(i, H, U) for i in opciones])[0]
        cola.append(x)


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
    pool, cola, recientes = L, [], deque(maxlen=3)
    terminal.iniciar()
    cache = audio.CacheAudio()
    salida = None
    try:
        try:
            salida = audio.SalidaAudio()
        except Exception as e:
            sys.exit(f"No se pudo iniciar el audio: {e}")
        while True:
            if not cola:
                completar_cola(cola, pool, H, U, recientes[0] if recientes else None)
            x = cola.pop(0)
            completar_cola(cola, pool, H, U, x)
            r = reproductor.reproducir(x, U, P, cola[:3], list(recientes), cache, salida)
            recientes.appendleft(x)
            if r == "salir": break
            if r == "biblioteca":
                terminal.limpiar()
                n2, p2, c2 = terminal.fuera(lambda: menus.biblioteca(L, H, U, P))
                if p2:
                    pool, cola = p2, []
                if c2:
                    cola = list(c2)
                elif n2:
                    cola = [n2]
    finally:
        if salida: salida.cerrar()
        cache.cerrar()
        terminal.restaurar()
        almacen.guardar_aprendizaje(H, U)
