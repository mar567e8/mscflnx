#!/usr/bin/env python3
# Centro Musical (Linux, terminal). Colócalo en la carpeta "musica/" junto a "datos/".
# Uso: ./musica.sh [RUTA_MUSICA] [-s SPOTIFY_ZIP_O_CARPETA] [-r]
# datos/ (interna, se crea sola) guarda el índice de tus canciones, el aprendizaje y la última ruta.
# Ejecuta ./musica.sh (trae su propio Python y librerías; no instala nada).
# Teclas: n siguiente | p pausa | m menú | q salir   (salir NO penaliza)
import argparse, threading, os, sys, io, json, math, time, zipfile, random, select, termios, tty, collections
from pathlib import Path
from mutagen import File
from mutagen.id3 import ID3
from PIL import Image
import miniaudio

B = Path(__file__).resolve().parent
D = Path(os.environ.get("MUSICA_DATOS") or B / "datos")
DB = D / "aprendizaje.json"
IDX = D / "indice.json"
CFG = D / "config.json"
EXT = (".mp3", ".flac", ".ogg", ".wav")
W, H_PX = 28, 50  # portada 28 cols x 25 filas


def key(a, t): return a.lower() + "|" + t.lower()


def jload(p):
    try: return json.loads(p.read_text())
    except Exception: return {}


def biblioteca(root, forzar):
    old = jload(IDX)
    old = old.get("f", {}) if old.get("root") == str(root) and not forzar else {}
    nuevo, L = {}, []
    for p in sorted(root.rglob("*")):
        if p.suffix.lower() not in EXT: continue
        rel, st = str(p.relative_to(root)), p.stat()
        e = old.get(rel)
        if not e or e["m"] != st.st_mtime or e["s"] != st.st_size:
            try:
                t = File(p, easy=True) or {}
                g = lambda k: (t.get(k) or [""])[0]
                e = dict(t=g("title") or p.stem, a=g("artist") or "?", g=g("genre") or "?")
            except Exception:
                e = dict(t=p.stem, a="?", g="?")
            e.update(m=st.st_mtime, s=st.st_size)
        nuevo[rel] = e
        L.append(dict(p=p, r=rel, t=e["t"], a=e["a"], g=e["g"]))
    IDX.write_text(json.dumps({"root": str(root), "f": nuevo}))
    return L


def historial(ruta):
    s = collections.Counter()
    for z in ([ruta] if ruta.is_file() else sorted(ruta.glob("*.zip"))):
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


def cargar(spotify):
    d = jload(DB)
    if spotify:
        print("Leyendo historial de Spotify...")
        d["h"] = historial(Path(spotify).expanduser())
    return d.get("h", {}), d.get("u", {})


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


OLD = None
LST = D / "listas.json"


def guardarP(P): LST.write_text(json.dumps(P))


def fuera(fn):
    termios.tcsetattr(0, termios.TCSADRAIN, OLD)
    try: return fn()
    finally: tty.setcbreak(0)


def pintar(x):
    sys.stdout.write("\x1b[2J\x1b[H" + "\n".join(portada(x["p"])) + "\n")
    print(f"\n {x['t']}\n {x['a']} · {x['g']}\n\n n siguiente | p pausa | a añadir a lista | b biblioteca | q salir")


def anadir(x, P):
    print()
    ns = sorted(P)
    for i, n in enumerate(ns): print(f" {i + 1}. {n}")
    o = input("nº de lista o nombre nuevo (Enter cancela): ").strip()
    if not o: return
    n = ns[int(o) - 1] if o.isdigit() and 0 < int(o) <= len(ns) else o
    P.setdefault(n, [])
    if x["r"] not in P[n]: P[n].append(x["r"])
    guardarP(P)


class Nulo:  # "dispositivo" sin sonido (pruebas / máquinas sin audio): MUSICA_SIN_AUDIO=1
    def start(self, g):
        next(g); self.on = True
        def run():
            while self.on:
                g.send(1024); time.sleep(1024 / 44100)
        threading.Thread(target=run, daemon=True).start()
    def close(self): self.on = False


def reproducir(x, H, U, P):
    pintar(x)
    st = {"p": False, "fin": False, "fr": 0}
    try:
        dev = Nulo() if os.environ.get("MUSICA_SIN_AUDIO") else miniaudio.PlaybackDevice(); dev.start(flujo(x["p"], st))
    except Exception as e:
        print("\nError de audio:", e); time.sleep(2); return "q"
    r = "fin"
    while not st["fin"]:
        if select.select([sys.stdin], [], [], .2)[0]:
            c = sys.stdin.read(1)
            if c == "p": st["p"] = not st["p"]
            elif c == "a":
                pv = st["p"]; st["p"] = True
                fuera(lambda: anadir(x, P)); pintar(x); st["p"] = pv
            elif c in "nmbq": r = "m" if c == "b" else c; break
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


