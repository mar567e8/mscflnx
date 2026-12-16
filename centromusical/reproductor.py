# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Marco Acebes Luna
"""Pantalla de reproducción: portada, teclas (siguiente, pausa, añadir, biblioteca, salir)."""
import sys
import time
import select
from plugins import descubrir
from plugins.paleta import color_cancion, colorizar
from . import config as C, audio, aprendizaje, biblioteca, terminal, menus


def _resumen(x):
    texto = f"{x['a']} - {x['t']}"
    return texto if len(texto) <= 18 else texto[:17] + "…"


def _tiempo(segundos):
    segundos = max(0, int(segundos))
    horas, resto = divmod(segundos, 3600)
    minutos, segundos = divmod(resto, 60)
    return f"{horas}:{minutos:02}:{segundos:02}" if horas else f"{minutos}:{segundos:02}"


def _progreso(x, frames):
    transcurrido = frames / C.FRECUENCIA
    duracion = float(x.get("d") or 0)
    if duracion > 0:
        proporcion = min(1.0, transcurrido / duracion)
        ancho = 12
        llenos = int(proporcion * ancho)
        barra = "#" * llenos + "-" * (ancho - llenos)
        return f"{_tiempo(transcurrido)}/{_tiempo(duracion)} [{barra}]"
    return f"{_tiempo(transcurrido)}/--:--"


def _actualizar_progreso(x, frames):
    linea = f" {_progreso(x, frames)}"
    sys.stdout.write(f"\x1b[s\x1b[1A\r{linea}\x1b[K\x1b[u")
    sys.stdout.flush()


def _lineas_visual(visualizador, cancion, st, estados):
    estado = estados.setdefault(visualizador.NOMBRE, {})
    if "error" in estado:
        return [estado["error"]]
    contexto = {
        "color": color_cancion(cancion),
        "estado": estado,
        "frecuencia_muestreo": C.FRECUENCIA // 4,
        "muestras": audio.leer_muestras_visuales(st),
    }
    try:
        filas = visualizador.render(cancion, contexto)
        if not isinstance(filas, list) or not all(isinstance(fila, str) for fila in filas):
            raise TypeError("render() debe devolver una lista de líneas de texto")
    except Exception as error:
        mensaje = f"Error en visualizador {visualizador.NOMBRE}: {error}"
        print(mensaje, file=sys.stderr)
        estado["error"] = mensaje
        return [mensaje]
    alto = (C.PORTADA_ALTO_PX + 1) // 2
    return [f" {visualizador.NOMBRE}"] + filas[:alto] + [""] * max(0, alto - len(filas))


def _actualizar_visual(cancion, st, visualizador, estados):
    filas = _lineas_visual(visualizador, cancion, st, estados)
    sys.stdout.write("\x1b[s\x1b[H")
    for fila in filas:
        sys.stdout.write("\x1b[2K" + fila + "\n")
    sys.stdout.write("\x1b[u")
    sys.stdout.flush()


def pintar(
    x, siguientes=(), recientes=(), preferencias=None, aviso_mpris=None,
    visualizador=None, estado_audio=None, estados_visualizador=None,
):
    T = C.TECLAS
    preferencias = preferencias or {"modo": "modular", "modulos": {}}
    modular = preferencias["modo"] == "modular"
    modulos = preferencias["modulos"]
    visualizador = visualizador or descubrir()[0]
    estado_audio = {} if estado_audio is None else estado_audio
    estados_visualizador = {} if estados_visualizador is None else estados_visualizador
    filas = _lineas_visual(visualizador, x, estado_audio, estados_visualizador)
    sys.stdout.write("\x1b[2J\x1b[H" + "\n".join(filas) + "\n")
    print(f"\n {colorizar(x['t'], color_cancion(x))}\n {x['a']} · {x['g']}")
    if modular and modulos.get("cola", True):
        print(" Siguientes: " + (" | ".join(_resumen(c) for c in siguientes[:3]) or "(vacía)"))
    if modular and modulos.get("recientes", True):
        print(" Recientes: " + (" | ".join(_resumen(c) for c in recientes[:3]) or "(vacía)"))
    if aviso_mpris:
        print(f" MPRIS no disponible: {aviso_mpris}")
    controles = [f"{T['pausa']} pausa", f"{T['visualizar']} visualizador", f"{T['salir']} salir"]
    if modular and modulos.get("teclas", True):
        controles[1:1] = [
            f"{T['siguiente']} siguiente",
            f"{T['anadir']} añadir a lista",
            f"{T['biblioteca']} biblioteca",
        ]
    print("\n " + " | ".join(controles))
    print(f" {_progreso(x, 0)}")


