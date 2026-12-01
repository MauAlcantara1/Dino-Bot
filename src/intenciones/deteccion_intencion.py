from pathlib import Path
from joblib import load
from .generacion import responder_consulta
from .preprocesamiento import limpiar_texto

BASE_DIR = Path(__file__).resolve().parents[2]
modelo = load(BASE_DIR / "models" / "clasificador_intenciones.joblib")

# Puntuaciones de decisión del LinearSVC guardado en el proyecto.
PUNTUACION_MINIMA = 0.0
MARGEN_MINIMO = 0.35


def evaluar_intencion(frase):
    """Devuelve una intención aceptada y las señales que explican la decisión."""
    vectorizador = modelo.named_steps["tfidfvectorizer"]
    palabras = limpiar_texto(frase).split()
    # El vocabulario distingue «comía» de «comían». Reutiliza solo un
    # imperfecto singular conocido cuando falta la forma plural completa.
    vocabulario = vectorizador.vocabulary_
    for i, palabra in enumerate(palabras):
        if (palabra not in vocabulario and palabra.endswith(("ian", "aban"))
                and palabra[:-1] in vocabulario):
            palabras[i] = palabra[:-1]
    vector = vectorizador.transform([" ".join(palabras)])
    detalle = {
        "estado": "sin_vocabulario",
        "candidata": None,
        "puntuacion": None,
        "margen": None,
        "puntuacion_minima": PUNTUACION_MINIMA,
        "margen_minimo": MARGEN_MINIMO,
    }
    if vector.nnz == 0:
        return None, detalle

    clasificador = modelo.named_steps["linearsvc"]
    valores = clasificador.decision_function(vector)[0]
    primera, segunda = valores.argsort()[-2:][::-1]
    candidata = str(clasificador.classes_[primera])
    puntuacion = float(valores[primera])
    margen = float(valores[primera] - valores[segunda])
    aceptada = puntuacion >= PUNTUACION_MINIMA and margen >= MARGEN_MINIMO
    detalle.update(estado="aceptada" if aceptada else "baja_confianza",
                   candidata=candidata, puntuacion=puntuacion, margen=margen)
    return (candidata if aceptada else None), detalle


def clasificar_intencion(frase):
    intencion, _ = evaluar_intencion(frase)
    return intencion


def respuestas(intencion, dinosaurio, pregunta=None):
    """Permite también las consultas por tema del prototipo original."""
    tema = intencion.removeprefix("consultar_").replace("_", " ")
    consulta = pregunta or f"¿Qué se sabe sobre {tema} de {dinosaurio}?"
    texto, _ = responder_consulta(consulta, intencion, [dinosaurio])
    return texto


def detectar_intencion(frase, dinosaurios):
    intencion = clasificar_intencion(frase)
    if intencion is None:
        return "Lo siento, no logré entender tu pregunta."
    if not dinosaurios:
        return "¿Sobre qué dinosaurio quieres preguntar?"
    texto, _ = responder_consulta(frase, intencion, dinosaurios)
    return texto
