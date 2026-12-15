# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Marco Acebes Luna
"""Importa el historial de Spotify (zip o carpeta con zips) y lo convierte en puntuaciones."""
import json
import zipfile
import collections
from . import aprendizaje as A


def historial(ruta):
    s = collections.Counter()
    for z in ([ruta] if ruta.is_file() else sorted(ruta.glob("*.zip"))):
        with zipfile.ZipFile(z) as f:
            for n in f.namelist():
                if n.endswith(".json") and "Streaming" in n:
                    for e in json.loads(f.read(n)):
                        a = e.get("master_metadata_album_artist_name") or e.get("artistName")
                        t = e.get("master_metadata_track_name") or e.get("trackName")
                        ms = e.get("ms_played", e.get("msPlayed", 0))
                        if a and t:
                            v = A.puntos_spotify(ms)
                            s["t|" + A.key(a, t)] += v
                            s["a|" + a.lower()] += v
    return dict(s)
