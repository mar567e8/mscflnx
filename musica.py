#!/usr/bin/env python3
# Centro Musical (Linux, terminal). Colócalo en la carpeta "musica/" junto a "datos/".
# datos/ = tus mp3 (en subcarpetas si quieres) + zips del historial de Spotify.
# Ejecuta ./musica.sh (trae su propio Python y librerías; no instala nada).
# Teclas: n siguiente | p pausa | m menú | q salir   (salir NO penaliza)
import os, sys, io, json, math, time, zipfile, random, select, termios, tty, collections
from pathlib import Path
from mutagen import File
from mutagen.id3 import ID3
from PIL import Image
import miniaudio

B = Path(__file__).resolve().parent
D = B / "datos"
DB = D / "aprendizaje.json"
W, H_PX = 28, 50  # portada 28 cols x 25 filas


def key(a, t): return a.lower() + "|" + t.lower()


def biblioteca():
    L = []
    for p in sorted(D.rglob("*")):
        if p.suffix.lower() not in (".mp3", ".flac", ".ogg", ".wav"): continue
        try:
            t = File(p, easy=True) or {}
            g = lambda k: (t.get(k) or [""])[0]
            L.append(dict(p=p, t=g("title") or p.stem, a=g("artist") or "?", g=g("genre") or "?"))
        except Exception:
            L.append(dict(p=p, t=p.stem, a="?", g="?"))
    return L


def historial():
    s = collections.Counter()
    for z in D.glob("*.zip"):
        with zipfile.ZipFile(z) as f:
            for n in f.namelist():
                if n.endswith(".json") and "Streaming" in n:
                    for e in json.loads(f.read(n)):
                        a = e.get("master_metadata_album_artist_name") or e.get("artistName")
                        t = e.get("master_metadata_track_name") or e.get("trackName")
                        m = e.get("ms_played", e.get("msPlayed", 0))
                        if a and t:
                            v = 1 if m >= 30000 else -0.5
                            s["t|" + key(a, t)] += v
                            s["a|" + a.lower()] += v
    return dict(s)


def cargar(reparse):
    try:
        d = json.loads(DB.read_text())
    except Exception:
        d = {}
    if reparse or "h" not in d:
        print("Leyendo historial de Spotify...")
        d["h"] = historial()
    d.setdefault("u", {})
    return d["h"], d["u"]


def guardar(H, U):
    DB.write_text(json.dumps({"h": H, "u": U}))


def peso(x, H, U):
    k, a = "t|" + key(x["a"], x["t"]), "a|" + x["a"].lower()
    ts = H.get(k, 0) + U.get(k, 0)
    ar = H.get(a, 0) + U.get(a, 0)
    return max(.1, 1 + 2 * math.log1p(max(ts, 0)) + math.log1p(max(ar, 0)) + min(ts, 0) * .3)


def portada(p):
    im = None
    try:
        for x in ID3(p).getall("APIC"):
            im = Image.open(io.BytesIO(x.data)); break
    except Exception:
        pass
    if not im:
        for n in ("cover.jpg", "folder.jpg", "cover.png"):
            if (p.parent / n).exists():
                im = Image.open(p.parent / n); break
    if not im:
        im = Image.new("RGB", (W, H_PX), (60, 60, 60))
    im = im.convert("RGB").resize((W, H_PX))
    return ["".join("\x1b[38;2;%d;%d;%d;48;2;%d;%d;%dm▀" % (im.getpixel((x, y)) + im.getpixel((x, y + 1)))
                    for x in range(W)) + "\x1b[0m" for y in range(0, H_PX, 2)]


def flujo(path, st):
    g = miniaudio.stream_file(str(path)); next(g)
    n = yield b""
    while True:
        if st["p"] or st["fin"]:
            n = yield b"\0" * (n * 4)
        else:
            try: d = g.send(n)
            except StopIteration:
                st["fin"] = True; continue
            st["fr"] += n
            n = yield d


def reproducir(x, H, U):
    sys.stdout.write("\x1b[2J\x1b[H" + "\n".join(portada(x["p"])) + "\n")
    print(f"\n {x['t']}\n {x['a']} · {x['g']}\n\n n siguiente | p pausa | m menú | q salir")
    st = {"p": False, "fin": False, "fr": 0}
    try:
        dev = miniaudio.PlaybackDevice(); dev.start(flujo(x["p"], st))
    except Exception as e:
        print("\nError de audio:", e); time.sleep(2); return "q"
    r = "fin"
    while not st["fin"]:
        if select.select([sys.stdin], [], [], .2)[0]:
            c = sys.stdin.read(1)
            if c == "p": st["p"] = not st["p"]
            elif c in "nmq": r = c; break
    dev.close()
    pl = st["fr"] / 44100
    k, a = "t|" + key(x["a"], x["t"]), "a|" + x["a"].lower()
    v = 1 if (r == "fin" or (r == "n" and pl >= 30)) else (-.5 if r == "n" else 0)
    if v:
        U[k] = U.get(k, 0) + v; U[a] = U.get(a, 0) + v
    return r


def stats(H, U):
    t = collections.Counter(); a = collections.Counter()
    for d in (H, U):
        for k, v in d.items():
            (t if k[0] == "t" else a)[k[2:]] += v
    print("\nTop artistas:"); [print(f"  {v:6.1f}  {k}") for k, v in a.most_common(10)]
    print("Top canciones:"); [print(f"  {v:6.1f}  {k.replace('|', ' - ')}") for k, v in t.most_common(10)]
    input("\nEnter para volver")


def menu(L, H, U):
    print("\n1 elegir canción | 2 género | 3 artista | 4 estadísticas | Enter volver")
    o = input("> ").strip()
    if o == "1":
        q = input("buscar: ").lower()
        r = [x for x in L if q in (x["t"] + " " + x["a"]).lower()][:15]
        for i, x in enumerate(r): print(f" {i + 1}. {x['a']} - {x['t']}")
        if r:
            try: return r[int(input("nº: ")) - 1], L
            except Exception: pass
    elif o in ("2", "3"):
        c = "g" if o == "2" else "a"
        cats = sorted({x[c] for x in L})
        for i, n in enumerate(cats): print(f" {i + 1}. {n}")
        try:
            n = cats[int(input("nº: ")) - 1]
            return None, [x for x in L if x[c] == n]
        except Exception: pass
    elif o == "4":
        stats(H, U)
    return None, None


def main():
    L = biblioteca()
    if not L:
        sys.exit(f"No hay mp3 en {D}")
    H, U = cargar("-r" in sys.argv)
    pool, ult = L, None
    old = termios.tcgetattr(0)
    try:
        tty.setcbreak(0)
        nxt = None
        while True:
            x = nxt or random.choices(pool, [peso(i, H, U) for i in pool])[0]
            if x is ult and len(pool) > 1 and not nxt: continue
            nxt, ult = None, x
            r = reproducir(x, H, U)
            if r == "q": break
            if r == "m":
                termios.tcsetattr(0, termios.TCSADRAIN, old)
                sys.stdout.write("\x1b[2J\x1b[H")
                nxt, p2 = menu(L, H, U)
                if p2: pool = p2
                tty.setcbreak(0)
    finally:
        termios.tcsetattr(0, termios.TCSADRAIN, old)
        guardar(H, U)


if __name__ == "__main__":
    main()
