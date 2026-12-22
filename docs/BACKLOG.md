# BACKLOG.md — metodo-ciclico

**Lo que falta.** Se escribe en el momento en que algo se deja para después.

**Prioridades:** alta (puede dar un resultado equivocado o impide usarlo), media (mejora clara sin riesgo), baja (espera datos o solo si estorba). Cada entrada dice qué es, por qué queda, de dónde viene y qué haría falta.

Última actualización: 2026-12-22.

## Índice de lo abierto

*Alta: 2 · Media: 11 · Baja: 1.*

- B1 · El guardián no ve lo que escribe un programa por dentro · media
- B2 · Sin probar en Windows · media
- B3 · Las firmas de los hallazgos dependen de que el juez las repita igual · media
- B4 · Un proyecto no puede ajustar los papeles · baja
- B5 · El costo de cada ciclo no queda registrado · media
- B6 · No encadena varias metas de una hoja de ruta · media
- B7 · El analista promete en el contrato más de lo que pidió el autor · media
- B8 · Cada menor se vuelve una entrada del BACKLOG del proyecto · media
- B9 · Al cerrar recomienda una meta nueva para lo que es solo pulido · media
- B10 · El autor no se entera cuando una meta pregunta, cierra o se atora · media
- B11 · Las opciones del cierre las arma el conductor y recomendó integrar una fuga · alta
- B12 · `fusionar` integra con bloqueantes abiertos sin frenar ni avisar · alta
- B13 · Una mala elección del autor no se deshace con un paso · media
- B14 · El contrato puede exigir algo que los permisos del proyecto impiden · media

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

### B5 · El costo de cada ciclo no queda registrado · media

- Qué es: la bitácora dice qué pasó en cada ciclo, pero no cuántos tokens ni dólares costó.
- Por qué queda: el conductor no ve el costo de sus subagentes desde dentro de la sesión.
- De dónde viene: los escenarios (el costo se leyó del registro de `claude -p`). Sube a media el 2026-12-22: en la prueba real (S1 con intensidad L, hasta 8 ciclos, sin tope en dólares en modo interactivo) nadie sabe cuánto lleva gastado; para confiar sin vigilar hace falta verlo y poder ponerle tope.
- Qué haría falta: un hook `SubagentStop` que anote el uso por papel en `ciclos/<meta>/costos.jsonl`.

### B6 · No encadena varias metas de una hoja de ruta · media

- Qué es: una corrida trabaja una meta con un contrato. Un proyecto con varios slices (p. ej. un NORTH_STAR con S0…S5) se lanza meta por meta a mano.
- Por qué queda: encadenar pide decidir cuándo una entrega es base suficiente para la siguiente sin el autor; hoy lo decide él al leer entrega.md.
- De dónde viene: la revisión del proyecto asistente-personal (2026-12-21).
- Qué haría falta: una skill `hoja-de-ruta` que lance metas en orden y pare en la primera que no salga «suficiente».

## Cerrados

*Ninguno todavía.*

### B7 · El analista promete en el contrato más de lo que pidió el autor · media

- Qué es: en S0 del asistente, el contrato añadió «con código 2 nunca queda un pase» (§6), que el pedido no decía. Un hallazgo contra esa promesa fue mayor, dejó la meta «estancada» y originó una meta corta solo para eso.
- Por qué queda: no siempre es malo (a veces la promesa es la forma medible de lo pedido) y una regla mal hecha recortaría contratos buenos.
- De dónde viene: `asistente-personal`, `ciclos/001-fundaciones-evals/` (contrato §6, veredictos c1 y c2).
- Qué haría falta: que el contrato marque cada promesa como «del pedido», «de las invariantes» o «del analista», y que un hallazgo contra una promesa solo del analista no pase de menor salvo que el juez muestre que afecta al pedido.

### B8 · Cada menor se vuelve una entrada del BACKLOG del proyecto · media

- Qué es: S0 dejó 15 entradas, la meta corta 2 más y el ciclo 2 de S1 ya junta 20 menores. Un BACKLOG que crece así deja de leerse y el autor pierde la confianza en él.
- Por qué queda: hace falta ver el cierre de S1 para saber cuántas llegan y cómo se agrupan.
- De dónde viene: `asistente-personal/docs/BACKLOG.md` tras las metas 001 y 002; `ciclos/003-nucleo-ingesta-telegram/bitacora.md`.
- Qué haría falta: que el juez agrupe los menores por tema y marque cuáles valen una entrada; los demás quedan solo en la entrega. Un tope por meta (p. ej. 5) y el resto en una sola entrada «Detalles menores de Meta NNN».

### B9 · Al cerrar recomienda una meta nueva para lo que es solo pulido · media

