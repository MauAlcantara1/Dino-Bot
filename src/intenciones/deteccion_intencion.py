from pathlib import Path
from joblib import load
from .generacion import consulta_canibalismo, responder_consulta
from .preprocesamiento import limpiar_texto
from .representacion import tokenizar_stem

BASE_DIR = Path(__file__).resolve().parents[2]
modelo = load(BASE_DIR / "models" / "clasificador_intenciones.joblib")

# Distancia mínima entre las dos mejores puntuaciones del SVM multiclase.
UMBRAL_MARGEN = 0.06
_SIN_TEMA = frozenset(
    "a al algo como con cual cuales cuando cuanto cuanta cuantos cuantas de del donde "
    "dia dias dime decir decirme en es era eran esta estan estaba estaban estar esto fue "
    "ha habia hacia hora horas hoy lo me mi para por puede "
    "puedes que quien quienes se si son su sus te tiene tienen tenia tenian".split()
)


_vocabulario = getattr(modelo, "vocabulario_palabras_", None)
if _vocabulario is None:
    _vocabulario = modelo.named_steps["tfidfvectorizer"].vocabulary_
_RAICES_TEMATICAS = frozenset(tokenizar_stem(" ".join(set(_vocabulario) - _SIN_TEMA)))


def clasificar_intencion(frase):
    """Clasificar independientemente de la especie y de las respuestas disponibles."""
    frase = limpiar_texto(frase)
    if consulta_canibalismo(frase):
        return "consultar_alimentacion"
    palabras = set(frase.split()) - _SIN_TEMA
    if not _RAICES_TEMATICAS.intersection(tokenizar_stem(" ".join(palabras))):
        return None
    puntuaciones = modelo.decision_function([frase])[0]
    segundo, primero = puntuaciones.argsort()[-2:]
    if puntuaciones[primero] - puntuaciones[segundo] < UMBRAL_MARGEN:
        return None
    return str(modelo.classes_[primero])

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
