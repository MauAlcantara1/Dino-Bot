from .pruebaDeteccionDino import extraer_multiples_dinosaurios
from .deteccion_intencion import clasificar_intencion, respuestas
from .preprocesamiento import limpiar_texto

def contexto_inicial():
    return {"especies": [], "intencion_pendiente": None}

def procesar_mensaje(pregunta, contexto=None):
    """Devuelve respuesta, nuevo contexto y diagnostico sin depender de Gradio."""
    dinosaurios_lista = ["Tyrannosaurus rex", "Triceratops", "Stegosaurus", "Brachiosaurus", "Ankylosaurus", "Velociraptor", "Spinosaurus", "Parasaurolophus", "Diplodocus", "Allosaurus"]
    intenciones_lista = ["Alimentacion", "Tamaño", "Anatomia", "Comportamiento", "Locomocion", "Crecimiento", "Reproduccion", "Clasificacion", "Extincion"]
    contexto = contexto or contexto_inicial()
    frase_original, detectadas = extraer_multiples_dinosaurios(pregunta)
    frase = limpiar_texto(frase_original)
    especies = detectadas or list(contexto["especies"])
    intencion = clasificar_intencion(frase)

    if intencion is None and detectadas and not any(c.isalnum() for c in frase):
        intencion = contexto.get("intencion_pendiente")
    pendiente = None
    if intencion is None:
        pendientes_formateados = "\n".join(
            f"- {intencion_actual}" for intencion_actual in intenciones_lista
        )
        respuesta = f"¿Qué te gustaría saber sobre el dinosaurio {especies}? Poseo la siguiente información: \n{pendientes_formateados}" if especies else "No logré identificar el tema.¿Qué te gustaría saber sobre los dinosaurios?"
    elif not especies:
        pendiente = intencion
        lista_formateada = "\n".join(
            f"- {dinosaurio}" for dinosaurio in dinosaurios_lista
        )
        respuesta = f"Lo siento no logre entender que dinosaurio buscas, solo dispongo informacion sobre los siguientes dinosaurios \n: {lista_formateada}"
    else:
        respuesta = "\n".join(respuestas(intencion, d) for d in especies)
    diagnostico = {
        "texto_sin_especies": frase_original,
        "texto_clasificado": frase,
        "intencion": intencion,
        "especies_detectadas": detectadas,
        "especies_contexto": especies,
    }
    return respuesta, {"especies": especies, "intencion_pendiente": pendiente}, diagnostico
