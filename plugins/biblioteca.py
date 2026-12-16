# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Marco Acebes Luna
"""Pantallas y operaciones de búsqueda, exploración y listas de la biblioteca."""
from centromusical import almacen, aprendizaje, listas as LS

from .paleta import color_cancion, colorizar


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
    consulta = input("buscar: ").lower()
    resultados = [cancion for cancion in canciones
                  if consulta in (cancion["t"] + " " + cancion["a"]).lower()][:15]
    if not resultados:
        print("No se encontraron canciones.")
        return None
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
        nombres = sorted(listas)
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


def mostrar(biblioteca, historial, uso, listas):
    """Muestra el menú de biblioteca y devuelve la selección realizada."""
    print("\nBIBLIOTECA: 1 buscar | 2 géneros | 3 artistas | 4 mis listas | 5 estadísticas | Enter volver")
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
    return None, None, None
