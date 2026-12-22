# metodo-ciclico

El plugin hermano de `metodo-claude`. Allá el autor autoriza cada plan y hace cada commit. Aquí **se delega una meta completa** y Claude la trabaja en ciclos autónomos (planear, ejecutar, verificar, criticar, corregir) hasta un estado suficiente o un bloqueo real confirmado, **sin aprobaciones intermedias y sin tocar la rama principal**. Al final entrega un informe con evidencia y la integración la decides tú.

El modo estricto (`metodo-claude`) no cambia: son dos plugins aparte.

## Instalar

Dentro de Claude Code, un comando a la vez:

```text
/plugin marketplace add chuyAguilar/metodo-ciclico
```

```text
/plugin install ciclico@metodo-ciclico
```

Sal con `/exit` y vuelve a abrir `claude`. Para probarlo sin instalarlo: `claude --plugin-dir ./plugins/ciclico`.

Necesita **git** y **Python 3** (solo biblioteca estándar), para el guardián y para `ciclo.py`.

## Usar

En el repo del proyecto, con el árbol limpio (todo commiteado):

```text
/ciclico:metodo-ciclico Agrega la exportación a Excel con los mismos totales que el PDF en todos los casos de prueba
```

Lo que pasa:

```
ciclo 0   analista -> contrato.md + guardia.json     (criterios medibles, lo vedado)
          autor-pruebas -> pruebas de aceptación + casos ocultos
          ciclo.py congelar -> commit base           (lo nuevo falla, lo viejo pasa)
             |
ciclo N   estratega -> K hipótesis distintas
          K ejecutores en paralelo, cada uno en su copia de git
          K verificadores -> ciclo.py medir           (copia limpia + pruebas de la base + ocultas)
          embudo -> los finalistas aptos
          3 críticos por finalista (corrección, diseño, integridad), en paralelo
          juez -> veredicto -> ciclo.py integrar | descartar | registrar
          ciclo.py siguiente -> seguir | suficiente | estancado | agotado | escalar
             |
cierre    investigador (si es un bloqueo) -> relator -> entrega.md -> ciclo.py terminar
```

Cada meta lleva un **título que dice qué entrega**, y así se nombra en todo: «Meta 002 · El arnés no deja un pase viejo tras un error de argumentos», nunca «B1» ni la carpeta. `ciclo.py nuevo` no abre una meta con un título que no lo diga (un código, «ajustes», «pendientes»).

Todo queda en `ciclos/NNN-nombre/`, en la rama `ciclico/NNN-nombre`. Si la sesión se corta, vuelve a escribir `/ciclico:metodo-ciclico` en el mismo repo: retoma donde iba.

Al terminar te da un resumen corto y **una pregunta cerrada**: integrar, seguir con lo abierto en otra meta, ver la entrega o dejarlo en la rama. Las opciones y la recomendada no las elige el agente: las calcula `ciclo.py opciones` con lo que quedó abierto, y cada una dice qué pasa y cómo se deshace. Una meta que deja abierto un bloqueante que ella introdujo no se integra sin un motivo escrito, y si expone datos privados o rompe una invariante no se integra nunca. Solo hace lo que elijas; sin terminal interactiva (`claude -p`) no integra nada.

«Ver la entrega» abre `entrega.md` como página en el navegador: arriba el resultado, el porqué, lo que queda abierto y cada criterio antes y después; abajo la entrega completa, con las rutas de la evidencia como enlaces. Es un archivo local en la carpeta temporal: nada sale de tu máquina y el repo no cambia. También a mano:

```bash
python3 <carpeta de la skill>/scripts/ciclo.py ver        # la última meta, o: ver 001-exportar-excel
python3 <carpeta de la skill>/scripts/ciclo.py fusionar   # integra la meta cerrada a su rama de origen
python3 <carpeta de la skill>/scripts/ciclo.py deshacer   # revierte esa integración con un commit propio
```

### Los comandos alrededor de las metas

| Comando | Para qué |
| --- | --- |
| `/ciclico:retomar` | Dónde va el proyecto respecto a su hoja de ruta, qué espera de ti y el comando de la siguiente meta. Solo lee |
| `/ciclico:iniciar-proyecto` | Una pasada, con tu «autorizado»: declara la hoja de ruta y las invariantes en `.claude/ciclico.json`, agrega el bloque del método a `CLAUDE.md`, crea el BACKLOG y revisa que los permisos protejan los secretos sin bloquear lo que una meta necesita |
| `/ciclico:actualizar-metodo` | Si hay versión nueva, qué trae (de `CAMBIOS.md`) y si es buen momento: entre metas, nunca con una a medias |
| `/ciclico:actualizar-proyecto` | Lleva al proyecto lo que cambió en las plantillas de `iniciar-proyecto`, sin pisar lo suyo |


## Lo que se garantiza y cómo

| Qué | Cómo | Quién lo hace cumplir |
| --- | --- | --- |
| La rama principal no se toca | Todo en `ciclico/NNN-nombre`; git de escritura solo por `ciclo.py`; sin push; el merge solo si el autor lo elige | El guardián (hook) y `ciclo.py` |
| No se hace trampa | El contrato y las pruebas se congelan en el commit base; se mide en limpio **restaurando las pruebas de la base**; casos ocultos que el ejecutor no ve; un crítico de integridad | `ciclo.py medir` e `integrar`, el guardián |
| Cada quien su papel | 12 agentes con herramientas limitadas; los críticos y el juez no tienen Bash ni edición | Claude Code (`tools:`) y el guardián |
| Entra solo lo que se midió y eligió el juez | La puerta compara el árbol medido, el veredicto y la mejora del puntaje | `ciclo.py integrar` |
| Saber cuándo parar | Reglas deterministas: todo verde sin bloqueantes ni mayores = suficiente; un hallazgo que sobrevive N intentos de cerrarlo, o N ciclos sin mejora = estancado; tope de ciclos | `ciclo.py siguiente` |
| No inventar requisitos | Una sola ronda de preguntas antes del ciclo 1; un bloqueo se confirma con segunda opinión | El investigador |
| Datos privados | `prohibidos` del contrato: ni se leen ni se escriben | El guardián |
| Tus otras carpetas | En un ciclo ningún papel lee fuera del repo, salvo la skill, lo temporal, el sistema y las herramientas instaladas; una carpeta extra se declara en `leer_fuera` | El guardián |

**Lo que no se garantiza** (y está en el BACKLOG): lo que un programa escribe por dentro (`python script.py`), rutas armadas en variables de la shell y el soporte en Windows sin probar.

## Validar el plugin

```bash
python3 scripts/validar.py
```

Revisa los manifiestos, el frontmatter de los 12 agentes y de la skill, las referencias cruzadas y las líneas largas, y corre las pruebas unitarias y `claude plugin validate .`. Los escenarios A, B y C del brief se corren de verdad con `pruebas/escenarios/correr.sh <a|b|c> [tope_usd]` y se comprueban por separado con `pruebas/escenarios/verificar.py`.
