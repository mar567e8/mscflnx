# 🎵 Centro Musical

An **offline, adaptive music player for Linux terminals**. It displays album art, learns from what you listen to, and includes a library, playlists, and desktop controls without relying on the cloud.

[Español](README.md) · **English**

**Latest release:** [v0.2.0-beta.4: notes and downloads](https://github.com/mar567e8/mscflnx/releases/tag/v0.2.0-beta.4).

## Contents
- [Features](#features)
- [Who is it for?](#who-is-it-for)
- [Installation and first run](#installation-and-first-run)
- [Help test the beta](#help-test-the-beta)
- [Playback controls](#playback-controls)
- [Library and playlists](#library-and-playlists)
- [Import Spotify history](#import-spotify-history)
- [Other commands and settings](#other-commands-and-settings)
- [Troubleshooting](#troubleshooting)
- [Custom visualizers and development](#custom-visualizers-and-development)
- [Authorship and license](#authorship-and-license)

## Features

- Plays **MP3, FLAC, OGG, and WAV** files from a folder you choose, including its subfolders.
- Learns from what you listen to and is less likely to skip songs you enjoy. You can optionally import your Spotify streaming history.
- Includes a library for searching songs, browsing genres and artists, managing playlists, and viewing statistics.
- **Extensible visualizers**: press `v` to cycle between ASCII cover art and an eight-band real-time equalizer; add custom visualizers in `plugins/`.
- **Per-track colors**: library search and playlists show a stable color for each song, reused by the equalizer bars.
- Keeps a lightweight queue: it prepares a short audio fragment for the next three tracks, retains the beginnings of the last three tracks in the session for faster replay, keeps the audio device open between songs, and displays both lists. Full songs are never loaded into memory.
- **Modular interface**: choose a modular or simple screen, and independently show or hide the key hints, upcoming queue, and recently played tracks.
- **Desktop media controls (MPRIS)**: integrates with Linux desktop media controls and clients such as Waybar to pause, resume, change tracks, seek, and adjust volume. The player screen shows track progress and duration. It does not need a graphical window and works in Hyprland when a D-Bus session is available.
- Supports 64-bit glibc-based Linux on **x86_64** and **ARM64 (aarch64)**, including 64-bit Raspberry Pi systems. CI is configured for Ubuntu on both architectures; community testing on CachyOS, Arch, and Hyprland is welcome. Alpine/musl is not supported.
- **Works in Hyprland**: this is a terminal application, not a desktop-specific app. Run it in your terminal emulator (for example Kitty, foot, or Alacritty); audio uses the backend configured on your system.
- Uses a portable Python runtime and keeps its dependencies inside the project folder. It does not install Python packages system-wide.

## Who is it for?

For people who already have local music files and want a simple terminal player that learns from listening history while keeping data on-device. It is not intended to replace streaming services or a graphical media center.

## Installation and first run

You need Linux, `curl`, `tar`, Python 3 with `pip`, an internet connection for the initial setup, and a folder containing music. After setup, the player can work offline.

### 1. Install the setup tools

The bootstrap script needs `curl`, `tar`, `python3`, and `pip` to download and prepare the portable runtime. Git is only needed to clone the repository. For Debian or Ubuntu:

```sh
sudo apt update
sudo apt install git curl tar python3 python3-pip
```

On other distributions, install the equivalent packages with your package manager.

For Arch Linux or CachyOS:

```sh
sudo pacman -S --needed git curl tar python python-pip
```

These are setup tools; Centro Musical keeps its own Python libraries in the project folder. If sound is unavailable on CachyOS/Hyprland, check that your user audio session is running. For PipeWire, the relevant packages are usually `pipewire`, `pipewire-alsa`, `pipewire-pulse`, and `wireplumber`.

If you use PipeWire and those components are missing on Arch/CachyOS:

```sh
sudo pacman -S --needed pipewire pipewire-alsa pipewire-pulse wireplumber
```

### 2. Download the project

```sh
git clone https://github.com/mar567e8/mscflnx.git
cd mscflnx
```

If you do not have Git, open the repository on GitHub, choose **Code → Download ZIP**, extract the archive, and open a terminal in the extracted project folder.

### 3. Download the portable runtime and libraries

```sh
./tools/bootstrap.sh
```

This downloads Python and the required libraries for the current architecture into `runtime/` and `libs/`. It does not require `sudo` and does not install those libraries into your system Python. The script checks required tools first and reports missing prerequisites. To create a universal package for both architectures, prepare both:

```sh
ARCHS="x86_64 aarch64" ./tools/bootstrap.sh
```

You only need to run the bootstrap script again if you remove those folders or want to rebuild the runtime.

### 4. Check the installation

```sh
./tools/verificar.sh
```

To also test audio playback (you should hear a short tone), run:

```sh
./tools/verificar.sh --sonido
```

### 5. Start listening

Pass the folder containing your music:

```sh
./musica.sh "$HOME/Music"
```

For a Spanish-language Linux installation, the folder may instead be:

```sh
./musica.sh "$HOME/Música"
```

The player remembers the last music folder, so next time you can simply run `./musica.sh`.

## Help test the beta

If you try it, report what worked or failed in a [GitHub issue](https://github.com/mar567e8/mscflnx/issues/new/choose). Include your distribution and version, architecture (`uname -m`), terminal, audio backend, and the output of `./tools/verificar.sh`. Real-world tests on CachyOS, Hyprland, and ARM64 are especially useful.

## Playback controls

| Key | Action |
|---|---|
| `n` | Next song |
| `p` | Pause or resume |
| `a` | Add the current song to a playlist |
| `b` | Open the library |
| `v` | Cycle through cover art, equalizer, and custom visualizers |
| `q` | Quit without penalizing the current song |

In menus, type the number of an option and press Enter. Pressing Enter by itself goes back.

## Library and playlists

Press `b` to open the library: **1** search, **2** genres, **3** artists, **4** playlists, **5** statistics, **6** all songs, **7** Favorites, and **8** recently played. Search ignores accents and tolerates small typos; it shows matches from your local library.

In **all songs**, choose alphabetical, artist, or genre order. Artist and genre views use separated group headings. The list is paginated in groups of 30; `n`/`p` changes page and a number selects a track.

In **Favorites**, use `+` to search local songs or `i` to import M3U/M3U8 playlists or Spotify CSV/JSON exports. Only songs matched to your local library are added. Other playlists still use `n` to create, a number to open, `p` to play, `+` to add, `-2` to remove song 2, and `x` to delete. **Recently played** stores up to 100 tracks in playback order for the current music folder.

Songs in search results, playlists, and Favorites use their stable per-track color.

## Import Spotify history (optional)

Spotify's **Extended streaming history** can help the player learn your preferences from the start:

1. In your Spotify account settings, open **Privacy** and request your extended streaming history. Spotify may take several days to email the archive.
2. Save the ZIP file and run:

   ```sh
   ./musica.sh -s /path/to/your/spotify-history.zip
   ```

   You can also pass a folder containing multiple history ZIP files.

Your Spotify data and listening history stay on your computer, in the `datos/` folder by default.

## Other commands and settings

```sh
./musica.sh -r                    # Re-read tags for all music files
MUSICA_SIN_AUDIO=1 ./musica.sh    # Run without an audio device (for testing)
MUSICA_DATOS=/path ./musica.sh    # Store player data in a different folder
```

### Modules and desktop controls

The modular screen is enabled by default. Settings are saved in `datos/preferencias.json`:

```sh
./musica.sh modulos                         # Show mode and module settings
./musica.sh modo simple                     # Show only essential controls
./musica.sh modo modular                    # Restore the modular screen
./musica.sh modulo cola ocultar             # Hide the upcoming queue
./musica.sh modulo recientes ocultar        # Hide recently played tracks
./musica.sh modulo teclas ocultar           # Hide secondary key hints
./musica.sh modulo mpris ocultar            # Disable desktop media controls
./musica.sh modulo cola mostrar             # Show a module again
./musica.sh mpris volume 0.5                # Set volume to 50%
./musica.sh mpris seek 30                   # Seek forward 30 seconds (-10 seeks backward)
```

Even when secondary key hints are hidden, `p` (pause), `v` (visualizer), and `q` (quit) still work and remain visible. The `./musica.sh mpris status|play|pause|toggle|stop|next|previous` commands control a player already running in the same desktop session; `stop` pauses and resets the current track to the beginning. Use `./musica.sh mpris volume 0.5` to set the volume to 50%, or `./musica.sh mpris seek 30` to seek forward 30 seconds (`-10` seeks backward). Leave the MPRIS module enabled for automatic desktop integration. If no D-Bus session is available, normal playback continues.

## Troubleshooting

| Problem | What to try |
|---|---|
| `Permission denied` | Run `chmod +x musica.sh tools/*.sh`, then retry. |
| `runtime/... missing` or `libs/... missing` | Run `./tools/bootstrap.sh` from the project folder. |
| `Unsupported architecture` | Only x86_64 and ARM64 are supported. On Raspberry Pi, use a 64-bit operating system. |
| No sound | Run `./tools/verificar.sh --sonido`; check your volume and audio output (ALSA, PulseAudio, or PipeWire). |
| No music found | Check the folder path. The player searches for MP3, FLAC, OGG, and WAV files, including in subfolders. |
| Colours or album art look wrong | Try a modern terminal such as GNOME Terminal, Konsole, Kitty, or Alacritty. |
| CachyOS/Hyprland with no sound | Check that PipeWire/PulseAudio is running in your user session; install `pipewire-alsa` if using PipeWire. |
| Alpine Linux or a very old Linux distribution | Not supported; the portable runtime requires 64-bit glibc-based Linux. |

Still having trouble? Open a GitHub issue and include the output of `./tools/verificar.sh`.

## Custom visualizers and development

The playback engine is in `centromusical/`; customizable library screens and visualizers are in `plugins/`. To add a visualizer, create `plugins/my_visualizer.py` with `NOMBRE = "My visualizer"` and `render(track, context)`, returning a list of terminal lines. Restart the player and press `v` to select it. See [`plugins/README.md`](plugins/README.md) for the API, available context, and security notes. Plugins run as Python code with your user permissions; use only code you trust.

Contributions are welcome; see [`CONTRIBUTING.md`](CONTRIBUTING.md) and the [development guide](docs/DESARROLLO.md). Run `./tools/verificar.sh` before submitting a change.

## Authorship and license

Created by **Marco Acebes Luna** and licensed under **GPL-3.0**. You may use, modify, and redistribute it under the license terms; when distributing a modified version, you must also provide it under GPL-3.0. See [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE). Third-party library licenses are listed in [`THIRD_PARTY_LICENSES.md`](THIRD_PARTY_LICENSES.md).

To build a portable package for the current architecture, run `./tools/empaquetar.sh`. It writes an archive to `dist/` with an `-x86_64` or `-aarch64` suffix and includes third-party license texts. To build a universal package, first prepare both architectures, then run `ARCHS="x86_64 aarch64" ./tools/empaquetar.sh`.
