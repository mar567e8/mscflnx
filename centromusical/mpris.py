# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Marco Acebes Luna
"""MPRIS service for desktop media controls and a small command-line client."""
import asyncio
import math
import queue
import threading

from dbus_next import BusType, NameFlag, RequestNameReply, Variant
from dbus_next.aio import MessageBus
from dbus_next.constants import PropertyAccess
from dbus_next.service import ServiceInterface, dbus_property, method, signal


_NAME = "org.mpris.MediaPlayer2.mscflnx"
_PATH = "/org/mpris/MediaPlayer2"


class _RootInterface(ServiceInterface):
    def __init__(self):
        super().__init__("org.mpris.MediaPlayer2")

    @dbus_property(access=PropertyAccess.READ)
    def CanQuit(self) -> "b":
        return False

    @dbus_property(access=PropertyAccess.READ)
    def CanRaise(self) -> "b":
        return False

    @dbus_property(access=PropertyAccess.READ)
    def HasTrackList(self) -> "b":
        return False

    @dbus_property(access=PropertyAccess.READ)
    def Identity(self) -> "s":
        return "Centro Musical"

    @dbus_property(access=PropertyAccess.READ)
    def DesktopEntry(self) -> "s":
        return "mscflnx"

    @dbus_property(access=PropertyAccess.READ)
    def SupportedUriSchemes(self) -> "as":
        return []

    @dbus_property(access=PropertyAccess.READ)
    def SupportedMimeTypes(self) -> "as":
        return []

    @method()
    def Raise(self):
        pass

    @method()
    def Quit(self):
        pass


class _PlayerInterface(ServiceInterface):
    def __init__(self, owner):
        super().__init__("org.mpris.MediaPlayer2.Player")
        self.owner = owner

    @dbus_property(access=PropertyAccess.READ)
    def PlaybackStatus(self) -> "s":
        return self.owner.estado()["status"]

    @dbus_property(access=PropertyAccess.READ)
    def LoopStatus(self) -> "s":
        return "None"

    @dbus_property(access=PropertyAccess.READ)
    def Rate(self) -> "d":
        return 1.0

    @dbus_property(access=PropertyAccess.READ)
    def Shuffle(self) -> "b":
        return False

    @dbus_property(access=PropertyAccess.READ)
    def Metadata(self) -> "a{sv}":
        return self.owner.estado()["metadata"]

    @dbus_property(access=PropertyAccess.READWRITE)
    def Volume(self) -> "d":
        return self.owner.estado()["volume"]

    @Volume.setter
    def Volume(self, value: "d"):
        self.owner.cambiar_volumen(value)

    @dbus_property(access=PropertyAccess.READ)
    def Position(self) -> "x":
        return self.owner.posicion()

    @dbus_property(access=PropertyAccess.READ)
    def MinimumRate(self) -> "d":
        return 1.0

    @dbus_property(access=PropertyAccess.READ)
    def MaximumRate(self) -> "d":
        return 1.0

    @dbus_property(access=PropertyAccess.READ)
    def CanGoNext(self) -> "b":
        return True

    @dbus_property(access=PropertyAccess.READ)
    def CanGoPrevious(self) -> "b":
        return self.owner.estado()["can_previous"]

    @dbus_property(access=PropertyAccess.READ)
    def CanPlay(self) -> "b":
        return True

    @dbus_property(access=PropertyAccess.READ)
    def CanPause(self) -> "b":
        return True

    @dbus_property(access=PropertyAccess.READ)
    def CanSeek(self) -> "b":
        return self.owner.estado()["duration"] > 0

    @dbus_property(access=PropertyAccess.READ)
    def CanControl(self) -> "b":
        return True

    @method()
    def Next(self):
        self.owner.enviar("next")

    @method()
    def Previous(self):
        self.owner.enviar("previous")

    @method()
    def Pause(self):
        self.owner.enviar("pause")

    @method()
    def PlayPause(self):
        self.owner.enviar("toggle")

    @method()
    def Stop(self):
        self.owner.enviar("stop")

    @method()
    def Play(self):
        self.owner.enviar("play")

    @method()
    def Seek(self, offset: "x"):
        position = self.owner.buscar(offset, relativo=True)
        if position is not None:
            self.Seeked(position)

    @method()
    def SetPosition(self, track_id: "o", position: "x"):
        actual = self.owner.buscar(position, track_id=track_id)
        if actual is not None:
            self.Seeked(actual)

    @signal()
    def Seeked(self, position: "x") -> "x":
        return position

    @method()
    def OpenUri(self, uri: "s"):
        pass


