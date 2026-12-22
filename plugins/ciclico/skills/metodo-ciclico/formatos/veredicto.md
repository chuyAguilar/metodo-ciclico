# Veredicto · ciclo N · <meta>

Lo escribe el `juez` en dos archivos: `ciclos/<meta>/veredictos/cN.md` para las personas y `cN.json` para `ciclo.py`, que lo valida. Si el JSON no es válido, la puerta no integra nada.

## cN.md

- **Ganador:** el id elegido, o «ninguno» y por qué.
- **Hallazgos consolidados:** una tabla con firma, gravedad, candidato, lente y resumen. Los hallazgos repetidos entre lentes se juntan en uno. **Una firma que ya estaba abierta conserva su nombre exacto** (está en `estado.json`, `hallazgos_vigentes`), porque así se detecta el estancamiento.
- **Gravedades corregidas:** si bajaste o subiste la de un crítico, cuál y por qué, con la regla de `critica.md`.
- **Recomendación:** seguir, suficiente o escalar, con su motivo.

## cN.json

```json
{
  "ciclo": 2,
  "ganador": "c2-h1",
  "recomendacion": "seguir",
  "motivo": "queda abierto excel-redondeo-mitad; lo demás está cerrado",
  "hallazgos": [
    {"candidato": "c2-h1", "firma": "excel-redondeo-mitad", "gravedad": "mayor", "lente": "correccion",
     "resumen": "0.005 se redondea hacia abajo y el PDF lo hace hacia arriba"}
  ],
  "descartes": [
    {"candidato": "c2-h2", "por_que": "recalcula los totales con float", "leccion": "usar Factura.total(), no sumar en la hoja"}
  ]
}
```

Reglas:

- `ganador` es un candidato medido, apto (sin vedados ni regresiones) y que **mejora** lo vigente (pasa más criterios, o pasa los mismos con menos bloqueantes o mayores). Si ninguno mejora: `null`.
- `hallazgos` lleva los de todos los finalistas, con su `candidato`. En el ciclo 0 (diagnóstico de la base) el candidato es `c0-h0` y `ganador` es `null`.
- `descartes`: uno por cada candidato que no gana, con su lección para no repetirlo.
- `recomendacion` = `escalar` solo con una causa externa o una contradicción que ningún cambio del código arregla; el conductor la manda confirmar a `investigador` antes de cerrar.
