#!/bin/sh
# Verifica el entorno completo. Uso: ./tools/verificar.sh [--sonido]
D=$(cd "$(dirname "$0")/.." && pwd)
A=$(uname -m); case "$A" in amd64) A=x86_64;; arm64) A=aarch64;; esac
PY="$D/runtime/$A/python/bin/python3"
[ -x "$PY" ] || { echo "FALLO: falta runtime/$A (ejecuta ./tools/bootstrap.sh)"; exit 1; }
[ -d "$D/libs/$A" ] || { echo "FALLO: faltan libs/$A (ejecuta ./tools/bootstrap.sh)"; exit 1; }
echo "OK  arquitectura $A, Python portable"
export PYTHONPATH="$D/libs/$A:$D" PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1
exec "$PY" - "$@" <<'PYEOF'
import sys, os, math, struct, wave, tempfile, traceback
from pathlib import Path
bad = 0
def t(n, f):
    global bad
    try:
        r = f(); print("OK ", n + (f" ({r})" if r else ""))
    except Exception as e:
        bad += 1; print("FALLO", n, "->", e)
def imp():
    import tinytag, PIL, miniaudio
    return f"tinytag {tinytag.__version__}, Pillow {PIL.__version__}, miniaudio {miniaudio.__version__}"
t("librerías", imp)
import miniaudio
from centromusical import config as C, audio, aprendizaje, biblioteca, almacen, menus, portada, reproductor, spotify as spotify_mod
from centromusical.app import completar_cola
from plugins import descubrir as descubrir_plugins
from plugins import ecualizador as plugin_ecualizador
from plugins.paleta import color_cancion
audio_mod = audio
tmp = Path(tempfile.mkdtemp())
(tmp / "m" / "sub").mkdir(parents=True)
w = wave.open(str(tmp / "m" / "sub" / "tono.wav"), "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(44100)
w.writeframes(b"".join(struct.pack("<hh", int(6000 * math.sin(i / 20)), 0) for i in range(44100))); w.close()
def dev():
    d = miniaudio.Devices().get_playbacks()
    if not d and not os.environ.get("CI"): raise Exception("no hay dispositivo de audio (ALSA/Pulse/PipeWire)")
    if not d: return "sin dispositivo (permitido en CI)"
    return d[0]["name"]
t("dispositivo de audio", dev)
def dec():
    st = {"p": False, "fin": False, "fr": 0}; g = audio.flujo(tmp / "m" / "sub" / "tono.wav", st); next(g)
    while not st["fin"]: g.send(1024)
    if st["fr"] < 40000: raise Exception("decodificación incompleta")
    return f"{st['fr']} frames"
t("decodificar audio", dec)
def volumen_busqueda():
    st = {"p": False, "fin": False, "fr": 0, "vol": .5}
    g = audio.flujo(tmp / "m" / "sub" / "tono.wav", st); next(g)
    try:
        pcm = g.send(512)
        esperado = int(6000 * math.sin(1 / 20) * .5)
        if struct.unpack_from("<h", pcm, 4)[0] != esperado:
            raise Exception("no se aplicó el volumen")
        st["seek_frame"] = 22050
        g.send(512)
        if st["fr"] != 22562 or "seek_error" in st:
            raise Exception(f"posición incorrecta tras buscar: {st}")
        return "volumen PCM y búsqueda por frame"
    finally:
        g.close()
t("audio: volumen y búsqueda", volumen_busqueda)
def cache_audio():
    cache = audio.CacheAudio()
    p = tmp / "m" / "sub" / "tono.wav"
    x = {"p": p, "r": str(p), "t": "tono", "a": "prueba"}
    try:
        cache.priorizar([x])
        preparado = cache.obtener(p)
        if not preparado.inicio: raise Exception("no se precargó audio")
        esperado = bytes(preparado.buffer[:2048])
        st = {"p": False, "fin": False, "fr": 0}
        g = audio.flujo(p, st, preparado); next(g)
        if g.send(512) != esperado: raise Exception("se omitió el inicio precargado")
        cache.registrar(p, preparado)
        repetido = cache.obtener(p)
        if not repetido.buffer.startswith(repetido.inicio): raise Exception("no se reutilizó el inicio reciente")
        return "precarga acotada y reutilizable al repetir"
    finally:
        cache.cerrar()
t("caché de audio", cache_audio)
def device_callback():
    import time
    p = tmp / "m" / "sub" / "tono.wav"
    cache = audio.CacheAudio()
    salida = audio.SalidaAudio(miniaudio.PlaybackDevice(backends=[miniaudio.Backend.NULL]))
    try:
        for _ in range(2):
            st = {"p": False, "fin": False, "fr": 0}
            preparado = cache.obtener(p)
            g = audio.flujo(p, st, preparado); next(g)
            salida.reproducir(g, st)
            deadline = time.time() + 5
            while not st["fin"] and time.time() < deadline: time.sleep(.01)
            if not st["fin"] or st["fr"] < 40000: raise Exception("no acabó el callback de audio")
            salida.detener(st)
            cache.registrar(p, preparado)
    finally:
        salida.cerrar()
        cache.cerrar()
    return "dos canciones por un único dispositivo miniaudio"
t("dispositivo persistente", device_callback)
def cola_siguiente():
    pool = [
        {"p": tmp / str(i), "r": str(i), "t": str(i), "a": "prueba"}
        for i in range(4)
    ]
    q = []
    from unittest.mock import patch
    with patch("centromusical.app.aprendizaje.peso", wraps=aprendizaje.peso) as calcular:
        completar_cola(q, pool, {}, {}, pool[0])
    if calcular.call_count != len(pool): raise Exception("se recalcularon los pesos al completar la cola")
    if len(q) != 3 or q[0]["r"] == pool[0]["r"]:
        raise Exception("cola incompleta o repetición inmediata")
    if any(a["r"] == b["r"] for a, b in zip(q, q[1:])):
        raise Exception("repetición consecutiva en cola")
    return "tres canciones próximas sin repetir consecutivamente"
t("cola de reproducción", cola_siguiente)
C.IDX = tmp / "indice.json"; C.LST = tmp / "listas.json"
def idx():
    L = biblioteca.escanear(tmp / "m", True)
    if len(L) != 1 or L[0]["r"] != "sub/tono.wav": raise Exception("índice incorrecto")
    if not .99 <= biblioteca.duracion(L[0]) <= 1.01: raise Exception("duración incorrecta")
    L2 = biblioteca.escanear(tmp / "m", False)
    if not .99 <= biblioteca.duracion(L2[0]) <= 1.01: raise Exception("duración incorrecta con índice existente")
    return f"{len(L2)} canción, duración bajo demanda y caché compatible"
t("índice de música", idx)
def indice_danado():
    from contextlib import redirect_stderr
    import io
    C.IDX = tmp / "indice-danado.json"
    C.IDX.write_text("{", encoding="utf-8")
    with redirect_stderr(io.StringIO()) as avisos:
        L = biblioteca.escanear(tmp / "m", False)
    if len(L) != 1 or "se reconstruirá el índice" not in avisos.getvalue():
        raise Exception("no se reconstruyó el índice dañado")
    if len(almacen.leer_json(C.IDX).get("f", {})) != 1:
        raise Exception("no se guardó el índice reconstruido")
    return "caché corrupta reconstruida con aviso"
t("recuperación del índice", indice_danado)
def indice_formato_invalido():
    from contextlib import redirect_stderr
    import io
    import json
    root = tmp / "m"
    C.IDX = tmp / "indice-formato-invalido.json"
    C.IDX.write_text(json.dumps({"root": str(root), "f": []}), encoding="utf-8")
    with redirect_stderr(io.StringIO()) as avisos:
        L = biblioteca.escanear(root, False)
    if len(L) != 1 or "formato interno no válido" not in avisos.getvalue():
        raise Exception("no se reconstruyó un índice con esquema incorrecto")
    return "esquema de caché inválido reconstruido con aviso"
t("esquema del índice", indice_formato_invalido)
def etiquetas_danadas():
    from contextlib import redirect_stderr
    import io
    root = tmp / "musica-danada"
    root.mkdir(exist_ok=True)
    (root / "roto.flac").write_bytes(b"no es un FLAC")
    C.IDX = tmp / "indice-musica-danada.json"
    with redirect_stderr(io.StringIO()) as avisos:
        L = biblioteca.escanear(root, True)
    if len(L) != 1 or L[0]["t"] != "roto" or "no se pudieron leer las etiquetas" not in avisos.getvalue():
        raise Exception("un archivo de audio dañado no se informó o no se omitió")
    return "archivo dañado omitido del parser con aviso y fallback"
t("etiquetas dañadas", etiquetas_danadas)
def persistencia():
    import json
    p = tmp / "estado.json"
    if almacen.leer_json(p) != {}: raise Exception("archivo inexistente")
    almacen.guardar_json(p, {"nombre": "Música"})
    if almacen.leer_json(p) != {"nombre": "Música"}: raise Exception("guardado JSON")
    p.write_text("{", encoding="utf-8")
    try: almacen.leer_json(p)
    except RuntimeError as e:
        if str(p) not in str(e): raise Exception("error JSON sin ruta")
    else: raise Exception("JSON corrupto aceptado")
    if p.read_text(encoding="utf-8") != "{": raise Exception("archivo corrupto modificado")
    C.LST.write_text(json.dumps({"Prueba": "no es una lista"}), encoding="utf-8")
    try: almacen.cargar_listas()
    except RuntimeError as e:
        if str(C.LST) not in str(e): raise Exception("error de listas sin ruta")
    else: raise Exception("esquema de lista no válido aceptado")
    if json.loads(C.LST.read_text(encoding="utf-8")) != {"Prueba": "no es una lista"}:
        raise Exception("el archivo de listas dañado fue alterado")
    return "escritura atómica y corrupción informada sin borrar datos"
t("persistencia JSON", persistencia)
def persistencia_recientes():
    C.REC = tmp / "recientes.json"
    root = tmp / "m"
    if almacen.cargar_recientes(root):
        raise Exception("historial reciente inexistente no estaba vacío")
    almacen.guardar_recientes(root, ["sub/tono.wav", "otra.wav"])
    if almacen.cargar_recientes(root) != ["sub/tono.wav", "otra.wav"]:
        raise Exception("historial reciente no persistió en orden")
    if almacen.cargar_recientes(tmp / "otra-biblioteca"):
        raise Exception("se mezcló el historial de otra carpeta")
    return "últimas canciones reproducidas guardadas por biblioteca"
t("historial reciente", persistencia_recientes)
def preferencias():
    C.PREF = tmp / "preferencias.json"
    p = almacen.cargar_preferencias()
    if p["modo"] != "modular" or not all(p["modulos"].values()):
        raise Exception("valores iniciales incorrectos")
    p["modo"] = "simple"; p["modulos"]["cola"] = False
    almacen.guardar_preferencias(p)
    if almacen.cargar_preferencias() != p: raise Exception("preferencias no persistieron")
    return "modo y módulos guardados"
t("preferencias de módulos", preferencias)
def pantalla_modular():
    from contextlib import redirect_stdout
    import io
    x = {"p": tmp / "m" / "sub" / "tono.wav", "t": "Tono", "a": "Prueba", "g": "Audio", "d": 65.5}
    salida = io.StringIO()
    with redirect_stdout(salida):
        reproductor.pintar(x, [x], [x], {
            "modo": "modular", "modulos": {"cola": False, "recientes": True, "teclas": False}
        })
    texto = salida.getvalue()
    if "Siguientes:" in texto or "Recientes:" not in texto:
        raise Exception("no se respetaron los módulos independientes")
    if "p pausa" not in texto or "q salir" not in texto:
        raise Exception("se ocultaron los controles esenciales")
    if "v visualizador" not in texto:
        raise Exception("falta la tecla para cambiar visualizadores")
    if "n siguiente" in texto:
        raise Exception("se mostró la ayuda de teclas desactivada")
    if "0:00/1:05" not in texto or "[------------]" not in texto:
        raise Exception("no se mostró la duración ni el progreso inicial")
    salida = io.StringIO()
    with redirect_stdout(salida):
        reproductor.pintar(x, [x], [x], {"modo": "simple", "modulos": {}})
    if "Recientes:" in salida.getvalue():
        raise Exception("modo simple muestra los módulos visuales")
    return "visibilidad independiente y modo simple"
t("interfaz modular", pantalla_modular)
def plugins_visuales():
    import tempfile as tempfile_mod
    from contextlib import redirect_stdout
    from unittest.mock import patch
    import io
    incluidos = descubrir_plugins()
    nombres = [modulo.NOMBRE for modulo in incluidos]
    if nombres[:2] != ["Portada", "Ecualizador"]:
        raise Exception(f"faltan los visualizadores incluidos: {nombres}")
    cancion = {"p": tmp / "m" / "sub" / "tono.wav", "r": "sub/tono.wav", "t": "Tono", "a": "Prueba"}
    if color_cancion(cancion) != color_cancion(cancion):
        raise Exception("el color de canción no es estable")
    if color_cancion(cancion) == color_cancion({**cancion, "r": "otra.wav"}):
        raise Exception("dos rutas de canción recibieron el mismo color")
    salida = io.StringIO()
    with patch("builtins.input", side_effect=["Tono", "1"]), redirect_stdout(salida):
        if menus.buscar([cancion]) != cancion:
            raise Exception("la búsqueda coloreada no devolvió la canción")
    color = color_cancion(cancion)
    if f"\x1b[38;2;{color[0]};{color[1]};{color[2]}m" not in salida.getvalue():
        raise Exception("el color de canción no se aplicó en la biblioteca")
    with tempfile_mod.TemporaryDirectory() as d:
        Path(d, "mivista.py").write_text(
            'NOMBRE = "Mi vista"\ndef render(cancion, contexto): return ["plugin propio"]\n',
            encoding="utf-8",
        )
        cargados = descubrir_plugins(d)
        if "Mi vista" not in [modulo.NOMBRE for modulo in cargados]:
            raise Exception("no se descubrió el plugin personalizado")
    return "plugins propios y colores estables en la biblioteca"
t("plugins visuales", plugins_visuales)
def biblioteca_agrupada():
    from contextlib import redirect_stdout
    from unittest.mock import patch
    import io
    canciones = [
        {"p": tmp / "z.wav", "r": "z.wav", "t": "Vivo", "a": "Rosalía", "g": "Pop"},
        {"p": tmp / "e.wav", "r": "e.wav", "t": "España", "a": "Joaquín Sabina", "g": "Rock"},
        {"p": tmp / "a.wav", "r": "a.wav", "t": "Agua", "a": "Amaral", "g": "Pop"},
    ]
    for modo, grupos in (("a", ("A", "E", "V")), ("r", ("Artista: Amaral", "Artista: Joaquín Sabina")),
                         ("g", ("Género: Pop", "Género: Rock"))):
        salida = io.StringIO()
        with patch("builtins.input", side_effect=["6", modo, ""]), redirect_stdout(salida):
            menus.biblioteca(canciones, {}, {}, {})
        texto = salida.getvalue()
        if any(grupo not in texto for grupo in grupos):
            raise Exception(f"faltan separadores del modo {modo}: {texto}")
    return "catálogo completo con orden alfabético y separadores por artista/género"
t("biblioteca completa agrupada", biblioteca_agrupada)
def busqueda_coincidencias():
    from contextlib import redirect_stdout
    from unittest.mock import patch
    import io
    canciones = [
        {"p": tmp / "uno.wav", "r": "uno.wav", "t": "España", "a": "Joaquín Sabina", "g": "Rock"},
        {"p": tmp / "dos.wav", "r": "dos.wav", "t": "Agua", "a": "Amaral", "g": "Pop"},
    ]
    salida = io.StringIO()
    with patch("builtins.input", side_effect=["espaa", "1"]), redirect_stdout(salida):
        elegida = menus.buscar(canciones)
    if elegida != canciones[0] or "Coincidencias en tu biblioteca" not in salida.getvalue():
        raise Exception("no se ofreció coincidencia tolerante a errores")
    return "coincidencias aproximadas sin distinguir acentos"
t("búsqueda de coincidencias", busqueda_coincidencias)
def importar_favoritos():
    import json
    from plugins.importar_favoritos import importar
    carpeta = tmp / "importar-favoritos"
    carpeta.mkdir(exist_ok=True)
    canciones = [
        {"p": carpeta / "uno.mp3", "r": "uno.mp3", "t": "España", "a": "Joaquín Sabina", "g": "Rock"},
        {"p": carpeta / "dos.mp3", "r": "dos.mp3", "t": "Vivo", "a": "Rosalía", "g": "Pop"},
    ]
    for cancion in canciones:
        cancion["p"].touch()
    lista = carpeta / "favoritos.m3u8"
    lista.write_text("#EXTM3U\nuno.mp3\nno-local.mp3\n", encoding="utf-8")
    P = {}
    if importar(lista, canciones, P) != (1, 1):
        raise Exception("M3U no enlazó rutas locales")
    csv = carpeta / "spotify.csv"
    csv.write_text("Track Name,Artist Name(s)\nEspaña,Joaquín Sabina\nNo local,Desconocido\n", encoding="utf-8")
    P = {}
    if importar(csv, canciones, P) != (1, 1):
        raise Exception("CSV de Spotify no enlazó título y artista")
    archivo_json = carpeta / "spotify.json"
    archivo_json.write_text(json.dumps([
        {"master_metadata_track_name": "España", "master_metadata_album_artist_name": "Joaquín Sabina"},
        {"trackName": "Vivo", "artistName": "Rosalía"},
        {"trackName": "No local", "artistName": "Desconocido"},
    ]), encoding="utf-8")
    P = {}
    if importar(archivo_json, canciones, P) != (2, 1):
        raise Exception("JSON de Spotify no enlazó canciones locales")
    return "M3U/M3U8, CSV y JSON de Spotify con coincidencias locales"
t("importación de favoritos", importar_favoritos)
def ecualizador_tiempo_real():
    st = {"p": False, "fin": False, "fr": 0}
    flujo = audio.flujo(tmp / "m" / "sub" / "tono.wav", st)
    next(flujo)
    try:
        for _ in range(16):
            flujo.send(512)
        muestras = audio.leer_muestras_visuales(st)
        estado = {}
        filas = plugin_ecualizador.render(
            {"r": "sub/tono.wav"},
            {
                "muestras": muestras,
                "frecuencia_muestreo": C.FRECUENCIA // 4,
                "color": (255, 80, 40),
                "estado": estado,
            },
        )
        if len(muestras) != 1024 or len(estado.get("niveles", [])) != 8:
            raise Exception("no se obtuvo una ventana PCM acotada o las ocho bandas")
        if max(estado["niveles"]) <= 0 or not any("█" in fila for fila in filas):
            raise Exception("no se detectó la señal de audio en las barras")
        if not any("\x1b[38;2;255;80;40;1m" in fila for fila in filas):
            raise Exception("las barras no usan el color RGB asignado a la canción")
        return "ocho bandas analizadas desde PCM en tiempo real"
    finally:
        flujo.close()
t("ecualizador en tiempo real", ecualizador_tiempo_real)
def entradas_menu_invalidas():
    from contextlib import redirect_stdout
    from unittest.mock import patch
    import io
    cancion = {"p": tmp / "m" / "sub" / "tono.wav", "r": "sub/tono.wav", "t": "Tono", "a": "Prueba", "g": "Audio"}
    salida = io.StringIO()
    with patch("builtins.input", side_effect=["Tono", "9"]), redirect_stdout(salida):
        if menus.buscar([cancion]) is not None:
            raise Exception("se aceptó una posición fuera de rango")
    if "Número no válido." not in salida.getvalue():
        raise Exception("no se informó la posición inválida")
    listas = {"Favoritas": [cancion["r"]]}
    with patch("builtins.input", side_effect=["-9", ""]), redirect_stdout(io.StringIO()):
        menus.abrir("Favoritas", [cancion], listas)
    if listas["Favoritas"] != [cancion["r"]]:
        raise Exception("un número de canción inválido modificó la lista")
    return "selecciones inválidas informadas sin modificar datos"
t("entradas de menú", entradas_menu_invalidas)
def mpris():
    if not os.environ.get("DBUS_SESSION_BUS_ADDRESS"):
        return "sin sesión D-Bus (integración omitida)"
    import time
    from contextlib import redirect_stdout
    import io
    from centromusical.mpris import MprisService, ejecutar_comando
    servicio = MprisService()
    try:
        servicio.actualizar_pista({"t": "Tono", "a": "Prueba", "d": 10}, {"fr": 4410}, True)
        estado = io.StringIO()
        with redirect_stdout(estado): ejecutar_comando("status")
        if "Playing" not in estado.getvalue() or "Tono" not in estado.getvalue():
            raise Exception("estado MPRIS incompleto")
        for action, expected in (("pause", "pause"), ("play", "play"), ("stop", "stop"), ("next", "next"), ("previous", "previous")):
            ejecutar_comando(action)
            fin = time.time() + 2
            while time.time() < fin:
                if servicio.siguiente_comando() == expected:
                    break
                time.sleep(.01)
            else:
                raise Exception(f"no se recibió la acción {action}")
        ejecutar_comando("volume", .4)
        if servicio.siguiente_comando() != ("volume", .4) or servicio.estado()["volume"] != .4:
            raise Exception("no se aplicó Volume por MPRIS")
        ejecutar_comando("seek", .25)
        if servicio.siguiente_comando() != ("seek_frame", 15435):
            raise Exception("no se aplicó Seek por MPRIS")
        return "estado y controles Play/Pause/Stop/Next/Previous/Volume/Seek"
    finally:
        servicio.close()
t("controles MPRIS", mpris)
def zip_invalido():
    p = tmp / "spotify-invalido.zip"; p.write_bytes(b"no es un ZIP")
    try: spotify_mod.historial(p)
    except ValueError as e:
        if str(p) not in str(e): raise Exception("error ZIP sin ruta")
    else: raise Exception("ZIP inválido aceptado")
    return "ZIP dañado informado con su ruta"
t("historial Spotify inválido", zip_invalido)
def lis():
    L = biblioteca.escanear(tmp / "m", False); P = {}
    import builtins; it = iter(["Prueba"]); builtins.input = lambda *a: next(it)
    menus.anadir(L[0], P); almacen.guardar_listas(P)
    if almacen.leer_json(C.LST) != {"Prueba": ["sub/tono.wav"]}: raise Exception("lista no guardada")
t("listas propias", lis)
def mp3():
    """Crea un mp3 con etiquetas ID3 y portada, y comprueba etiquetas, portada y decodificación."""
    import io
    from PIL import Image
    png = io.BytesIO(); Image.new("RGB", (64, 64), (200, 30, 30)).save(png, "PNG")
    fr = lambda i, d: i.encode() + len(d).to_bytes(4, "big") + b"\0\0" + d
    tx = lambda i, v: fr(i, b"\0" + v.encode("latin-1"))
    body = tx("TIT2", "Cancion Uno") + tx("TPE1", "Artista X") + tx("TCON", "Rock") + fr("APIC", b"\0image/png\0\3\0" + png.getvalue())
    n = len(body); sz = bytes([(n >> 21) & 127, (n >> 14) & 127, (n >> 7) & 127, n & 127])
    audio = (b"\xff\xfb\x90\x64" + b"\0" * 413) * 60
    d = tmp / "mp3"; d.mkdir(exist_ok=True); f = d / "uno.mp3"
    f.write_bytes(b"ID3\3\0\0" + sz + body + audio)
    C.IDX = tmp / "indice_mp3.json"
    L = biblioteca.escanear(d, True)
    if (L[0]["t"], L[0]["a"], L[0]["g"]) != ("Cancion Uno", "Artista X", "Rock"): raise Exception(f"etiquetas mal leídas: {L[0]}")
    if "200;30;30" not in "".join(portada.portada(f)): raise Exception("no se leyó la portada incrustada")
    st = {"p": False, "fin": False, "fr": 0}; g = audio_mod.flujo(f, st); next(g)
    while not st["fin"]: g.send(1024)
    return "etiquetas, portada y decodificación"
t("mp3 con etiquetas y portada", mp3)

t("portada ASCII", lambda: len(portada.portada(tmp / "m" / "sub" / "tono.wav")) == 25 or (_ for _ in ()).throw(Exception("tamaño")))
def portada_danada():
    from contextlib import redirect_stderr
    import io
    cover = tmp / "m" / "sub" / "cover.jpg"
    cover.write_bytes("imagen dañada".encode())
    try:
        with redirect_stderr(io.StringIO()) as avisos:
            filas = portada.portada(tmp / "m" / "sub" / "tono.wav")
        if len(filas) != 25 or "no se pudo leer" not in avisos.getvalue():
            raise Exception("no se aplicó el fallback o no se informó del error")
    finally:
        cover.unlink(missing_ok=True)
    return "fallback a portada neutra sin detener reproducción"
t("portada externa dañada", portada_danada)

# ---- Prueba completa de la aplicación con teclado simulado (pty) ----
def e2e():
    import pty, time, select as sl, zipfile, json, shutil
    root = tmp / "mus"; root.mkdir(); datos = tmp / "datos"
    for n in ("tono1", "tono2", "tono3"):
        w = wave.open(str(root / (n + ".wav")), "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(44100)
        w.writeframes(b"".join(struct.pack("<hh", int(5000 * math.sin(i / 25)), 0) for i in range(44100 * 12))); w.close()
    ev = [{"master_metadata_album_artist_name": "?", "master_metadata_track_name": "tono1", "ms_played": 200000}] * 3
    with zipfile.ZipFile(tmp / "sp.zip", "w") as z: z.writestr("Streaming_History_Audio_0.json", json.dumps(ev))
    env = dict(os.environ, MUSICA_DATOS=str(datos), MUSICA_SIN_AUDIO="1", TERM="xterm")
    pid, fd = pty.fork()
    if pid == 0:
        os.execve(sys.executable, [sys.executable, "-m", "centromusical", str(root), "-s", str(tmp / "sp.zip")], env)
    buf = ""
    def esp(txt, to=15):
        nonlocal buf
        fin = time.time() + to
        while txt not in buf:
            if time.time() > fin: raise Exception(f"no apareció «{txt}»; salida: " + repr(buf[-500:]))
            if sl.select([fd], [], [], .2)[0]:
                try: buf += os.read(fd, 65536).decode("utf8", "ignore")
                except OSError: raise Exception("la app terminó antes de tiempo; salida: " + repr(buf[-700:]))
        buf = buf.split(txt, 1)[1]
    def env_(x): os.write(fd, x.encode()); time.sleep(.15)
    esp("Siguientes:"); esp("Recientes:"); esp("n siguiente")  # cola visible y arranca
    env_("v"); esp("Ecualizador")
    if os.environ.get("DBUS_SESSION_BUS_ADDRESS"):
        from contextlib import redirect_stdout
        import io
        from centromusical.mpris import ejecutar_comando
        ejecutar_comando("pause")
        fin = time.time() + 3
        while time.time() < fin:
            estado = io.StringIO()
            with redirect_stdout(estado): ejecutar_comando("status")
            if "Paused" in estado.getvalue(): break
            time.sleep(.05)
        else: raise Exception("MPRIS no pausó la reproducción")
        ejecutar_comando("play")
        ejecutar_comando("volume", .7)
        time.sleep(.25)
        ejecutar_comando("seek", 1)
        time.sleep(.25)
        ejecutar_comando("stop")
        fin = time.time() + 3
        while time.time() < fin:
            estado = io.StringIO()
            with redirect_stdout(estado): ejecutar_comando("status")
            if "Stopped" in estado.getvalue():
                break
            time.sleep(.05)
        else: raise Exception("MPRIS no detuvo la reproducción")
        import asyncio
        from dbus_next import BusType
        from dbus_next.aio import MessageBus
        async def posicion_mpris():
            bus = await MessageBus(bus_type=BusType.SESSION).connect()
            try:
                intro = await bus.introspect("org.mpris.MediaPlayer2.mscflnx", "/org/mpris/MediaPlayer2")
                proxy = bus.get_proxy_object("org.mpris.MediaPlayer2.mscflnx", "/org/mpris/MediaPlayer2", intro)
                return await proxy.get_interface("org.mpris.MediaPlayer2.Player").get_position()
            finally:
                bus.disconnect()
        fin = time.time() + 3
        while time.time() < fin:
            if asyncio.run(posicion_mpris()) <= 100_000:
                break
            time.sleep(.05)
        else: raise Exception("MPRIS Stop no reinició la posición")
        ejecutar_comando("next")
        esp("Siguientes:")
    env_("a"); esp("nombre nuevo"); env_("Fav\n"); esp("n siguiente")   # añadir a lista
    env_("p"); env_("p")                                 # pausa y reanudar
    env_("b"); esp("BIBLIOTECA"); env_("4\n"); esp("Mis listas"); env_("1\n"); esp("== Fav =="); env_("p\n"); esp("n siguiente")  # reproducir lista
    env_("b"); esp("BIBLIOTECA"); env_("5\n"); esp("Top artistas"); esp("Enter para volver"); env_("\n"); esp("n siguiente")  # estadísticas
    env_("b"); esp("BIBLIOTECA"); env_("2\n"); esp("1."); env_("1\n"); esp("n siguiente")  # géneros
    env_("b"); esp("BIBLIOTECA"); env_("1\n"); esp("buscar:"); env_("tono2\n"); esp("nº:"); env_("1\n"); esp("n siguiente")  # buscar
    env_("b"); esp("BIBLIOTECA"); env_("7\n"); esp("Favoritos (0)")
    env_("+\n"); esp("buscar:"); env_("tono2\n"); esp("nº:"); env_("1\n"); esp("Favoritos (1)")
    env_("p\n"); esp("n siguiente")  # añadir y reproducir un favorito
    env_("b"); esp("BIBLIOTECA"); env_("8\n"); esp("Canciones"); env_("\n"); esp("n siguiente")  # ver historial reciente
    env_("n"); esp("n siguiente")                        # siguiente
    time.sleep(.5)  # espera a que el reproductor procese el siguiente control
    env_("b"); esp("BIBLIOTECA"); env_("4\n"); esp("Mis listas"); env_("n\n"); esp("nombre:"); env_("Otra\n"); esp("Mis listas"); 
    env_("\n"); esp("n siguiente"); env_("q")   # cierra el menú y sale
    t0 = time.time()
    while time.time() - t0 < 10:
        r, st = os.waitpid(pid, os.WNOHANG)
        if r: break
        try:
            if sl.select([fd], [], [], .2)[0]: os.read(fd, 65536)
        except OSError: pass
    else:
        os.kill(pid, 9); raise Exception("no salió con q")
    if os.WEXITSTATUS(st) != 0: raise Exception(f"código de salida {os.WEXITSTATUS(st)}")
    I = json.loads((datos / "indice.json").read_text()); H = json.loads((datos / "aprendizaje.json").read_text())
    P = json.loads((datos / "listas.json").read_text())
    assert len(I["f"]) == 3, "índice"
    assert H["h"].get("t|?|tono1") == 3, "historial Spotify"
    assert "Fav" in P and "Otra" in P and len(P["Fav"]) == 1, "listas"
    assert "Favoritos" in P and len(P["Favoritos"]) == 1, "favoritos"
    R = json.loads((datos / "recientes.json").read_text())
    assert R["root"] == str(root.resolve()) and R["tracks"], "historial reciente"
    assert (datos / "config.json").exists(), "config"
    return "teclas, biblioteca, listas, Spotify, estadísticas y salida"
t("aplicación completa", e2e)
if "--sonido" in sys.argv:
    def son():
        d = miniaudio.PlaybackDevice(); st = {"p": False, "fin": False, "fr": 0}
        d.start(audio.flujo(tmp / "m" / "sub" / "tono.wav", st))
        import time
        while not st["fin"]: time.sleep(.05)
        d.close()
    t("sonido (deberías oír un tono 1 s)", son)
print("\nTODO CORRECTO" if not bad else f"\n{bad} fallo(s)"); sys.exit(1 if bad else 0)
PYEOF
