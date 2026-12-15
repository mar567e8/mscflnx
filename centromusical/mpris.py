# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Marco Acebes Luna
"""MPRIS service for desktop media controls and a small command-line client."""
import asyncio
import queue
import threading

from dbus_next import BusType, NameFlag, RequestNameReply, Variant
from dbus_next.aio import MessageBus
from dbus_next.constants import PropertyAccess
from dbus_next.service import ServiceInterface, dbus_property, method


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

    @dbus_property(access=PropertyAccess.READ)
    def Volume(self) -> "d":
        return 1.0

    @dbus_property(access=PropertyAccess.READ)
    def Position(self) -> "x":
        state = self.owner.estado()
        return int(state["frames"]() * 1_000_000 / 44100) if state["frames"] else 0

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
        return False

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
        pass

    @method()
    def SetPosition(self, track_id: "o", position: "x"):
        pass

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
        metadata = {
            "mpris:trackid": Variant("o", track_id),
            "xesam:title": Variant("s", cancion["t"]),
            "xesam:artist": Variant("as", [cancion["a"]]),
        }
        with self._lock:
            self._state.update(
                status="Playing",
                metadata=metadata,
                frames=lambda: st["fr"],
                can_previous=can_previous,
            )
        self._emit({"PlaybackStatus": "Playing", "Metadata": metadata, "CanGoPrevious": can_previous})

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


async def _client_command(action):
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
        else:
            methods = {
                "play": player.call_play,
                "pause": player.call_pause,
                "next": player.call_next,
                "previous": player.call_previous,
            }
            await methods[action]()
    finally:
        bus.disconnect()


def ejecutar_comando(action):
    if action not in ("status", "play", "pause", "toggle", "next", "previous"):
        raise ValueError("Uso: musica mpris [status|play|pause|toggle|next|previous]")
    try:
        asyncio.run(_client_command(action))
    except Exception as e:
        raise RuntimeError(f"No hay un reproductor MPRIS activo en esta sesión: {e}") from e
