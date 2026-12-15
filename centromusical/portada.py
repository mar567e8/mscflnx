"""Portada en ASCII a color (medios bloques ▀ con colores de 24 bits)."""
import io
from mutagen.id3 import ID3
from PIL import Image
from . import config as C


def portada(p):
    im = None
    try:
        for x in ID3(p).getall("APIC"):
            im = Image.open(io.BytesIO(x.data)); break
    except Exception:
        pass
    if not im:
        for n in C.PORTADA_ARCHIVOS:
            if (p.parent / n).exists():
                im = Image.open(p.parent / n); break
    w, h = C.PORTADA_ANCHO, C.PORTADA_ALTO_PX
    if not im: im = Image.new("RGB", (w, h), (60, 60, 60))
    im = im.convert("RGB").resize((w, h))
    return ["".join("\x1b[38;2;%d;%d;%d;48;2;%d;%d;%dm▀" % (im.getpixel((x, y)) + im.getpixel((x, y + 1)))
                    for x in range(w)) + "\x1b[0m" for y in range(0, h, 2)]
