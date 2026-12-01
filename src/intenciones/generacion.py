"""Inferencia local con el paquete ajustado que exporta DinoBot v9."""
import json
import os
from functools import lru_cache
from pathlib import Path
from threading import Lock

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

PAQUETE_PREDETERMINADO = Path(__file__).resolve().parents[2] / "models" / "paquete_ajustado"
_bloqueo_carga = Lock()


class Generador:
    def __init__(self, ruta):
        config = json.loads((ruta / "dinobot_config.json").read_text(encoding="utf-8"))
        if config.get("ajustado") is not True:
            raise ValueError("El paquete debe contener el modelo ajustado en Colab.")
        self.top_k = config["top_k"]
        self.umbral = config["umbral_recuperacion"] or 0.0
        self.max_entrada = config["max_source_length"]
        self.max_salida = config["max_target_length"]

        corpus = ruta / "resultados" / "conocimiento_extraido.json"
        libros = json.loads(corpus.read_text(encoding="utf-8"))
        self.indices = {}
        for especie in config["especies"]:
            for intencion in config["intenciones"]:
                fragmentos = libros[especie][intencion]
                vectorizador = TfidfVectorizer(
                    analyzer="char_wb", ngram_range=(3, 5), strip_accents="unicode", lowercase=True
                )
                matriz = vectorizador.fit_transform([f["texto"] for f in fragmentos])
                self.indices[especie, intencion] = vectorizador, matriz, fragmentos

        import torch
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

        ruta_modelo = ruta / "modelo"
        self.tokenizer = AutoTokenizer.from_pretrained(ruta_modelo, local_files_only=True)
        self.modelo = AutoModelForSeq2SeqLM.from_pretrained(ruta_modelo, local_files_only=True)
        self.modelo.to("cuda" if torch.cuda.is_available() else "cpu").eval()

    def recuperar(self, pregunta, especie, intencion):
        indice = self.indices.get((especie, intencion))
        if indice is None:
            return []
        vectorizador, matriz, fragmentos = indice
        vector = vectorizador.transform([pregunta])
        if not vector.nnz:
            return []
        scores = cosine_similarity(vector, matriz).ravel()
        orden = np.argsort(-scores, kind="stable")[:self.top_k]
        return [
            {**fragmentos[i], "similitud": float(scores[i])}
            for i in orden if scores[i] > self.umbral
        ]

    def responder(self, pregunta, especie, intencion):
        # El formato y el orden de los fragmentos son los usados en el ajuste.
        tema = intencion.removeprefix("consultar_").replace("_", " ")
        entrada = f"question:{pregunta} context:Especie: {especie}. Tema: {tema}. "
        fuentes = []
        for f in self.recuperar(pregunta, especie, intencion):
            candidato = entrada + f" [{f['id']}] {f['texto']}"
            if len(self.tokenizer(candidato, add_special_tokens=True)["input_ids"]) <= self.max_entrada:
                entrada = candidato
                fuentes.append({k: f[k] for k in ("id", "archivo", "similitud")})

        if not fuentes:
            return "No encontré información suficiente en el libro.", "sin_evidencia", []

        import torch

        tokens = self.tokenizer(entrada, return_tensors="pt", truncation=False).to(self.modelo.device)
        with torch.inference_mode():
            ids = self.modelo.generate(
                **tokens, max_new_tokens=self.max_salida, num_beams=4,
                do_sample=False, no_repeat_ngram_size=3,
            )
        respuesta = self.tokenizer.decode(ids[0], skip_special_tokens=True).strip()
        if not respuesta:
            return "No pude elaborar una respuesta.", "salida_vacia", fuentes
        return respuesta, "generada", fuentes


@lru_cache(maxsize=1)
def cargar_generador(ruta):
    return Generador(ruta)


def responder_consulta(pregunta, intencion, especies):
    ruta = Path(os.getenv("DINOBOT_PAQUETE") or PAQUETE_PREDETERMINADO).expanduser()
    try:
        with _bloqueo_carga:
            generador = cargar_generador(ruta)
    except (OSError, ValueError, KeyError) as exc:
        mensaje = (
            "No pude cargar el modelo ajustado. Descomprime paquete_ajustado.zip en "
            "models/paquete_ajustado o indica su carpeta con DINOBOT_PAQUETE."
        )
        return mensaje, [{"estado": "paquete_no_disponible", "detalle": str(exc)}]

    respuestas, diagnostico = [], []
    for especie in especies:
        texto, estado, fuentes = generador.responder(pregunta, especie, intencion)
        respuestas.append(f"{especie}: {texto}" if len(especies) > 1 else texto)
        diagnostico.append({"especie": especie, "estado": estado, "evidencia": fuentes})
    return "\n\n".join(respuestas), diagnostico
