# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Marco Acebes Luna
"""Pantalla de reproducción: portada, teclas (siguiente, pausa, añadir, biblioteca, salir)."""
import sys
import time
import select
from . import config as C, audio, aprendizaje, portada, terminal, menus


def pintar(x):
    T = C.TECLAS
    sys.stdout.write("\x1b[2J\x1b[H" + "\n".join(portada.portada(x["p"])) + "\n")
    print(f"\n {x['t']}\n {x['a']} · {x['g']}\n\n {T['siguiente']} siguiente | {T['pausa']} pausa | "
          f"{T['anadir']} añadir a lista | {T['biblioteca']} biblioteca | {T['salir']} salir")


def reproducir(x, U, P):
    """Reproduce x. Devuelve 'fin' | 'siguiente' | 'biblioteca' | 'salir'."""
    T = C.TECLAS
    pintar(x)
    st = {"p": False, "fin": False, "fr": 0}
    try:
        dev = audio.abrir_dispositivo(); dev.start(audio.flujo(x["p"], st))
    except Exception as e:
        print("\nError de audio:", e); time.sleep(2); return "salir"
    motivo = "fin"
    while not st["fin"]:
        if select.select([sys.stdin], [], [], .2)[0]:
            c = sys.stdin.read(1)
            if c == T["pausa"]: st["p"] = not st["p"]
            elif c == T["anadir"]:
                pv = st["p"]; st["p"] = True
                terminal.fuera(lambda: menus.anadir(x, P)); pintar(x); st["p"] = pv
            elif c == T["siguiente"]: motivo = "siguiente"; break
            elif c == T["biblioteca"]: motivo = "biblioteca"; break
            elif c == T["salir"]: motivo = "salir"; break
    dev.close()
    aprendizaje.registrar(U, x, motivo, st["fr"] / C.FRECUENCIA)
    return motivo
