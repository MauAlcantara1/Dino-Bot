from pathlib import Path
from joblib import load
from .generacion import consulta_canibalismo, responder_consulta
from .preprocesamiento import limpiar_texto

BASE_DIR = Path(__file__).resolve().parents[2]
modelo = load(BASE_DIR / "models" / "clasificador_intenciones.joblib")

def clasificar_intencion(frase):
    """Clasificar independientemente de la especie y de las respuestas disponibles."""
    frase = limpiar_texto(frase)
    if consulta_canibalismo(frase):
        return "consultar_alimentacion"
    vocabulario = getattr(modelo, "vocabulario_palabras_", None)
    if vocabulario is None:
        # Compatibilidad con los clasificadores anteriores al vocabulario explícito.
        vocabulario = modelo.named_steps["tfidfvectorizer"].vocabulary_
    if not any(palabra in vocabulario for palabra in frase.split()):
        return None
    return str(modelo.predict([frase])[0])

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
