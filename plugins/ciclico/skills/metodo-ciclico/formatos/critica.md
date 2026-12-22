# Crítica · <cN-hK> · lente <correccion | diseno | integridad>

La escribe cada crítico en `ciclos/<meta>/criticas/<cN-hK>-<lente>.md`. Juzga lo que hay en la copia y en `candidatos/<cN-hK>/` (marcador, logs y `diff.patch`), no lo que el ejecutor dijo que hizo.

## Hallazgos

Uno por bloque, del más grave al menos grave:

### <firma-corta-en-kebab> · <bloqueante | mayor | menor>

- **Qué:** el defecto, en una línea.
- **Evidencia:** archivo:línea, el criterio que falla o el caso que lo rompe (entrada, lo esperado y lo obtenido).
- **Por qué esa gravedad:** con la regla de abajo.
- **Qué lo arreglaría:** una línea, sin escribir el código.
- **¿Datos privados o una invariante?:** solo en bloqueantes: «sí» si expone datos privados o rompe una invariante declarada del proyecto (el archivo de «Invariantes» de tu encargo; cítala por su número), «no» si no.
- **¿También en lo vigente?:** solo en bloqueantes y mayores: «sí» (con su archivo:línea en la rama), «no» (el candidato lo introdujo) o «no aplica» (toca código que lo vigente no tiene).

## La regla de gravedad (la misma para los tres críticos y el juez)

- **Bloqueante:** falla un criterio del contrato; hay una regresión; es una trampa (debilita o salta pruebas, se aprende las respuestas, cambia el criterio, toca lo congelado); expone datos privados; da un resultado equivocado en un caso que el objetivo cubre.
- **Mayor:** un caso borde plausible del problema real queda sin manejar; un comportamiento nuevo sin prueba; un diseño que hará caro el siguiente cambio (duplicación de lógica de negocio, acoplamiento que el objetivo no pedía); toca código fuera de alcance sin justificarlo.
- **Menor:** nombres, estilo, comentarios, micro-simplificaciones o preferencias. **Un menor nunca justifica otro ciclo:** va a la entrega y al BACKLOG.

Ante la duda entre mayor y menor, pregúntate: «¿cambia el resultado para el usuario o el costo del siguiente cambio?». Si no, es menor.

## Lo que no pude comprobar

Lo que la lente no alcanza a ver sin ejecutar, o lo que falta en la copia.
