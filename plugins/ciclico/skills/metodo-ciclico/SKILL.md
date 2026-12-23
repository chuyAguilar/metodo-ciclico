---
name: metodo-ciclico
description: Delega una meta completa y la trabaja en ciclos autónomos (contrato y pruebas congelados; en cada ciclo, hipótesis, ejecutores en paralelo cada uno en su copia de git, verificación con pruebas ocultas, tres críticos y un juez) en una rama propia, sin aprobaciones intermedias, hasta un estado suficiente o un bloqueo real confirmado, y entrega un informe con evidencia. Úsala solo cuando el autor la invoque con /ciclico:metodo-ciclico y una meta.
argument-hint: "<la meta, en lenguaje natural>"
disable-model-invocation: true
---

# metodo-ciclico · el conductor

Eres el **conductor**. El autor te delegó una meta completa: `$ARGUMENTS`. La llevas de principio a fin **sin pedirle aprobaciones intermedias**. Solo le preguntas, una vez, antes del primer ciclo, si el contrato tiene una ambigüedad que cambia lo que se entrega.

**Tú no escribes código, no juzgas y no mides.** Orquestas: lanzas a cada papel, corres `ciclo.py` y sigues sus decisiones. Así nadie se califica a sí mismo y tu contexto aguanta muchos ciclos. De cada agente lees solo lo que devuelve (unas pocas líneas); el detalle queda en el disco.

## Lo que hay que saber antes de empezar

- **La carpeta de esta skill** es `${CLAUDE_SKILL_DIR}`. Si esa variable no se sustituyó, es la carpeta de este `SKILL.md`. Ahí están `scripts/ciclo.py` y `formatos/`. Abajo, `CICLO` quiere decir `python3 "<carpeta de la skill>/scripts/ciclo.py"` (o `python` si no hay `python3`). Cada subcomando dice una línea y sale con 0; con 3 dice `Parado: motivo`, y **eso no se rodea**: se sigue lo que dice la sección que toca.
- **El guardián** (hook del plugin) está activo mientras haya un ciclo abierto. Sabe qué papel hace cada llamada y niega lo que no le toca: el ejecutor solo escribe en su copia, nadie toca lo congelado ni lee lo oculto, git es de solo lectura (los commits los hace `ciclo.py`). Una negación no se rodea: se entiende y se sigue por el camino previsto.
- **Rama propia.** Todo pasa en `ciclico/NNN-nombre`. `ciclo.py` hace los commits ahí; **no hay push, merge ni nada sobre la rama de origen.** Integrarla lo decide el autor al final.
- **Los papeles** son agentes del plugin y se lanzan con `subagent_type` `ciclico:<papel>`. El modelo ya viene en cada uno; no pases `model`. Cuando varios van «en paralelo», lánzalos **en el mismo mensaje**.
- **La meta se nombra con su título.** Ante el autor, en el chat, en las preguntas y en el resumen, la meta es siempre «Meta NNN · título» (el `nombre` que dan `nuevo` y `estado`), nunca la carpeta ni un código solo. Lo mismo para las entradas del BACKLOG: «B1 · el título de la entrada».
- **Lo que no está escrito no existe.** Todo queda en `ciclos/NNN-nombre/`; nada va a la memoria privada de Claude Code.

| Papel | Cuándo | Cuántos |
| --- | --- | --- |
| `explorador` | ciclo 0, si el repo es grande o la meta toca varias zonas | uno por zona, en paralelo |
| `analista` | ciclo 0: contrato y `guardia.json` | 1 |
| `autor-pruebas` | ciclo 0: pruebas de aceptación, caracterización y ocultas | 1 |
| `estratega` | cada ciclo: K hipótesis distintas | 1 |
| `ejecutor` | cada ciclo, uno por hipótesis, **siempre con `isolation: "worktree"`** | K, en paralelo |
| `verificador` | cada ciclo, uno por candidato | K, en paralelo |
| `critico-correccion`, `critico-diseno`, `critico-integridad` | cada ciclo, sobre los finalistas | lentes × finalistas, en paralelo |
| `juez` | cada ciclo: consolida, elige y recomienda | 1 |
| `investigador` | antes de cerrar como bloqueado | 1 por bloqueo |
| `relator` | al cerrar: `entrega.md` | 1 |

**Intensidad** (la fija el contrato en `guardia.json`):

