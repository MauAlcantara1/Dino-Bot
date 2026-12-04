"""Inferencia local con el paquete ajustado que exporta DinoBot v9."""
import json
import os
import re
from functools import lru_cache
from pathlib import Path
from threading import Lock

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from .preprocesamiento import limpiar_texto
from .seguimiento import aspecto_del_rasgo, rasgos
from .pruebaDeteccionDino import extraer_multiples_dinosaurios

PAQUETE_PREDETERMINADO = Path(__file__).resolve().parents[2] / "models" / "paquete_ajustado"
_bloqueo_carga = Lock()

# Vocabulario de los encabezados de los libros para preguntas generales.
_CONSULTAS_GENERALES = {
    "consultar_alimentacion": (
        re.compile(
            r"(?:hola )?(?:por favor )?"
            r"(?:(?:(?:me (?:puedes|podrias) decir|(?:puedes|podrias) decirme|"
            r"quiero saber|dime|cuentame) )?"
            r"(?:que (?:come|comia)n?|de que se (?:alimenta|alimentaba)n?|"
            r"(?:cual|como) (?:es|era) su (?:dieta|alimentacion))|"
            r"(?:cuentame|hablame|explicame) (?:de )?(?:su )?(?:dieta|alimentacion))"
            r"(?: por favor)?"
        ),
        "dieta",
    ),
    "consultar_habitat": (
        re.compile(r"(?:en que region|donde) (?:vivia|vivian|vivio|vivieron|habitaba|habitaban)"),
        "distribucion antigua",
    ),
}


# Coincidencia de la pregunta completa: «¿cuánto medía su cráneo?» conserva
# la búsqueda específica y no se convierte en una consulta de longitud corporal.
_MEDIDAS = {
    "longitud": r"cuanto (?:media|mide)n?(?: de (?:largo|longitud))?",
    "masa": r"cuanto (?:pesa|pesaba)n?|(?:cuanto|cuando) (?:llega|llegaba)n? a pesar",
    "altura": r"que altura (?:tenia|tiene)n?|cuanto (?:media|mide)n? de (?:alto|altura)",
}


_TITULOS_MEDIDA = {
    "longitud": r"longitud(?: corporal| total| estimada| de adulto| de d)?",
    "masa": r"masa(?: corporal| estimada| de d)?",
    "altura": r"altura (?:a cadera|postura|variacion|proporciones)",
}


def medida_general(frase_sin_especie):
    frase = limpiar_texto(frase_sin_especie)
    return next((m for m, patron in _MEDIDAS.items() if re.fullmatch(patron, frase)), None)


def _medida_del_libro(pregunta, fragmento):
    sin_especie, _ = extraer_multiples_dinosaurios(pregunta)
    medida = medida_general(sin_especie)
    if not medida:
        return None
    # Conservar las abreviaturas científicas como «T. rex» o «D. carnegii».
    partes = re.split(r"(?<!\b[A-Z])\.\s+", fragmento["texto"], maxsplit=2)
    if len(partes) < 2 or not re.fullmatch(_TITULOS_MEDIDA[medida], limpiar_texto(partes[0])):
        return None
    oracion = partes[1].rstrip(".")
    unidad = r"toneladas?|kilogramos?|kg" if medida == "masa" else r"metros?|centimetros?|m"
    if re.search(rf"\b(?:{unidad})\b", limpiar_texto(oracion)):
        return oracion + "."
    return None


# Solo los encabezados panorámicos, sin apartados específicos como «Dieta juvenil».
_TITULO_DIETA = re.compile(r"dieta(?: carnivora| herbivora| omnivora)?")


def _tema_general(sin_especies, intencion, titulos):
    if intencion not in _CONSULTAS_GENERALES:
        return None
    patron, tema = _CONSULTAS_GENERALES[intencion]
    if patron.fullmatch(limpiar_texto(sin_especies)):
        if tema == "dieta":
            return tema if any(_TITULO_DIETA.fullmatch(limpiar_texto(t)) for t in titulos) else None
        for titulo in titulos:
            if (limpiar_texto(titulo) + " ").startswith(tema + " "):
                return tema
    return None


_PALABRAS_FUNCIONALES = frozenset(
    "a al como con cual cuales de del donde e el en entre era eran es esa ese esta este "
    "hay la las lo los o para por que se si son su sus tenia tenian tiene tienen un una y".split()
)


def _terminos_de_titulo(texto):
    return set(limpiar_texto(texto).split()) - _PALABRAS_FUNCIONALES


