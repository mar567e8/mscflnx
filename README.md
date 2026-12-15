# Centro Musical
Reproductor de terminal para Linux (x86_64 / aarch64), portátil y offline. Portada ASCII a color y aprendizaje con tu historial de Spotify.

## Empezar
    ./tools/bootstrap.sh   # una vez (descarga Python y librerías)
    ./tools/verificar.sh [--sonido]   # comprueba todo (con --sonido suena un tono)
    ./musica.sh RUTA_MUSICA   # absoluta o relativa; se recuerda para la próxima vez
    ./musica.sh -s zips_spotify   # importa el historial (zip o carpeta)
    ./musica.sh -r            # relee las etiquetas

Teclas: n siguiente · p pausa · a añadir a lista · b biblioteca (buscar, géneros, artistas, mis listas, estadísticas) · q salir

Sin tarjeta de sonido (pruebas/servidor): `MUSICA_SIN_AUDIO=1 ./musica.sh RUTA`. Datos en otra carpeta: `MUSICA_DATOS=/ruta`.
