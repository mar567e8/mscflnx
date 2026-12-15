#!/bin/sh
# Lanzador portátil: usa su propio Python y librerías (x86_64 / aarch64). No necesita instalar nada.
D=$(cd "$(dirname "$0")" && pwd)
A=$(uname -m); case "$A" in amd64) A=x86_64;; arm64) A=aarch64;; esac
[ -x "$D/runtime/$A/python/bin/python3" ] || { echo "Arquitectura no soportada: $A"; exit 1; }
export PYTHONPATH="$D/libs/$A:$D" PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1
exec "$D/runtime/$A/python/bin/python3" -m centromusical "$@"
