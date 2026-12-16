# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Marco Acebes Luna
"""Audio streaming with a small, bounded cache for track beginnings."""
import os
import time
import threading
from array import array
from collections import OrderedDict, deque
from concurrent.futures import CancelledError, ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
import miniaudio
from . import config as C


_FRAMES_PREPARADOS = 4096
_BYTES_POR_FRAME = 4
_MAX_ADELANTE = 3
_MAX_RECIENTES = 3


@dataclass
class _Reciente:
    pcm: bytes
    frames: int
    mtime_ns: int
    size: int


@dataclass
class Preparado:
    decoder: object
    buffer: bytearray
    inicio: bytes
    frames: int
    mtime_ns: int
    size: int


def preparar_archivo(path, reciente=None):
    path = Path(path)
    stat = path.stat()
    if reciente and (reciente.mtime_ns, reciente.size) == (stat.st_mtime_ns, stat.st_size):
        decoder = miniaudio.stream_file(
            str(path), frames_to_read=_FRAMES_PREPARADOS, seek_frame=reciente.frames
        )
        try:
            continuacion = next(decoder).tobytes()
        except StopIteration:
            decoder = None
            continuacion = b""
        return Preparado(
            decoder,
            bytearray(reciente.pcm + continuacion),
            reciente.pcm,
            reciente.frames,
            stat.st_mtime_ns,
            stat.st_size,
        )

    decoder = miniaudio.stream_file(str(path), frames_to_read=_FRAMES_PREPARADOS)
    try:
        inicio = next(decoder).tobytes()
    except StopIteration:
        decoder = None
        inicio = b""
    return Preparado(
        decoder,
        bytearray(inicio),
        inicio,
        len(inicio) // _BYTES_POR_FRAME,
        stat.st_mtime_ns,
        stat.st_size,
    )


class CacheAudio:
    def __init__(self):
        self._lock = threading.Lock()
        self._worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="musica-audio")
        self._pendientes = {}
        self._recientes = OrderedDict()

    def priorizar(self, canciones):
        paths = list(dict.fromkeys(str(Path(x["p"])) for x in canciones[:_MAX_ADELANTE]))
        wanted = set(paths)
        with self._lock:
            for path, future in list(self._pendientes.items()):
                if path not in wanted:
                    future.cancel()
                    del self._pendientes[path]
            for path in paths:
                if path not in self._pendientes:
                    reciente = self._recientes.get(path)
                    self._pendientes[path] = self._worker.submit(
                        preparar_archivo, path, reciente
                    )

    def obtener(self, path):
        path = str(Path(path))
        with self._lock:
            future = self._pendientes.pop(path, None)
            reciente = self._recientes.get(path)
        if future:
            try:
                return future.result()
            except CancelledError:
                pass
        return preparar_archivo(path, reciente)

    def registrar(self, path, preparado):
        if not preparado.inicio or not preparado.frames:
            return
        path = str(Path(path))
        try:
            stat = Path(path).stat()
        except OSError:
            return
        if (stat.st_mtime_ns, stat.st_size) != (preparado.mtime_ns, preparado.size):
            return
        reciente = _Reciente(
            preparado.inicio, preparado.frames, stat.st_mtime_ns, stat.st_size
        )
        with self._lock:
            self._recientes[path] = reciente
            self._recientes.move_to_end(path)
            while len(self._recientes) > _MAX_RECIENTES:
                self._recientes.popitem(last=False)

    def cerrar(self):
        with self._lock:
            for future in self._pendientes.values():
                future.cancel()
            self._pendientes.clear()
        self._worker.shutdown(wait=True, cancel_futures=True)


