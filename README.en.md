# 🎵 Centro Musical

A **terminal music player for Linux**: simple, portable and cloud-free. It draws the album cover in colour with characters, learns your taste (it can use your Spotify history), has a library and your own playlists, and installs nothing on your system.

[Español](README.md) · **English**

## Features
- Plays **mp3, flac, ogg and wav** from any folder you choose (absolute or relative path).
- **Learns** what you like; optional import of your Spotify streaming history.
- **Library** (key `b`): search, genres, artists, playlists, stats. **Playlists** (key `a` adds the current song).
- **Portable & offline**: ships its own Python and libraries. Works on most Linux systems (x86_64 and ARM64, e.g. 64-bit Raspberry Pi).

## Quick start (beginner friendly)
Open a terminal (usually `Ctrl+Alt+T`) and paste:
```
git clone REPOSITORY_URL
cd musica
./tools/bootstrap.sh          # once: downloads Python + libraries into this folder
./tools/verificar.sh --sonido # checks everything (you should hear a short tone)
./musica.sh ~/Music           # play! The folder is remembered next time
```
No `git`? Use **Code → Download ZIP** on the repository page.

## Keys
`n` next · `p` pause · `a` add to playlist · `b` library · `q` quit. In menus type the option number and press Enter (empty Enter = back).

## Spotify history (optional)
Request your **Extended streaming history** in Spotify (Account → Privacy), then run `./musica.sh -s path/to/file.zip`. Data never leaves your computer.

## Troubleshooting
- `Permission denied` → `chmod +x musica.sh tools/*.sh`
- `runtime/... missing` → run `./tools/bootstrap.sh` first
- `Unsupported architecture` → only x86_64 / ARM64 (use a 64-bit OS on Raspberry Pi)
- No sound → `./tools/verificar.sh --sonido`; check volume and your audio server (ALSA/PulseAudio/PipeWire)
- Alpine / very old systems are not supported yet.

## Hack it
Each module in `centromusical/` does one thing (see the table in the [Spanish README](README.md#-cómo-está-hecho)). Start at `config.py`. Developer guide: [docs/DESARROLLO.md](docs/DESARROLLO.md) (in Spanish; translations welcome!). Contributions: [CONTRIBUTING.md](CONTRIBUTING.md). Run `./tools/verificar.sh` before sending changes.

## Support
If it is useful to you, a donation (repository **Sponsor** button), a ⭐ or sharing it helps it grow.

## Authorship & license
Created by **Marco Acebes Luna**. Licensed under **GPL-3.0**: use, modify and share it while keeping copyright notices and distributing derivative works under the same license (`LICENSE` and `NOTICE`). To cite it: `CITATION.cff`. To ship a self-contained bundle: `./tools/empaquetar.sh` (includes third-party licenses).

[GPL-3.0](LICENSE) © 2026 Marco Acebes Luna. Third-party libraries: [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md).
