# DECISIONS.md — metodo-ciclico

Registro de decisiones (ADR). **Aditivo:** un ADR nunca se reescribe; si se reemplaza, el viejo pasa a *superseded por ADR-MMM*. Formato: `ADR-NNN · Título · Fecha · Estado` y **Contexto → Decisión → Consecuencias**.

**Índice:**

- ADR-001 · Plugin aparte del método estricto · 2026-12-21 · aceptado
- ADR-002 · Doce papeles especializados, varios del mismo tipo en paralelo · 2026-12-21 · aceptado
- ADR-003 · Lo que se puede comprobar no se deja al criterio de un agente · 2026-12-21 · aceptado
- ADR-004 · Un guardián propio por papel, no los hooks del método estricto · 2026-12-21 · aceptado
- ADR-005 · Nada se copia al proyecto, así que no hay actualización por huellas · 2026-12-21 · aceptado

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