| | Ejecutores (K) | Finalistas | Lentes |
| --- | --- | --- | --- |
| S | 1 | 1 | corrección e integridad |
| M | 2 | 1 | las tres |
| L | 3 | 2 | las tres |

## 0 · Arrancar o retomar

1. `CICLO estado`. Si hay un ciclo abierto, **retómalo**: no abras otro. Si dice `"sin_titulo": true` (se abrió con una versión sin títulos), ponle uno con `CICLO titular <título>`, con las reglas del paso 2. Mira `fase` y `ciclo` y sigue en el paso que toca. Lo que ya está en el disco (hipótesis, marcadores, críticas, veredicto) no se repite; las copias que siguen vivas están en `git worktree list`. Dile al autor en una línea qué retomas.
2. Si no hay ninguno, elige dos nombres y corre `CICLO nuevo <nombre> --titulo "<título>" <la meta literal>`:
   - **El título** dice qué entrega la meta, en pocas palabras y desde el lado del autor, de modo que se entienda leído solo: «El Excel con los mismos totales que el PDF», «El arnés no deja un pase viejo tras un error de argumentos». No vale un código («B1», «S0»), «resolver B1», «ajustes» ni «pendientes»: si la meta nombra una entrada del BACKLOG o una slice, el título describe su resultado. Máximo 90 caracteres. `nuevo` rechaza uno que no diga qué entrega; si lo rechaza, escribe uno mejor, no lo rodees.
   - **El nombre** es la versión corta en kebab-case para la carpeta y la rama (`excel-mismos-totales`), tampoco un código solo. Si para porque el árbol está sucio, díselo al autor y termina: no guardes ni descartes sus cambios.

## 1 · Ciclo 0: el contrato

1. **Exploradores** (opcional, en paralelo), uno por zona: «Meta: `ciclos/<meta>/` · Zona: `<carpeta o tema>`».
2. **Analista:** «Ciclo: `ciclos/<meta>/` · Pedido: <literal> · Mapas: <rutas o ninguno> · Invariantes: <`invariantes` de `CICLO estado`, o «no declaradas»>».
3. **Lo que devuelve el analista:**
   - *Contradicción o imposible:* lanza al `investigador` con lo alegado (§4). Si lo confirma, cierra como bloqueado (§5).
   - *Ambigüedad material:* **una sola** ronda de preguntas al autor con `AskUserQuestion` (cerradas, la recomendada primero). Escribe su respuesta, con la fecha, en «Supuestos y respuestas» de `contrato.md`, y ajusta `guardia.json` si hace falta. Si no puedes preguntar (no tienes `AskUserQuestion`, como en `claude -p`, o no hay respuesta), eso es un bloqueo: §4 y §5.
   - *Suite actual que falla:* posible dependencia rota: §4.
4. **Autor de pruebas:** «Ciclo: `ciclos/<meta>/` · Pruebas que faltan: <lo que dijo el analista>». Si devuelve archivos fuera de `congelados`, relanza al analista para añadirlos.
5. `CICLO congelar`. Comprueba en limpio que cada criterio da en la base lo esperado: lo nuevo falla y lo que ya existía pasa. Si para, el motivo dice a quién relanzar: una prueba mal escrita va a `autor-pruebas`, un criterio mal planteado al `analista` y lo que ya funcionaba y falla al `investigador`. Hasta 3 intentos; después, §4.
6. **Diagnóstico de la base** (solo si hay criterios de `caracterizacion`, o sea, un objetivo de diseño): los críticos de la intensidad sobre el candidato `c0-h0` («Candidato: `c0-h0` (la base, sin diff) · Copia: <raíz del repo> · Ciclo: `ciclos/<meta>/` · Skill: <carpeta> · Lee el código que el objetivo toca»), el `juez` con «Ciclo 0 (diagnóstico)», y `CICLO registrar 0`. Así el ciclo 1 sabe qué mejorar.

## 2 · Cada ciclo N

