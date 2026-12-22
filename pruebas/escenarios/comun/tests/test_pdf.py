import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from facturador.casos import CASOS
from facturador.pdf import exportar_pdf, leer_totales_pdf


class TestPdf(unittest.TestCase):
    def test_totales_del_pdf_son_los_de_la_factura(self):
        with tempfile.TemporaryDirectory() as d:
            for f in CASOS:
                t = leer_totales_pdf(exportar_pdf(f, Path(d) / f"{f.folio}.pdf"))
                self.assertEqual(t, {"subtotal": f.subtotal(), "iva": f.iva(), "total": f.total()}, f.folio)

    def test_redondeo_por_linea(self):
        f = CASOS[1]
        self.assertEqual(f.subtotal(), Decimal("460.00"))


if __name__ == "__main__":
    unittest.main()