class MprisService:
    def __init__(self):
        self._lock = threading.Lock()
        self._commands = queue.SimpleQueue()
        self._state = {
            "status": "Stopped",
            "metadata": {},
            "frames": None,
            "can_previous": False,
            "duration": 0.0,
            "track_id": "/org/mpris/MediaPlayer2/TrackList/NoTrack",
            "volume": 1.0,
        }
        self._track_number = 0
        self._ready = threading.Event()
        self._error = None
        self._loop = None
        self._bus = None
        self._player = None
        self._thread = threading.Thread(target=self._run, name="mscflnx-mpris", daemon=True)
        self._thread.start()
        if not self._ready.wait(5):
            self.close()
            raise RuntimeError("Se agotó el tiempo al conectar con la sesión D-Bus.")
        if self._error:
            error = self._error
            self.close()
            raise RuntimeError(f"No se pudo iniciar MPRIS: {error}") from error

    async def _connect(self):
        bus = await MessageBus(bus_type=BusType.SESSION).connect()
        try:
            bus.export(_PATH, _RootInterface())
            self._player = _PlayerInterface(self)
            bus.export(_PATH, self._player)
            reply = await bus.request_name(_NAME, NameFlag.DO_NOT_QUEUE)
            if reply is not RequestNameReply.PRIMARY_OWNER:
                raise RuntimeError(f"El nombre MPRIS {_NAME} ya está ocupado.")
            return bus
        except Exception:
            bus.disconnect()
            raise

    def _run(self):
        self._loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._loop)
        try:
            self._bus = self._loop.run_until_complete(self._connect())
            self._ready.set()
            self._loop.run_forever()
        except Exception as e:
            self._error = e
            self._ready.set()
        finally:
            if self._bus:
                self._bus.disconnect()
            self._loop.close()

    def estado(self):
        with self._lock:
            return dict(self._state)

    def enviar(self, comando):
        self._commands.put(comando)

    def siguiente_comando(self):
        try:
            return self._commands.get_nowait()
        except queue.Empty:
            return None

    def actualizar_pista(self, cancion, st, can_previous):
        self._track_number += 1
        track_id = f"/org/mpris/MediaPlayer2/track/{self._track_number}"
        duration = max(0.0, float(cancion.get("d") or 0.0))
        metadata = {
            "mpris:trackid": Variant("o", track_id),
            "xesam:title": Variant("s", cancion["t"]),
            "xesam:artist": Variant("as", [cancion["a"]]),
        }
        if duration:
            metadata["mpris:length"] = Variant("x", int(duration * 1_000_000))
        with self._lock:
            self._state.update(
                status="Playing",
                metadata=metadata,
                frames=lambda: st["fr"],
                can_previous=can_previous,
                duration=duration,
                track_id=track_id,
            )
        self._emit({"PlaybackStatus": "Playing", "Metadata": metadata, "CanGoPrevious": can_previous})

    def posicion(self):
        state = self.estado()
        return int(state["frames"]() * 1_000_000 / 44100) if state["frames"] else 0

    def buscar(self, position, relativo=False, track_id=None):
        state = self.estado()
        if state["duration"] <= 0 or (track_id is not None and track_id != state["track_id"]):
            return None
        current = int(state["frames"]() * 1_000_000 / 44100) if state["frames"] else 0
        target = current + position if relativo else position
        target = max(0, min(int(state["duration"] * 1_000_000), target))
        frame = int(target * 44100 / 1_000_000)
        self._commands.put(("seek_frame", frame))
        return int(frame * 1_000_000 / 44100)

    def cambiar_volumen(self, volume):
        volume = max(0.0, min(1.0, float(volume)))
        with self._lock:
            self._state["volume"] = volume
        self._commands.put(("volume", volume))
        self._emit({"Volume": volume})

    def actualizar_estado(self, status):
        with self._lock:
            self._state["status"] = status
        self._emit({"PlaybackStatus": status})

    def _emit(self, changed):
        if self._loop and self._player:
            self._loop.call_soon_threadsafe(self._player.emit_properties_changed, changed)

    def close(self):
        if self._loop and self._loop.is_running():
            self._loop.call_soon_threadsafe(self._loop.stop)
        if self._thread.is_alive() and threading.current_thread() is not self._thread:
            self._thread.join(timeout=2)


async def _client_command(action, value=None):
    bus = await MessageBus(bus_type=BusType.SESSION).connect()
    try:
        introspection = await bus.introspect(_NAME, _PATH)
        proxy = bus.get_proxy_object(_NAME, _PATH, introspection)
        player = proxy.get_interface("org.mpris.MediaPlayer2.Player")
        if action == "status":
            status = await player.get_playback_status()
            metadata = await player.get_metadata()
            title = metadata.get("xesam:title")
            artists = metadata.get("xesam:artist")
            title = title.value if isinstance(title, Variant) else title
            artists = artists.value if isinstance(artists, Variant) else artists
            print(f"{status}: {', '.join(artists or [])} - {title or 'sin canción'}")
        elif action == "toggle":
            status = await player.get_playback_status()
            if status == "Playing":
                await player.call_pause()
            else:
                await player.call_play()
        elif action == "volume":
            await player.set_volume(value)
        elif action == "seek":
            await player.call_seek(int(value * 1_000_000))
        else:
            methods = {
                "play": player.call_play,
                "pause": player.call_pause,
                "stop": player.call_stop,
                "next": player.call_next,
                "previous": player.call_previous,
            }
            await methods[action]()
    finally:
        bus.disconnect()


def ejecutar_comando(action, value=None):
    if action not in ("status", "play", "pause", "toggle", "stop", "next", "previous", "volume", "seek"):
        raise ValueError("Uso: musica mpris [status|play|pause|toggle|stop|next|previous|volume 0-1|seek segundos]")
    if action in ("volume", "seek"):
        try:
            value = float(value)
        except (TypeError, ValueError) as e:
            raise ValueError("volume requiere un valor entre 0 y 1; seek requiere segundos.") from e
        if not math.isfinite(value) or (action == "volume" and not 0 <= value <= 1):
            raise ValueError("volume debe estar entre 0 y 1 y seek debe ser un número finito.")
    elif value is not None:
        raise ValueError("Este comando no admite un valor adicional.")
    try:
        asyncio.run(_client_command(action, value))
    except Exception as e:
        raise RuntimeError(f"No hay un reproductor MPRIS activo en esta sesión: {e}") from e
