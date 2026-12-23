# BACKLOG.md — metodo-ciclico

**Lo que falta.** Se escribe en el momento en que algo se deja para después.

**Prioridades:** alta (puede dar un resultado equivocado o impide usarlo), media (mejora clara sin riesgo), baja (espera datos o solo si estorba). Cada entrada dice qué es, por qué queda, de dónde viene y qué haría falta.

Última actualización: 2026-12-22.

## Índice de lo abierto

*Alta: 2 · Media: 15 · Baja: 1.*

- B1 · El guardián no ve lo que escribe un programa por dentro · media
- B2 · Sin probar en Windows · media
- B3 · Las firmas de los hallazgos dependen de que el juez las repita igual · media
- B4 · Un proyecto no puede ajustar los papeles · baja
- B5 · El costo de cada ciclo no queda registrado · media
- B6 · No encadena varias metas de una hoja de ruta · media
- B7 · El analista promete en el contrato más de lo que pidió el autor · media
- B8 · Cada menor se vuelve una entrada del BACKLOG del proyecto · media
- B10 · El autor no se entera cuando una meta pregunta, cierra o se atora · media
- B14 · El contrato puede exigir algo que los permisos del proyecto impiden · media
- B15 · Las ocultas reveladas no corren desde donde quedan · media
- B16 · Las ocultas salen del mismo contrato y no prueban fuera de su vocabulario · media
- B17 · Los mayores que deja una meta se vuelven la meta siguiente y la hoja de ruta se frena · media
- B18 · Un candidato llega al juez sin el informe del verificador y nadie lo frena · alta
- B19 · Una copia bloqueada deja el ciclo parado hasta que llega el autor · alta
- B20 · El guardián se cae cuando no encuentra la carpeta personal y niega trabajo legítimo · media
- B21 · La entrega escribe a mano el comando de integración y puede equivocarse · media
- B22 · Lo privado que se corrige en el código queda en el historial de la meta · media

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
- De dónde viene: `asistente-personal/docs/BACKLOG.md` tras las metas 001 y 002; `ciclos/003-nucleo-ingesta-telegram/bitacora.md`. La Meta 008 · Las notificaciones del teléfono llegan al asistente sin duplicarse ni perderse sin red sola deja 24 entradas nuevas (B79 a B102 del proyecto), y entre ellas hay menores que contradicen el pedido («una falla de la base al encolar pierde el mensaje sin aviso»), mezcladas con nombres desfasados. Tras la Meta 006 · El asistente recuerda hechos, conversaciones y pendientes, y los busca sin perderlos, el BACKLOG del proyecto tiene 67 entradas, 55 de ellas bajas; la 006 sola dejó 28 menores en `estado.json` (2026-12-22).
- Qué haría falta: que el juez agrupe los menores por tema y marque cuáles valen una entrada; los demás quedan solo en la entrega. Un tope por meta (p. ej. 5) y el resto en una sola entrada «Detalles menores de Meta NNN».

### B10 · El autor no se entera cuando una meta pregunta, cierra o se atora · media

- Qué es: la única pregunta del contrato y la del cierre esperan en una terminal que quizá nadie mira; una sesión parada (límite de uso, error) tampoco avisa. En la prueba real hizo falta un vigía externo.
- Por qué queda: avisar al cerrar o al preguntar es fácil (una notificación del conductor); detectar que la sesión se paró no se puede desde la propia sesión.
- De dónde viene: la prueba real del 2026-12-22 (S0, la meta corta y S1), vigiladas desde fuera.
- Qué haría falta: que el conductor mande una notificación de escritorio al preguntar y al cerrar, y un `ciclo.py vigia` (o una línea en el README) para quien quiera saber si una meta lleva mucho sin moverse.

### B14 · El contrato puede exigir algo que los permisos del proyecto impiden · media

- Qué es: en Meta 003 el criterio A9 pedía `.env.example`, pero `Read(.env.*)` en `.claude/settings.json` del proyecto lo bloquea para todos los agentes. Nadie podía crearlo; en el ciclo 1 el conductor tuvo que hacer una segunda pregunta y el autor copiar el archivo con `!`. Sin supervisor, la meta se habría parado ahí.
- Por qué queda: hay que ver qué permisos de Claude Code puede leer `ciclo.py` de forma fiable (proyecto, local, usuario).
- De dónde viene: `ciclos/003-nucleo-ingesta-telegram/`, ciclo 1.
- Qué haría falta: que el analista lea las reglas `permissions.deny` del proyecto y `congelar` compruebe que ninguna ruta que exige un criterio choca con ellas (fnmatch sobre las reglas `Read(...)`/`Edit(...)`); si choca, se resuelve antes de congelar (otro nombre, o una pregunta en la única ronda permitida).

