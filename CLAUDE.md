# CLAUDE.md — instrucciones para Claude Code en metodo-ciclico

Este repo **es** el plugin `ciclico` (skill `metodo-ciclico`). Aquí no se corre el método sobre sí mismo: se usan sus piezas de registro (`docs/BACKLOG.md`, `docs/DECISIONS.md`) y se prueba en repos desechables (los escenarios).

## 1. Al arrancar

1. Lee este archivo y el índice de `docs/BACKLOG.md`.
2. `docs/DECISIONS.md` por su índice; solo el ADR que haga falta.
3. Antes de tocar un mecanismo, lee su prueba: `plugins/ciclico/pruebas/test_ciclo.py` o `test_guardia.py`.

## 2. Qué hay y dónde

| Ruta | Qué es |
| --- | --- |
| `plugins/ciclico/skills/metodo-ciclico/SKILL.md` | El procedimiento del conductor |
| `plugins/ciclico/skills/metodo-ciclico/scripts/ciclo.py` | Lo determinista: contrato, medición, puerta, registro y reglas de parada |
| `plugins/ciclico/skills/metodo-ciclico/scripts/pagina.py` | La entrega como página HTML local (`ciclo.py ver`) |
| `plugins/ciclico/skills/{retomar,actualizar-metodo,iniciar-proyecto,actualizar-proyecto}/` | Los comandos alrededor de las metas (equivalentes cíclicos de los del método original; ADR-009) |
| `plugins/ciclico/CAMBIOS.md` | Qué trae cada versión, en lenguaje llano; lo leen `actualizar-metodo` y `actualizar-proyecto`. Una entrada por versión (`validar.py` lo mira) |
| `plugins/ciclico/skills/metodo-ciclico/formatos/` | Los formatos que copian `ciclo.py` y los agentes |
| `plugins/ciclico/agents/` | Los 12 papeles |
| `plugins/ciclico/hooks/` | El guardián (`guardia.py`) y su registro (`hooks.json`) |
| `plugins/ciclico/pruebas/` | Pruebas unitarias de `ciclo.py` y del guardián |
| `pruebas/escenarios/` | Los casos A, B y C del brief: los repos de juguete, `correr.sh` y `verificar.py` |
| `scripts/validar.py` | La validación completa del plugin |

## 3. Reglas

- **Frontera.** `../metodo-claude/` es solo referencia: nunca se escribe allí. Este plugin no hereda sus hooks, permisos ni la regla de commits del autor (ADR-001 · Plugin aparte del método estricto).
- **Lo determinista va en `ciclo.py`, el criterio en los agentes.** Si una regla puede comprobarse con git o con un número, va al script o al guardián, con su prueba, y no al texto de un agente (ADR-003 · Lo que se puede comprobar no se deja al criterio de un agente).
- **Una sola fuente.** La regla de gravedad vive en `formatos/critica.md`; las reglas de parada, en `ciclo.decidir`; lo que escribe cada papel, en `guardia.escribe`. Lo demás remite ahí.
- **Papel nuevo** = agente en `agents/`, su fila en la tabla de `SKILL.md`, su entrada en `guardia.PAPELES` y en `guardia.escribe`, y sus pruebas. `validar.py` comprueba que coincidan.
- **Versión.** Vive en `plugins/ciclico/.claude-plugin/plugin.json` y en `ciclo.VERSION` (iguales; `validar.py` lo mira). Semver: parche si cambia redacción, menor si cambia una regla o un papel, mayor si un ciclo abierto con la versión anterior no puede seguir con la nueva.
- **Commits.** Claude hace los commits de este repo al terminar cada cambio verificado. Título en español, imperativo y corto, con la línea `Co-Authored-By`. **Sin push** hasta que el autor lo pida.
- **Nombres.** Toda entrada del BACKLOG o ADR va con número y título: «B3 · El guardián no ve lo que escribe un programa por dentro».
- **Idioma.** Español para personas; los identificadores, como estén.

## 4. Verificación

Antes de dar un cambio por terminado:

```bash
timeout 600 python3 scripts/validar.py
```

Si el cambio toca la skill, un agente, el guardián o `ciclo.py`, además corre el escenario que lo ejercita (`pruebas/escenarios/correr.sh <a|b|c> <tope_usd>`) y reporta lo que dice `verificar.py` y lo que costó. C es el más barato y valida el conjunto completo.
