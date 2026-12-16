# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Marco Acebes Luna
"""Pantallas y operaciones de búsqueda, exploración y listas de la biblioteca."""
import difflib
import unicodedata
from centromusical import almacen, aprendizaje, listas as LS

from .paleta import color_cancion, colorizar

FAVORITOS = "Favoritos"
_POR_PAGINA = 30


def _normalizar(texto):
    normalizado = unicodedata.normalize("NFD", str(texto)).casefold()
    return "".join(caracter for caracter in normalizado if not unicodedata.combining(caracter))


def stats(historial, uso):
    artistas, temas = aprendizaje.ranking(historial, uso)
    print("\nTop artistas:")
    for nombre, puntos in artistas.most_common(10):
        print(f"  {puntos:6.1f}  {nombre}")
    print("Top canciones:")
    for nombre, puntos in temas.most_common(10):
        print(f"  {puntos:6.1f}  {nombre.replace('|', ' - ')}")
    input("\nEnter para volver")


def buscar(canciones):
    consulta = _normalizar(input("buscar: ").strip())
    if not consulta:
        print("Escribe un título o artista para buscar.")
        return None
    tokens = consulta.split()
    puntuados = []
    sin_coincidencia_exacta = []
    for cancion in canciones:
        titulo = _normalizar(cancion["t"])
        artista = _normalizar(cancion["a"])
        combinado = f"{artista} {titulo} {_normalizar(cancion.get('g', ''))}"
        if consulta in titulo:
            puntuacion = 4.0 + len(consulta) / max(1, len(titulo))
        elif consulta in artista:
            puntuacion = 3.0 + len(consulta) / max(1, len(artista))
        elif all(token in combinado for token in tokens):
            puntuacion = 2.0
        else:
            puntuacion = 0
            sin_coincidencia_exacta.append((titulo, artista, cancion))
        if puntuacion:
            puntuados.append((puntuacion, cancion))
    if not puntuados and len(consulta) >= 3:
        for titulo, artista, cancion in sin_coincidencia_exacta:
            parecido = max(
                difflib.SequenceMatcher(None, consulta, texto).ratio()
                for texto in (titulo, artista, f"{artista} {titulo}")
            )
            if parecido >= 0.55:
                puntuados.append((parecido, cancion))
    puntuados.sort(key=lambda elemento: (-elemento[0], _normalizar(elemento[1]["t"]), _normalizar(elemento[1]["a"])))
    resultados = [cancion for _, cancion in puntuados[:15]]
    if not resultados:
        print("No se encontraron canciones.")
        return None
    print("\nCoincidencias en tu biblioteca:")
    for indice, cancion in enumerate(resultados):
        texto = f" {indice + 1}. {cancion['a']} - {cancion['t']}"
        print(colorizar(texto, color_cancion(cancion)))
    try:
        numero = int(input("nº: "))
    except ValueError:
        print("Número no válido.")
        return None
    if not 1 <= numero <= len(resultados):
        print("Número no válido.")
        return None
    return resultados[numero - 1]


def anadir(cancion, listas):
    """Añade una canción a una lista existente o a otra con nombre nuevo."""
    print()
    nombres = sorted(listas)
    for indice, nombre in enumerate(nombres):
        print(f" {indice + 1}. {nombre}")
    opcion = input("nº de lista o nombre nuevo (Enter cancela): ").strip()
    if not opcion:
        return
    nombre = nombres[int(opcion) - 1] if opcion.isdigit() and 0 < int(opcion) <= len(nombres) else opcion
    LS.agregar(listas, nombre, cancion["r"])
    almacen.guardar_listas(listas)


def abrir(nombre, biblioteca, listas):
    while True:
        temas = LS.canciones(listas, nombre, biblioteca)
        print(f"\n== {nombre} ==")
        for indice, cancion in enumerate(temas):
            texto = f" {indice + 1}. {cancion['a']} - {cancion['t']}"
            print(colorizar(texto, color_cancion(cancion)))
        opcion = input("p reproducir | + añadir | -nº quitar | x borrar lista | Enter volver: ").strip()
        if opcion == "p" and temas:
            return temas
        if opcion == "+":
            cancion = buscar(biblioteca)
            if cancion:
                LS.agregar(listas, nombre, cancion["r"])
                almacen.guardar_listas(listas)
        elif opcion[:1] == "-" and opcion[1:].isdigit():
            numero = int(opcion[1:])
            if 1 <= numero <= len(temas):
                LS.quitar(listas, nombre, temas[numero - 1]["r"])
                almacen.guardar_listas(listas)
            else:
                print("Número de canción no válido.")
        elif opcion == "x":
            LS.borrar(listas, nombre)
            almacen.guardar_listas(listas)
            return None
        elif not opcion:
            return None


def mis_listas(biblioteca, listas):
    while True:
        nombres = sorted(nombre for nombre in listas if nombre != FAVORITOS)
        print("\nMis listas:")
        for indice, nombre in enumerate(nombres):
            print(f" {indice + 1}. {nombre} ({len(listas[nombre])})")
        opcion = input("n nueva | nº abrir | Enter volver: ").strip()
        if not opcion:
            return None
        if opcion == "n":
            nombre = input("nombre: ").strip()
            if nombre:
                listas.setdefault(nombre, [])
                almacen.guardar_listas(listas)
        elif opcion.isdigit() and 0 < int(opcion) <= len(nombres):
            temas = abrir(nombres[int(opcion) - 1], biblioteca, listas)
            if temas:
                return temas


