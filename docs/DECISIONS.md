# DECISIONS.md — metodo-ciclico

Registro de decisiones (ADR). **Aditivo:** un ADR nunca se reescribe; si se reemplaza, el viejo pasa a *superseded por ADR-MMM*. Formato: `ADR-NNN · Título · Fecha · Estado` y **Contexto → Decisión → Consecuencias**.

**Índice:**

- ADR-001 · Plugin aparte del método estricto · 2026-12-21 · aceptado
- ADR-002 · Doce papeles especializados, varios del mismo tipo en paralelo · 2026-12-21 · aceptado
- ADR-003 · Lo que se puede comprobar no se deja al criterio de un agente · 2026-12-21 · aceptado
- ADR-004 · Un guardián propio por papel, no los hooks del método estricto · 2026-12-21 · aceptado
- ADR-005 · Nada se copia al proyecto, así que no hay actualización por huellas · 2026-12-21 · aceptado
- ADR-006 · El ganador lo da `ciclo.mejora` y lo vigente se mide con el mismo rigor · 2026-12-22 · aceptado
- ADR-007 · En un ciclo nadie lee fuera del proyecto salvo lo necesario para trabajar · 2026-12-22 · aceptado
- ADR-008 · La pregunta del cierre la arma `ciclo.py` y una integración se deshace en un paso · 2026-12-22 · aceptado
- ADR-009 · Los comandos del método original llegan como equivalentes cíclicos · 2026-12-22 · aceptado

---

## ADR-001 · Plugin aparte del método estricto · 2026-12-21 · aceptado

**Contexto.** El brief pide delegar una meta completa sin aprobaciones intermedias y que `metodo-claude` (plan aprobado, una fase a la vez, el autor commitea) quede intacto.

**Decisión.** `ciclico` es un plugin aparte, en su propio marketplace (`metodo-ciclico`), con la skill `metodo-ciclico`. No es un perfil ni un flag del otro y no lo modifica. Del original se toman formatos (el spec como contrato, el BACKLOG `B<n> · título · prioridad`, los ADR, «número con título», el tope de 2 000 caracteres por línea, «Parado: por qué» y la regla de que lo que no está escrito no existe), no mecanismos.

**Consecuencias.** Un proyecto puede usar los dos: el estricto para lo que necesita al autor en cada paso y el cíclico para metas delegables. No comparten código; un cambio en uno no rompe el otro.

## ADR-002 · Doce papeles especializados, varios del mismo tipo en paralelo · 2026-12-21 · aceptado

**Contexto.** La primera propuesta tenía solo ejecutor y crítico, lo que dejaba un bucle en serie y a un solo agente calificando todo. El autor pidió más papeles específicos y varios agentes a la vez, del mismo tipo y de tipos distintos.

**Decisión.** Doce papeles: `analista`, `autor-pruebas`, `explorador` (N), `estratega`, `ejecutor` (K, en paralelo, cada uno en su copia de git), `verificador` (K), tres críticos por lente (`correccion`, `diseno`, `integridad`), `juez`, `investigador` y `relator`. El conductor es la sesión que corre la skill: orquesta sin escribir código ni juzgar. Para que el costo no se multiplique, un **embudo**: solo los finalistas aptos según el marcador pasan a los críticos. La intensidad (S, M o L) fija K y las lentes por meta.

**Consecuencias.** Quien define el éxito (analista, autor-pruebas), quien lo persigue (ejecutor) y quien lo juzga (verificador, críticos, juez) son agentes distintos, con su propio contexto. Cada ciclo de intensidad M cuesta unos 8 lanzamientos (1 estratega, 2 ejecutores, 2 verificadores, 3 críticos, 1 juez, menos los críticos que se ahorra el embudo).

## ADR-003 · Lo que se puede comprobar no se deja al criterio de un agente · 2026-12-21 · aceptado

**Contexto.** El brief prohíbe la trampa (suavizar requisitos, debilitar pruebas, cambiar el criterio) y pide un criterio operable de «casi perfecto». Si un agente decide si hizo trampa o si ya terminó, ese agente puede equivocarse o ceder.

**Decisión.** `ciclo.py` hace lo determinista. `congelar` comprueba que lo nuevo falla y lo viejo pasa en la base. `medir` restaura lo congelado desde el commit base en una copia limpia y copia dentro los casos ocultos. `integrar` acepta solo lo que el juez eligió, sin vedados ni regresiones, con el mismo árbol que se midió y con un puntaje mejor. `siguiente` aplica las reglas de parada: suficiente, estancado (misma firma en `repeticion_max` ciclos, o `sin_mejora_max` ciclos sin mejora) y agotado. Los menores nunca piden otra vuelta.

