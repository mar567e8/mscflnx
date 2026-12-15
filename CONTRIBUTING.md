# Cómo contribuir
¡Gracias por querer ayudar! No hace falta ser experto: arreglar una errata, traducir o probarlo en tu distro ya es una gran ayuda.

## Formas de ayudar (de menos a más esfuerzo)
1. **Probarlo** en tu distro/máquina y contar qué pasó (abre un *issue* con la salida de `./tools/verificar.sh`).
2. **Mejorar la documentación** o traducirla.
3. **Arreglar un fallo** o añadir una función (ver `docs/DESARROLLO.md`).

## Flujo de trabajo
1. Haz un *fork* y crea una rama: `git checkout -b mi-cambio`.
2. Haz el cambio (cambios pequeños y claros).
3. Ejecuta `./tools/verificar.sh`: debe acabar en `TODO CORRECTO`.
4. Si cambias algo visible, actualiza el `README` y `CHANGELOG.md`.
5. Abre una *pull request* explicando qué cambia y por qué.

## Estilo
- Un módulo, una responsabilidad (mira la tabla del README).
- Ajustes y valores mágicos en `config.py`.
- Nombres y mensajes en español (el código acepta inglés en comentarios y PR).
- Sin dependencias nuevas salvo que haya un buen motivo y su licencia sea compatible con GPL-3.0 (MIT, BSD, Apache…).

## Convivencia
Sé amable y paciente, sobre todo con quien empieza. No se toleran insultos ni acoso. Las personas mantenedoras pueden moderar o cerrar conversaciones.

## Licencia de las contribuciones
Al contribuir aceptas que tu aportación se publique bajo la licencia GPL-3.0 del proyecto.
