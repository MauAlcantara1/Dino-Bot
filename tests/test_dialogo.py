import sys
import unittest
from unittest.mock import patch
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from intenciones.dialogo import contexto_inicial, procesar_mensaje
from intenciones.pruebaDeteccionDino import extraer_multiples_dinosaurios
from intenciones.preprocesamiento import limpiar_texto
from intenciones.deteccion_intencion import clasificar_intencion

class TestDialogo(unittest.TestCase):
    def test_habitat_y_ubicacion_actual(self):
        for pregunta in ("¿Dónde vivían?", "¿En qué lugares habitaban?"):
            self.assertEqual(clasificar_intencion(pregunta), "consultar_habitat")
        for pregunta in ("¿Dónde se exhiben sus fósiles?", "¿Qué museo tiene hoy sus esqueletos?"):
            self.assertEqual(clasificar_intencion(pregunta), "consultar_ubicacion_actual")
        self.assertIsNone(clasificar_intencion("xilofon xilografia"))

    def test_dataset(self):
        datos = pd.read_excel(ROOT / "data" / "prueba.xlsx", sheet_name="Ejemplos")
        for fila in datos.itertuples():
            with self.subTest(texto=fila.texto):
                _, _, debug = procesar_mensaje(fila.texto, contexto_inicial())
                self.assertEqual(debug["intencion"], fila.intencion)
                self.assertEqual(debug["especies_detectadas"], [])

    def test_limpieza(self):
        self.assertEqual(limpiar_texto("que comian los dinosaurios y"), "que comian")
        self.assertEqual(limpiar_texto("¿Dónde no vivía el dinosaurio?"), "donde no vivia")
        self.assertEqual(limpiar_texto("¿Cuánto pesaba?"), "cuanto pesaba")
        self.assertEqual(limpiar_texto("¿En qué época vivió?"), "en que epoca vivio")
        self.assertIsNone(clasificar_intencion("los dinosaurios y"))
        self.assertEqual(clasificar_intencion("que comian los dinosaurios y"), "consultar_alimentacion")

    @patch("intenciones.dialogo.responder_consulta", return_value=("Dos respuestas", []))
    def test_limpieza_en_dialogo(self, generar):
        _, _, debug = procesar_mensaje("que comian los dinosaurios t-rex y velociraptor")
        self.assertEqual(debug["texto_clasificado"], "que comian")
        self.assertEqual(debug["intencion"], "consultar_alimentacion")
        self.assertEqual(debug["especies_detectadas"], ["Tyrannosaurus rex", "Velociraptor"])
        generar.assert_called_once_with("que comian los dinosaurios t-rex y velociraptor",
                                       "consultar_alimentacion", ["Tyrannosaurus rex", "Velociraptor"])

    def test_detector(self):
        self.assertEqual(extraer_multiples_dinosaurios("¿Qué comía el T-rex?"), ("¿Qué comía?", ["Tyrannosaurus rex"]))
        self.assertEqual(extraer_multiples_dinosaurios("¿Qué comía?"), ("¿Qué comía?", []))

    @patch("intenciones.dialogo.responder_consulta", return_value=("Respuesta del modelo", []))
    def test_contexto(self, generar):
        respuesta, estado, debug = procesar_mensaje("¿Qué comía el T-rex?")
        self.assertEqual(debug["intencion"], "consultar_alimentacion")
        self.assertEqual(respuesta, "Respuesta del modelo")
        generar.assert_called_once_with("¿Qué comía el T-rex?", "consultar_alimentacion", ["Tyrannosaurus rex"])
        _, estado, debug = procesar_mensaje("¿Cuánto medía?", estado)
        self.assertEqual(debug["intencion"], "consultar_tamano")
        self.assertEqual(debug["especies_contexto"], ["Tyrannosaurus rex"])
        generar.assert_called_with("¿Cuánto medía?", "consultar_tamano", ["Tyrannosaurus rex"])
        _, _, debug = procesar_mensaje("¿En qué época vivió?", estado)
        self.assertEqual(debug["intencion"], "consultar_epoca")
        _, _, debug = procesar_mensaje("¿Cuánto medía?", contexto_inicial())
        self.assertEqual(debug["especies_contexto"], [])

    @patch("intenciones.dialogo.responder_consulta", return_value=("Respuesta del modelo", []))
    def test_aclaracion(self, generar):
        _, estado, debug = procesar_mensaje("¿Qué comía?")
        self.assertEqual(debug["intencion"], "consultar_alimentacion")
        respuesta, _, debug = procesar_mensaje("T-rex", estado)
        self.assertEqual(debug["intencion"], "consultar_alimentacion")
        generar.assert_called_once_with("¿Qué comía?", "consultar_alimentacion", ["Tyrannosaurus rex"])
        self.assertEqual(respuesta, "Respuesta del modelo")

if __name__ == "__main__":
    unittest.main()
