from .generacion import responder_consulta
from .pruebaDeteccionDino import ALIAS, extraer_multiples_dinosaurios
from .deteccion_intencion import evaluar_intencion, modelo
from .preprocesamiento import limpiar_texto


def contexto_inicial():
    return {"especies": [], "intencion_pendiente": None, "pregunta_pendiente": None}


def procesar_mensaje(pregunta, contexto=None):
    """Clasifica el texto limpio y conserva la pregunta original para el generador."""
    contexto = contexto or contexto_inicial()
    frase_original, detectadas = extraer_multiples_dinosaurios(pregunta)
    frase = limpiar_texto(frase_original)
    especies = detectadas or list(contexto["especies"])
    intencion, clasificacion = evaluar_intencion(frase)
    consulta = pregunta.strip()
    if intencion is None and detectadas and not frase:
        intencion = contexto.get("intencion_pendiente")
        consulta = contexto.get("pregunta_pendiente") or consulta
        if intencion is not None:
            clasificacion["estado"] = "intencion_pendiente"

    nuevo_contexto = contexto_inicial()
    nuevo_contexto["especies"] = especies
    generacion = []
    if intencion is None:
        if frase:
            sobre = f" sobre {', '.join(especies)}" if especies else ""
            respuesta = f"No entendí bien tu pregunta{sobre}. ¿Puedes decirla de otra manera?"
        elif especies:
            temas = [i.removeprefix("consultar_").replace("_", " ") for i in modelo.classes_]
            respuesta = f"¿Qué te gustaría saber sobre {', '.join(especies)}?\n" + "\n".join(
                f"- {tema}" for tema in temas
            )
        else:
            respuesta = "¿Qué te gustaría saber sobre los dinosaurios?"
    elif not especies:
        nuevo_contexto.update(intencion_pendiente=intencion, pregunta_pendiente=consulta)
        respuesta = "¿Sobre qué dinosaurio quieres saber?\n" + "\n".join(f"- {d}" for d in ALIAS)
    else:
        respuesta, generacion = responder_consulta(consulta, intencion, especies)

    diagnostico = {
        "texto_sin_especies": frase_original,
        "texto_clasificado": frase,
        "intencion": intencion,
        "clasificacion": clasificacion,
        "especies_detectadas": detectadas,
        "especies_contexto": especies,
        "generacion": generacion,
    }
    return respuesta, nuevo_contexto, diagnostico
