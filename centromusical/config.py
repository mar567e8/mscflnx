# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Marco Acebes Luna
"""Ajustes y rutas. Este es el sitio para personalizar: teclas, umbrales, portada, formatos."""
import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DATOS = Path(os.environ.get("MUSICA_DATOS") or RAIZ / "datos")   # carpeta interna (se crea sola)
DB = DATOS / "aprendizaje.json"    # historial de Spotify + lo que escuchas
IDX = DATOS / "indice.json"        # índice (etiquetas) de tu música
CFG = DATOS / "config.json"        # última carpeta de música usada
LST = DATOS / "listas.json"        # tus listas de reproducción
PREF = DATOS / "preferencias.json" # módulos visibles e integración MPRIS
REC = DATOS / "recientes.json"    # historial local de reproducción reciente

EXT = (".mp3", ".flac", ".ogg", ".wav")      # formatos que se indexan
FRECUENCIA = 44100                            # Hz de salida

PORTADA_ANCHO, PORTADA_ALTO_PX = 28, 50       # 28 columnas x 25 filas (2 px por fila)
PORTADA_ARCHIVOS = ("cover.jpg", "folder.jpg", "cover.png")

# Aprendizaje
UMBRAL_REPRODUCIDA = 30        # segundos: saltar después de esto cuenta como "escuchada"
PUNTOS_COMPLETA = 1            # canción escuchada
PUNTOS_SALTO = -0.5            # canción saltada pronto (salir NO penaliza)
SPOTIFY_MS_MIN = 30000         # ms mínimos en el historial de Spotify para contar como escuchada

TECLAS = dict(siguiente="n", pausa="p", anadir="a", biblioteca="b", visualizar="v", salir="q")
