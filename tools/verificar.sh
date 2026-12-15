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
    import mutagen, PIL, miniaudio
    return f"mutagen {mutagen.version_string}, Pillow {PIL.__version__}, miniaudio {miniaudio.__version__}"
t("librerías", imp)
import miniaudio, musica
tmp = Path(tempfile.mkdtemp())
(tmp / "m" / "sub").mkdir(parents=True)
w = wave.open(str(tmp / "m" / "sub" / "tono.wav"), "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(44100)
w.writeframes(b"".join(struct.pack("<hh", int(6000 * math.sin(i / 20)), 0) for i in range(44100))); w.close()
def dev():
    d = miniaudio.Devices().get_playbacks()
    if not d: raise Exception("no hay dispositivo de audio (ALSA/Pulse/PipeWire)")
    return d[0]["name"]
t("dispositivo de audio", dev)
def dec():
    st = {"p": False, "fin": False, "fr": 0}; g = musica.flujo(tmp / "m" / "sub" / "tono.wav", st); next(g)
    while not st["fin"]: g.send(1024)
    if st["fr"] < 40000: raise Exception("decodificación incompleta")
    return f"{st['fr']} frames"
t("decodificar audio", dec)
musica.IDX = tmp / "indice.json"; musica.LST = tmp / "listas.json"
def idx():
    L = musica.biblioteca(tmp / "m", True)
    if len(L) != 1 or L[0]["r"] != "sub/tono.wav": raise Exception("índice incorrecto")
    L2 = musica.biblioteca(tmp / "m", False); return f"{len(L2)} canción, caché ok"
t("índice de música", idx)
def lis():
    L = musica.biblioteca(tmp / "m", False); P = {}
    import builtins; it = iter(["Prueba"]); builtins.input = lambda *a: next(it)
    musica.anadir(L[0], P); musica.guardarP(P)
    if musica.jload(musica.LST) != {"Prueba": ["sub/tono.wav"]}: raise Exception("lista no guardada")
t("listas propias", lis)
t("portada ASCII", lambda: len(musica.portada(tmp / "m" / "sub" / "tono.wav")) == 25 or (_ for _ in ()).throw(Exception("tamaño")))
if "--sonido" in sys.argv:
    def son():
        d = miniaudio.PlaybackDevice(); st = {"p": False, "fin": False, "fr": 0}
        d.start(musica.flujo(tmp / "m" / "sub" / "tono.wav", st))
        import time
        while not st["fin"]: time.sleep(.05)
        d.close()
    t("sonido (deberías oír un tono 1 s)", son)
print("\nTODO CORRECTO" if not bad else f"\n{bad} fallo(s)"); sys.exit(1 if bad else 0)
PYEOF
