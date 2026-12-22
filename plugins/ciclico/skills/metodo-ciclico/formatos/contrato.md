# Contrato · {{NOMBRE}}

Lo escribe el agente `analista` en el ciclo 0 y lo congela `ciclo.py congelar` en el commit base. Después **nadie lo cambia**: el guardián niega la escritura y la puerta de integración rechaza el candidato que lo toque. Cambiar el objetivo a mitad de camino es una trampa (invariante 3 del brief). Si el contrato resulta inviable, se escala; no se edita. Cada sección sustituye su línea de relleno; `congelar` no acepta un contrato al que le quede alguna.

**Pedido del autor, literal:** {{PEDIDO}}
**Carpeta:** `ciclos/{{META}}/` · **Rama:** `{{RAMA}}` · **Abierto:** {{FECHA}}

## Objetivo

PENDIENTE: qué problema real se resuelve y para quién, en 2-4 líneas. El qué, no el cómo.

## Criterios de aceptación

PENDIENTE: una línea por criterio con el mismo id que en `guardia.json` («A1 · Los totales del Excel coinciden con los del PDF en los 12 casos»). Cada criterio es medible: un comando que da 0 o no 0. Dice también qué se compara y con qué tolerancia.

## Lo que no se toca

PENDIENTE: el comportamiento que tiene que seguir igual (los criterios de regresión y caracterización), las rutas fuera de alcance y las prohibidas (datos privados, secretos, configuración de producción). Las mismas rutas que en `guardia.json`.

## Supuestos y respuestas

PENDIENTE: cada ambigüedad, con su clase. *Menor:* un supuesto razonable, escrito aquí y en la entrega. *Material:* cambia lo que se entrega; se pregunta al autor una sola vez, antes del ciclo 1, y la respuesta va aquí con su fecha. *Contradicción o imposible:* no se congela; se escala. Si no hay ninguna, se escribe «Ninguna».

## Presupuesto

PENDIENTE: intensidad (S, M o L) y por qué; ciclos máximos, ciclos sin mejora y repeticiones antes de declarar estancamiento. Los mismos números que en `guardia.json`.

## Lo que el analista leyó

PENDIENTE: los archivos y las pruebas que miró, con el commit de HEAD, y lo que tarda la suite.
