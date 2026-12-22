# BACKLOG.md — metodo-ciclico

**Lo que falta.** Se escribe en el momento en que algo se deja para después.

**Prioridades:** alta (puede dar un resultado equivocado o impide usarlo), media (mejora clara sin riesgo), baja (espera datos o solo si estorba). Cada entrada dice qué es, por qué queda, de dónde viene y qué haría falta.

Última actualización: 2026-12-21.

## Índice de lo abierto

*Alta: 0 · Media: 4 · Baja: 2.*

- B1 · El guardián no ve lo que escribe un programa por dentro · media
- B2 · Sin probar en Windows · media
- B3 · Las firmas de los hallazgos dependen de que el juez las repita igual · media
- B4 · Un proyecto no puede ajustar los papeles · baja
- B5 · El costo de cada ciclo no queda registrado · baja
- B6 · No encadena varias metas de una hoja de ruta · media

## Abiertos

### B1 · El guardián no ve lo que escribe un programa por dentro · media

- Qué es: en Bash, `guardia.py` ve el texto del comando. `python guion.py` que escribe en una ruta vedada, o una ruta armada en una variable, pasan.
- Por qué queda: cerrarlo de verdad pide un sandbox del sistema de archivos, no un hook. La puerta de `ciclo.py` sigue rechazando un candidato que toque lo vedado dentro de su copia.
- De dónde viene: ADR-004.
- Qué haría falta: probar el sandbox de Bash de Claude Code (escritura limitada a la copia del ejecutor) y, si sirve, documentarlo como requisito opcional.

### B2 · Sin probar en Windows · media

- Qué es: el comando del hook usa `[ -d … ]` y `python3 || python`; los enlaces de `enlazar` usan symlinks, que en Windows piden permisos.
- Por qué queda: los escenarios se corrieron en Linux (Omarchy).
- De dónde viene: la construcción de la 0.1.0.
- Qué haría falta: correr la suite y el escenario C en la VM de Windows (skill `vm-windows`).

### B3 · Las firmas de los hallazgos dependen de que el juez las repita igual · media

- Qué es: el estancamiento por firma repetida funciona si el juez reutiliza el nombre exacto. Si la renombra, el mismo defecto parece nuevo y solo lo frena la regla de ciclos sin mejora o el tope.
- Por qué queda: el juez recibe las firmas abiertas y la instrucción de reutilizarlas; falta ver en uso real cuánto se desvía.
- De dónde viene: el diseño de `ciclo.decidir`.
- Qué haría falta: medirlo en los escenarios y, si se desvía, que `registrar` avise cuando una firma nueva se parece a una abierta.

### B4 · Un proyecto no puede ajustar los papeles · baja

- Qué es: los agentes viven en el plugin; un proyecto no puede, por ejemplo, darle al ejecutor sus convenciones.
- Por qué queda: ADR-005 (nada se copia). El `CLAUDE.md` del proyecto ya lo leen los agentes.
- De dónde viene: ADR-005.
- Qué haría falta: si aparece el caso, un `ciclos/AJUSTES.md` opcional que la skill pase a cada papel.

### B5 · El costo de cada ciclo no queda registrado · baja

- Qué es: la bitácora dice qué pasó en cada ciclo, pero no cuántos tokens ni dólares costó.
- Por qué queda: el conductor no ve el costo de sus subagentes desde dentro de la sesión.
- De dónde viene: los escenarios (el costo se leyó del registro de `claude -p`).
- Qué haría falta: un hook `SubagentStop` que anote el uso por papel en `ciclos/<meta>/costos.jsonl`.

### B6 · No encadena varias metas de una hoja de ruta · media

- Qué es: una corrida trabaja una meta con un contrato. Un proyecto con varios slices (p. ej. un NORTH_STAR con S0…S5) se lanza meta por meta a mano.
- Por qué queda: encadenar pide decidir cuándo una entrega es base suficiente para la siguiente sin el autor; hoy lo decide él al leer entrega.md.
- De dónde viene: la revisión del proyecto asistente-personal (2026-12-21).
- Qué haría falta: una skill `hoja-de-ruta` que lance metas en orden y pare en la primera que no salga «suficiente».

## Cerrados

*Ninguno todavía.*
