# Licencias de terceros
Este repositorio **no incluye** estas piezas: `tools/bootstrap.sh` las descarga en cada máquina. Si repartes un paquete con ellas dentro, conserva sus avisos de licencia.

| Componente | Licencia |
|---|---|
| Python (python-build-standalone) | PSF License |
| tinytag | MIT |
| Pillow | MIT-CMU (HPND) |
| miniaudio (Python) y la librería miniaudio de C | MIT / dominio público |
| cffi, pycparser (las usa miniaudio) | MIT / BSD |
| dbus-next (integración MPRIS) | MIT |

Todas son permisivas y compatibles con la licencia GPL-3.0 de este proyecto.

`./tools/empaquetar.sh` crea un paquete con todo dentro e incluye en `LICENSES/` el texto de cada licencia, como exigen estas licencias.