def flujo(path, st, preparado=None):
    """Genera PCM estéreo y conserva muestras mono acotadas para visualización."""
    preparado = preparado or preparar_archivo(path)
    decoder = preparado.decoder
    buffer = preparado.buffer
    muestras_visuales = st.setdefault("muestras_visuales", deque(maxlen=1024))
    bloqueo_visual = st.setdefault("bloqueo_visual", threading.Lock())
    n = yield b""
    while True:
        seek_frame = st.pop("seek_frame", None)
        if seek_frame is not None:
            try:
                nuevo_decoder = miniaudio.stream_file(
                    str(path), frames_to_read=_FRAMES_PREPARADOS, seek_frame=seek_frame
                )
                nuevo_buffer = bytearray(next(nuevo_decoder).tobytes())
            except StopIteration:
                nuevo_decoder = None
                nuevo_buffer = bytearray()
            except Exception as e:
                st["seek_error"] = str(e)
            else:
                decoder, buffer = nuevo_decoder, nuevo_buffer
                st["fr"] = seek_frame
                st["fin"] = not bool(buffer or decoder)
                with bloqueo_visual:
                    muestras_visuales.clear()
        if st["p"] or st["fin"]:
            n = yield b"\0" * (n * _BYTES_POR_FRAME)
            continue

        requerido = n * _BYTES_POR_FRAME
        salida = bytearray()
        if buffer:
            tomar = min(requerido, len(buffer))
            salida.extend(buffer[:tomar])
            del buffer[:tomar]
        faltan = requerido - len(salida)
        if faltan and decoder is not None:
            try:
                muestras = decoder.send(faltan // _BYTES_POR_FRAME)
            except StopIteration:
                decoder = None
                st["fin"] = True
            else:
                datos = muestras.tobytes()
                if len(datos) > faltan:
                    raise RuntimeError("El decodificador produjo más audio del solicitado.")
                salida.extend(datos)
        if not salida and decoder is None:
            st["fin"] = True
        st["fr"] += len(salida) // _BYTES_POR_FRAME
        if len(salida) < requerido:
            salida.extend(b"\0" * (requerido - len(salida)))
        volumen = max(0.0, min(1.0, st.get("vol", 1.0)))
        if volumen < 1.0:
            muestras = array("h")
            muestras.frombytes(salida)
            for i, muestra in enumerate(muestras):
                muestras[i] = int(muestra * volumen)
            salida = bytearray(muestras.tobytes())
        if salida:
            muestras = array("h")
            muestras.frombytes(salida)
            with bloqueo_visual:
                for i in range(0, len(muestras), 8):
                    muestras_visuales.append((muestras[i] + muestras[i + 1]) // 2)
        n = yield bytes(salida)


def leer_muestras_visuales(st):
    """Copia una ventana acotada de PCM para analizarla fuera del callback de audio."""
    bloqueo = st.get("bloqueo_visual")
    if bloqueo is None:
        return []
    with bloqueo:
        return list(st.get("muestras_visuales", ()))


class Nulo:
    """Dispositivo sin sonido para pruebas o máquinas sin audio."""
    def start(self, g):
        self.on = True

        def run():
            while self.on:
                g.send(1024)
                time.sleep(1024 / C.FRECUENCIA)

        self._thread = threading.Thread(target=run, daemon=True)
        self._thread.start()

    def close(self):
        self.on = False
        if self._thread is not threading.current_thread():
            self._thread.join(timeout=1)


class SalidaAudio:
    def __init__(self, dispositivo=None):
        self._lock = threading.Lock()
        self._solicitud = None
        self._cerrado = False
        self._mezclador = self._mezclar()
        next(self._mezclador)
        self._dispositivo = dispositivo or abrir_dispositivo()
        try:
            self._dispositivo.start(self._mezclador)
        except Exception:
            self._dispositivo.close()
            raise

    def _mezclar(self):
        actual = None
        n = yield b""
        while True:
            with self._lock:
                if self._solicitud is not None:
                    solicitud, self._solicitud = self._solicitud, None
                    actual = solicitud if solicitud[0] is not None else None
            if actual is None:
                salida = b"\0" * (n * _BYTES_POR_FRAME)
            else:
                flujo, st = actual
                if st["fin"]:
                    actual = None
                    salida = b"\0" * (n * _BYTES_POR_FRAME)
                else:
                    try:
                        salida = flujo.send(n)
                    except StopIteration:
                        st["fin"] = True
                        actual = None
                        salida = b"\0" * (n * _BYTES_POR_FRAME)
                    if st["fin"]:
                        actual = None
            n = yield salida

    def reproducir(self, flujo, st):
        with self._lock:
            self._solicitud = (flujo, st)

    def detener(self, st):
        with self._lock:
            self._solicitud = (None, st)

    def cerrar(self):
        if self._cerrado:
            return
        with self._lock:
            self._solicitud = (None, None)
        try:
            self._dispositivo.close()
        finally:
            self._mezclador.close()
            self._cerrado = True


def abrir_dispositivo():
    return Nulo() if os.environ.get("MUSICA_SIN_AUDIO") else miniaudio.PlaybackDevice()
