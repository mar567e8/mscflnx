# Guía de desarrollo
Para quien quiera tocar el código. Si nunca has contribuido a un proyecto, empieza por `CONTRIBUTING.md`.

## Preparar el entorno
```
./tools/bootstrap.sh              # (con ARCHS=$(uname -m) descarga solo tu arquitectura)
./tools/verificar.sh              # debe decir TODO CORRECTO
```
Para probar sin altavoces: `MUSICA_SIN_AUDIO=1 ./musica.sh carpeta`. Para no mezclar con tus datos: `MUSICA_DATOS=/tmp/prueba ./musica.sh carpeta`.

## Cómo fluye el programa
```
app.main()
 ├─ biblioteca.escanear()   → lista de canciones (usa el índice en datos/)
 ├─ almacen.cargar_*()      → historial (H), uso (U) y listas (P)
 └─ bucle:
     ├─ elige canción: aprendizaje.peso() (o la cola de una lista)
     ├─ reproductor.reproducir() → audio.flujo() + teclas
     └─ si pulsas «b» → menus.biblioteca() (terminal en modo normal)
```
Una **canción** es un dict: `p` (ruta), `r` (ruta relativa), `t` título, `a` artista, `g` género.

## Recetas
**Cambiar una tecla** → `config.TECLAS`.

**Cambiar cómo se eligen las canciones** → `aprendizaje.peso(x, H, U)` devuelve un número: más alto = más probable.

**Añadir una tecla nueva** (p. ej. «m» = silenciar)
1. Añade `silenciar="m"` en `config.TECLAS`.
2. En `reproductor.reproducir()` añade `elif c == T["silenciar"]: ...` junto a las otras teclas.
3. Añádela al texto de ayuda en `reproductor.pintar()`.

**Añadir una opción al menú de biblioteca**
1. Escribe la función en `menus.py` (usa `input()`/`print()`, aquí el terminal está en modo normal).
2. Engánchala en `menus.biblioteca()`: `elif o == "6": ...`. Devuelve `(canción, grupo, cola)` si quieres que suene algo.

**Soportar otro formato** → añade la extensión en `config.EXT` (debe poder leerla `miniaudio` y `tinytag`).

**Cambiar la portada** → `portada.py` (usa medios bloques `▀` con colores de 24 bits).

## Datos que se guardan (`datos/`)
`indice.json` (etiquetas), `aprendizaje.json` (historial y uso), `listas.json` (listas), `config.json` (última carpeta). Son JSON: se pueden editar a mano.

## Pruebas
`./tools/verificar.sh` comprueba entorno, librerías, audio, índice, etiquetas ID3 y portada de un mp3 de prueba, listas y **toda la aplicación con teclado simulado**. Si añades una función, añade su comprobación allí.

## Publicar una versión
1. Actualiza `CHANGELOG.md` y `__version__` en `centromusical/__init__.py`.
2. `git tag -a v0.2.0 -m "v0.2.0" && git push --tags`.

## Dependencias y licencias
Solo librerías con licencia compatible con GPL-3.0 (por ejemplo MIT/BSD/Apache). Anótalas en `THIRD_PARTY_LICENSES.md` y `requirements.txt`.
