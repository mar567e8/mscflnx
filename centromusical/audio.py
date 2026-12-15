# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Marco Acebes Luna
"""Audio: flujo con pausa, dispositivo real (miniaudio) y dispositivo nulo para pruebas."""
import os
import time
import threading
import miniaudio
from . import config as C


def flujo(path, st):
    """Generador para miniaudio. st = {'p': pausa, 'fin': terminó, 'fr': frames reproducidos}."""
    g = miniaudio.stream_file(str(path)); next(g)
    n = yield b""
    while True:
        if st["p"] or st["fin"]:
            n = yield b"\0" * (n * 4)
        else:
            try: d = g.send(n)
            except StopIteration:
                st["fin"] = True; continue
            st["fr"] += n
            n = yield d


class Nulo:
    """Dispositivo sin sonido (pruebas o máquinas sin audio): MUSICA_SIN_AUDIO=1."""
    def start(self, g):
        next(g); self.on = True
        def run():
            while self.on:
                g.send(1024); time.sleep(1024 / C.FRECUENCIA)
        threading.Thread(target=run, daemon=True).start()

    def close(self): self.on = False


def abrir_dispositivo():
    return Nulo() if os.environ.get("MUSICA_SIN_AUDIO") else miniaudio.PlaybackDevice()
