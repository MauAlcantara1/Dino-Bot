import sys
import unittest
from unittest.mock import call, patch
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

    def test_preguntas_con_el_margen_reducido(self):
        self.assertEqual(clasificar_intencion("¿La forma de las patas afectaba su aceleración?"),
                         "consultar_locomocion")
        self.assertEqual(clasificar_intencion("¿Cuántas horas dormía?"), "consultar_habitos")

    def test_dataset(self):
        datos = pd.read_excel(ROOT / "data" / "prueba.xlsx", sheet_name="Ejemplos")
        for fila in datos.itertuples():
            with self.subTest(texto=fila.texto):
                _, _, debug = procesar_mensaje(fila.texto, contexto_inicial())
                self.assertEqual(debug["intencion"], fila.intencion)
                self.assertEqual(debug["especies_detectadas"], [])

    @patch("intenciones.dialogo.responder_consulta")
    def test_rechazo_sin_contexto(self, generar):
        for texto in ("xyzqwert", "¿Qué hora es?", "¿Qué día es hoy?", "¿Cuánto cuesta una pizza?", "¿Dónde está mi teléfono?", "¿Cómo?"):
            with self.subTest(texto=texto):
                respuesta, estado, diag = procesar_mensaje(texto)
                self.assertIn("no entendí tu pregunta", respuesta)
                self.assertNotIn("anterior", respuesta)
                self.assertIsNone(diag["intencion"])
                self.assertEqual(estado, contexto_inicial())
        generar.assert_not_called()

    @patch("intenciones.dialogo.responder_consulta", return_value=("Respuesta del libro", [{"estado": "extractiva"}]))
    def test_rechazo_conserva_respuesta_y_seguimiento(self, generar):
        pregunta = "¿Cuánto pesaba el T-rex?"
        _, estado, _ = procesar_mensaje(pregunta)
        for texto in ("¿Qué hora es?", "¿Cuánto cuesta una pizza, Triceratops?"):
            respuesta, estado, diag = procesar_mensaje(texto, estado)
            self.assertIn(pregunta, respuesta)
            self.assertIn("Respuesta del libro", respuesta)
            self.assertEqual(diag["generacion"], [])
            self.assertEqual(estado["especies"], ["Tyrannosaurus rex"])
        generar.assert_called_once()
        _, estado, _ = procesar_mensaje("¿Y el Triceratops?", estado)
        generar.assert_called_with("¿Cuánto pesaba?", "consultar_tamano", ["Triceratops"])
        respuesta, _, _ = procesar_mensaje("¿Qué hora es?", estado)
        self.assertIn("sobre Triceratops", respuesta)
        self.assertNotIn("T-rex", respuesta)

    @patch("intenciones.dialogo.responder_consulta")
    def test_rechazo_mientras_falta_especie(self, generar):
        _, estado, _ = procesar_mensaje("¿Qué comía?")
        respuesta, estado, _ = procesar_mensaje("¿Qué hora es?", estado)
        self.assertIn("¿Qué comía?", respuesta)
        self.assertIn("¿sobre qué dinosaurio", respuesta)
        generar.assert_not_called()
        generar.return_value = ("Respuesta del libro", [])
        procesar_mensaje("Triceratops", estado)
        generar.assert_called_once_with("¿Qué comía?", "consultar_alimentacion", ["Triceratops"])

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
        self.assertEqual(generar.call_args_list, [
            call("¿Qué comía Tyrannosaurus rex?", "consultar_alimentacion", ["Tyrannosaurus rex"]),
            call("¿Qué comía Velociraptor?", "consultar_alimentacion", ["Velociraptor"]),
        ])

    @patch("intenciones.dialogo.responder_consulta", return_value=("Detalle del libro", []))
    def test_tres_temas_y_seguimiento(self, generar):
        pregunta = "¿Qué comía el Brachiosaurus, dónde vivía el Triceratops y cómo caminaba el Velociraptor?"
        respuesta, estado, debug = procesar_mensaje(pregunta)
        self.assertEqual([(c["especies"], c["intencion"]) for c in debug["consultas"]], [
            (["Brachiosaurus"], "consultar_alimentacion"),
            (["Triceratops"], "consultar_habitat"),
            (["Velociraptor"], "consultar_locomocion"),
        ])
        self.assertIsNone(debug["intencion"])
        self.assertEqual(respuesta.splitlines()[::2], [
            "Brachiosaurus: Detalle del libro", "Triceratops: Detalle del libro",
            "Velociraptor: Detalle del libro",
        ])
        _, _, seguimiento = procesar_mensaje("¿Y dónde vivían?", estado)
        self.assertEqual(seguimiento["especies_contexto"], estado["especies"])
        self.assertEqual(seguimiento["intencion"], "consultar_habitat")

    @patch("intenciones.dialogo.responder_consulta", return_value=("Respuesta", []))
    def test_dos_especies_comparten_un_tema_y_otra_cambia(self, generar):
        _, _, debug = procesar_mensaje("¿Qué comían el T-rex y el Triceratops y dónde vivía el Diplodocus?")
        self.assertEqual([c["intencion"] for c in debug["consultas"]],
                         ["consultar_alimentacion", "consultar_alimentacion", "consultar_habitat"])
        self.assertEqual([c["especies"] for c in debug["consultas"]],
                         [["Tyrannosaurus rex"], ["Triceratops"], ["Diplodocus"]])

    @patch("intenciones.dialogo.responder_consulta", return_value=("Respuesta", []))
    def test_preguntas_con_sujeto_al_principio(self, generar):
        _, _, debug = procesar_mensaje("El T. rex, ¿qué comía? Y el Triceratops, ¿dónde vivía?")
        self.assertEqual([c["intencion"] for c in debug["consultas"]],
                         ["consultar_alimentacion", "consultar_habitat"])

    @patch("intenciones.dialogo.responder_consulta", return_value=("Respuesta", []))
    def test_comparacion_conserva_la_relacion(self, generar):
        pregunta = "¿Podrían haberse encontrado un T. rex y un Stegosaurus? Compara las épocas en que vivieron."
        _, _, debug = procesar_mensaje(pregunta)
        self.assertEqual(len(debug["consultas"]), 1)
        self.assertEqual(debug["consultas"][0]["pregunta"], pregunta)
        self.assertEqual(debug["consultas"][0]["especies"], ["Tyrannosaurus rex", "Stegosaurus"])

    @patch("intenciones.dialogo.responder_consulta", return_value=("Respuesta", [{"evidencia": ["fuente"]}]))
    def test_referentes_ambiguos_y_cambio_de_tema(self, generar):
        _, contexto, _ = procesar_mensaje("¿Tenía cuernos y volante el Triceratops?")
        texto, contexto, _ = procesar_mensaje("¿Para qué los usaba?", contexto)
        self.assertIn("qué parte", texto)
        _, contexto, diag = procesar_mensaje("sus cuernos", contexto)
        self.assertEqual(diag["consultas"][0]["pregunta"], "¿Para qué usaba sus cuernos?")
        _, contexto, _ = procesar_mensaje("gracias", contexto)
        _, contexto, diag = procesar_mensaje("¿Atacaba con ellos?", contexto)
        self.assertEqual(diag["consultas"][0]["pregunta"], "¿Atacaba con sus cuernos?")
        _, contexto, _ = procesar_mensaje("¿Cuánto pesaba?", contexto)
        texto, _, _ = procesar_mensaje("¿Atacaba con ellos?", contexto)
        self.assertIn("qué parte", texto)
        texto, contexto, _ = procesar_mensaje("¿Para qué lo usaba?", contexto_inicial())
        self.assertIn("qué dinosaurio", texto)
        _, _, diag = procesar_mensaje("los cuernos del Triceratops", contexto)
        self.assertEqual(diag["consultas"][0]["pregunta"], "¿Para qué usaba sus cuernos?")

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

    @patch("intenciones.dialogo.responder_consulta", return_value=("Respuesta", []))
    def test_cambio_de_especie_conserva_la_pregunta_de_peso(self, generar):
        _, estado, _ = procesar_mensaje("Cuánto medía el T. rex")
        _, estado, _ = procesar_mensaje("cuánto pesaba?", estado)
        _, _, debug = procesar_mensaje("¿Y el Triceratops?", estado)
        generar.assert_called_with("cuánto pesaba?", "consultar_tamano", ["Triceratops"])
        self.assertEqual(debug["especies_contexto"], ["Triceratops"])
        generar.reset_mock()
        procesar_mensaje("¿Y el Triceratops?", contexto_inicial())
        generar.assert_not_called()

    @patch("intenciones.dialogo.responder_consulta", return_value=("Respuesta", []))
    def test_seguimiento_reemplaza_el_nombre_anterior(self, generar):
        _, estado, _ = procesar_mensaje("¿Dónde vivía el Spinosaurus?")
        procesar_mensaje("¿Y el Triceratops?", estado)
        generar.assert_called_with("¿Dónde vivía?", "consultar_habitat", ["Triceratops"])


if __name__ == "__main__":
    unittest.main()
