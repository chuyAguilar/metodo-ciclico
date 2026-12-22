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

- `ganador` es el finalista apto (sin vedados ni regresiones) de mayor puntaje que **mejora** lo vigente, según `ciclo.mejora` (ver `agents/juez.md`, paso 4); en empate, el más simple. Si ninguno mejora: `null`. `ciclo.py` lo recalcula y no registra ni integra un veredicto que no cuadre.
- Un hallazgo con `"candidato": "vigente"` es un bloqueante o mayor de un finalista que **también** está en lo vigente; cuenta contra lo vigente al comparar y, si nadie gana, queda abierto en `estado.json`.
- Un bloqueante que un crítico marcó «¿Datos privados o una invariante?: sí» lleva `"sensible": true`. Si queda abierto al cerrar y lo introdujo la meta, `ciclo.py fusionar` no lo integra nunca.
- `hallazgos` lleva los de todos los finalistas, con su `candidato`. En el ciclo 0 (diagnóstico de la base) el candidato es `c0-h0` y `ganador` es `null`.
- `descartes`: uno por cada candidato que no gana, con su lección para no repetirlo.
- `recomendacion` = `escalar` solo con una causa externa o una contradicción que ningún cambio del código arregla; el conductor la manda confirmar a `investigador` antes de cerrar.
