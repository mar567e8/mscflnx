# Cambios
Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/).

## [0.1.0] - 2026-12-15
### Añadido
- Reproductor de terminal portátil (x86_64 y aarch64) con su propio Python y librerías.
- Portada ASCII a color, selección con aprendizaje, importación del historial de Spotify.
- Biblioteca (buscar, géneros, artistas, estadísticas) y listas propias.
- Carpeta de música por argumento; índice y datos en `datos/`.
- `tools/bootstrap.sh` y `tools/verificar.sh` (prueba completa con teclado simulado).
- Documentación, guía de desarrollo, CI y licencia MIT.
- Avisos de autoría (SPDX en cada módulo, `NOTICE`, `AUTHORS`, `CITATION.cff`) y `tools/empaquetar.sh` con licencias de terceros.
### Cambiado
- Etiquetas con `tinytag` (MIT) en lugar de `mutagen` (GPL) para facilitar la redistribución.
- Licencia cambiada de MIT a GPL-3.0.
