#!/bin/sh
# Descarga Python portable 3.12 y librerías para x86_64 y aarch64 (necesita curl, tar, pip del sistema).
set -e
cd "$(dirname "$0")/.."
for A in ${ARCHS:-x86_64 aarch64}; do
  mkdir -p runtime/$A libs/$A
  URL=$(curl -fsSL https://api.github.com/repos/astral-sh/python-build-standalone/releases/latest |
    python3 -c 'import json, re, sys
a = sys.argv[1]
for asset in json.load(sys.stdin)["assets"]:
    if re.fullmatch(r"cpython-3\.12\.\d+\+\d+-" + re.escape(a) + r"-unknown-linux-gnu-install_only\.tar\.gz", asset["name"]):
        print(asset["browser_download_url"])
        break
else:
    sys.exit("No Python 3.12 runtime found for " + a)
' "$A")
  curl -fsSL "$URL" | tar xz -C runtime/$A
  L=runtime/$A/python/lib/python3.12
  rm -rf $L/test $L/idlelib $L/tkinter $L/turtledemo $L/ensurepip $L/lib2to3 runtime/$A/python/share runtime/$A/python/include runtime/$A/python/lib/libtcl* runtime/$A/python/lib/libtk*
  python3 -m pip install -q --target libs/$A --platform manylinux2014_$A --python-version 3.12 --implementation cp --abi cp312 --only-binary=:all: -r requirements.txt
done
echo "Listo. Ejecuta ./musica.sh"
