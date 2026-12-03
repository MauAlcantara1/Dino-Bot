import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from intenciones.representacion import texto_con_conceptos


class TestRepresentacion(unittest.TestCase):
    def test_raiz_compartida_con_distintos_significados(self):
        self.assertIn("temaestructura", texto_con_conceptos("mano").split())
        self.assertIn("temasocial", texto_con_conceptos("manada").split())
        self.assertIn("temaconducta", texto_con_conceptos("habito").split())
        self.assertIn("temaentorno", texto_con_conceptos("habitar").split())

    def test_conserva_interrogativo_y_negacion(self):
        salida = texto_con_conceptos("que no comia").split()
        self.assertIn("que", salida)
        self.assertIn("no", salida)
        self.assertIn("temacomida", salida)