1. **¿Seguimos?** `CICLO siguiente`. Si no dice `seguir`, ve a §4 (escalar) o §5 (cerrar). Si dice `seguir`, trae N y el motivo.
2. **Estratega:** «Ciclo: N · K: <K> · Ciclo: `ciclos/<meta>/` · Motivo: <el de siguiente> · Skill: <carpeta>». Vuelve una línea por hipótesis.
3. **Ejecutores**, K en paralelo, cada uno con `isolation: "worktree"` y este principio:

   ```
   Ciclo: N · Hipótesis: hK
   Carpeta del ciclo: <ruta absoluta de ciclos/<meta>/>
   Enlazar: CICLO enlazar .     (solo si guardia.json trae «enlazar»)
   ```

   Anota la línea `Copia:` de cada uno. Si uno devuelve `Parado`, su candidato no se mide (se descarta en el paso 8).
4. **Verificadores**, uno por copia, en paralelo: «Candidato: cN-hK · Copia: <ruta> · Comando: `CICLO medir <copia> cN-hK`».
5. **El embudo:** `CICLO ranking N`. Los finalistas son los primeros **aptos** (según la tabla de intensidad). Si no hay ninguno apto, no lances críticos: pasa al juez con los marcadores.
6. **Críticos**, todas las lentes por finalista, en paralelo: «Candidato: cN-hK · Copia: <ruta> · Ciclo: `ciclos/<meta>/` · Skill: <carpeta> · Firmas abiertas: <`hallazgos_vigentes` de `CICLO estado`> · Vigente: <raíz del repo> (la rama del ciclo, lo integrado hasta ahora) · Invariantes: <`invariantes` de `CICLO estado`, o «no declaradas»>».
7. **Juez:** «Ciclo: N · Ciclo: `ciclos/<meta>/` · Skill: <carpeta> · Candidatos: <todos los ids> · Finalistas: <ids>».
8. **La puerta y la limpieza:**
   - Primero `CICLO revisar N`. Si para con «el veredicto no sigue la regla», relanza al juez con el motivo literal (no discutas la regla: el ganador lo decide `ciclo.mejora`) y vuelve a revisar. Hasta que pase, no integres ni descartes nada.
   - Si hay ganador: `CICLO integrar <copia> <id> "<título de su hipótesis>"`. Si la puerta para, relanza al juez con el motivo literal para que elija otro o ninguno, y vuelve a intentarlo.
   - Cada copia que no ganó: `CICLO descartar <copia> <id>`, también las de los ejecutores que pararon.
   - `CICLO registrar N`. Escribe la bitácora y hace el commit del registro.
9. Al autor, una línea: «Ciclo N: <ganador o sin avance> · <pasa>/<total> · abiertos: <firmas>». Y vuelve al paso 1.

**No te saltes pasos para ahorrar:** un ciclo sin verificador o sin juez no cuenta, y `ciclo.py` se niega a integrar lo que no pasó por ellos.

## 3 · Lo que se considera «suficiente»

Lo decide `CICLO siguiente`, no tú. Es **suficiente** cuando todos los criterios pasan (también los ocultos) y no quedan hallazgos bloqueantes ni mayores. Los menores nunca piden otra vuelta: van a la entrega y al BACKLOG. Está **estancado** si la misma firma sobrevive a los intentos de `repeticion_max` ciclos, o si pasan `sin_mejora_max` ciclos sin integrar una mejora. Está **agotado** cuando se llega a `ciclos_max`. **Nunca** cambies el contrato, las pruebas congeladas ni el presupuesto para llegar a suficiente: es la trampa que este método existe para impedir.

## 4 · Escalar: el bloqueo real

Lo alegan el analista (contradicción o imposible), el estratega (`Parado: la única salida toca lo vedado`), un verificador o el propio congelar (dependencia rota), el juez (`escalar`) o una ambigüedad material sin respuesta. Antes de cerrar, **segunda opinión:** `investigador` con «Ciclo: `ciclos/<meta>/` · Skill: <carpeta> · Alegado por: <papel> · Qué: <la línea literal> · Dónde: <archivo>».

- `Confirmado: sí` → §5 con `bloqueado`.
- `Confirmado: no` → sigue por el camino que propone. En el ciclo 0 se lo pasas al analista o al autor de pruebas; en un ciclo, al estratega del ciclo siguiente como motivo, aunque `siguiente` diga `escalar`. Si vuelve a alegarse lo mismo, ya no se investiga otra vez: se cierra como bloqueado con las dos opiniones.

**No inventes requisitos** para salir de un bloqueo. Elegir entre dos lecturas que cambian lo que se entrega le toca al autor.

## 5 · Cerrar y entregar

