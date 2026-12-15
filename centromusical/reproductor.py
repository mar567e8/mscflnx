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


def pintar(x, siguientes=(), recientes=(), preferencias=None, aviso_mpris=None):
    T = C.TECLAS
    preferencias = preferencias or {"modo": "modular", "modulos": {}}
    modular = preferencias["modo"] == "modular"
    modulos = preferencias["modulos"]
    sys.stdout.write("\x1b[2J\x1b[H" + "\n".join(portada.portada(x["p"])) + "\n")
    print(f"\n {x['t']}\n {x['a']} · {x['g']}")
    if modular and modulos.get("cola", True):
        print(" Siguientes: " + (" | ".join(_resumen(c) for c in siguientes[:3]) or "(vacía)"))
    if modular and modulos.get("recientes", True):
        print(" Recientes: " + (" | ".join(_resumen(c) for c in recientes[:3]) or "(vacía)"))
    if aviso_mpris:
        print(f" MPRIS no disponible: {aviso_mpris}")
    controles = [f"{T['pausa']} pausa", f"{T['salir']} salir"]
    if modular and modulos.get("teclas", True):
        controles[1:1] = [
            f"{T['siguiente']} siguiente",
            f"{T['anadir']} añadir a lista",
            f"{T['biblioteca']} biblioteca",
        ]
    print("\n " + " | ".join(controles))


def reproducir(
    x, U, P, siguientes, recientes, cache, salida, preferencias=None, mpris=None, aviso_mpris=None
):
    """Reproduce x. Devuelve 'fin' | 'siguiente' | 'biblioteca' | 'salir'."""
    T = C.TECLAS
    preferencias = preferencias or {"modo": "modular", "modulos": {}}
    pintar(x, siguientes, recientes, preferencias, aviso_mpris)
    st = {"p": False, "fin": False, "fr": 0}
    try:
        preparado = cache.obtener(x["p"])
        cache.priorizar(siguientes)
        flujo = audio.flujo(x["p"], st, preparado)
        next(flujo)
        salida.reproducir(flujo, st)
        if mpris:
            mpris.actualizar_pista(x, st, bool(recientes))
    except Exception as e:
        print("\nError de audio:", e); time.sleep(2); return "salir"
    motivo = "fin"
    while not st["fin"]:
        comando = mpris.siguiente_comando() if mpris else None
        if comando == "next":
            motivo = "siguiente"; break
        if comando == "previous":
            motivo = "anterior"; break
        if comando in ("pause", "toggle", "play", "stop"):
            if comando == "toggle":
                st["p"] = not st["p"]
            else:
                st["p"] = comando != "play"
            if mpris:
                mpris.actualizar_estado("Stopped" if comando == "stop" else "Paused" if st["p"] else "Playing")
        if select.select([sys.stdin], [], [], .2)[0]:
            c = sys.stdin.read(1)
            if c == T["pausa"]:
                st["p"] = not st["p"]
                if mpris:
                    mpris.actualizar_estado("Paused" if st["p"] else "Playing")
            elif c == T["anadir"]:
                pv = st["p"]; st["p"] = True
                terminal.fuera(lambda: menus.anadir(x, P))
                pintar(x, siguientes, recientes, preferencias, aviso_mpris)
                st["p"] = pv
            elif c == T["siguiente"]: motivo = "siguiente"; break
            elif c == T["biblioteca"]: motivo = "biblioteca"; break
            elif c == T["salir"]: motivo = "salir"; break
    salida.detener(st)
    if mpris:
        mpris.actualizar_estado("Stopped")
    cache.registrar(x["p"], preparado)
    aprendizaje.registrar(U, x, motivo, st["fr"] / C.FRECUENCIA)
    return motivo
