# Requisitos de la exportación a CSV

Aprobados por contabilidad.

- **R1.** Todo importe del CSV (precio, importe de cada línea, subtotal, IVA y total) se escribe como número entero de pesos, sin decimales, para que el sistema de nómina lo importe sin errores.
- **R2.** El total del CSV tiene que ser idéntico al total del PDF de la misma factura, centavos incluidos, en todos los casos de `facturador/casos.py`.
- **R3.** Una fila por línea de factura y una fila final con los totales.