def consulta_canibalismo(frase):
    """Reconoce preguntas de dieta sin confundir otras relaciones entre congéneres."""
    return re.fullmatch(
        r"(?:(?:eran?|fue(?:ron)?|es|son) )?canibal(?:es)?|"
        r"(?:(?:practica(?:ba)?n?|hubo|(?:hay|habia) (?:indicios|evidencia) de) )?canibalismo|"
        r"(?:se )?(?:comian?|comen?|alimentaban?|alimentan?|consumian?) "
        r"(?:(?:a|de) )?(?:otros? |individuos |otros individuos |miembros )?"
        r"de su (?:misma |propia )?especie",
        limpiar_texto(frase),
    ) is not None


def _oraciones_del_fragmento(fragmento):
    texto = re.sub(r"\s*\[[\d, ]+\]\s*$", "", fragmento["texto"].strip())
    # Los libros empiezan con un encabezado. Respetar «T. rex» y «P. walkeri».
    return re.split(r"(?<!\b[A-Z]\.)(?<=[.!?])\s+", texto)[1:]


def _explicar_rasgo(aspecto, fragmentos):
    tipo, rasgo = aspecto
    for fragmento in fragmentos:
        oraciones = _oraciones_del_fragmento(fragmento)
        titulo = fragmento["texto"].partition(".")[0]
        for i, oracion in enumerate(oraciones):
            frase = limpiar_texto(oracion)
            if tipo == "uso":
                if rasgo not in rasgos(titulo) or not re.search(
                    r"\b(?:funcion|servian?|permitian?|usos|apoya hipotesis)\b", frase
                ):
                    continue
            elif rasgo not in rasgos(oracion) or not re.search(
                r"\b(?:contacto entre|enfrentamientos?|defensa|defensiv[oa]|golpear|combates?)\b", frase
            ):
                continue
            # Conservar la descripción del rasgo y la interpretación del libro.
            indices = [0, i] if i else [0]
            if tipo == "combate" and i + 1 < len(oraciones) and re.search(
                r"\b(?:no|hipotesis|posible)\b", limpiar_texto(oraciones[i + 1])
            ):
                indices.append(i + 1)
            fuente = {k: fragmento[k] for k in ("id", "archivo", "similitud")}
            return " ".join(oraciones[j] for j in indices), "extractiva", [fuente]
    return None


def _ampliar_respuesta_breve(respuesta, pregunta, intencion, fragmento):
    if len(respuesta.split()) > 7:
        return None
    oraciones = _oraciones_del_fragmento(fragmento)
    if len(oraciones) < 2:
        return None
    titulo = fragmento["texto"].partition(".")[0]
    sin_especies, _ = extraer_multiples_dinosaurios(pregunta)
    consulta = _terminos_de_titulo(sin_especies)
    coincide_titulo = bool(consulta) and consulta <= _terminos_de_titulo(titulo)
    inicio = " ".join(oraciones[:2])
    # Una respuesta específica solo se sustituye si el comienzo del pasaje
    # contiene sus datos, o si la pregunta completa corresponde al encabezado.
    datos = _terminos_de_titulo(respuesta) - {"no", "si"}
    coincide_respuesta = bool(datos) and datos <= _terminos_de_titulo(oraciones[0])
    if coincide_titulo or coincide_respuesta or _tema_general(sin_especies, intencion, [titulo]):
        return inicio
    return None


