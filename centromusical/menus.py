# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Marco Acebes Luna
"""Menús interactivos (biblioteca, búsqueda, listas, estadísticas). Se usan con el terminal en modo normal."""
from . import almacen, aprendizaje, listas as LS


def stats(H, U):
    a, t = aprendizaje.ranking(H, U)
    print("\nTop artistas:"); [print(f"  {v:6.1f}  {k}") for k, v in a.most_common(10)]
    print("Top canciones:"); [print(f"  {v:6.1f}  {k.replace('|', ' - ')}") for k, v in t.most_common(10)]
    input("\nEnter para volver")


def buscar(L):
    q = input("buscar: ").lower()
    r = [x for x in L if q in (x["t"] + " " + x["a"]).lower()][:15]
    if not r:
        print("No se encontraron canciones.")
        return None
    for i, x in enumerate(r): print(f" {i + 1}. {x['a']} - {x['t']}")
    try:
        numero = int(input("nº: "))
    except ValueError:
        print("Número no válido.")
        return None
    if not 1 <= numero <= len(r):
        print("Número no válido.")
        return None
    return r[numero - 1]


def anadir(x, P):
    """Añade la canción x a una lista existente o nueva."""
    print()
    ns = sorted(P)
    for i, n in enumerate(ns): print(f" {i + 1}. {n}")
    o = input("nº de lista o nombre nuevo (Enter cancela): ").strip()
    if not o: return
    n = ns[int(o) - 1] if o.isdigit() and 0 < int(o) <= len(ns) else o
    LS.agregar(P, n, x["r"]); almacen.guardar_listas(P)


def abrir(n, L, P):
    while True:
        T = LS.canciones(P, n, L)
        print(f"\n== {n} ==")
        for i, x in enumerate(T): print(f" {i + 1}. {x['a']} - {x['t']}")
        o = input("p reproducir | + añadir | -nº quitar | x borrar lista | Enter volver: ").strip()
        if o == "p" and T: return T
        elif o == "+":
            x = buscar(L)
            if x: LS.agregar(P, n, x["r"]); almacen.guardar_listas(P)
        elif o[:1] == "-" and o[1:].isdigit():
            numero = int(o[1:])
            if 1 <= numero <= len(T):
                LS.quitar(P, n, T[numero - 1]["r"]); almacen.guardar_listas(P)
            else:
                print("Número de canción no válido.")
        elif o == "x": LS.borrar(P, n); almacen.guardar_listas(P); return None
        elif not o: return None


def mis_listas(L, P):
    while True:
        ns = sorted(P)
        print("\nMis listas:")
        for i, n in enumerate(ns): print(f" {i + 1}. {n} ({len(P[n])})")
        o = input("n nueva | nº abrir | Enter volver: ").strip()
        if not o: return None
        if o == "n":
            n = input("nombre: ").strip()
            if n: P.setdefault(n, []); almacen.guardar_listas(P)
        elif o.isdigit() and 0 < int(o) <= len(ns):
            T = abrir(ns[int(o) - 1], L, P)
            if T: return T


def biblioteca(L, H, U, P):
    """Devuelve (cancion_a_sonar, nuevo_grupo, cola): lo que haya elegido el usuario o None."""
    print("\nBIBLIOTECA: 1 buscar | 2 géneros | 3 artistas | 4 mis listas | 5 estadísticas | Enter volver")
    o = input("> ").strip()
    if o == "1":
        x = buscar(L)
        if x: return x, L, None
    elif o in ("2", "3"):
        c = "g" if o == "2" else "a"
        cats = sorted({x[c] for x in L})
        for i, n in enumerate(cats): print(f" {i + 1}. {n}")
        try:
            numero = int(input("nº: "))
        except ValueError:
            print("Número no válido.")
            return None, None, None
        if not 1 <= numero <= len(cats):
            print("Número no válido.")
            return None, None, None
        n = cats[numero - 1]
        return None, [x for x in L if x[c] == n], None
    elif o == "4":
        T = mis_listas(L, P)
        if T: return None, None, T
    elif o == "5": stats(H, U)
    return None, None, None
