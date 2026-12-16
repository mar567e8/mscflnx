# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Marco Acebes Luna
"""Importa favoritos desde listas M3U/M3U8 y exportaciones Spotify CSV/JSON."""
import csv
import json
import re
import unicodedata
from pathlib import Path

from centromusical import listas as LS


def _normalizar(texto):
    texto = unicodedata.normalize("NFD", str(texto)).casefold()
    return "".join(caracter for caracter in texto if not unicodedata.combining(caracter)).strip()


def _artistas(valor):
    if isinstance(valor, dict):
        valor = valor.get("name", "")
    if isinstance(valor, list):
        nombres = [item.get("name", "") if isinstance(item, dict) else str(item) for item in valor]
        valor = ", ".join(nombre for nombre in nombres if nombre)
    if not isinstance(valor, str):
        return []
    return [_normalizar(nombre) for nombre in re.split(r"[,;]", valor) if nombre.strip()]


def _campos_spotify(registro):
    titulo = (
        registro.get("master_metadata_track_name")
        or registro.get("trackName")
        or registro.get("Track Name")
        or registro.get("track_name")
        or registro.get("name")
    )
    artista = (
        registro.get("master_metadata_album_artist_name")
        or registro.get("artistName")
        or registro.get("Artist Name(s)")
        or registro.get("artist_name")
        or registro.get("artist")
        or registro.get("artists")
    )
    return (_normalizar(titulo), _artistas(artista)) if titulo and artista else None


def _registros_json(datos):
    encontrados = []
    if isinstance(datos, list):
        for elemento in datos:
            encontrados.extend(_registros_json(elemento))
    elif isinstance(datos, dict):
        registro = _campos_spotify(datos)
        if registro:
            encontrados.append(registro)
        for clave in ("track", "tracks", "items", "playlist", "data"):
            if clave in datos:
                encontrados.extend(_registros_json(datos[clave]))
    return encontrados


def _registros_csv(ruta):
    with ruta.open(encoding="utf-8-sig", newline="") as archivo:
        lector = csv.DictReader(archivo)
        if not lector.fieldnames:
            raise ValueError("el CSV no contiene una fila de encabezados")
        encabezados = {re.sub(r"[^a-z0-9]", "", _normalizar(nombre)): nombre
                       for nombre in lector.fieldnames if nombre}
        titulo = next((encabezados[nombre] for nombre in
                       ("trackname", "track", "name") if nombre in encabezados), None)
        artista = next((encabezados[nombre] for nombre in
                        ("artistnames", "artistname", "artist", "artists")
                        if nombre in encabezados), None)
        if not titulo or not artista:
            raise ValueError("se requieren columnas Track Name y Artist Name(s)")
        return [registro for fila in lector if (registro := _campos_spotify({
            "Track Name": fila.get(titulo), "Artist Name(s)": fila.get(artista)
        }))]


def _mapa_local(canciones):
    por_ruta = {}
    por_pista = {}
    for cancion in canciones:
        por_ruta[str(Path(cancion["p"]).resolve())] = cancion
        titulo = _normalizar(cancion["t"])
        artista = _normalizar(cancion["a"])
        por_pista.setdefault(titulo, []).append((artista, cancion))
    return por_ruta, por_pista


def _importar_m3u(ruta, por_ruta):
    pistas = []
    no_encontradas = 0
    try:
        lineas = ruta.read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeError) as error:
        raise ValueError(f"No se pudo leer la lista M3U {ruta}: {error}") from error
    for linea in lineas:
        entrada = linea.strip()
        if not entrada or entrada.startswith("#"):
            continue
        archivo = Path(entrada).expanduser()
        if not archivo.is_absolute():
            archivo = ruta.parent / archivo
        cancion = por_ruta.get(str(archivo.resolve()))
        if cancion:
            pistas.append(cancion)
        else:
            no_encontradas += 1
    return pistas, no_encontradas


def importar(ruta, canciones, listas, nombre="Favoritos"):
    """Añade coincidencias locales y devuelve (añadidas, no encontradas)."""
    ruta = Path(ruta).expanduser()
    if not ruta.is_file():
        raise ValueError(f"No existe el archivo de favoritos: {ruta}")
    extension = ruta.suffix.lower()
    por_ruta, por_pista = _mapa_local(canciones)
    if extension in (".m3u", ".m3u8"):
        importadas, no_encontradas = _importar_m3u(ruta, por_ruta)
    elif extension == ".csv":
        try:
            registros = _registros_csv(ruta)
        except (OSError, UnicodeError, csv.Error) as error:
            raise ValueError(f"No se pudo leer el CSV de favoritos {ruta}: {error}") from error
        importadas = []
        for titulo, artistas in registros:
            coincidencia = next(
                (cancion for artista, cancion in por_pista.get(titulo, [])
                 if artista in artistas),
                None,
            )
            if coincidencia:
                importadas.append(coincidencia)
        no_encontradas = len(registros) - len(importadas)
    elif extension == ".json":
        try:
            datos = json.loads(ruta.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as error:
            raise ValueError(f"No se pudo leer el JSON de favoritos {ruta}: {error}") from error
        registros = _registros_json(datos)
        if not registros:
            raise ValueError(f"No se encontraron canciones de Spotify en {ruta}.")
        importadas = []
        for titulo, artistas in registros:
            coincidencia = next(
                (cancion for artista, cancion in por_pista.get(titulo, [])
                 if artista in artistas),
                None,
            )
            if coincidencia:
                importadas.append(coincidencia)
        no_encontradas = len(registros) - len(importadas)
    else:
        raise ValueError("Formato no compatible. Usa M3U/M3U8, CSV o JSON.")

    anteriores = len(listas.get(nombre, []))
    for cancion in importadas:
        LS.agregar(listas, nombre, cancion["r"])
    añadidas = len(listas[nombre]) - anteriores
    return añadidas, no_encontradas
