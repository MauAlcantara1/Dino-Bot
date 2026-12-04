import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class TestCargaClasificador(unittest.TestCase):
    def test_carga_en_otro_proceso_y_fuera_del_repositorio(self):
        raiz = Path(__file__).resolve().parents[1]
        entorno = {**os.environ, "PYTHONPATH": str(raiz / "src")}
        codigo = (
            "from intenciones.deteccion_intencion import clasificar_intencion; "
            "print(clasificar_intencion('¿Qué comía?'))"
        )
        with tempfile.TemporaryDirectory() as carpeta:
            resultado = subprocess.run(
                [sys.executable, "-c", codigo], cwd=carpeta, env=entorno,
                capture_output=True, text=True, check=True,
            )
        self.assertEqual(resultado.stdout.strip(), "consultar_alimentacion")
