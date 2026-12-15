#!/bin/sh
# Descarga Python portable 3.12 y librerías para x86_64 y aarch64 (necesita curl, tar, pip del sistema).
set -e
cd "$(dirname "$0")/.."
T=$(curl -sI https://github.com/astral-sh/python-build-standalone/releases/latest | grep -i '^location' | sed 's#.*/tag/##' | tr -d '\r\n')
for A in ${ARCHS:-x86_64 aarch64}; do
  mkdir -p runtime/$A libs/$A
  URL=$(curl -s https://github.com/astral-sh/python-build-standalone/releases/expanded_assets/$T | grep -o "href=\"[^\"]*cpython-3\.12\.[0-9]*+[0-9]*-$A-unknown-linux-gnu-install_only\.tar\.gz\"" | head -1 | sed 's/href="//;s/"$//')
  curl -sL "https://github.com$URL" | tar xz -C runtime/$A
  L=runtime/$A/python/lib/python3.12
  rm -rf $L/test $L/idlelib $L/tkinter $L/turtledemo $L/ensurepip $L/lib2to3 runtime/$A/python/share runtime/$A/python/include runtime/$A/python/lib/libtcl* runtime/$A/python/lib/libtk*
  python3 -m pip install -q --target libs/$A --platform manylinux2014_$A --python-version 3.12 --implementation cp --abi cp312 --only-binary=:all: -r requirements.txt
done
echo "Listo. Ejecuta ./musica.sh"