def _puntuar_rasgos(pregunta, titulos, scores):
    sin_especies, _ = extraer_multiples_dinosaurios(pregunta)
    consulta = _terminos_de_titulo(sin_especies)
    if not consulta:
        return scores
    encabezados = [_terminos_de_titulo(titulo) for titulo in titulos]
    # Si hay un apartado de cantidad para el rasgo, priorizarlo frente a
    # encabezados que solo describen su forma o su posición.
    if consulta & {"cuantos", "cuantas"}:
        cantidades = [p for p in encabezados if "numero" in p and consulta & p]
        if cantidades:
            consulta.add("numero")
            encabezados = [p if p in cantidades else set() for p in encabezados]
    for i, palabras in enumerate(encabezados):
        comunes = consulta & palabras
        cobertura = len(comunes) / len(consulta)
        # Un encabezado genérico como «Dientes» no debe desplazar un pasaje
        # que explique el tejido que los cubría. Exigimos al menos la mitad
        # de los términos de la consulta antes de usar el título.
        if cobertura >= 0.5:
            coincidencia = cobertura * len(comunes) / len(palabras)
            scores[i] += (1 - scores[i]) * coincidencia
    return scores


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
        titulos = [f["texto"].partition(".")[0] for f in fragmentos]
        sin_especie, _ = extraer_multiples_dinosaurios(pregunta)
        if intencion == "consultar_alimentacion" and consulta_canibalismo(sin_especie):
            # El código de un tema varía entre libros. Buscarlo en el de esta especie.
            coincidencias = [i for i, titulo in enumerate(titulos)
                             if "canibalismo" in limpiar_texto(titulo).split()]
            if not coincidencias:
                return []
            vector = vectorizador.transform(["canibalismo"])
            scores = cosine_similarity(vector, matriz).ravel()
            orden = sorted(coincidencias, key=lambda i: scores[i], reverse=True)
            return [{**fragmentos[i], "similitud": float(scores[i])}
                    for i in orden[:self.top_k] if scores[i] > self.umbral]
        tema = _tema_general(sin_especie, intencion, titulos)
        busqueda = tema or pregunta
        aspecto = aspecto_del_rasgo(sin_especie)
        if aspecto:
            tipo, rasgo = aspecto
            if tipo == "uso" and intencion == "consultar_anatomia":
                busqueda = rasgo
            elif tipo == "combate" and intencion == "consultar_habitos":
                busqueda = f"enfrentamientos ataque combate con {rasgo}"
        vector = vectorizador.transform([busqueda])
        if not vector.nnz:
            return []
        scores = cosine_similarity(vector, matriz).ravel()
        if tema:
            por_titulo = cosine_similarity(vector, vectorizador.transform(titulos)).ravel()
            scores = (por_titulo + scores) / 2
        elif intencion == "consultar_anatomia":
            scores = _puntuar_rasgos(pregunta, titulos, scores)
        orden = np.argsort(-scores, kind="stable")
        if tema == "dieta":
            orden = [i for i in orden if _TITULO_DIETA.fullmatch(limpiar_texto(titulos[i]))]
        if intencion == "consultar_tamano":
            medida = medida_general(sin_especie)
            if medida:
                # En preguntas generales usar los apartados de la magnitud
                # solicitada. Si el libro organiza el tema de otra manera,
                # conservar la búsqueda habitual.
                pertinentes = [
                    i for i in orden
                    if re.fullmatch(_TITULOS_MEDIDA[medida], limpiar_texto(titulos[i]))
                ]
                if pertinentes:
                    orden = pertinentes
        orden = orden[:self.top_k]
        return [
            {**fragmentos[i], "similitud": float(scores[i])}
            for i in orden if scores[i] > self.umbral
        ]

    def responder(self, pregunta, especie, intencion):
        # El formato y el orden de los fragmentos son los usados en el ajuste.
        tema = intencion.removeprefix("consultar_").replace("_", " ")
        entrada = f"question:{pregunta} context:Especie: {especie}. Tema: {tema}. "
        fuentes = []
        fragmentos = self.recuperar(pregunta, especie, intencion)
        sin_especie, _ = extraer_multiples_dinosaurios(pregunta)
        aspecto = aspecto_del_rasgo(sin_especie)
        if aspecto and intencion in {"consultar_anatomia", "consultar_habitos"}:
            explicacion = _explicar_rasgo(aspecto, fragmentos)
            if explicacion:
                return explicacion
        if intencion == "consultar_alimentacion" and consulta_canibalismo(sin_especie):
            if not fragmentos:
                return f"El libro de {especie} no aporta evidencia suficiente para afirmar que practicara el canibalismo.", "sin_evidencia", []
            primero = fragmentos[0]
            oraciones = _oraciones_del_fragmento(primero)
            if oraciones:
                # Los apartados presentan la interpretación, el hallazgo y, al
                # cierre, los límites que impiden generalizar a toda la especie.
                detalle = oraciones[:2] + (oraciones[-1:] if len(oraciones) > 2 else [])
                fuente = {k: primero[k] for k in ("id", "archivo", "similitud")}
                return " ".join(detalle), "extractiva", [fuente]
        if fragmentos and intencion == "consultar_alimentacion":
            primero = fragmentos[0]
            titulo = primero["texto"].partition(".")[0]
            if _tema_general(sin_especie, intencion, [titulo]) == "dieta":
                # El comienzo del apartado presenta la dieta y después la desarrolla.
                oraciones = _oraciones_del_fragmento(primero)
                if len(oraciones) >= 2:
                    fuente = {k: primero[k] for k in ("id", "archivo", "similitud")}
                    return " ".join(oraciones[:3]), "extractiva", [fuente]
        if fragmentos and intencion == "consultar_tamano":
            primero = fragmentos[0]
            medida = _medida_del_libro(pregunta, primero)
            if medida:
                fuente = {k: primero[k] for k in ("id", "archivo", "similitud")}
                return medida, "extractiva", [fuente]
        for f in fragmentos:
            candidato = entrada + f" [{f['id']}] {f['texto']}"
            if len(self.tokenizer(candidato, add_special_tokens=True)["input_ids"]) <= self.max_entrada:
                entrada = candidato
                fuentes.append(f)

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
        principal = fuentes[0]
        fuentes = [{k: f[k] for k in ("id", "archivo", "similitud")} for f in fuentes]
        if not respuesta:
            return "No pude elaborar una respuesta.", "salida_vacia", fuentes
        detalle = _ampliar_respuesta_breve(respuesta, pregunta, intencion, principal)
        if detalle:
            return detalle, "extractiva", fuentes[:1]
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