**Consecuencias.** El criterio de los agentes se usa donde hace falta: qué intentar, qué es un defecto y con qué gravedad. El número y la puerta no dependen de ellos. Las reglas tienen pruebas unitarias.

## ADR-004 · Un guardián propio por papel, no los hooks del método estricto · 2026-12-21 · aceptado

**Contexto.** El encargo decía no copiar los hooks del método estricto; el autor aclaró que apoya los hooks propios si aportan. Una sonda (2026-12-21) comprobó que el hook de un plugin se dispara dentro de los subagentes con `agent_type` (`ciclico:ejecutor`) y `cwd` (la copia de `.claude/worktrees/`), y que `isolation: "worktree"` crea la copia desde el HEAD de la rama actual.

**Decisión.** `hooks/guardia.py`, escrito desde cero, actúa solo con un ciclo abierto y decide por papel: qué escribe cada uno, que el ejecutor escriba solo en su copia, que nadie lea lo prohibido ni lo oculto, que git sea de solo lectura fuera de `ciclo.py` y que `ciclico:ejecutor` se lance siempre con copia propia. Falla cerrado. Sin `ciclos/` en el repo, ni siquiera arranca Python.

**Consecuencias.** Los bloqueos son reales para las herramientas de archivo y para los lanzamientos. En Bash son parciales: lo que un programa escribe por dentro no se ve (B1 · El guardián no ve lo que escribe un programa por dentro).

## ADR-005 · Nada se copia al proyecto, así que no hay actualización por huellas · 2026-12-21 · aceptado

**Contexto.** El método estricto copia plantillas a cada proyecto y por eso necesita `actualizar-proyecto` con huellas.

**Decisión.** Aquí todo vive en el plugin (skill, agentes, guardián, formatos) y se actualiza con él. En el proyecto solo se escribe `ciclos/NNN-nombre/` en su rama y, al cerrar, las entradas de `docs/BACKLOG.md`. `estado.json` guarda la versión del plugin con la que corrió el ciclo.

**Consecuencias.** No hay nada que actualizar por huellas. Un proyecto no puede ajustar los papeles a su medida; si llega a hacer falta, es una decisión nueva.

## ADR-006 · El ganador lo da `ciclo.mejora` y lo vigente se mide con el mismo rigor · 2026-12-22 · aceptado

**Contexto.** En la primera prueba real (S1 del asistente, ciclo 2), el candidato c2-h3 pasaba los 15 criterios con 1 bloqueante y 2 mayores frente a lo vigente con 1 y 3, y no entró. La regla de quién gana estaba en dos sitios que no decían lo mismo: `juez.md` («pasa los mismos con menos bloqueantes o mayores») y `ciclo.py integrar`, que además negaba todo candidato con bloqueantes que no pasara más criterios. El juez siguió la segunda sin que nadie se la diera escrita. Y había un sesgo: lo vigente se comparaba con lo que se le vio en su ciclo, mientras los candidatos nuevos se revisaban sabiendo más; un defecto hallado en el candidato podía estar también en lo vigente sin contar contra él. Con la regla de dos ciclos sin mejora, eso lleva a «estancado» con avances reales en la mesa.

**Decisión.** La regla vive solo en `ciclo.mejora`: puntaje `[pasan, −bloqueantes, −mayores]` estrictamente mayor que el de lo vigente, con una sola excepción (una base sin diagnóstico exige pasar más criterios a quien trae bloqueantes). `ciclo.errores_ganador` la recalcula sobre los finalistas (los que tienen críticas) y `revisar`, `integrar` y `registrar` se niegan a un veredicto que no cuadre. Los críticos dicen, por cada bloqueante o mayor, si también está en lo vigente; el juez lo anota con `"candidato": "vigente"`, cuenta contra lo vigente y, si nadie gana, queda abierto en `estado.json`.

**Consecuencias.** El juez solo desempata por simplicidad y escribe lecciones; no decide quién mejora. Cambiar un bloqueante por otro con menos mayores sí entra: nunca se integra algo con más bloqueantes que lo vigente. Las metas abiertas con 0.3.0 siguen con la regla nueva al actualizar el plugin (es menor: sus archivos no cambian de forma).

## ADR-007 · En un ciclo nadie lee fuera del proyecto salvo lo necesario para trabajar · 2026-12-22 · aceptado

**Contexto.** Claude Code no carga las carpetas hermanas, pero una sesión con Bash permitido puede leerlas (`cat ~/Dev/otro/…`), y Read fuera del repo solo pide permiso. El guardián protegía `prohibidos` y los papeles dentro del repo, no el resto de la carpeta personal: otros proyectos, notas, `~/.claude/projects`, credenciales. Una meta que corre sola toda la noche no debería poder leer nada de eso.

