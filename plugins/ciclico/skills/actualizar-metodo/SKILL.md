---
name: actualizar-metodo
description: Dice si hay una versión nueva del método cíclico, qué trae en lenguaje llano y si es buen momento para pasar el proyecto a ella (sin una meta a medias), y guía al autor con los comandos exactos. Úsala cuando el autor escriba /ciclico:actualizar-metodo o pregunte «¿hay versión nueva?», «¿actualizo el método?».
disable-model-invocation: true
---

# actualizar-metodo · la versión nueva, en el momento seguro

## Reglas

- **No instalas nada ni reinicias nada.** El autor corre `claude plugin update` en su terminal y reinicia Claude Code; tú le das los comandos. Tampoco tocas el proyecto: lo que cambie en sus plantillas lo lleva `/ciclico:actualizar-proyecto`.
- **Una meta se mide con una sola versión.** Actualizar el plugin no rompe una sesión que ya corre (usa la versión que tenía en caché), pero una sesión nueva sobre una meta abierta correría la versión nueva sobre un contrato de la vieja. Por eso el momento seguro es entre metas.
- **Número con título** para metas y entradas del BACKLOG.

`CICLO` es `python3 "<carpeta de esta skill>/../metodo-ciclico/scripts/ciclo.py"` (la carpeta es `${CLAUDE_SKILL_DIR}`).

## 1. Lo que se mira

1. `claude plugin marketplace update metodo-ciclico`: trae el catálogo nuevo (no instala). Si falla (sin red), dilo y sigue con lo que hay en disco.
2. `CICLO actualizar`: `instalada`, `disponible`, `nueva`, `seguro`, `motivo`, `meta_abierta` y `cambios` (las entradas de `CAMBIOS.md` desde la instalada).

## 2. La respuesta

- **Sin versión nueva** (`nueva: false`): una línea, «Tienes la versión <instalada>, la más nueva. Sigue trabajando».
- **Con versión nueva**, máximo 15 líneas:

```
## Método cíclico · <instalada> → <disponible>
**Qué trae:** <de `cambios`, 2 a 4 líneas en lenguaje llano, de lo que más cambia tu forma de trabajar a lo que menos>
**¿Ahora?:** <sí, porque <motivo> | todavía no: <motivo>>
```

  Después, con `AskUserQuestion`:
  - `seguro: true` → «¿Actualizo el método ahora?»: «Darme los comandos (recomendada)» · «Después».
  - `seguro: false` → «La Meta NNN · título está abierta. ¿Qué hago?»: «Esperar a que cierre (recomendada)» · «Actualizar de todos modos» (su consecuencia: la meta abierta sigue con la versión vieja solo mientras no reinicies; si la retomas en una sesión nueva, la corre la versión nueva).

## 3. Los comandos

En la terminal del autor, cada uno en su bloque:

```bash
claude plugin update ciclico@metodo-ciclico
```

Luego cerrar y volver a abrir Claude Code en la carpeta del proyecto. Al volver: `/ciclico:actualizar-proyecto` si `cambios` trae líneas «Plantillas:» (o si el proyecto tiene `.claude/ciclico.json`), y `/ciclico:retomar` para ver dónde quedó.
