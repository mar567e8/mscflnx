#!/bin/sh
# Descarga Python portable 3.12 y librerías para la arquitectura local (o las de ARCHS).
set -eu
cd "$(dirname "$0")/.."
for C in curl tar python3 uname mktemp; do
  if ! command -v "$C" >/dev/null 2>&1; then
    echo "Falta el comando requerido: $C." >&2
    echo "Instala los requisitos: Debian/Ubuntu: sudo apt install curl tar python3 python3-pip; Arch/CachyOS: sudo pacman -S --needed curl tar python python-pip." >&2
    exit 1
  fi
done
if ! python3 -m pip --version >/dev/null 2>&1; then
  echo "Falta pip para Python 3. Instálalo con python3-pip (Debian/Ubuntu) o python-pip (Arch/CachyOS)." >&2
  exit 1
fi

case "$(uname -m)" in
  x86_64|amd64) HOST_ARCH=x86_64 ;;
  aarch64|arm64) HOST_ARCH=aarch64 ;;
  *) echo "Arquitectura no soportada: $(uname -m). Se requiere x86_64 o aarch64." >&2; exit 1 ;;
esac
ARCH_LIST=${ARCHS:-$HOST_ARCH}
COUNT=0
UNIQUE_ARCHS=
for A in $ARCH_LIST; do
  case "$A" in
    x86_64|aarch64) ;;
    *) echo "Arquitectura no válida en ARCHS: $A (usa x86_64 y/o aarch64)." >&2; exit 1 ;;
  esac
  case " $UNIQUE_ARCHS " in *" $A "*) continue ;; esac
  UNIQUE_ARCHS="${UNIQUE_ARCHS:+$UNIQUE_ARCHS }$A"
  COUNT=$((COUNT + 1))
done
[ "$COUNT" -gt 0 ] || { echo "ARCHS no contiene ninguna arquitectura." >&2; exit 1; }
ARCH_LIST=$UNIQUE_ARCHS

for A in $ARCH_LIST; do
  mkdir -p "runtime/$A" "libs/$A"
  if ! RELEASE_JSON=$(curl -fsSL https://api.github.com/repos/astral-sh/python-build-standalone/releases/latest); then
    echo "No se pudo consultar la descarga del entorno Python para $A. Comprueba tu conexión e inténtalo de nuevo." >&2
    exit 1
  fi
  if ! URL=$(printf '%s\n' "$RELEASE_JSON" | python3 -c 'import json, re, sys
a = sys.argv[1]
try:
    assets = json.load(sys.stdin)["assets"]
except (ValueError, KeyError, TypeError):
    sys.exit("GitHub no devolvió una lista de descargas válida.")
for asset in assets:
    if re.fullmatch(r"cpython-3\.12\.\d+\+\d+-" + re.escape(a) + r"-unknown-linux-gnu-install_only\.tar\.gz", asset["name"]):
        print(asset["browser_download_url"])
        break
else:
    sys.exit("No se encontró el entorno Python 3.12 para " + a + ".")
' "$A"); then
    echo "No se encontró una descarga válida de Python para $A." >&2
    exit 1
  fi
  if [ -z "$URL" ]; then
    echo "La URL de descarga de Python para $A está vacía." >&2
    exit 1
  fi
  ARCHIVE=$(mktemp)
  if ! curl -fsSL "$URL" -o "$ARCHIVE"; then
    rm -f "$ARCHIVE"
    echo "No se pudo descargar Python para $A." >&2
    exit 1
  fi
  if ! tar xzf "$ARCHIVE" -C "runtime/$A"; then
    rm -f "$ARCHIVE"
    echo "No se pudo extraer Python para $A." >&2
    exit 1
  fi
  rm -f "$ARCHIVE"
  L="runtime/$A/python/lib/python3.12"
  rm -rf -- "$L/test" "$L/idlelib" "$L/tkinter" "$L/turtledemo" "$L/ensurepip" "$L/lib2to3" \
    "runtime/$A/python/share" "runtime/$A/python/include" runtime/$A/python/lib/libtcl* runtime/$A/python/lib/libtk*
  python3 -m pip install -q --upgrade --target "libs/$A" --platform "manylinux2014_$A" \
    --python-version 3.12 --implementation cp --abi cp312 --only-binary=:all: -r requirements.txt
  echo "Preparado: $A"
done
echo "Listo para: $ARCH_LIST"
