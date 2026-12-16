# 🎵 Centro Musical

Un reproductor de música local, **offline y adaptativo para la terminal de Linux**. Muestra portadas, aprende de lo que escuchas y ofrece biblioteca, listas y controles multimedia sin depender de una nube.

```
 ▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀      ← la portada, dibujada con colores
 ▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀

 Canción Uno
 Artista X · Rock

 n siguiente | p pausa | v visualizador | a añadir a lista | b biblioteca | q salir
```

**Español** · [English](README.en.md)

**Última release:** [v0.2.0-beta.4: notas y descargas](https://github.com/mar567e8/mscflnx/releases/tag/v0.2.0-beta.4).

## Índice
- [Qué hace](#que-hace)
- [Para quién es](#para-quien)
- [Guía rápida](#guia-rapida)
- [Ayuda a probar la beta](#probar-beta)
- [Teclas](#teclas)
- [Biblioteca y listas](#biblioteca-listas)
- [Importar Spotify](#importar-spotify)
- [Otros comandos](#otros-comandos)
- [Módulos y controles](#modulos-controles)
- [Solución de problemas](#solucion-problemas)
- [Cómo está hecho](#como-esta-hecho)
- [Personalización](#personalizacion)
- [Contribuir](#contribuir)
- [Autoría y licencia](#autoria-licencia)

<a id="que-hace"></a>
## ✨ Qué hace
- Reproduce **mp3, flac, ogg y wav** de la carpeta que tú elijas (absoluta o relativa).
- **Aprende** de lo que escuchas y salta menos las canciones que te gustan. Opcional: importa tu historial de Spotify.
- **Biblioteca** (tecla `b`): buscar, géneros, artistas, tus listas y estadísticas.
- **Visualizadores extensibles**: pulsa `v` para cambiar entre portada ASCII y ecualizador de ocho bandas en tiempo real; los plugins de `plugins/` añaden visualizadores propios.
- **Colores por canción**: la biblioteca asigna un color estable a cada pista y el ecualizador utiliza ese mismo color.
- **Listas propias** (tecla `a` para añadir lo que suena).
- **Cola y caché ligera**: prepara un fragmento corto de las 3 canciones siguientes, conserva el inicio de las 3 últimas de la sesión para repetirlas más rápido, mantiene abierto el dispositivo de audio entre canciones y muestra ambas listas. No carga canciones completas en memoria.
- **Interfaz por módulos**: elige el modo modular o una pantalla simple, y muestra u oculta por separado la ayuda de teclas, la cola y las canciones recientes.
- **Controles de escritorio (MPRIS)**: aparece en los controles multimedia de escritorios Linux y clientes como Waybar; permite pausar, continuar, cambiar de canción, buscar y ajustar el volumen. La pantalla muestra el progreso y la duración. No necesita una ventana gráfica y funciona en Hyprland si hay una sesión D-Bus.
- **Portátil**: lleva su propio Python y sus librerías. Compatible con Linux de 64 bits con glibc en x86_64 y ARM64 (aarch64). La CI está configurada para Ubuntu en ambas arquitecturas; se buscan pruebas de usuarios en CachyOS, Arch e Hyprland. Alpine/musl no está soportado.
- **Funciona en Hyprland**: es una aplicación de terminal, no necesita un escritorio concreto. Ábrela en tu terminal habitual (por ejemplo, Kitty, foot o Alacritty); el audio usa el backend de sonido configurado en tu sistema.

<a id="para-quien"></a>
## Para quién es

Para quien ya tiene archivos de música y quiere una experiencia sencilla en terminal, con selección que aprende de lo que escucha y datos locales. No intenta reemplazar servicios de streaming ni ser un centro multimedia gráfico.

<a id="guia-rapida"></a>
## 🚀 Guía rápida para novatos
No hace falta saber programar. Solo copiar y pegar comandos en la **terminal** (en la mayoría de escritorios se abre con `Ctrl+Alt+T`, o buscando "Terminal" en el menú).

**Necesitas:** Linux, `curl`, `tar`, Python 3 con `pip`, conexión a internet **solo para la primera preparación**, y música en una carpeta.

**Herramientas para instalar:** en Debian/Ubuntu:
```sh
sudo apt update
sudo apt install git curl tar python3 python3-pip
```
En Arch/CachyOS:
```sh
sudo pacman -S --needed git curl tar python python-pip
```
Son herramientas para descargar el entorno portable; Centro Musical no instala sus librerías en el Python del sistema. Si en CachyOS/Hyprland no tienes audio, comprueba que tu sesión de PipeWire/PulseAudio/ALSA esté funcionando (en PipeWire suelen usarse `pipewire-alsa`, `pipewire-pulse` y `wireplumber`).

Si usas PipeWire y te faltan esos componentes en Arch/CachyOS:
```sh
sudo pacman -S --needed pipewire pipewire-alsa pipewire-pulse wireplumber
```

**1. Descarga el proyecto**
```
git clone https://github.com/mar567e8/mscflnx.git
cd mscflnx
```
(Si no tienes `git`, en la página del repositorio pulsa **Code → Download ZIP**, descomprime y entra en la carpeta con `cd`.)

**2. Prepara el entorno (una sola vez)** — descarga Python y las librerías de la arquitectura actual dentro de la carpeta, sin tocar tu Python del sistema:
```
./tools/bootstrap.sh
```
Si falta alguna herramienta, el script te indicará cuál instalar. Para preparar un paquete universal que incluya x86_64 y ARM64:
```
ARCHS="x86_64 aarch64" ./tools/bootstrap.sh
```

**3. Comprueba que todo funciona**
```
./tools/verificar.sh --sonido
```
Debe terminar con `TODO CORRECTO` y oirás un tono corto.

**4. ¡A escuchar!** Dile dónde está tu música:
```
./musica.sh ~/Música
```
La próxima vez basta con `./musica.sh`: recuerda la carpeta.

<a id="probar-beta"></a>
## Ayuda a probar la beta

Si la pruebas, informa de qué funcionó y qué no mediante un [issue](https://github.com/mar567e8/mscflnx/issues/new/choose). Incluye distro y versión, arquitectura (`uname -m`), terminal, backend de audio y la salida de `./tools/verificar.sh`. Las pruebas reales en CachyOS, Hyprland y ARM64 son especialmente útiles.

<a id="teclas"></a>
## ⌨️ Teclas
| Tecla | Acción |
|---|---|
| `n` | Siguiente canción |
| `p` | Pausa / continuar |
| `a` | Añadir la canción que suena a una lista (existente o nueva) |
| `b` | Abrir la biblioteca |
| `v` | Rotar entre portada, ecualizador y visualizadores propios |
| `q` | Salir (no penaliza la canción) |

En los menús escribes el **número** de la opción y pulsas Enter. Enter solo = volver.

<a id="biblioteca-listas"></a>
## 📚 Biblioteca y listas
Pulsa `b`: **1** buscar · **2** géneros · **3** artistas · **4** listas · **5** estadísticas · **6** todas las canciones · **7** Favoritos · **8** reproducidas recientemente. La búsqueda tolera acentos y errores pequeños; muestra coincidencias locales.

En **todas las canciones** puedes elegir orden alfabético, artista o género; los dos últimos muestran encabezados y separadores por categoría. La lista se pagina de 30 en 30: `n`/`p` cambia de página y el número reproduce una canción.

En **Favoritos**, `+` busca canciones locales y `i` importa listas M3U/M3U8 o exportaciones CSV/JSON de Spotify. Solo se añaden pistas que coinciden con la biblioteca local. En otras listas: `n` crea una, el número la abre; dentro: `p` reproducir, `+` añadir canciones, `-2` quitar la nº 2, `x` borrar la lista.

**Reproducidas recientemente** conserva hasta 100 canciones en orden de reproducción para la carpeta de música actual.

<a id="importar-spotify"></a>
## 🎧 Importar tu historial de Spotify (opcional)
Sirve para que el programa conozca tus gustos desde el primer día.
1. En Spotify (web) → **Cuenta → Privacidad** → pide **"Historial de streaming ampliado"**. Te enviarán un `.zip` por correo (puede tardar días).
2. Guárdalo y ejecuta: `./musica.sh -s ruta/al/archivo.zip` (también vale una carpeta con varios zips).

Tus datos se quedan en tu ordenador, dentro de `datos/`.

<a id="otros-comandos"></a>
## 🧰 Otros comandos
```
./musica.sh -r        # releer las etiquetas de toda la música (si cambiaste archivos)
MUSICA_SIN_AUDIO=1 ./musica.sh   # sin tarjeta de sonido (pruebas)
MUSICA_DATOS=/ruta ./musica.sh   # guardar los datos en otra carpeta
```

<a id="modulos-controles"></a>
## 🧩 Módulos y controles de escritorio
La pantalla modular viene activada por defecto. Los ajustes se guardan en `datos/preferencias.json`:
```
./musica.sh modulos                         # ver el modo y los módulos
./musica.sh modo simple                     # mostrar solo lo esencial
./musica.sh modo modular                    # volver a la pantalla modular
./musica.sh modulo cola ocultar             # ocultar la cola
./musica.sh modulo recientes ocultar        # ocultar las canciones recientes
./musica.sh modulo teclas ocultar           # ocultar atajos secundarios
./musica.sh modulo mpris ocultar            # desactivar controles de escritorio
./musica.sh modulo cola mostrar             # volver a mostrar un módulo
./musica.sh mpris volume 0.5                # establecer el volumen al 50 %
./musica.sh mpris seek 30                   # avanzar 30 segundos (-10 retrocede)
```
Aunque ocultes las teclas secundarias, `p` (pausa), `v` (visualizador) y `q` (salir) siguen funcionando y se muestran. Las acciones `./musica.sh mpris status|play|pause|toggle|stop|next|previous` controlan un reproductor que ya esté abierto en la misma sesión de escritorio; `stop` pausa y reinicia la canción al principio. También puedes usar `./musica.sh mpris volume 0.5` para fijar el volumen al 50 % o `./musica.sh mpris seek 30` para avanzar 30 segundos (`-10` retrocede). Para la integración automática, deja activado el módulo MPRIS; si no hay sesión D-Bus, la reproducción normal sigue funcionando.

<a id="solucion-problemas"></a>
## 🩺 Si algo falla
| Problema | Solución |
|---|---|
| `Permission denied` al ejecutar | `chmod +x musica.sh tools/*.sh` |
| `falta runtime/...` | Ejecuta primero `./tools/bootstrap.sh` |
| `Arquitectura no soportada` | Solo x86_64 y ARM64. En Raspberry Pi usa un sistema de **64 bits** |
| No suena | Prueba `./tools/verificar.sh --sonido`. Revisa que el volumen no esté en silencio y que haya salida de audio (ALSA, PulseAudio o PipeWire) |
| `No hay música en ...` | Comprueba la ruta; solo busca mp3, flac, ogg y wav (también en subcarpetas) |
| Portada con colores raros | Usa un terminal moderno (GNOME Terminal, Konsole, kitty, Alacritty…) |
| Distros muy antiguas o sin glibc (Alpine) | Se necesita Linux de 64 bits con glibc; Alpine/musl no es compatible |
| CachyOS/Hyprland sin sonido | Comprueba que PipeWire/PulseAudio esté activo en tu sesión y que `pipewire-alsa` esté instalado si usas PipeWire |

¿Sigue fallando? Abre un *issue* con el resultado de `./tools/verificar.sh`.

<a id="como-esta-hecho"></a>
## 🧩 ¿Cómo está hecho?
El código está separado por responsabilidades. La biblioteca personalizable y los visualizadores están en `plugins/`; el motor y la reproducción permanecen en `centromusical/`.

| Ruta | Responsabilidad |
|---|---|
| `plugins/biblioteca.py` | Pantallas de búsqueda, géneros, artistas, listas y estadísticas |
| `plugins/portada_ascii.py` | Carga y dibujo ASCII de portadas |
| `plugins/ecualizador.py` | Análisis de audio y barras de frecuencia |
| `plugins/paleta.py` | Asignación estable de colores por canción |
| `centromusical/biblioteca.py` | Escaneo, índice de etiquetas y duración |
| `centromusical/audio.py` | Flujo PCM, volumen, búsqueda, caché y salida de audio |
| `centromusical/reproductor.py` | Pantalla común, teclas y conexión con visualizadores/MPRIS |
| `centromusical/config.py` | Rutas, teclas, umbrales, portada y formatos. **Empieza aquí** |
| `centromusical/almacen.py` | Lectura y escritura de los datos locales |
| `centromusical/app.py` | Argumentos de inicio y bucle principal |

### Crear un visualizador
Añade un archivo `plugins/mi_visualizador.py` con un nombre y una función `render(cancion, contexto)` que devuelva una lista de líneas de texto:

```python
NOMBRE = "Mi visualizador"

def render(cancion, contexto):
    color = contexto["color"]  # RGB estable de la canción
    muestras = contexto["muestras"]  # ventana PCM reciente, en mono
    return [f"{cancion['a']} - {cancion['t']}", f"muestras: {len(muestras)}"]
```

Reinicia el reproductor y pulsa `v` hasta llegar a tu visualizador. Los plugins son código Python local y se ejecutan con los permisos de tu usuario: instala solo plugins cuyo código consideres confiable. La guía completa está en [`plugins/README.md`](plugins/README.md).

<a id="personalizacion"></a>
## 🛠️ Personalízalo
- Cambiar teclas, tamaño de portada o formatos → `centromusical/config.py`.
- Otro algoritmo de gustos → `aprendizaje.peso()`.
- Biblioteca y visualizadores → `plugins/` y [`plugins/README.md`](plugins/README.md).
- Arquitectura y pruebas → guía completa en [docs/DESARROLLO.md](docs/DESARROLLO.md).

<a id="contribuir"></a>
## 🤝 Contribuir
¡Toda ayuda cuenta, también la de quien empieza! Lee [CONTRIBUTING.md](CONTRIBUTING.md). Antes de enviar cambios ejecuta `./tools/verificar.sh`. Ideas en marcha: versión para ESP32, más formatos, temas de color, traducciones.

<a id="autoria-licencia"></a>
## ✍️ Autoría y licencia
Creado por **Marco Acebes Luna**. Es software libre bajo **GPL-3.0**: puedes usarlo, modificarlo y compartirlo, siempre que conserves la autoría y distribuyas las modificaciones bajo la misma licencia (`LICENSE` y `NOTICE`). Para citarlo: `CITATION.cff`.

Para crear un paquete portátil de tu arquitectura: `./tools/empaquetar.sh`. El archivo se guarda en `dist/` con el sufijo `-x86_64` o `-aarch64` e incluye las licencias de terceros. Para un paquete universal, prepara ambas arquitecturas y ejecuta `ARCHS="x86_64 aarch64" ./tools/empaquetar.sh`.

[GPL-3.0](LICENSE) © 2026 Marco Acebes Luna. Librerías de terceros en [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md).