def buscar(L):
    q = input("buscar: ").lower()
    r = [x for x in L if q in (x["t"] + " " + x["a"]).lower()][:15]
    for i, x in enumerate(r): print(f" {i + 1}. {x['a']} - {x['t']}")
    try: return r[int(input("nº: ")) - 1]
    except Exception: return None


def abrir(n, L, P):
    por = {x["r"]: x for x in L}
    while True:
        T = [por[r] for r in P[n] if r in por]
        print(f"\n== {n} ==")
        for i, x in enumerate(T): print(f" {i + 1}. {x['a']} - {x['t']}")
        o = input("p reproducir | + añadir | -nº quitar | x borrar lista | Enter volver: ").strip()
        if o == "p" and T: return T
        elif o == "+":
            x = buscar(L)
            if x: P[n].append(x["r"]); guardarP(P)
        elif o[:1] == "-" and o[1:].isdigit():
            try: P[n].remove(T[int(o[1:]) - 1]["r"]); guardarP(P)
            except Exception: pass
        elif o == "x": del P[n]; guardarP(P); return None
        elif not o: return None


def listas(L, P):
    while True:
        ns = sorted(P)
        print("\nMis listas:")
        for i, n in enumerate(ns): print(f" {i + 1}. {n} ({len(P[n])})")
        o = input("n nueva | nº abrir | Enter volver: ").strip()
        if not o: return None
        if o == "n":
            n = input("nombre: ").strip()
            if n: P.setdefault(n, []); guardarP(P)
        elif o.isdigit() and 0 < int(o) <= len(ns):
            T = abrir(ns[int(o) - 1], L, P)
            if T: return T


def menu(L, H, U, P):
    print("\nBIBLIOTECA: 1 buscar | 2 géneros | 3 artistas | 4 mis listas | 5 estadísticas | Enter volver")
    o = input("> ").strip()
    if o == "1":
        x = buscar(L)
        if x: return x, L, None
    elif o in ("2", "3"):
        c = "g" if o == "2" else "a"
        cats = sorted({x[c] for x in L})
        for i, n in enumerate(cats): print(f" {i + 1}. {n}")
        try:
            n = cats[int(input("nº: ")) - 1]
            return None, [x for x in L if x[c] == n], None
        except Exception: pass
    elif o == "4":
        T = listas(L, P)
        if T: return None, None, T
    elif o == "5": stats(H, U)
    return None, None, None


def main():
    ap = argparse.ArgumentParser(description="Centro Musical")
    ap.add_argument("ruta", nargs="?", help="carpeta de música (absoluta o relativa); se recuerda")
    ap.add_argument("-s", "--spotify", help="zip o carpeta con zips del historial de Spotify (sustituye al anterior)")
    ap.add_argument("-r", "--rescan", action="store_true", help="releer las etiquetas de todos los archivos")
    ar = ap.parse_args()
    D.mkdir(exist_ok=True)
    ruta = ar.ruta or jload(CFG).get("ruta")
    if not ruta: sys.exit("Indica la carpeta de música: ./musica.sh RUTA")
    root = Path(ruta).expanduser().resolve()
    if not root.is_dir(): sys.exit(f"No existe la carpeta: {root}")
    CFG.write_text(json.dumps({"ruta": str(root)}))
    L = biblioteca(root, ar.rescan)
    if not L: sys.exit(f"No hay música en {root}")
    H, U = cargar(ar.spotify)
    global OLD
    OLD = termios.tcgetattr(0)
    P = jload(LST); pool, ult, nxt, cola = L, None, None, []
    try:
        tty.setcbreak(0)
        while True:
            if nxt: x, nxt = nxt, None
            elif cola: x = cola.pop(0)
            else:
                x = random.choices(pool, [peso(i, H, U) for i in pool])[0]
                if x is ult and len(pool) > 1: continue
            ult = x
            r = reproducir(x, H, U, P)
            if r == "q": break
            if r == "m":
                sys.stdout.write("\x1b[2J\x1b[H")
                n2, p2, c2 = fuera(lambda: menu(L, H, U, P))
                nxt = n2
                if p2: pool = p2
                if n2 or p2 or c2: cola = list(c2) if c2 else []
    finally:
        termios.tcsetattr(0, termios.TCSADRAIN, OLD)
        guardar(H, U)


if __name__ == "__main__":
    main()