def _mostrar_canciones(canciones, agrupar=None):
    if not canciones:
        print("No hay canciones para mostrar.")
        return None
    ordenadas = list(canciones)
    if agrupar:
        ordenadas.sort(
            key=lambda cancion: (
                _normalizar(cancion["t"]),
                _normalizar(cancion["a"]),
            ) if agrupar == "alfabetico" else (
                _normalizar(cancion.get(agrupar, "?")),
                _normalizar(cancion["a"]),
                _normalizar(cancion["t"]),
            )
        )
    pagina = 0
    total_paginas = (len(ordenadas) + _POR_PAGINA - 1) // _POR_PAGINA
    while True:
        inicio = pagina * _POR_PAGINA
        fin = min(inicio + _POR_PAGINA, len(ordenadas))
        print(f"\nCanciones {inicio + 1}-{fin} de {len(ordenadas)}")
        anteriores = None
        for indice in range(inicio, fin):
            cancion = ordenadas[indice]
            if agrupar == "alfabetico":
                grupo = _normalizar(cancion["t"])[:1].upper() or "#"
                etiqueta = grupo
            elif agrupar:
                grupo = cancion.get(agrupar) or "Sin clasificar"
                etiqueta = ("Artista" if agrupar == "a" else "Género") + f": {grupo}"
            else:
                grupo = None
                etiqueta = None
            if etiqueta and grupo != anteriores:
                print(f"\n──────── {etiqueta} ────────")
                anteriores = grupo
            texto = f" {indice + 1}. {cancion['a']} - {cancion['t']}"
            print(colorizar(texto, color_cancion(cancion)))
        opcion = input("n siguiente | p anterior | nº reproducir | Enter volver: ").strip().lower()
        if opcion == "n" and pagina + 1 < total_paginas:
            pagina += 1
        elif opcion == "p" and pagina:
            pagina -= 1
        elif opcion.isdigit() and inicio < int(opcion) <= fin:
            return ordenadas[int(opcion) - 1]
        elif not opcion:
            return None
        else:
            print("Opción no válida.")


def _favoritos(biblioteca, listas):
    listas.setdefault(FAVORITOS, [])
    while True:
        temas = LS.canciones(listas, FAVORITOS, biblioteca)
        print(f"\n== Favoritos ({len(temas)}) ==")
        for indice, cancion in enumerate(temas):
            texto = f" {indice + 1}. {cancion['a']} - {cancion['t']}"
            print(colorizar(texto, color_cancion(cancion)))
        opcion = input("p reproducir | + buscar y añadir | i importar | -nº quitar | Enter volver: ").strip()
        if opcion == "p" and temas:
            return temas
        if opcion == "+":
            cancion = buscar(biblioteca)
            if cancion:
                LS.agregar(listas, FAVORITOS, cancion["r"])
                almacen.guardar_listas(listas)
        elif opcion == "i":
            from .importar_favoritos import importar

            ruta = input("Archivo M3U/M3U8, CSV o JSON (Enter cancela): ").strip()
            if ruta:
                try:
                    añadidas, no_encontradas = importar(ruta, biblioteca, listas)
                    almacen.guardar_listas(listas)
                    print(f"Favoritos añadidos: {añadidas}; sin coincidencia local: {no_encontradas}.")
                except (OSError, ValueError) as error:
                    print(f"No se pudieron importar los favoritos: {error}")
        elif opcion[:1] == "-" and opcion[1:].isdigit():
            numero = int(opcion[1:])
            if 1 <= numero <= len(temas):
                LS.quitar(listas, FAVORITOS, temas[numero - 1]["r"])
                almacen.guardar_listas(listas)
            else:
                print("Número de canción no válido.")
        elif not opcion:
            return None


def mostrar(biblioteca, historial, uso, listas, recientes=()):
    """Muestra el menú de biblioteca y devuelve la selección realizada."""
    print("\nBIBLIOTECA: 1 buscar | 2 géneros | 3 artistas | 4 mis listas | 5 estadísticas")
    print("6 todas las canciones | 7 favoritos | 8 reproducidas recientemente | Enter volver")
    opcion = input("> ").strip()
    if opcion == "1":
        cancion = buscar(biblioteca)
        if cancion:
            return cancion, biblioteca, None
    elif opcion in ("2", "3"):
        clave = "g" if opcion == "2" else "a"
        categorias = sorted({cancion[clave] for cancion in biblioteca})
        for indice, nombre in enumerate(categorias):
            print(f" {indice + 1}. {nombre}")
        try:
            numero = int(input("nº: "))
        except ValueError:
            print("Número no válido.")
            return None, None, None
        if not 1 <= numero <= len(categorias):
            print("Número no válido.")
            return None, None, None
        nombre = categorias[numero - 1]
        return None, [cancion for cancion in biblioteca if cancion[clave] == nombre], None
    elif opcion == "4":
        temas = mis_listas(biblioteca, listas)
        if temas:
            return None, None, temas
    elif opcion == "5":
        stats(historial, uso)
    elif opcion == "6":
        modo = input("a alfabético | r por artista | g por género | Enter volver: ").strip().lower()
        clave = {"a": "alfabetico", "r": "a", "g": "g"}.get(modo)
        if clave:
            cancion = _mostrar_canciones(biblioteca, clave)
            if cancion:
                return cancion, biblioteca, None
        elif modo:
            print("Opción no válida.")
    elif opcion == "7":
        temas = _favoritos(biblioteca, listas)
        if temas:
            return None, None, temas
    elif opcion == "8":
        por_ruta = {cancion["r"]: cancion for cancion in biblioteca}
        temas = [por_ruta[ruta] for ruta in recientes if ruta in por_ruta]
        cancion = _mostrar_canciones(temas)
        if cancion:
            return cancion, biblioteca, None
    return None, None, None
