# Cambios del método cíclico

Una entrada por versión, la más nueva arriba, en lenguaje llano. La lee `/ciclico:actualizar-metodo` para decirle al autor qué trae la versión nueva; `/ciclico:actualizar-proyecto` lee las líneas «Plantillas:», que dicen qué cambió en lo que monta `/ciclico:iniciar-proyecto` y su huella. Semver: parche = redacción; menor = una regla, un papel o un comando nuevo; mayor = un ciclo abierto con la versión anterior no puede seguir con la nueva.

## 0.7.0 · 2026-12-23

- Un ciclo ya no se queda parado cuando Claude Code deja con candado la copia de un subagente que ya entregó: `descartar` e `integrar` la quitan y lo dicen.
- Los verificadores escriben su informe con Write, y `ciclo.py ranking` no deja seguir si a un candidato le falta el suyo.
- El guardián ya no se cae, ni niega trabajo legítimo, cuando no encuentra la carpeta personal.
- La entrega trae el comando de integración copiado tal cual de `ciclo.py`, y `terminar` lo comprueba.

## 0.6.0 · 2026-12-22

- Comandos nuevos: `/ciclico:retomar` (dónde va el proyecto, respecto a su hoja de ruta, y qué sigue), `/ciclico:actualizar-metodo` (si hay versión nueva, qué trae y cuándo pasar a ella), `/ciclico:iniciar-proyecto` (deja el repo listo para correr metas) y `/ciclico:actualizar-proyecto` (le lleva los cambios de esas plantillas).
- Las invariantes del proyecto se declaran en `.claude/ciclico.json` y llegan al analista, a los críticos y al juez.
- Integrar es siempre con `ciclo.py fusionar` (la entrega y la página ya no dan un `git merge` a mano, que se saltaría el freno de los bloqueantes).
- La entrega cita los requisitos del proyecto con su nombre tal cual, sin renombrarlos.
- Plantillas: primera versión. `.claude/ciclico.json` (huella: el archivo), el bloque del método en `CLAUDE.md` (huella: `<!-- ciclico -->`), `docs/BACKLOG.md` y los permisos que niegan secretos sin bloquear `.env.example`.

## 0.5.0 · 2026-12-22

- Al cerrar, las opciones y la recomendada las calcula el método; cada una dice qué pasa y cómo se deshace.
- Una meta que deja abierto un bloqueante que ella introdujo no se integra sin un motivo escrito; si expone datos privados o rompe una invariante, no se integra nunca.
- `ciclo.py deshacer` revierte una integración en un paso.
- Si solo queda pulido, recomienda integrar y anotarlo, no abrir otra meta.

## 0.4.0 · 2026-12-22

- El ganador de cada ciclo lo decide una sola regla con número (`ciclo.mejora`): una mejora parcial entra aunque traiga un bloqueante nuevo, si deja menos problemas que lo vigente.
- Lo vigente se mide con el mismo rigor que las propuestas nuevas.
- En un ciclo ningún papel lee carpetas fuera del proyecto, salvo lo necesario para trabajar.

## 0.3.0 · 2026-12-22

- Cada meta lleva un título que dice qué entrega, y así se nombra en commits, bitácora, entrega y página.

## 0.2.0 · 2026-12-22

- Al cerrar, una pregunta cerrada y la entrega como página en el navegador (`ciclo.py ver`); `ciclo.py fusionar` integra lo elegido.
- «Estancado» cuenta los intentos, no las veces que aparece un hallazgo.

## 0.1.0 · 2026-12-21

- Primera versión: doce papeles, el guardián, la medición con contrato congelado y las reglas de parada.