def reproducir(
    x, U, P, siguientes, recientes, cache, salida, preferencias=None, mpris=None, aviso_mpris=None
):
    """Reproduce x. Devuelve 'fin' | 'siguiente' | 'biblioteca' | 'salir'."""
    T = C.TECLAS
    preferencias = preferencias or {"modo": "modular", "modulos": {}}
    biblioteca.duracion(x)
    visualizadores = descubrir()
    estados_visualizador = {}
    indice_visualizador = 0
    visualizador = visualizadores[indice_visualizador]
    pintar(
        x, siguientes, recientes, preferencias, aviso_mpris,
        visualizador, {}, estados_visualizador,
    )
    volumen = mpris.estado()["volume"] if mpris else 1.0
    st = {"p": False, "fin": False, "fr": 0, "vol": volumen}
    try:
        preparado = cache.obtener(x["p"])
        cache.priorizar(siguientes)
        flujo = audio.flujo(x["p"], st, preparado)
        next(flujo)
        salida.reproducir(flujo, st)
        if mpris:
            mpris.actualizar_pista(x, st, bool(recientes))
    except Exception as e:
        print("\nError de audio:", e); time.sleep(2); return "salir"
    motivo = "fin"
    ultimo_progreso = 0.0
    ultima_visualizacion = 0.0
    while not st["fin"]:
        error_busqueda = st.pop("seek_error", None)
        if error_busqueda:
            print(f"\nNo se pudo cambiar la posición: {error_busqueda}", file=sys.stderr)
        ahora = time.monotonic()
        if ahora - ultimo_progreso >= 1:
            _actualizar_progreso(x, st["fr"])
            ultimo_progreso = ahora
        if getattr(visualizador, "DINAMICO", False) and ahora - ultima_visualizacion >= .12:
            _actualizar_visual(x, st, visualizador, estados_visualizador)
            ultima_visualizacion = ahora
        comando = mpris.siguiente_comando() if mpris else None
        if isinstance(comando, tuple):
            accion, valor = comando
            if accion == "volume":
                st["vol"] = valor
            elif accion == "seek_frame":
                st["seek_frame"] = valor
            continue
        if comando == "next":
            motivo = "siguiente"; break
        if comando == "previous":
            motivo = "anterior"; break
        if comando in ("pause", "toggle", "play", "stop"):
            if comando == "stop":
                st["p"] = True
                st["seek_frame"] = 0
            elif comando == "toggle":
                st["p"] = not st["p"]
            else:
                st["p"] = comando != "play"
            if mpris:
                mpris.actualizar_estado("Stopped" if comando == "stop" else "Paused" if st["p"] else "Playing")
        if select.select([sys.stdin], [], [], .2)[0]:
            c = sys.stdin.read(1)
            if c == T["pausa"]:
                st["p"] = not st["p"]
                if mpris:
                    mpris.actualizar_estado("Paused" if st["p"] else "Playing")
            elif c == T["anadir"]:
                pv = st["p"]; st["p"] = True
                terminal.fuera(lambda: menus.anadir(x, P))
                pintar(
                    x, siguientes, recientes, preferencias, aviso_mpris,
                    visualizador, st, estados_visualizador,
                )
                st["p"] = pv
            elif c == T["visualizar"]:
                indice_visualizador = (indice_visualizador + 1) % len(visualizadores)
                visualizador = visualizadores[indice_visualizador]
                _actualizar_visual(x, st, visualizador, estados_visualizador)
                ultima_visualizacion = time.monotonic()
            elif c == T["siguiente"]: motivo = "siguiente"; break
            elif c == T["biblioteca"]: motivo = "biblioteca"; break
            elif c == T["salir"]: motivo = "salir"; break
    salida.detener(st)
    if mpris:
        mpris.actualizar_estado("Stopped")
    cache.registrar(x["p"], preparado)
    aprendizaje.registrar(U, x, motivo, st["fr"] / C.FRECUENCIA)
    return motivo
