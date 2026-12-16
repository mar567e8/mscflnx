# Plugins y personalización

`v` rota entre los visualizadores instalados durante la reproducción. El contrato de un visualizador es intencionadamente pequeño: define `NOMBRE` y `render(cancion, contexto)`, que devuelve una lista de líneas de texto. Cada línea puede incluir secuencias ANSI.

## Crear un visualizador

1. Crea `plugins/mi_visualizador.py` junto a este archivo.
2. Define una función `render(cancion, contexto)` que devuelva filas de texto.
3. Reinicia Centro Musical y pulsa `v` para llegar a tu plugin.

Ejemplo mínimo:

```python
NOMBRE = "Mi visualizador"

def render(cancion, contexto):
    color = contexto["color"]  # RGB asignado de forma estable a la pista
    r, g, b = color
    titulo = f"\x1b[38;2;{r};{g};{b}m{cancion['t']}\x1b[0m"
    return [titulo, f"{cancion['a']} - {cancion['t']}"]
```

`cancion` contiene `p` (ruta), `r` (ruta relativa), `t` (título), `a` (artista) y `g` (género). El diccionario `contexto` proporciona:

| Clave | Valor |
|---|---|
| `color` | RGB estable de la canción, como `(255, 120, 40)` |
| `muestras` | Ventana acotada de muestras PCM mono recientes, enteros de 16 bits; puede estar vacía |
| `frecuencia_muestreo` | Frecuencia en Hz de esas muestras |
| `estado` | Diccionario conservado durante la reproducción de esa pista |

Los visualizadores que deban refrescarse mientras suena la canción pueden definir `DINAMICO = True`. El reproductor los actualiza aproximadamente ocho veces por segundo. Mantén `render()` ligero; se ejecuta en el bucle de interfaz, no en el callback de audio. Mantén las filas dentro del espacio del panel (28 columnas por 25 filas) para evitar que se desplace el resto de la pantalla.

## Modificar la interfaz de biblioteca

Las pantallas de búsqueda, categorías, listas y estadísticas están en `biblioteca.py`. La paleta reutilizable está en `paleta.py`; `portada_ascii.py` y `ecualizador.py` son visualizadores incluidos que sirven como ejemplos. El escaneo de archivos y el índice siguen en `centromusical/biblioteca.py`, separados de la interfaz.

Puedes editar esos módulos directamente. El autodescubrimiento reserva esos nombres para los componentes incluidos; los visualizadores personalizados deben usar otro nombre de archivo que termine en `.py`.

## Biblioteca, favoritos y búsquedas

`biblioteca.py` contiene el menú y las vistas por orden alfabético, artista o género; `importar_favoritos.py` reconoce rutas en M3U/M3U8 y filas de canciones/artista en CSV/JSON. La importación enlaza con la biblioteca local y no copia archivos de audio. Favoritos y listas viven en `datos/listas.json`; las últimas 100 reproducciones se guardan por carpeta en `datos/recientes.json`.

## Confianza

Los plugins son código Python y se ejecutan con todos los permisos de tu usuario. Revisa el código antes de usar plugins de terceros. Un plugin inválido se omite con una advertencia; un error durante `render()` se muestra en el panel y no detiene la reproducción.
