#!/bin/sh
# Crea dist/musica-VERSION.tar.gz con Python y librerías dentro + textos de licencia de terceros.
# Uso: ./tools/empaquetar.sh [VERSION]   (antes: ./tools/bootstrap.sh)
set -e
cd "$(dirname "$0")/.."
V=${1:-$(sed -n 's/^__version__ = "\(.*\)"/\1/p' centromusical/__init__.py)}
[ -d runtime ] && [ -d libs ] || { echo "Falta runtime/ o libs/: ejecuta ./tools/bootstrap.sh"; exit 1; }
S=$(mktemp -d); N="musica-$V"; mkdir -p "$S/$N/LICENSES" dist
tar --exclude=.git --exclude=datos --exclude=dist --exclude=__pycache__ -cf - . | tar -xf - -C "$S/$N"
for A in $(ls libs); do
  find libs/$A -path '*.dist-info*' \( -iname 'LICENSE*' -o -iname 'COPYING*' -o -iname 'NOTICE*' \) -type f | while read f; do
    cp "$f" "$S/$N/LICENSES/$A-$(basename $(dirname $(dirname "$f")) .dist-info)-$(basename "$f")" 2>/dev/null || cp "$f" "$S/$N/LICENSES/$A-$(basename "$f")"
  done
  find runtime/$A/python -maxdepth 5 -iname 'LICENSE*' -type f | head -1 | while read f; do cp "$f" "$S/$N/LICENSES/python-$A-LICENSE.txt"; done
done
tar -czf "dist/$N.tar.gz" -C "$S" "$N" && rm -rf "$S"
echo "Creado dist/$N.tar.gz ($(du -h dist/$N.tar.gz | cut -f1)); licencias de terceros incluidas: $(tar -tzf dist/$N.tar.gz | grep -c "LICENSES/.")"
