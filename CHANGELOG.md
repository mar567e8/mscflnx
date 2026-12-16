# Cambios
Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/).

## [0.2.0-beta.3] - 2026-12-16
### Cambiado
- README enfocado en el público objetivo y una guía más útil para probar y reportar la beta.
- Plantillas de issues piden contexto para reproducir fallos y priorizar solicitudes.
### Corregido
- Las selecciones inválidas en los menús se informan sin alterar listas.
- El escaneo reconstruye índices con formato incorrecto y avisa cuando un archivo desaparece o sus etiquetas no se pueden leer.
- Las listas guardadas con una estructura incorrecta se informan antes de abrir el reproductor, sin sobrescribir el archivo.
- El empaquetado excluye correctamente los entornos locales y evita duplicarlos dentro de los paquetes.

## [0.2.0-beta.4] - 2026-12-16
### Añadido
- Biblioteca completa paginada con orden alfabético, por artista o por género, Favoritos importables y las 100 reproducciones recientes.
- Búsqueda local tolerante a acentos y errores de escritura, con coincidencias priorizadas.
- Importación desde M3U/M3U8 y CSV/JSON de canciones de Spotify, enlazando solo archivos presentes en la biblioteca local.
### Cambiado
- El menú de biblioteca amplía sus opciones sin cambiar los accesos existentes de búsqueda, géneros, artistas, listas y estadísticas.
- Biblioteca y componentes visuales organizados como módulos extensibles; visualizadores intercambiables con `v`, plugins locales y ecualizador de ocho bandas desde el PCM en tiempo real.
- Color estable por canción en la biblioteca, listas y barras del ecualizador.

## [0.2.0-beta.2] - 2026-12-15
### Añadido
- Progreso y duración de la canción en pantalla; la duración se consulta al reproducir para no ralentizar el escaneo de la biblioteca.
- Controles MPRIS para ajustar el volumen y buscar en la pista, además de exponer la duración y la posición actuales.
- Comandos `musica mpris volume 0-1`, `musica mpris seek segundos` y `musica mpris stop`.
- Preparación por defecto de la arquitectura detectada y selección de ambas arquitecturas para crear un paquete universal.
- Comprobaciones previas y mensajes claros para dependencias, descargas y arquitecturas no válidas.
- Paquetes portátiles específicos por arquitectura o universales, con licencias de terceros incluidas.
- La selección de la cola calcula los pesos una vez por llenado, evitando cálculos repetidos para bibliotecas grandes.
### Cambiado
- La CI ejecuta las pruebas MPRIS dentro de una sesión D-Bus aislada.
### Corregido
- MPRIS Stop ahora pausa y reinicia la canción al principio, tanto desde el escritorio como desde la línea de comandos.

## [0.2.0-beta.1] - 2026-12-15
### Añadido
- Interfaz configurable por módulos, con modo simple y controles para mostrar u ocultar teclas, cola y canciones recientes.
- Controles de escritorio MPRIS para pausar, continuar y cambiar canciones desde la barra multimedia o clientes como Waybar.
- Comandos `musica modulos`, `musica modo`, `musica modulo` y `musica mpris`.
- Compatibilidad opcional cuando no hay una sesión D-Bus: la reproducción normal continúa.
- Pruebas para ajustes de módulos y controles MPRIS con una sesión D-Bus aislada.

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
