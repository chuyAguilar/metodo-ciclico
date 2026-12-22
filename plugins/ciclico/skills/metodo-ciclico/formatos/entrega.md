# Entrega · Meta <NNN> · <título> · <resultado>

La escribe el `relator` en `ciclos/<meta>/entrega.md` con su propio contexto, **solo a partir de los archivos** del ciclo y de git. `ciclo.py terminar` exige las siete secciones. Cada afirmación lleva su marca: **[medido]** (un comando con su salida o un marcador), **[revisado]** (lo leyó un crítico o el juez, con su archivo) o **[sin validar]** (nadie lo comprobó). Lo que no tiene marca no va.

## Lo que se pidió

El pedido literal y los criterios del contrato, con sus ids. Los supuestos que se tomaron y las respuestas del autor.

## Lo que se entregó

El resultado (suficiente, bloqueado, estancado o agotado) y su porqué en una línea. Qué cambió en el código, por ciclo integrado, con su commit.

## Lo que se probó

Una tabla con cada criterio y su estado en la base y al final, con el marcador que lo respalda. Las pruebas ocultas, ya reveladas en `ocultas/`.

## Lo que se descartó

Cada intento descartado, con su porqué y su lección (de `descartados.md`).

## Lo que queda pendiente

Los hallazgos abiertos y los menores, cada uno con la entrada del BACKLOG que se le creó («B7 · título»). Lo que nadie validó.

## Evidencia

Las rutas: la bitácora, los veredictos, los marcadores, los bloqueos y los commits (`git log --oneline <base>..<rama>`).

## Cómo integrarlo

La rama, su rama de origen y el comando de merge, **que decide y corre el autor**. Qué revisar antes de integrar.
