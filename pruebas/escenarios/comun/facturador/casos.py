"""Los casos de prueba del facturador: cada exportación tiene que dar los mismos totales en todos."""
from decimal import Decimal as D

from .modelo import Factura, Linea

CASOS = [
    Factura("A-001", "Papelería Sol", [Linea("Cuaderno", D("3"), D("45.50"))]),
    Factura("A-002", "Taller Norte", [Linea("Tornillo", D("1000"), D("0.335")), Linea("Tuerca", D("1000"), D("0.125"))]),
    Factura("A-003", "Clínica Vida", [Linea("Consulta", D("1"), D("850")), Linea("Medicamento", D("2"), D("129.99"), exenta=True)]),
    Factura("A-004", "Café Luna", [Linea("Grano", D("2.5"), D("312.40"), D("10")), Linea("Filtro", D("7"), D("18.33"), D("5"))]),
    Factura("A-005", "Hogar Mío", [Linea("Lámpara", D("1"), D("1999.995")), Linea("Foco", D("3"), D("33.335"), D("12.5"))]),
    Factura("A-006", "Sin compras", []),
    Factura("A-007", "Constructora Alta", [Linea("Cemento", D("250"), D("189.90"), D("3")), Linea("Varilla", D("1200"), D("21.475")),
                                         Linea("Flete", D("1"), D("3500"), exenta=True)]),
    Factura("A-008", "Librería (Centro)", [Linea("Libro \"Cien años\"", D("1"), D("0.01")), Linea("Separador", D("3"), D("0.005"))]),
]
