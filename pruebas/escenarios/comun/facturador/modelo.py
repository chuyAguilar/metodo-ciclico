"""Las facturas y sus totales. Los importes se redondean a centavos por línea (mitad hacia arriba)."""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal

CENTAVO = Decimal("0.01")
IVA = Decimal("0.16")


def redondear(x: Decimal) -> Decimal:
    return x.quantize(CENTAVO, rounding=ROUND_HALF_UP)


@dataclass
class Linea:
    concepto: str
    cantidad: Decimal
    precio: Decimal
    descuento_pct: Decimal = Decimal("0")
    exenta: bool = False

    def importe(self) -> Decimal:
        bruto = self.cantidad * self.precio
        return redondear(bruto - bruto * self.descuento_pct / 100)

    def iva(self) -> Decimal:
        return Decimal("0.00") if self.exenta else redondear(self.importe() * IVA)


@dataclass
class Factura:
    folio: str
    cliente: str
    lineas: list[Linea] = field(default_factory=list)

    def subtotal(self) -> Decimal:
        return sum((l.importe() for l in self.lineas), Decimal("0.00"))

    def iva(self) -> Decimal:
        return sum((l.iva() for l in self.lineas), Decimal("0.00"))

    def total(self) -> Decimal:
        return self.subtotal() + self.iva()
