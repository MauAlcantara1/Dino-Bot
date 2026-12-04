import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from intenciones.generacion import Generador, PAQUETE_PREDETERMINADO, cargar_generador, responder_consulta


class TestGeneracion(unittest.TestCase):
    def setUp(self):
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.ruta = Path(temporal.name)
        entorno = patch.dict("os.environ", DINOBOT_PAQUETE=temporal.name)
        entorno.start()
        self.addCleanup(entorno.stop)
        self.addCleanup(cargar_generador.cache_clear)
        self.config = {
            "ajustado": True, "top_k": 3, "umbral_recuperacion": None,
            "max_source_length": 30, "max_target_length": 128,
            "especies": ["Triceratops"], "intenciones": ["consultar_anatomia"],
        }

    def consultar(self, pregunta):
        return responder_consulta(pregunta, "consultar_anatomia", ["Triceratops"])

    @patch("transformers.AutoModelForSeq2SeqLM.from_pretrained")
    @patch("transformers.AutoTokenizer.from_pretrained")
    def test_recuperacion_en_los_libros(self, abrir_tokenizer, abrir_modelo):
        generador = Generador(PAQUETE_PREDETERMINADO)
        rex = "Tyrannosaurus rex"
        casos = [
            ("¿Qué comía el T. rex?", rex, "alimentacion", "ALIM-01"),
            ("¿Qué comía Tyrannosaurus rex?", rex, "alimentacion", "ALIM-01"),
            ("¿Qué comía?", rex, "alimentacion", "ALIM-01"),
            ("¿El T. rex comía a otros de su especie?", rex, "alimentacion", "ALIM-06"),
            ("¿Qué comían el T-rex y el triceratops?", "Triceratops", "alimentacion", "ALIM-01"),
            ("donde vivia el t-rex y el triceratops", rex, "habitat", "HAB-01"),
            ("donde vivia el t-rex y el triceratops", "Triceratops", "habitat", "HAB-01"),
        ]
        for pregunta, especie, tema, esperado in casos:
            with self.subTest(pregunta=pregunta, especie=especie):
                fuentes = generador.recuperar(pregunta, especie, f"consultar_{tema}")
                self.assertEqual(fuentes[0]["id"], esperado)

    @patch("transformers.AutoModelForSeq2SeqLM.from_pretrained")
    @patch("transformers.AutoTokenizer.from_pretrained")
    def test_dieta_general_en_conversacion(self, tokenizer, modelo):
        from intenciones.dialogo import procesar_mensaje
        with patch.dict("os.environ", DINOBOT_PAQUETE=str(PAQUETE_PREDETERMINADO)):
            contexto = None
            for pregunta in ("¿Qué comía el T. rex?", "¿Me puedes decir qué comía?", "Cuéntame de su dieta"):
                with self.subTest(pregunta=pregunta):
                    texto, contexto, diag = procesar_mensaje(pregunta, contexto)
                    self.assertEqual(diag["intencion"], "consultar_alimentacion")
                    self.assertEqual(diag["consultas"][0]["pregunta"], pregunta)
                    generacion, = diag["generacion"]
                    self.assertEqual(generacion["especie"], "Tyrannosaurus rex")
                    self.assertEqual([f["id"] for f in generacion["evidencia"]], ["ALIM-01"])
                    self.assertEqual(generacion["estado"], "extractiva")
                    self.assertIn("tejidos de otros animales", texto)
                    self.assertIn("fracturar huesos", texto)
            _, _, diag = procesar_mensaje("¿Y era caníbal?", contexto)
            self.assertEqual(diag["generacion"][0]["evidencia"][0]["id"], "ALIM-06")

    @patch("transformers.AutoModelForSeq2SeqLM.from_pretrained")
    @patch("transformers.AutoTokenizer.from_pretrained")
    def test_seguimientos_sobre_cuernos_con_evidencia(self, tokenizer, modelo):
        from intenciones.dialogo import procesar_mensaje
        tokenizer.return_value.decode.return_value = "Tenía tres cuernos principales."
        with patch.dict("os.environ", DINOBOT_PAQUETE=str(PAQUETE_PREDETERMINADO)):
            _, contexto, _ = procesar_mensaje("tenia 3 cuernos?")
            _, contexto, _ = procesar_mensaje("Triceratops", contexto)
            texto, contexto, diag = procesar_mensaje("para que lo usaban", contexto)
            self.assertIn("tres cuernos principales", texto)
            self.assertIn("defensa es plausible", texto)
            self.assertEqual(diag["generacion"][0]["evidencia"][0]["id"], "ANAT-02")
            texto, contexto, diag = procesar_mensaje("atacaba con ellos?", contexto)
            self.assertEqual(diag["consultas"][0]["pregunta"], "¿Atacaba con sus cuernos?")
            self.assertEqual(diag["generacion"][0]["evidencia"][0]["id"], "HABT-02")
            self.assertIn("hipótesis de contacto entre cuernos", texto)
            self.assertIn("no una observación directa", texto)
            self.assertEqual(len(contexto["historial_preguntas"]), 4)

    def test_dieta_general_respeta_los_matices(self):
        from intenciones.generacion import _tema_general
        for pregunta in ("¿Qué comía cuando era joven?", "Cuéntame de su dieta de peces",
                         "¿Qué comía y cómo cazaba?", "¿Comía a otros de su propia especie?"):
            with self.subTest(pregunta=pregunta):
                self.assertIsNone(_tema_general(pregunta, "consultar_alimentacion", ["Dieta carnívora"]))
        self.assertIsNone(_tema_general("Qué comía", "consultar_alimentacion", ["Dieta juvenil"]))

    @patch("transformers.AutoModelForSeq2SeqLM.from_pretrained")
    @patch("transformers.AutoTokenizer.from_pretrained")
    def test_separar_longitud_altura_y_peso(self, tokenizer, modelo):
        generador = Generador(PAQUETE_PREDETERMINADO)
        casos = [
            ("Cuánto medía el T. rex", "Tyrannosaurus rex", "TAM-01"),
            ("¿Qué altura tenía?", "Tyrannosaurus rex", "TAM-02"),
            ("cuánto pesaba?", "Tyrannosaurus rex", "TAM-03"),
            ("cuánto pesaba?", "Triceratops", "TAM-02"),
        ]
        for pregunta, especie, codigo in casos:
            with self.subTest(especie=especie, pregunta=pregunta):
                fuentes = generador.recuperar(pregunta, especie, "consultar_tamano")
                self.assertEqual([f["id"] for f in fuentes], [codigo])
        texto, estado, fuentes = generador.responder("¿cuánto pesaba?", "Triceratops", "consultar_tamano")
        self.assertEqual(estado, "extractiva")
        self.assertEqual(fuentes[0]["id"], "TAM-02")
        self.assertIn("toneladas", texto)
        self.assertIn(texto, generador.recuperar("cuánto pesaba?", "Triceratops", "consultar_tamano")[0]["texto"])

    @patch("transformers.AutoModelForSeq2SeqLM.from_pretrained")
    @patch("transformers.AutoTokenizer.from_pretrained")
    def test_canibalismo_en_contexto_y_por_especie(self, tokenizer, modelo):
        from intenciones.dialogo import procesar_mensaje
        with patch.dict("os.environ", DINOBOT_PAQUETE=str(PAQUETE_PREDETERMINADO)):
            _, contexto, _ = procesar_mensaje("T. rex")
            texto, contexto, diag = procesar_mensaje("y era canibal?", contexto)
            self.assertEqual(diag["intencion"], "consultar_alimentacion")
            self.assertEqual(diag["generacion"][0]["evidencia"][0]["id"], "ALIM-06")
            self.assertIn("cuatro ejemplares", texto)
            self.assertIn("marcas de dientes", texto)
            self.assertIn("no se sabe si", texto)
            texto, contexto, diag = procesar_mensaje("¿Y el Allosaurus?", contexto)
            self.assertIn("Es posible", texto)
            self.assertEqual(diag["generacion"][0]["evidencia"][0]["id"], "ALIM-04")
            texto, _, diag = procesar_mensaje("¿Y el Triceratops?", contexto)
            self.assertIn("Triceratops", texto)
            self.assertEqual(diag["generacion"][0]["estado"], "sin_evidencia")
            self.assertFalse(diag["generacion"][0]["evidencia"])

    @patch("transformers.AutoModelForSeq2SeqLM.from_pretrained")
    @patch("transformers.AutoTokenizer.from_pretrained")
    def test_detalle_de_una_respuesta_breve(self, tokenizer, modelo):
        generador = Generador(PAQUETE_PREDETERMINADO)
        tokenizer.return_value.decode.return_value = "Sí."
        pregunta = "¿Tenía cresta el Parasaurolophus?"
        texto, estado, fuentes = generador.responder(pregunta, "Parasaurolophus", "consultar_anatomia")
        self.assertEqual(estado, "extractiva")
        self.assertEqual([f["id"] for f in fuentes], ["ANAT-02"])
        self.assertIn("conductos conectados con las vías nasales", texto)
        completa = "Tenía una cresta ósea hueca con conductos conectados con las vías nasales."
        tokenizer.return_value.decode.return_value = completa
        texto, estado, _ = generador.responder(pregunta, "Parasaurolophus", "consultar_anatomia")
        self.assertEqual((texto, estado), (completa, "generada"))

    def test_paquete_ausente_o_sin_ajuste(self):
        _, diag = self.consultar("¿Cuántos cuernos tenía?")
        self.assertEqual(diag[0]["estado"], "paquete_no_disponible")
        self.config["ajustado"] = False
        (self.ruta / "dinobot_config.json").write_text(json.dumps(self.config), encoding="utf-8")
        _, diag = self.consultar("¿Cuántos cuernos tenía?")
        self.assertIn("ajustado", diag[0]["detalle"])

    @patch("transformers.AutoModelForSeq2SeqLM.from_pretrained")
    @patch("transformers.AutoTokenizer.from_pretrained")
    def test_rasgos_anatomicos_y_preguntas_especificas(self, abrir_tokenizer, abrir_modelo):
        generador = Generador(PAQUETE_PREDETERMINADO)
        casos = [
            ("Parasaurolophus", "¿Tenía cresta el Parasaurolophus?", "ANAT-02"),
            ("Parasaurolophus", "¿Tenía cresta?", "ANAT-02"),
            ("Triceratops", "¿Cuántos cuernos tenía el Triceratops?", "ANAT-02"),
            ("Ankylosaurus", "¿Cómo era la maza de la cola del Ankylosaurus?", "ANAT-06"),
            ("Stegosaurus", "¿Cuántas placas tenía en la espalda el Stegosaurus?", "ANAT-03"),
            ("Tyrannosaurus rex", "¿En qué se basa la propuesta de tejido que cubría los dientes?", "ANAT-07"),
        ]
        for especie, pregunta, esperado in casos:
            with self.subTest(especie=especie, pregunta=pregunta):
                fuentes = generador.recuperar(pregunta, especie, "consultar_anatomia")
                self.assertEqual(fuentes[0]["id"], esperado)

    @patch("transformers.AutoModelForSeq2SeqLM.from_pretrained")
    @patch("transformers.AutoTokenizer.from_pretrained")
    def test_fragmentos_completos_y_carga_local(self, abrir_tokenizer, abrir_modelo):
        (self.ruta / "dinobot_config.json").write_text(json.dumps(self.config), encoding="utf-8")
        (self.ruta / "resultados").mkdir()
        libro = {"Triceratops": {"consultar_anatomia": [
            {"id": "ANAT-01", "texto": "Cuernos " * 50, "archivo": "libro.docx"},
            {"id": "ANAT-02", "texto": "Tenía tres cuernos.", "archivo": "libro.docx"},
        ]}}
        (self.ruta / "resultados/conocimiento_extraido.json").write_text(json.dumps(libro), encoding="utf-8")

        tokenizer = abrir_tokenizer.return_value
        tokens = MagicMock()
        tokenizer.side_effect = lambda s, **kw: tokens if "return_tensors" in kw else {"input_ids": s.split()}
        tokenizer.decode.return_value = "Tres."
        texto, diag = self.consultar("¿Cuántos cuernos tenía?")
        self.assertEqual(texto, "Tres.")
        self.assertEqual(diag[0]["estado"], "generada")
        self.assertEqual([f["id"] for f in diag[0]["evidencia"]], ["ANAT-02"])
        tokenizer.assert_called_with(
            "question:¿Cuántos cuernos tenía? context:Especie: Triceratops. Tema: anatomia.  [ANAT-02] Tenía tres cuernos.",
            return_tensors="pt", truncation=False,
        )
        _, diag = self.consultar("00000")
        self.assertEqual(diag[0]["estado"], "sin_evidencia")
        abrir_modelo.return_value.generate.assert_called_once()
        opciones = abrir_modelo.return_value.generate.call_args.kwargs
        self.assertEqual(opciones["num_beams"], 4)
        self.assertEqual(opciones["max_new_tokens"], 128)
        self.assertFalse(opciones["do_sample"])
        self.assertEqual(opciones["no_repeat_ngram_size"], 3)
        for abrir in (abrir_tokenizer, abrir_modelo):
            abrir.assert_called_once_with(self.ruta / "modelo", local_files_only=True)
