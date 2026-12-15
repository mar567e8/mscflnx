# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Marco Acebes Luna
"""Importa el historial de Spotify (zip o carpeta con zips) y lo convierte en puntuaciones."""
import json
import zipfile
import collections
from . import aprendizaje as A


def historial(ruta):
    ruta = ruta.expanduser()
    if not ruta.exists():
        raise ValueError(f"No existe el archivo o carpeta del historial: {ruta}")
    if ruta.is_file():
        zips = [ruta]
    elif ruta.is_dir():
        zips = sorted(p for p in ruta.iterdir() if p.is_file() and p.suffix.lower() == ".zip")
    else:
        raise ValueError(f"La ruta del historial no es un archivo ni una carpeta: {ruta}")
    if not zips:
        raise ValueError(f"No hay archivos ZIP de Spotify en {ruta}")

    s = collections.Counter()
    encontrados = 0
    for z in zips:
        try:
            with zipfile.ZipFile(z) as f:
                archivos = [n for n in f.namelist() if n.endswith(".json") and "Streaming" in n]
                if not archivos:
                    raise ValueError(f"El ZIP no contiene archivos de historial de Spotify: {z}")
                for n in archivos:
                    encontrados += 1
                    try:
                        eventos = json.loads(f.read(n))
                    except (UnicodeError, json.JSONDecodeError) as e:
                        raise ValueError(f"El historial {n} dentro de {z} no contiene JSON válido: {e}") from e
                    if not isinstance(eventos, list):
                        raise ValueError(f"El historial {n} dentro de {z} debe ser una lista JSON.")
                    for i, e in enumerate(eventos, 1):
                        if not isinstance(e, dict):
                            raise ValueError(f"Registro {i} no válido en {n} dentro de {z}.")
                        a = e.get("master_metadata_album_artist_name") or e.get("artistName")
                        t = e.get("master_metadata_track_name") or e.get("trackName")
                        ms = e.get("ms_played", e.get("msPlayed", 0))
                        if a and t:
                            if not isinstance(a, str) or not isinstance(t, str) or not isinstance(ms, (int, float)):
                                raise ValueError(f"Registro {i} no válido en {n} dentro de {z}.")
                            v = A.puntos_spotify(ms)
                            s["t|" + A.key(a, t)] += v
                            s["a|" + a.lower()] += v
        except (OSError, zipfile.BadZipFile) as e:
            raise ValueError(f"No se pudo leer el ZIP del historial {z}: {e}") from e
    if not encontrados:
        raise ValueError(f"No se encontraron archivos de historial de Spotify en {ruta}")
    return dict(s)
