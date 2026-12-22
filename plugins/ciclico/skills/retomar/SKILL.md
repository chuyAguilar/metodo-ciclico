---
name: retomar
description: Resume en pocas líneas dónde va un proyecto que trabaja con el método cíclico — cuánto lleva de su hoja de ruta, la meta abierta o la última cerrada, qué espera del autor y el comando exacto de la siguiente meta — leyendo ciclos/, el BACKLOG y git. Solo lee. Úsala cuando el autor escriba /ciclico:retomar o pregunte «¿dónde vamos?», «¿qué sigue?», «me perdí».
disable-model-invocation: true
---

# retomar · dónde va el proyecto y qué sigue

## Reglas

- **Solo lectura.** No edites, no hagas commit, no lances agentes, no corras pruebas ni `git fetch`. `git` va con `--no-optional-locks`.
- **Sin inventar.** Cada afirmación sale de un archivo o de git. Si dos fuentes no cuadran, dilo en «Ojo».
- **Número con título.** Cada meta es «Meta NNN · título» (el `nombre` que da `CICLO metas`) y cada entrada del BACKLOG «B<n> · título». Nunca el número solo.
- **Corto.** Unas 15 líneas, en la terminal, sin abrir nada.

`CICLO` es `python3 "<carpeta de esta skill>/../metodo-ciclico/scripts/ciclo.py"` (la carpeta es `${CLAUDE_SKILL_DIR}`).

## 1. Lo que se lee

1. `CICLO metas`: todas las metas con fase, resultado, lo abierto y si se integraron, y las rutas de `hoja_de_ruta`, `invariantes` y `backlog` del proyecto. Si dice «no hay ciclos», el proyecto aún no corre metas: dilo y ofrece `/ciclico:iniciar-proyecto` y `/ciclico:metodo-ciclico <meta>`.
2. **La hoja de ruta**, si hay `hoja_de_ruta`; si no, busca en la raíz, `docs/` y `SPECS/` un `NORTH_STAR`, `ROADMAP` u «hoja de ruta» y dilo en «Ojo» (se declara con `/ciclico:iniciar-proyecto`). De ahí, solo la lista de etapas (slices, hitos) con su nombre.
3. **El BACKLOG**: solo su índice; nombra lo de prioridad alta.
4. `git --no-optional-locks status --short --branch` y `git --no-optional-locks log --oneline -5`.

## 2. Qué etapa cubrió cada meta

Una meta cubre una etapa si su `pedido` la nombra («Slice S2», el nombre de la etapa) y quedó **integrada**. Las metas que siguen a una estancada para cerrar lo que dejó abierto cuentan para la misma etapa. Una etapa está:
- **hecha** si su última meta integrada cerró `suficiente`, o si cerró con otro resultado y lo abierto ya no tiene bloqueantes ni mayores;
- **en curso** si hay una meta abierta para ella, o si la última integrada dejó bloqueantes o mayores;
- **pendiente** si ninguna meta la nombra.
Si no puedes asignar una meta a una etapa, dilo en «Ojo»; no adivines.

## 3. Qué espera del autor (lo primero que se dice)

- Una meta **cerrada sin integrar** que nadie continuó: «decidir qué hacer con Meta NNN · título» y el comando `CICLO opciones NNN-nombre`.
- Una meta **abierta** en `contrato` con una pregunta sin responder en «Supuestos y respuestas»: responderla.
- `git status` con cambios sin commit: el método no abre una meta con el árbol sucio.
- Si nada: «nada; puedes lanzar la siguiente meta».

## 4. La respuesta

```
## <proyecto> · <rama> · último commit <fecha>
**Espera de ti:** <de §3, una línea>
**Hoja de ruta:** <etapas hechas>/<total> · <la etapa en curso o la siguiente, con su nombre>
  ✔ <etapa> (Meta NNN · título[, Meta NNN · título])
  >> <etapa en curso> (Meta NNN · título, fase y ciclo, o lo que dejó abierto)
  [ ] <etapas pendientes, una por línea; máximo 4>
**Última meta:** Meta NNN · título · <resultado> · <integrada | en la rama | abierta>
**Pendiente alto:** <B<n> · título, o «nada»>
**Ojo:** <lo que no cuadra; omite la línea si nada>
**Siguiente:**
/ciclico:metodo-ciclico <la meta literal de la siguiente etapa: su nombre y lo que pide la hoja de ruta, en una línea, sobre lo ya integrado>
```

La línea «Siguiente» es lo que el autor copia: si hay una meta abierta, en su lugar va `/ciclico:metodo-ciclico` (la retoma); si hay una decisión pendiente (§3), va el comando de esa decisión. No recomiendes cambiar el orden de la hoja de ruta: si el autor quiere otro, lo pide él.