- Qué es: S0 recomendó una meta corta para un defecto del instrumento de medición (el reporte del arnés), que no cambia lo que se entrega: el método mide con el código de salida. El autor gastó una meta en pulido antes de llegar al producto.
- Por qué queda: hace falta distinguir «afecta a lo que pidió el autor» de «afecta a una herramienta interna», y eso hoy no está en los hallazgos.
- De dónde viene: `asistente-personal`, cierre de `ciclos/001-fundaciones-evals/`; meta 002.
- Qué haría falta: un campo `afecta_al_pedido` en los hallazgos abiertos; la opción «seguir con lo abierto en una meta nueva» solo es la recomendada si alguno lo afecta; si no, la recomendada es integrar y dejarlo en el BACKLOG para la siguiente meta del producto.

### B10 · El autor no se entera cuando una meta pregunta, cierra o se atora · media

- Qué es: la única pregunta del contrato y la del cierre esperan en una terminal que quizá nadie mira; una sesión parada (límite de uso, error) tampoco avisa. En la prueba real hizo falta un vigía externo.
- Por qué queda: avisar al cerrar o al preguntar es fácil (una notificación del conductor); detectar que la sesión se paró no se puede desde la propia sesión.
- De dónde viene: la prueba real del 2026-12-22 (S0, la meta corta y S1), vigiladas desde fuera.
- Qué haría falta: que el conductor mande una notificación de escritorio al preguntar y al cerrar, y un `ciclo.py vigia` (o una línea en el README) para quien quiera saber si una meta lleva mucho sin moverse.

### B11 · Las opciones del cierre las arma el conductor y recomendó integrar una fuga · alta

- Qué es: al cerrar Meta 003 (S1 del asistente) como estancada con un bloqueante abierto (una contraseña dentro de una pregunta pasa el filtro), la skill manda «Ver la entrega (recomendada) · Integrar de todos modos · Dejarlo en la rama». El conductor ofreció la fila de «sin bloqueantes» y recomendó «Integrar y nueva meta». El autor siguió la recomendación y la fuga quedó en `main`.
- Por qué queda: el autor pidió no cambiar el método hasta el siguiente experimento; se diseña y se prueba junto con B12 y B13.
- De dónde viene: `asistente-personal`, cierre de `ciclos/003-nucleo-ingesta-telegram/` (2026-12-22), sesión del conductor.
- Qué haría falta: que las opciones, su orden, la recomendada y el porqué los dé `ciclo.py opciones` a partir de `estado.json` (resultado, bloqueantes y mayores abiertos, si afectan al pedido o a una invariante) y que el conductor las copie tal cual. Cada opción con su consecuencia y cómo se deshace. Sin respuesta (o sin `AskUserQuestion`), lo seguro: dejarlo en la rama. Sin autor que mire, la recomendación tiene que poder seguirse a ciegas.

### B12 · `fusionar` integra con bloqueantes abiertos sin frenar ni avisar · alta

- Qué es: `ciclo.py fusionar` revisa el árbol limpio y los conflictos, pero no `hallazgos_vigentes`. Integró Meta 003 con un bloqueante de privacidad.
- Por qué queda: va con B11.
- De dónde viene: el mismo cierre (commit `42417d3` del asistente).
- Qué haría falta: con bloqueantes abiertos, `fusionar` se niega salvo `--con-bloqueantes "<por qué>"`, que deja el motivo en el commit y en la bitácora; un bloqueante que expone datos privados o rompe una invariante no se integra ni con la bandera.

### B13 · Una mala elección del autor no se deshace con un paso · media

- Qué es: integrar es un merge en la rama de origen; deshacerlo pide saber git (`git revert -m 1`) y, si ya se abrió otra meta encima, se complica. Una elección equivocada se vuelve una cascada.
- Por qué queda: va con B11.
- De dónde viene: Meta 003 integrada y Meta 004 abierta encima, el mismo día.
- Qué haría falta: `ciclo.py deshacer <meta>`, que revierte la integración con un commit propio si nada la usa todavía, y que cada opción del cierre diga si se puede deshacer y cómo. Las decisiones del autor quedan en la bitácora («Decisiones del autor») para auditarlas.

### B14 · El contrato puede exigir algo que los permisos del proyecto impiden · media

- Qué es: en Meta 003 el criterio A9 pedía `.env.example`, pero `Read(.env.*)` en `.claude/settings.json` del proyecto lo bloquea para todos los agentes. Nadie podía crearlo; en el ciclo 1 el conductor tuvo que hacer una segunda pregunta y el autor copiar el archivo con `!`. Sin supervisor, la meta se habría parado ahí.
- Por qué queda: hay que ver qué permisos de Claude Code puede leer `ciclo.py` de forma fiable (proyecto, local, usuario).
- De dónde viene: `ciclos/003-nucleo-ingesta-telegram/`, ciclo 1.
- Qué haría falta: que el analista lea las reglas `permissions.deny` del proyecto y `congelar` compruebe que ninguna ruta que exige un criterio choca con ellas (fnmatch sobre las reglas `Read(...)`/`Edit(...)`); si choca, se resuelve antes de congelar (otro nombre, o una pregunta en la única ronda permitida).

