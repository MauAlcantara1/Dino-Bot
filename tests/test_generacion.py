import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from intenciones.generacion import cargar_generador, responder_consulta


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

    def test_paquete_ausente_o_sin_ajuste(self):
        _, diag = self.consultar("¿Cuántos cuernos tenía?")
        self.assertEqual(diag[0]["estado"], "paquete_no_disponible")
        self.config["ajustado"] = False
        (self.ruta / "dinobot_config.json").write_text(json.dumps(self.config), encoding="utf-8")
        _, diag = self.consultar("¿Cuántos cuernos tenía?")
        self.assertIn("ajustado", diag[0]["detalle"])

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
