# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Marco Acebes Luna
"""Operaciones sobre listas de reproducción: {nombre: [ruta relativa, ...]}."""


def agregar(P, nombre, r):
    P.setdefault(nombre, [])
    if r not in P[nombre]: P[nombre].append(r)


def quitar(P, nombre, r):
    if r in P.get(nombre, []): P[nombre].remove(r)


def borrar(P, nombre): P.pop(nombre, None)


def canciones(P, nombre, L):
    por = {x["r"]: x for x in L}
    return [por[r] for r in P.get(nombre, []) if r in por]
