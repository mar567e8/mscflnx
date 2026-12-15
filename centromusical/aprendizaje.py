# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Marco Acebes Luna
"""Gustos: puntuación por canción y artista, y selección con pesos. Cambia peso() a tu gusto."""
import math
import collections
from . import config as C


def key(artista, titulo): return artista.lower() + "|" + titulo.lower()


def claves(x): return "t|" + key(x["a"], x["t"]), "a|" + x["a"].lower()


def puntos_spotify(ms): return C.PUNTOS_COMPLETA if ms >= C.SPOTIFY_MS_MIN else C.PUNTOS_SALTO


def peso(x, H, U):
    """Probabilidad relativa de que suene x. H = historial Spotify, U = tu uso en la app."""
    k, a = claves(x)
    ts = H.get(k, 0) + U.get(k, 0)
    ar = H.get(a, 0) + U.get(a, 0)
    return max(.1, 1 + 2 * math.log1p(max(ts, 0)) + math.log1p(max(ar, 0)) + min(ts, 0) * .3)


def registrar(U, x, motivo, segundos):
    """motivo: 'fin' | 'siguiente' | 'biblioteca' | 'salir'. Salir/abrir biblioteca no penaliza."""
    if motivo == "fin" or (motivo == "siguiente" and segundos >= C.UMBRAL_REPRODUCIDA): v = C.PUNTOS_COMPLETA
    elif motivo == "siguiente": v = C.PUNTOS_SALTO
    else: return
    for k in claves(x): U[k] = U.get(k, 0) + v


def ranking(H, U):
    """Devuelve (artistas, canciones) como Counter."""
    t, a = collections.Counter(), collections.Counter()
    for d in (H, U):
        for k, v in d.items(): (t if k[0] == "t" else a)[k[2:]] += v
    return a, t
