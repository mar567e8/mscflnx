# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Marco Acebes Luna
"""Visualizador en tiempo real de ocho bandas de frecuencia."""
import math

NOMBRE = "Ecualizador"
DINAMICO = True
_BANDAS = (80, 160, 315, 630, 1250, 2500, 4000, 5000)
_ALTURA = 14
_MUESTRAS_MINIMAS = 256


def _energia_goertzel(muestras, frecuencia, frecuencia_muestreo):
    omega = 2.0 * math.pi * frecuencia / frecuencia_muestreo
    coeficiente = 2.0 * math.cos(omega)
    previo = anterior = 0.0
    for muestra in muestras:
        actual = muestra + coeficiente * previo - anterior
        anterior, previo = previo, actual
    potencia = previo * previo + anterior * anterior - coeficiente * previo * anterior
    return math.sqrt(max(0.0, potencia)) / len(muestras)


def render(cancion, contexto):
    """Analiza una ventana PCM reciente y dibuja barras usando el color de la pista."""
    muestras = contexto["muestras"]
    estado = contexto["estado"]
    if len(muestras) < _MUESTRAS_MINIMAS:
        niveles = [0.0] * len(_BANDAS)
    else:
        frecuencia_muestreo = contexto["frecuencia_muestreo"]
        objetivo = [
            min(1.0, _energia_goertzel(muestras, frecuencia, frecuencia_muestreo) / 650.0)
            for frecuencia in _BANDAS
        ]
        anterior = estado.get("niveles", [0.0] * len(_BANDAS))
        niveles = [
            max(nuevo, viejo * 0.72) if nuevo < viejo else viejo * 0.35 + nuevo * 0.65
            for viejo, nuevo in zip(anterior, objetivo)
        ]
    estado["niveles"] = niveles
    color = contexto["color"]
    filas = []
    for fila in range(_ALTURA, 0, -1):
        linea = []
        for nivel in niveles:
            altura = nivel * _ALTURA
            linea.append("\x1b[38;2;%d;%d;%d;1m█\x1b[0m" % color if altura >= fila else " ")
        filas.append(" ".join(linea))
    filas.extend(["  ".join(f"{frecuencia // 1000:g}k" if frecuencia >= 1000 else str(frecuencia)
                            for frecuencia in _BANDAS), ""])
    return filas