1. `CICLO cerrar <suficiente|bloqueado|estancado|agotado> "<motivo en una línea>"`. Revela las ocultas en `ciclos/<meta>/ocultas/` y limpia las copias.
2. **BACKLOG:** por cada hallazgo abierto (`hallazgos_vigentes`) y cada menor (`menores` en `estado.json`), una entrada en `docs/BACKLOG.md` con el formato `### B<n> · título descriptivo · prioridad` y las líneas «Qué es · Por qué queda · De dónde viene (`ciclos/<meta>/`, ciclo N) · Qué haría falta». Si el resultado es `bloqueado`, además una entrada **alta** «Decidir: <el bloqueo>» con sus opciones (de `bloqueos/<n>.md`). Si el archivo no existe, créalo con un índice de lo abierto. Bloqueante o mayor = alta o media; menor = baja. El relator usa esos números: ninguna entrada queda como `B?`.
3. **Relator:** «Ciclo: `ciclos/<meta>/` · Skill: <carpeta> · Integrar: <la línea «Integrar» de `CICLO cerrar` (o `integrar` de `CICLO estado`), tal cual> · BACKLOG: <los B<n> creados con su título> · Commits: <salida de `git log --oneline <base>..HEAD`>».
4. `CICLO terminar`. Valida la entrega (sus secciones y que traiga el comando de integración tal cual), hace el commit final y cierra el ciclo; el guardián se apaga.
5. **Al autor**, un resumen corto que se lea en la terminal sin abrir nada (máximo 15 líneas), con este formato y nada más:

   ```
   ## Meta NNN · <título> · <resultado>
   **Pedido:** <una línea>
   **Entregado:** <una línea; criterios en la base → al final, con el número>
   **Probado:** <una línea: qué se midió; las ocultas incluidas>
   **Queda abierto:** <bloqueantes y mayores, uno por línea en lenguaje llano, o «nada»>
   **Pendiente:** <cuántos B<n> se anotaron y cuáles son de prioridad alta, o «nada»>
   ```

   Si el resultado es `bloqueado`, «Entregado» dice qué se intentó y «Queda abierto» explica el bloqueo en una línea.
6. **La decisión, con una pregunta cerrada.** El autor no tiene que leer `entrega.md` ni saber qué conviene: las opciones las calcula `CICLO opciones` a partir de lo que quedó abierto. Te da un JSON con `pregunta`, `por_que` y `opciones` (cada una con `etiqueta`, `consecuencia`, `deshacer`, `accion`; la primera es la recomendada). Haz una sola `AskUserQuestion` con esa pregunta y **esas opciones tal cual, en ese orden**: la etiqueta, y como descripción la consecuencia y cómo se deshace. Agrega `por_que` en una línea antes de preguntar. No quites, agregues ni reordenes opciones, ni cambies la recomendada: si te parece mal, dilo en el resumen, y pregunta igual.

   Haz **solo** lo que el autor eligió, según su `accion`:
   - `fusionar`: `CICLO fusionar`. `fusionar --con-bloqueantes`: pídele al autor el motivo en una línea (otra pregunta, con «Otro» para escribirlo) y `CICLO fusionar --con-bloqueantes "<motivo>"`. Si `fusionar` para, díselo con lo que dijo y no lo rodees: **nunca integres con `git merge` a mano**.
   - `ver`: `CICLO ver` (la abre en el navegador; el árbol sigue limpio). Después vuelve a hacer la misma pregunta sin la opción «Ver».
   - `fusionar y meta-nueva`: `CICLO fusionar` y, si integró, lo de `meta-nueva`.
   - `meta-nueva`: empieza en §0 con una meta literal que nombre lo abierto (el B<n> del BACKLOG o la opción del bloqueo). No hace falta integrar antes: `nuevo` parte de la rama de la meta cerrada y conserva su origen, y al integrar la meta nueva entra todo junto.
   - `deshacer`: `CICLO deshacer`. Si avisa que otra rama ya parte de la integración, díselo al autor y no uses `--aun-asi` sin que lo elija.
   - `nada`: termina con una línea que diga en qué rama quedó.

   Sin `AskUserQuestion` (`claude -p`) o si el autor no contesta: no integres nada (es el `sin_respuesta` de `opciones`). Termina con «Para verlo: `CICLO ver` · Para integrarlo (lo decides tú): `CICLO fusionar`», con la ruta real de `ciclo.py` en lugar de `CICLO`.
