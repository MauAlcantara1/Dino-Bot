import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from interfaz.interfaz import conversacion_vacia, enviar, limpiar_chat, mostrar_chat, nuevo_chat


class TestChats(unittest.TestCase):
    @patch("interfaz.interfaz.procesar_mensaje")
    def test_cambiar_y_limpiar_chats_independientes(self, procesar):
        inicial = {"1": conversacion_vacia()}
        procesar.return_value = ("Respuesta A", {"especies": ["Triceratops"]}, {"turno": "A"})
        chats, *_ = enviar("Pregunta A", inicial, "1")
        chats, _, historial, _, diagnostico = nuevo_chat(chats)
        self.assertEqual(historial, [])
        self.assertIsNone(diagnostico)
        procesar.return_value = ("Respuesta B", {"especies": ["Diplodocus"]}, {"turno": "B"})
        chats, *_ = enviar("Pregunta B", chats, "2")
        procesar.assert_called_with("Pregunta B", conversacion_vacia()["contexto"])

        _, _, historial, _, diagnostico = mostrar_chat(chats, "1")
        self.assertEqual(historial[-1]["content"], "Respuesta A")
        self.assertEqual(diagnostico, {"turno": "A"})
        chats, *_ = enviar("¿Y cuánto pesaba?", chats, "1")
        procesar.assert_called_with("¿Y cuánto pesaba?", {"especies": ["Triceratops"]})

        chats, *_ = limpiar_chat(chats, "1")
        self.assertEqual(chats["1"], conversacion_vacia())
        self.assertEqual(chats["2"]["historial"][-1]["content"], "Respuesta B")
        self.assertEqual(chats["2"]["diagnostico"], {"turno": "B"})
        self.assertEqual(inicial, {"1": conversacion_vacia()})