**Decisión.** Mientras hay un ciclo abierto, el guardián niega a todos los papeles (conductor incluido) leer, con Read, Grep, Glob o una ruta escrita en un comando, cualquier cosa de la carpeta personal fuera del repo, salvo la carpeta del plugin y las de herramientas instaladas (`~/.local`, `~/.cache`, `~/.cargo`, `~/.nvm`…). Fuera de la carpeta personal (sistema y temporales) no restringe. Si el objetivo necesita otra carpeta, el analista la declara en `guardia.json` `leer_fuera` (ruta absoluta, sin patrones, nunca credenciales ni `~/.claude`), y queda congelada y a la vista del juez.

**Consecuencias.** Cierra la lectura de carpetas ajenas por las herramientas y por rutas escritas; no la de un programa que las abra por dentro ni la de rutas armadas en variables (B1, la misma frontera). Para un cierre total hace falta el sandbox del sistema operativo (`sandbox` de Claude Code o un contenedor), que el README explica como opción.

## ADR-008 · La pregunta del cierre la arma `ciclo.py` y una integración se deshace en un paso · 2026-12-22 · aceptado

**Contexto.** Al cerrar Meta 003 del asistente (estancada, con una fuga de contraseñas abierta), el conductor no siguió la tabla de opciones de `SKILL.md`: ofreció las de «sin bloqueantes» y recomendó integrar. El autor siguió la recomendación y `fusionar`, que no miraba lo abierto, integró la fuga; encima se abrió otra meta. Sin supervisor, el autor no tiene cómo saber que la recomendación estaba mal (B11, B12, B13).

**Decisión.**
- `ciclo.py opciones` calcula la pregunta, las opciones, su orden, la recomendada, el porqué y qué pasa sin respuesta, a partir de `estado.json` y del diagnóstico de la base. El conductor las copia tal cual.
- `fusionar` distingue los bloqueantes que la meta **introdujo** (no están en `veredictos/c0.json`) de los que ya traía el origen. Con uno introducido, lo recomendado es seguir en una meta nueva desde la rama, sin integrar; integrar pide `--con-bloqueantes "<motivo>"`, que queda en el commit. Con uno `sensible` (datos privados o una invariante, lo marcan los críticos y el juez), no se integra.
- `ciclo.py deshacer` revierte la integración con un commit propio (`Ciclico-deshace: <rama>`), avisa si otra rama ya parte de ella, y `fusionar` la vuelve a integrar revirtiendo la reversión.
- Si quedan solo menores, la recomendada es integrar y anotarlos, no otra meta (B9).

**Consecuencias.** La recomendación sale de una regla con pruebas, no del criterio del conductor. Lo que no cubre: que el conductor ignore `opciones` (lo dice la skill, no lo impone el guardián, que se apaga al cerrar) o integre con `git` a mano; y que un crítico no marque `sensible` lo que sí lo es. Las elecciones quedan en los mensajes de commit, no en la bitácora.

## ADR-009 · Los comandos del método original llegan como equivalentes cíclicos · 2026-12-22 · aceptado

**Contexto.** El método original trae `retomar`, `actualizar-metodo`, `iniciar-proyecto` y `actualizar-proyecto`, y las skills de proyecto `planear`, `fase` y `cerrar-fase`. En el asistente, tras dos slices, el autor no sabía cómo seguir ni cuánto faltaba: el método decía qué hacer con cada meta, no dónde iba el proyecto.

**Decisión.** Los cuatro comandos del plugin llegan como skills propias, reescritas para el ciclo, no copiadas: lo que se puede comprobar va a `ciclo.py` (`metas`, `proyecto`, `preparar`, `actualizar`), con pruebas. `iniciar-proyecto` es ligero (una pasada: `.claude/ciclico.json` con hoja de ruta, invariantes y versión de plantillas, el bloque de `CLAUDE.md`, el BACKLOG y los permisos). `planear`, `fase` y `cerrar-fase` no se traen, por decisión del autor: sus papeles los cubren los ciclos. Las invariantes declaradas llegan al analista y a los críticos.

**Consecuencias.** `retomar` cuenta las etapas de la hoja de ruta por el pedido de cada meta, con criterio y no con un número: si el pedido no nombra la etapa, lo dice en «Ojo». B6 sigue abierta: nadie encadena las metas solo, pero `retomar` da el comando de la siguiente. `CAMBIOS.md` es obligatorio por versión.

