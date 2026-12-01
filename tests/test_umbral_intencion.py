import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from intenciones.deteccion_intencion import evaluar_intencion, modelo
from intenciones.dialogo import procesar_mensaje


class TestUmbralIntencion(unittest.TestCase):
    def test_dos_cortes_independientes(self):
        svm = modelo.named_steps["linearsvc"]
        for mejor, segunda, aceptar in [(0, -0.35, True), (-0.01, -0.8, False),
                                        (0.6, 0.59, False), (0.5, 0.5, False)]:
            with self.subTest(mejor=mejor, segunda=segunda):
                scores = np.full((1, len(svm.classes_)), -1.0)
                scores[0, :2] = (mejor, segunda)
                with patch.object(svm, "decision_function", return_value=scores):
                    intencion, info = evaluar_intencion("¿Qué comía?")
                self.assertEqual(intencion, svm.classes_[0] if aceptar else None)
                self.assertEqual(info["estado"], "aceptada" if aceptar else "baja_confianza")
                self.assertAlmostEqual(info["margen"], mejor - segunda)

    @patch("intenciones.dialogo.responder_consulta", return_value=("Una respuesta", []))
    def test_reformular_conserva_especie(self, generar):
        pregunta = "¿Cuántos euros cuesta un boleto de tren para mañana?"
        for estado_inicial in (None, {"especies": ["Triceratops"]}):
            with self.subTest(estado=estado_inicial):
                texto, estado, debug = procesar_mensaje(pregunta, estado_inicial)
                self.assertIn("otra manera", texto)
                self.assertEqual(debug["clasificacion"]["estado"], "baja_confianza")
                self.assertIsNone(debug["intencion"])
                self.assertFalse(debug["generacion"])
                self.assertIsNone(estado["intencion_pendiente"])
        generar.assert_not_called()
        _, _, debug = procesar_mensaje("¿Qué comía?", estado)
        generar.assert_called_once_with("¿Qué comía?", "consultar_alimentacion", ["Triceratops"])
        self.assertEqual(debug["clasificacion"]["estado"], "aceptada")

    def test_flexion_ausente_en_vocabulario(self):
        singular, info_singular = evaluar_intencion("¿Qué comía?")
        plural, info_plural = evaluar_intencion("¿Qué comían?")
        self.assertEqual(singular, "consultar_alimentacion")
        self.assertEqual(plural, singular)
        self.assertEqual(info_plural["puntuacion"], info_singular["puntuacion"])

    def test_sin_vocabulario(self):
        intencion, info = evaluar_intencion("zxzxzxzx")
        self.assertIsNone(intencion)
        self.assertEqual(info["estado"], "sin_vocabulario")
        self.assertIsNone(info["puntuacion"])
