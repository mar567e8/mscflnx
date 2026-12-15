# Centro Musical
Reproductor de terminal para Linux (x86_64 / aarch64), portátil y offline. Portada ASCII a color, biblioteca, listas propias y aprendizaje con tu historial de Spotify.

## Empezar
    ./tools/bootstrap.sh              # una vez: descarga Python portable y librerías
    ./tools/verificar.sh [--sonido]   # prueba todo (con --sonido suena un tono)
    ./musica.sh RUTA_MUSICA           # absoluta o relativa; se recuerda
    ./musica.sh -s zips_spotify       # importa el historial (zip o carpeta)
    ./musica.sh -r                    # relee las etiquetas

Teclas (cambiables en `config.py`): n siguiente · p pausa · a añadir a lista · b biblioteca · q salir.
Sin tarjeta de sonido: `MUSICA_SIN_AUDIO=1`. Datos en otra carpeta: `MUSICA_DATOS=/ruta`.

## Estructura (cada módulo hace una sola cosa)
| Módulo | Qué hace |
|---|---|
| `config.py` | Rutas, teclas, umbrales, tamaño de portada, formatos. **Empieza por aquí.** |
| `aprendizaje.py` | Puntuaciones y `peso()`: cómo se elige la siguiente canción |
| `spotify.py` | Importa el historial de Spotify |
| `biblioteca.py` | Escanea la música y cachea las etiquetas |
| `almacen.py` | Lee/escribe los JSON de `datos/` |
| `listas.py` | Operaciones sobre listas de reproducción |
| `portada.py` | Portada ASCII a color |
| `audio.py` | Flujo con pausa, dispositivo real y dispositivo nulo |
| `terminal.py` | Teclas sueltas vs. modo normal |
| `menus.py` | Menús de biblioteca, búsqueda, listas y estadísticas |
| `reproductor.py` | Pantalla de reproducción y teclas |
| `app.py` | Argumentos y bucle principal |

## Personalizar (ideas)
- Otro algoritmo de gustos: edita `aprendizaje.peso()`.
- Otra portada o tamaño: `portada.py` / `config.py`.
- Nuevo menú o tecla: añade la función en `menus.py` y engánchala en `reproductor.py`.
- Antes de enviar cambios, ejecuta `./tools/verificar.sh`.

## Licencia
MIT (ver `LICENSE`).
