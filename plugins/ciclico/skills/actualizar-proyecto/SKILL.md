---
name: actualizar-proyecto
description: Lleva a un proyecto que ya trabaja con el método cíclico lo que cambió en las plantillas de /ciclico:iniciar-proyecto (CLAUDE.md, .claude/ciclico.json, invariantes, BACKLOG, permisos), sin pisar lo que el proyecto ajustó, con el «autorizado» del autor. Úsala cuando el autor escriba /ciclico:actualizar-proyecto, después de actualizar el método.
disable-model-invocation: true
---

# actualizar-proyecto · las plantillas al día

## Reglas

- **Propones, el autor autoriza, y después escribes.** Nada se aplica sin su «autorizado».
- **No pisas lo del proyecto.** Si una regla propia del proyecto contradice el cambio, no lo apliques: explica el choque y que decida el autor.
- **No con una meta abierta** (`meta_abierta` en `CICLO proyecto`): se actualiza al cerrarla.
- **Número con título** para metas, entradas del BACKLOG e invariantes.

`CICLO` es `python3 "<carpeta de esta skill>/../metodo-ciclico/scripts/ciclo.py"`; las plantillas, en `<carpeta de esta skill>/../iniciar-proyecto/plantillas/`; los cambios, en `<carpeta de esta skill>/../../CAMBIOS.md` (la carpeta es `${CLAUDE_SKILL_DIR}`).

## 1. Lo que se lee

1. `git --no-optional-locks status --short`: con cambios sin commit en lo que vas a tocar, dilo y para.
2. `CICLO proyecto`: `plantillas` (la versión que tiene el proyecto), `metodo` (la instalada) y cada pieza.
   - Si `config` dice `falta`, el proyecto nunca se preparó: lo que toca es `/ciclico:iniciar-proyecto`. Dilo y para.
   - Si todo dice `ok`, el proyecto está al día. Dilo en una línea y para.
3. De `CAMBIOS.md`, las entradas con versión mayor que `plantillas` y hasta `metodo`: solo sus líneas «Plantillas:», que dicen qué cambió y su huella.

## 2. Qué le falta

Por cada pieza que no da `ok` y por cada línea «Plantillas:» nueva, una de estas:
- **Ya está:** la huella está en el archivo (o la regla ya dice lo mismo con otras palabras; cita la línea).
- **Falta:** prepara el cambio desde la plantilla, con los valores que el proyecto ya usa.
- **Choca:** el proyecto tiene una regla propia que lo contradice; no lo prepares.

## 3. La propuesta, los cambios y el cierre

1. Una tabla corta (pieza · estado · qué cambia) y la pregunta «¿Lo aplico?»: «Aplicar (recomendada)» · «Solo algunos» (otra pregunta, multiselección) · «No».
2. Aplica solo lo autorizado, primero lo de `.claude/` (Claude Code pide permiso aparte ahí). Si una escritura sale negada, deshaz lo que esta corrida ya aplicó y di qué se negó.
3. `CICLO preparar` (sin argumentos: conserva la hoja de ruta y las invariantes, y sube la versión de las plantillas). Es lo último que se escribe.
4. `CICLO proyecto`: lo autorizado tiene que dar `ok`.
5. Un commit con esos archivos: `git commit -m "Actualiza el proyecto al método cíclico <metodo>"`.
6. Cuatro líneas: qué cambió, lo que se dejó fuera y por qué, y el siguiente paso (`/ciclico:retomar`).
