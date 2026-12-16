# Guía de desarrollo
Para quien quiera tocar el código. Si nunca has contribuido a un proyecto, empieza por `CONTRIBUTING.md`.

## Preparar el entorno
```
./tools/bootstrap.sh              # detecta y prepara la arquitectura local
./tools/verificar.sh              # debe decir TODO CORRECTO
```
Para preparar ambos runtimes y crear un paquete universal:
```
ARCHS="x86_64 aarch64" ./tools/bootstrap.sh
ARCHS="x86_64 aarch64" ./tools/empaquetar.sh
```
`./tools/empaquetar.sh` sin `ARCHS` crea un paquete solo para la arquitectura local; los archivos se guardan en `dist/` e incluyen las licencias de terceros.
Para probar sin altavoces: `MUSICA_SIN_AUDIO=1 ./musica.sh carpeta`. Para no mezclar con tus datos: `MUSICA_DATOS=/tmp/prueba ./musica.sh carpeta`.

## Cómo fluye el programa
```
app.main()
 ├─ biblioteca.escanear()   → lista de canciones (usa el índice en datos/)
 ├─ almacen.cargar_*()      → historial (H), uso (U) y listas (P)
 └─ bucle:
     ├─ elige canción: aprendizaje.peso() (o la cola de una lista)
     ├─ reproductor.reproducir() → audio.flujo() + teclas + plugins visuales
     └─ si pulsas «b» → plugins.biblioteca.mostrar() (terminal en modo normal)
```
Una **canción** es un dict: `p` (ruta), `r` (ruta relativa), `t` título, `a` artista, `g` género. Al empezar a reproducirla, `biblioteca.duracion()` calcula su duración bajo demanda; el reproductor usa los frames PCM para mostrar progreso y sincronizar la posición MPRIS. Para los visualizadores, `audio.flujo()` conserva una ventana pequeña de muestras PCM; el análisis gráfico ocurre en el hilo de interfaz.

## Recetas
**Cambiar una tecla** → `config.TECLAS`.

**Cambiar cómo se eligen las canciones** → `aprendizaje.peso(x, H, U)` devuelve un número: más alto = más probable.

**Añadir una tecla nueva** (p. ej. «m» = silenciar)
1. Añade `silenciar="m"` en `config.TECLAS`.
2. En `reproductor.reproducir()` añade `elif c == T["silenciar"]: ...` junto a las otras teclas.
3. Añádela al texto de ayuda en `reproductor.pintar()`.

**Modificar las pantallas de biblioteca** → `plugins/biblioteca.py`. El módulo mantiene la interfaz y las operaciones de búsqueda/listas separadas del escaneo `centromusical/biblioteca.py`.

**Importar favoritos** → `plugins/importar_favoritos.py` adapta rutas M3U/M3U8 y pares título/artista de CSV/JSON a rutas existentes de la biblioteca.

**Soportar otro formato** → añade la extensión en `config.EXT` (debe poder leerla `miniaudio` y `tinytag`).

**Modificar la portada o el ecualizador** → `plugins/portada_ascii.py` o `plugins/ecualizador.py`.

**Crear un visualizador propio** → añade `plugins/mi_visualizador.py`; sigue el contrato y el ejemplo de [`plugins/README.md`](../plugins/README.md). Pulsa `v` durante la reproducción para rotar visualizadores.

## Datos que se guardan (`datos/`)
`indice.json` (etiquetas), `aprendizaje.json` (historial y uso), `listas.json` (listas y Favoritos), `recientes.json` (hasta 100 reproducciones por carpeta) y `config.json` (última carpeta). Son JSON: se pueden editar a mano.

## Pruebas
`./tools/verificar.sh` comprueba entorno, librerías, audio y búsqueda, volumen, caché, índice y duración, preferencias de módulos, controles MPRIS, etiquetas ID3, listas y **toda la aplicación con teclado simulado**. En Linux con D-Bus, `dbus-run-session -- env CI=true ./tools/verificar.sh` también ejecuta la integración MPRIS. Si añades una función, añade su comprobación allí.

## Publicar una versión
1. Actualiza `CHANGELOG.md`, `__version__` en `centromusical/__init__.py` y `CITATION.cff`.
2. Ejecuta las pruebas y genera un paquete por cada arquitectura compatible.
3. Crea y publica la etiqueta correspondiente, y adjunta los paquetes a una GitHub Release marcada como pre-release si es una beta.

## Dependencias y licencias
Solo librerías con licencia compatible con GPL-3.0 (por ejemplo MIT/BSD/Apache). Anótalas en `THIRD_PARTY_LICENSES.md` y `requirements.txt`.
