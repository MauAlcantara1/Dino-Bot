import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from intenciones.dialogo import procesar_mensaje
from intenciones.pruebaDeteccionDino import ALIAS


class TestEspeciesSinLibro(unittest.TestCase):
    @patch("intenciones.dialogo.responder_consulta")
    def test_especies_sin_libro_muestran_la_lista_sin_generar(self, generar):
        for pregunta in ("¿Y el Iguanodon?", "Iguanodonte", "¿Qué comía el Carnotaurus?",
                         "¿Para qué lo usaba el Iguanodon?"):
            with self.subTest(pregunta=pregunta):
                respuesta, contexto, debug = procesar_mensaje(pregunta)
                self.assertIn("no dispongo de un libro", respuesta)
                self.assertNotIn("No encontré información suficiente", respuesta)
                lista = [linea[2:] for linea in respuesta.splitlines() if linea.startswith("- ")]
                self.assertEqual(lista, list(ALIAS))
                self.assertEqual(debug["especies_disponibles"], [])
                self.assertEqual(debug["generacion"][0]["estado"], "especie_no_disponible")
                self.assertEqual(contexto["historial_preguntas"][-1]["pregunta"], pregunta)
        generar.assert_not_called()

    @patch("intenciones.dialogo.responder_consulta", return_value=("Respuesta del libro", []))
    def test_cambio_a_especie_sin_libro_y_regreso(self, generar):
        _, contexto, _ = procesar_mensaje("¿Cuánto pesaba el T-rex?")
        generar.reset_mock()
        respuesta, contexto, debug = procesar_mensaje("¿Y el Iguanodon?", contexto)
        generar.assert_not_called()
        self.assertIn("libro sobre Iguanodon", respuesta)
        self.assertEqual(debug["especies_contexto"], ["Iguanodon"])
        self.assertEqual(debug["intencion"], "consultar_tamano")
        _, contexto, _ = procesar_mensaje("¿Y el Triceratops?", contexto)
        generar.assert_called_once_with("¿Cuánto pesaba?", "consultar_tamano", ["Triceratops"])
        self.assertEqual(len(contexto["historial_preguntas"]), 3)

    @patch("intenciones.dialogo.responder_consulta")
    def test_especie_sin_libro_tras_pregunta_pendiente(self, generar):
        _, contexto, _ = procesar_mensaje("¿Qué comía?")
        respuesta, _, debug = procesar_mensaje("Iguanodon", contexto)
        self.assertIn("libro sobre Iguanodon", respuesta)
        self.assertEqual(debug["intencion"], "consultar_alimentacion")
        generar.assert_not_called()

    @patch("intenciones.dialogo.responder_consulta", return_value=("Respuesta del libro", []))
    def test_consultas_independientes_con_especie_sin_libro(self, generar):
        respuesta, _, _ = procesar_mensaje("¿Qué comían el T-rex y el Iguanodon?")
        self.assertIn("libro sobre Iguanodon", respuesta)
        self.assertIn("Tyrannosaurus rex: Respuesta del libro", respuesta)
        generar.assert_called_once_with("¿Qué comía Tyrannosaurus rex?", "consultar_alimentacion", ["Tyrannosaurus rex"])

    @patch("intenciones.dialogo.responder_consulta")
    def test_consulta_conjunta_incompleta_no_genera(self, generar):
        respuesta, _, _ = procesar_mensaje("¿Cuál era más grande, el T-rex o el Iguanodon?")
        self.assertIn("No puedo resolver la consulta conjunta", respuesta)
        self.assertIn("libro sobre Iguanodon", respuesta)
        generar.assert_not_called()

    @patch("intenciones.dialogo.responder_consulta", return_value=("No encontré información suficiente en el libro.", []))
    def test_especie_con_libro_conserva_el_aviso_sin_evidencia(self, generar):
        respuesta, _, _ = procesar_mensaje("¿Qué comía el T-rex?")
        self.assertEqual(respuesta, "No encontré información suficiente en el libro.")
        generar.assert_called_once()

