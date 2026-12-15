# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Marco Acebes Luna
"""Modo del terminal: teclas sueltas durante la reproducción, modo normal para los menús."""
import sys
import termios
import tty

_viejo = None


def iniciar():
    global _viejo
    _viejo = termios.tcgetattr(0); tty.setcbreak(0)


def restaurar():
    if _viejo: termios.tcsetattr(0, termios.TCSADRAIN, _viejo)


def fuera(fn):
    """Ejecuta fn en modo normal (input() funciona) y vuelve al modo de teclas sueltas."""
    restaurar()
    try: return fn()
    finally: tty.setcbreak(0)


def limpiar(): sys.stdout.write("\x1b[2J\x1b[H")