### B15 · Las ocultas reveladas no corren desde donde quedan · media

- Qué es: `cerrar` mueve las ocultas a `ciclos/<meta>/ocultas/`, pero se escriben pensando en `ocultas_destino` (`pruebas/ocultas/`): calculan rutas desde su propia carpeta e importan dobles de `pruebas/aceptacion/`. Para usarlas como regresión en la meta siguiente, el analista tuvo que poner `PYTHONPATH=pruebas/aceptacion` y deseleccionar una prueba que buscaba `datos/` en `ciclos/datos/`.
- Por qué queda: hay que decidir si se revelan en `ocultas_destino` o si `autor-pruebas` las escribe para correr desde cualquier carpeta.
- De dónde viene: `asistente-personal`, R4 de las metas 004 y 005 (`test_oc_s1_arnes.py::test_el_dataset_generado_es_valido_y_cubre_las_filas`), revisado en una copia limpia de `main` (2026-12-22).
- Qué haría falta: que `cerrar` compruebe que las ocultas reveladas pasan desde su carpeta final igual que al medir (si no, avisa) y que `autor-pruebas` resuelva rutas desde la raíz del repo, no desde `__file__`.

### B16 · Las ocultas salen del mismo contrato y no prueban fuera de su vocabulario · media

- Qué es: las ocultas las escribe `autor-pruebas` a partir del mismo contrato que ven los ejecutores, así que comparten su vocabulario. Tras la Meta 005 · Un mensaje que nombra la contraseña y trae algo con forma de secreto nunca pasa (8/8, 23 ocultas en verde), una prueba propia con 18 frases fuera de ese vocabulario encontró 2 contraseñas que pasan («la contra del wifi es GatoAzul7», «pass: Hunter2») y un falso positivo («La clave del éxito es la constancia, 2026 será mejor» se descarta como código).
- Por qué queda: hace falta un papel o un paso que pruebe el objetivo y no la letra del contrato, sin que se vuelva un criterio movible.
- De dónde viene: `asistente-personal`, `main` en `2997e73`, `src/asistente/gate.py` (2026-12-22).
- Qué haría falta: en la entrega, una sonda adversarial con entradas que el contrato no nombra (sinónimos, abreviaturas, otro orden), escrita sin ver las pruebas; lo que encuentre va a «Queda abierto» con su gravedad y no cambia el resultado de la meta ya medida.

### B17 · Los mayores que deja una meta se vuelven la meta siguiente y la hoja de ruta se frena · media

- Qué es: cuando una meta mejora pero cierra estancada con mayores, `ciclo.opciones` recomienda «Integrar y seguir» con una meta nueva para esos mayores. En `asistente-personal`, 3 de 7 metas (004, 005 y 007) arreglan lo que dejó la anterior, y la Meta 007 · Todo lo pendiente entra al índice aunque el Jetson sea lento, con una sola regla cerró sus 4 firmas en el ciclo 1 y abrió un mayor nuevo de la misma forma que vino a quitar (`timeout-tratado-en-dos-sitios`, la regla escrita dos veces). La hoja de ruta lleva S0 a S2 de 6.
- Por qué queda: hay mayores que rompen el comportamiento (un lote que nunca entra al índice) y otros que son de diseño (una regla escrita en dos sitios); los primeros sí valen una meta, los segundos podrían esperar. Distinguirlos cambia la regla de gravedad de `formatos/critica.md` y la recomendación del cierre, y hace falta ver cómo cierra la 007.
- De dónde viene: `asistente-personal`, `ciclos/006-memoria-en-capas/estado.json` y `ciclos/007-indice-jetson-lento/estado.json` (2026-12-22).
- Qué haría falta: que el juez marque cada mayor como «de comportamiento» o «de diseño» (un campo como `sensible`), y que `opciones` recomiende «Integrar y seguir con la siguiente etapa; los de diseño al BACKLOG» cuando solo queden de diseño. Un tope de metas de arreglo seguidas (p. ej. 1) antes de volver a la hoja de ruta.

### B18 · Un candidato llega al juez sin el informe del verificador y nadie lo frena · alta

