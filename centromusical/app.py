# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Marco Acebes Luna
"""Punto de entrada: argumentos, carga de datos y bucle principal."""
import sys
import random
import argparse
from collections import deque
from pathlib import Path
from . import config as C, almacen, aprendizaje, audio, biblioteca, menus, reproductor, terminal


def _comando_modulos(args):
    if not args or args[0] not in ("modulos", "modo", "modulo", "mpris"):
        return False
    if args[0] == "mpris":
        accion = args[1] if len(args) > 1 else "status"
        if accion in ("volume", "seek"):
            if len(args) != 3:
                sys.exit("Uso: musica mpris volume 0-1 | musica mpris seek segundos")
            valor = args[2]
        else:
            if len(args) > 2:
                sys.exit("Uso: musica mpris [status|play|pause|toggle|stop|next|previous|volume 0-1|seek segundos]")
            valor = None
        from .mpris import ejecutar_comando
        try:
            ejecutar_comando(accion, valor)
        except (RuntimeError, ValueError) as e:
            sys.exit(str(e))
        return True

    try:
        C.DATOS.mkdir(parents=True, exist_ok=True)
        preferencias = almacen.cargar_preferencias()
    except (OSError, RuntimeError) as e:
        sys.exit(f"No se pudieron cargar las preferencias: {e}")
    if args[0] == "modulos":
        if len(args) != 1:
            sys.exit("Uso: musica modulos")
        print(f"Modo: {preferencias['modo']}")
        for nombre, visible in preferencias["modulos"].items():
            estado = "activado" if visible else "desactivado"
            print(f"{nombre}: {estado}")
        return True
    if args[0] == "modo":
        if len(args) != 2 or args[1] not in ("modular", "simple"):
            sys.exit("Uso: musica modo modular|simple")
        preferencias["modo"] = args[1]
    else:
        acciones = {"mostrar": True, "ocultar": False, "on": True, "off": False}
        if len(args) != 3 or args[1] not in preferencias["modulos"] or args[2] not in acciones:
            sys.exit("Uso: musica modulo <teclas|cola|recientes|mpris> <mostrar|ocultar>")
        preferencias["modulos"][args[1]] = acciones[args[2]]
    almacen.guardar_preferencias(preferencias)
    print("Preferencias guardadas.")
    return True


def completar_cola(cola, pool, H, U, anterior=None):
    if len(cola) >= 3 or not pool:
        return
    puntuaciones = [(x, aprendizaje.peso(x, H, U)) for x in pool]
    while len(cola) < 3 and pool:
        previa = cola[-1] if cola else anterior
        opciones = (
            [(x, peso) for x, peso in puntuaciones if x["r"] != previa["r"]]
            if previa and len(pool) > 1
            else puntuaciones
        )
        canciones, pesos = zip(*opciones)
        x = random.choices(canciones, weights=pesos)[0]
        cola.append(x)


def main():
    if _comando_modulos(sys.argv[1:]):
        return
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
        historial_reciente = almacen.cargar_recientes(root)
        preferencias = almacen.cargar_preferencias()
    except (OSError, RuntimeError, ValueError) as e:
        sys.exit(f"No se pudieron cargar los datos: {e}")
    pool, cola, recientes = L, [], deque(maxlen=3)
    terminal.iniciar()
    cache = audio.CacheAudio()
    salida = None
    servicio_mpris = None
    aviso_mpris = None
    try:
        if preferencias["modulos"]["mpris"]:
            from .mpris import MprisService
            try:
                servicio_mpris = MprisService()
            except RuntimeError as e:
                aviso_mpris = str(e)
        try:
            salida = audio.SalidaAudio()
        except Exception as e:
            sys.exit(f"No se pudo iniciar el audio: {e}")
        while True:
            if not cola:
                completar_cola(cola, pool, H, U, recientes[0] if recientes else None)
            x = cola.pop(0)
            completar_cola(cola, pool, H, U, x)
            r = reproductor.reproducir(
                x, U, P, cola[:3], list(recientes), cache, salida, preferencias, servicio_mpris, aviso_mpris
            )
            recientes.appendleft(x)
            historial_reciente = [x["r"]] + [ruta for ruta in historial_reciente if ruta != x["r"]]
            historial_reciente = historial_reciente[:100]
            almacen.guardar_recientes(root, historial_reciente)
            if r == "salir": break
            if r == "anterior":
                if len(recientes) > 1:
                    cola[:0] = [recientes[1], x]
                continue
            if r == "biblioteca":
                terminal.limpiar()
                n2, p2, c2 = terminal.fuera(
                    lambda: menus.biblioteca(L, H, U, P, historial_reciente)
                )
                if p2:
                    pool, cola = p2, []
                if c2:
                    cola = list(c2)
                elif n2:
                    cola = [n2]
    finally:
        if servicio_mpris:
            servicio_mpris.close()
        if salida: salida.cerrar()
        cache.cerrar()
        terminal.restaurar()
        almacen.guardar_aprendizaje(H, U)
