# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Marco Acebes Luna
"""Pantalla de reproducción: portada, teclas (siguiente, pausa, añadir, biblioteca, salir)."""
import sys
import time
import select
from . import config as C, audio, aprendizaje, portada, terminal, menus


def _resumen(x):
    texto = f"{x['a']} - {x['t']}"
    return texto if len(texto) <= 18 else texto[:17] + "…"


def pintar(x, siguientes=(), recientes=()):
    T = C.TECLAS
    sys.stdout.write("\x1b[2J\x1b[H" + "\n".join(portada.portada(x["p"])) + "\n")
    print(f"\n {x['t']}\n {x['a']} · {x['g']}")
    print(" Siguientes: " + (" | ".join(_resumen(c) for c in siguientes[:3]) or "(vacía)"))
    print(" Recientes: " + (" | ".join(_resumen(c) for c in recientes[:3]) or "(vacía)"))
    print(f"\n {T['siguiente']} siguiente | {T['pausa']} pausa | "
          f"{T['anadir']} añadir a lista | {T['biblioteca']} biblioteca | {T['salir']} salir")


def reproducir(x, U, P, siguientes, recientes, cache, salida):
    """Reproduce x. Devuelve 'fin' | 'siguiente' | 'biblioteca' | 'salir'."""
    T = C.TECLAS
    pintar(x, siguientes, recientes)
    st = {"p": False, "fin": False, "fr": 0}
    try:
        preparado = cache.obtener(x["p"])
        cache.priorizar(siguientes)
        flujo = audio.flujo(x["p"], st, preparado)
        next(flujo)
        salida.reproducir(flujo, st)
    except Exception as e:
        print("\nError de audio:", e); time.sleep(2); return "salir"
    motivo = "fin"
    while not st["fin"]:
        if select.select([sys.stdin], [], [], .2)[0]:
            c = sys.stdin.read(1)
            if c == T["pausa"]: st["p"] = not st["p"]
            elif c == T["anadir"]:
                pv = st["p"]; st["p"] = True
                terminal.fuera(lambda: menus.anadir(x, P))
                pintar(x, siguientes, recientes)
                st["p"] = pv
            elif c == T["siguiente"]: motivo = "siguiente"; break
            elif c == T["biblioteca"]: motivo = "biblioteca"; break
            elif c == T["salir"]: motivo = "salir"; break
    salida.detener(st)
    cache.registrar(x["p"], preparado)
    aprendizaje.registrar(U, x, motivo, st["fr"] / C.FRECUENCIA)
    return motivo