- Qué es: en el ciclo 3 de la Meta 006, el ganador `c3-h1` no tenía `candidatos/c3-h1/informe.md`; el juez lo anotó como menor (`informe-ausente`) y lo juzgó con el diff y la copia. `ciclo.py` no comprueba que el informe exista antes de las críticas ni del veredicto.
- Por qué queda: el juicio salió bien, pero el informe es donde el verificador dice lo que el marcador no puede ver; sin él, un defecto de rendimiento o sin prueba pasa sin que nadie lo mire.
- De dónde viene: `asistente-personal`, `ciclos/006-memoria-en-capas/estado.json`, menor `informe-ausente`; en el proyecto quedó como su B67 (2026-12-22).
- Causa [verificada en las sesiones de las metas 006 a 008]: el verificador escribe el informe con `cat > informe.md <<…` desde Bash, y el guardián lo niega («en ciclos/ se escribe con la herramienta de cada papel…»): 28 negaciones en una noche, en casi todos los candidatos. Unos se recuperan con Write, otros terminan sin informe, y en la Meta 008 el conductor tuvo que reanudar a tres verificadores.
- Qué haría falta: que `agents/verificador.md` diga «el informe se escribe con Write, nunca desde la shell»; que el mensaje del guardián para ese caso nombre la herramienta Write; y que `ciclo.py ranking` falle si un candidato medido no tiene `informe.md`, con su prueba en `test_ciclo.py`.

### B19 · Una copia bloqueada deja el ciclo parado hasta que llega el autor · alta

- Qué es: en el ciclo 4 de la Meta 008, `ciclo.py descartar c4-h3` falló porque Claude Code tenía bloqueada la copia de un subagente (`git worktree` con candado «claude agent …», del proceso de la sesión). El guardián negó con razón el `git worktree unlock` del conductor, y el modo automático negó el reintento. El conductor se detuvo a las 05:35 y la meta quedó quieta 4 h 32 min, hasta que el autor corrió el `unlock` a mano.
- Por qué queda: el candado lo pone Claude Code mientras cree vivo al subagente; los verificadores que dejan algo corriendo (aquí, Gradle) siguen «vivos» aunque ya entregaron.
- De dónde viene: `asistente-personal`, sesión de la Meta 008, 2026-12-23 05:34–10:07.
- Qué haría falta: que `ciclo.py descartar` y `registrar`, sobre una copia que ya es un candidato medido de la meta, la quiten aunque tenga candado (`git worktree remove --force --force`) y lo digan en su salida, con su prueba; que el verificador no deje procesos en segundo plano (Gradle con `--no-daemon`); y B10 para que el autor se entere cuando algo sí lo necesita.

### B20 · El guardián se cae cuando no encuentra la carpeta personal y niega trabajo legítimo · media

- Qué es: `guardia.ajena` y `decidir_comando` llaman a `Path.home()`; en 3 llamadas de una noche lanzó `RuntimeError: Could not determine home directory`, y el guardián, que falla cerrado, negó dos ediciones legítimas de un ejecutor en su copia (`telegram.py`, `DECISIONS.md`).
- Por qué queda: falta ver en qué entorno el gancho corre sin `HOME`.
- De dónde viene: sesiones de las metas 006 y 008 en `asistente-personal`; código de ADR-007.
- Qué haría falta: una función que busque la carpeta personal en `HOME` y luego en `pwd`, y que si no la encuentra no tumbe la decisión: sin carpeta conocida se trata como ajena toda ruta fuera del repo, el plugin, el sistema y lo temporal. Con su prueba sin `HOME`.

### B21 · La entrega escribe a mano el comando de integración y puede equivocarse · media

- Qué es: la entrega de la Meta 008 da `…/0.6.0/skills/metodo-ciclico/ciclo.py fusionar 008-puente-android`, sin `scripts/`: esa ruta no existe. El relator rehízo la ruta en vez de copiar la de `ciclo.py`.
- Por qué queda: se vio en la primera meta con 0.6.0.
- De dónde viene: `asistente-personal/ciclos/008-puente-android/entrega.md`, «Cómo integrarlo».
- Qué haría falta: que `ciclo.py terminar` compruebe que `entrega.md` trae `comando_fusion(estado)` literal y, si no, pare con el texto que falta; con su prueba.

### B22 · Lo privado que se corrige en el código queda en el historial de la meta · media

- Qué es: la Meta 008 dejó la dirección real de la red privada en un commit del ciclo 2 y en `candidatos/c3-h1/diff.patch`; el código ya usa valores sintéticos, pero `fusionar` integra la rama con su historial y lo lleva a `main`. Se registró como baja (B78 del proyecto) y la sugerencia de «aplastar al integrar» la tendría que hacer el autor a mano.
- Por qué queda: aplastar pierde la historia por ciclos que usan `deshacer` y `metas`; hace falta decidir entre aplastar, reescribir solo los registros o avisar antes del push.
- De dónde viene: `asistente-personal/ciclos/008-puente-android/entrega.md`, «Lo que queda pendiente».
- Qué haría falta: que el juez marque `sensible` también lo que queda en registros y diffs aunque el código ya esté limpio, y que `opciones` lo diga en la pregunta del cierre con la forma de quitarlo antes de integrar.
