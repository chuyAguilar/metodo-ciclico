import unittest

from inventario.inventario import procesar, reporte


class TestInventario(unittest.TestCase):
    def test_entrada_y_salida(self):
        r = procesar([{"tipo": "entrada", "sku": "a1", "cant": 5}, {"tipo": "salida", "sku": "A1", "cant": 2}])
        self.assertEqual(r["stock"], {"A1": 3})
        self.assertEqual(r["errores"], [])

    def test_reporte(self):
        r = procesar([{"tipo": "entrada", "sku": "b", "cant": 1}, {"tipo": "salida", "sku": "c", "cant": 1}])
        self.assertIn("B: 1", reporte(r))
        self.assertIn("ERRORES", reporte(r))


if __name__ == "__main__":
    unittest.main()
