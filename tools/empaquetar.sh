#!/bin/sh
# Empaqueta la arquitectura local; ARCHS="x86_64 aarch64" crea un paquete universal.
# Uso: ./tools/empaquetar.sh [VERSION]
set -eu
cd "$(dirname "$0")/.."
V=${1:-$(sed -n 's/^__version__ = "\(.*\)"/\1/p' centromusical/__init__.py)}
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
  [ -x "runtime/$A/python/bin/python3" ] && [ -d "libs/$A" ] || {
    echo "Falta el entorno para $A; ejecuta ARCHS=$A ./tools/bootstrap.sh." >&2
    exit 1
  }
  UNIQUE_ARCHS="${UNIQUE_ARCHS:+$UNIQUE_ARCHS }$A"
  COUNT=$((COUNT + 1))
done
[ "$COUNT" -gt 0 ] || { echo "ARCHS no contiene ninguna arquitectura." >&2; exit 1; }
ARCH_LIST=$UNIQUE_ARCHS

if [ "$COUNT" -eq 1 ]; then
  SUFFIX=$ARCH_LIST
else
  SUFFIX=universal
fi
S=$(mktemp -d)
trap 'rm -rf "$S"' EXIT
N="musica-$V-$SUFFIX"
mkdir -p "$S/$N/LICENSES" "$S/$N/runtime" "$S/$N/libs" dist
tar --exclude=.git --exclude=./.git --exclude=datos --exclude=./datos \
  --exclude=dist --exclude=./dist --exclude=__pycache__ --exclude=./__pycache__ \
  --exclude=runtime --exclude=./runtime --exclude=libs --exclude=./libs \
  -cf - . | tar -xf - -C "$S/$N"
for A in $ARCH_LIST; do
  cp -a "runtime/$A" "$S/$N/runtime/$A"
  cp -a "libs/$A" "$S/$N/libs/$A"
  find "libs/$A" -path '*.dist-info*' \( -iname 'LICENSE*' -o -iname 'COPYING*' -o -iname 'NOTICE*' \) -type f | while IFS= read -r f; do
    cp "$f" "$S/$N/LICENSES/$A-$(basename "$(dirname "$(dirname "$f")")" .dist-info)-$(basename "$f")" 2>/dev/null || cp "$f" "$S/$N/LICENSES/$A-$(basename "$f")"
  done
  find "runtime/$A/python" -maxdepth 5 -iname 'LICENSE*' -type f | head -1 | while IFS= read -r f; do
    cp "$f" "$S/$N/LICENSES/python-$A-LICENSE.txt"
  done
done
tar -czf "dist/$N.tar.gz" -C "$S" "$N"
echo "Creado dist/$N.tar.gz ($(du -h "dist/$N.tar.gz" | cut -f1)); arquitecturas: $ARCH_LIST"
echo "Licencias de terceros incluidas: $(tar -tzf "dist/$N.tar.gz" | grep -c "LICENSES/.")"
