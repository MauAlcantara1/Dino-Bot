import re

from .generacion import medida_general, responder_consulta
from .pruebaDeteccionDino import ALIAS, extraer_multiples_dinosaurios
from .deteccion_intencion import clasificar_intencion, modelo
from .preprocesamiento import limpiar_texto
from .seguimiento import pregunta_con_rasgo, rasgos, resolver_seguimiento


def contexto_inicial():
    return {"historial_preguntas": [], "especies": [], "intencion_pendiente": None, "pregunta_pendiente": None}


# Una conjunción entre nombres pertenece a la lista de especies. Solo abre una
# segunda pregunta si la sigue un interrogativo.
_INICIO_PREGUNTA = (
    r"(?:(?:en|de|con|por|a)\s+)?(?:qu[eé]|d[oó]nde|c[oó]mo|cu[aá]ndo|"
    r"cu[aá]nt[oa]s?|qui[eé]n(?:es)?|cu[aá]l(?:es)?)\b"
)
_SEPARADOR = re.compile(
    r"(?:[?;]\s*(?:y\s+)?(?=\S)|(?:\s*,\s*(?:y\s+)?|\s+y\s+)(?=¿?\s*" + _INICIO_PREGUNTA + "))",
    re.IGNORECASE,
)

# Singularizar solo preguntas compartidas inequívocas conserva las relaciones
# y los matices de preguntas como «¿cuál de los dos era más grande?».
_PREGUNTAS_COMPARTIDAS = {
    "que comian": "Qué comía",
    "que comia": "Qué comía",
    "de que se alimentaban": "De qué se alimentaba",
    "donde vivian": "Dónde vivía",
    "donde vivia": "Dónde vivía",
    "como caminaban": "Cómo caminaba",
    "como se desplazaban": "Cómo se desplazaba",
    "cuanto median": "Cuánto medía",
    "cuanto pesaban": "Cuánto pesaba",
    "en que epoca vivieron": "En qué época vivió",
}


def _consultas_del_turno(pregunta, intencion, especies):
    if len(especies) <= 1:
        return [(pregunta, intencion, especies)]
    inicio = 0
    grupos = []
    for separador in _SEPARADOR.finditer(pregunta):
        parte = pregunta[inicio:separador.start()].strip()
        sin_nombres, nombres = extraer_multiples_dinosaurios(parte)
        if nombres and limpiar_texto(sin_nombres):
            grupos.append((parte, clasificar_intencion(sin_nombres), nombres))
            inicio = separador.end()
    if grupos:
        ultima = pregunta[inicio:].strip()
        sin_nombres, nombres = extraer_multiples_dinosaurios(ultima)
        if nombres and limpiar_texto(sin_nombres):
            grupos.append((ultima, clasificar_intencion(sin_nombres), nombres))
        else:
            # Una segunda oración sin sujeto explícito puede completar una
            # comparación; conservarla junto con la pregunta original.
            grupos = []
    consultas = []
    for texto, tema, nombres in grupos or [(pregunta, intencion, especies)]:
        if len(nombres) > 1:
            sin_nombres, _ = extraer_multiples_dinosaurios(texto)
            singular = _PREGUNTAS_COMPARTIDAS.get(limpiar_texto(sin_nombres))
            if singular:
                consultas.extend((f"¿{singular} {nombre}?", tema, [nombre]) for nombre in nombres)
                continue
        consultas.append((texto, tema, nombres))
    return consultas


def respuesta_sin_libro(especies):
    avisos = [f"Actualmente no dispongo de un libro sobre {especie}." for especie in especies]
    return "\n".join(avisos) + "\n\nPuedes preguntarme sobre estos dinosaurios:\n" + "\n".join(
        f"- {especie}" for especie in ALIAS
    )


def _pedir_aclaracion(contexto):
    aviso = "Lo siento, no entendí tu pregunta actual."
    if contexto.get("pregunta_pendiente"):
        return (f"{aviso} Si te refieres a «{contexto['pregunta_pendiente']}», "
                "¿sobre qué dinosaurio quieres saber?")
    anterior = contexto.get("ultima_respuesta")
    if anterior:
        especies = ", ".join(anterior["especies"])
        referencia = f"Si te refieres a tu pregunta anterior sobre {especies}, «{anterior['pregunta']}»"
        if anterior["respuesta"]:
            return f"{aviso} {referencia}, esto es lo que te respondí:\n\n{anterior['respuesta']}"
        return f"{aviso} {referencia}, ¿qué parte te gustaría aclarar?"
    return f"{aviso} ¿Puedes decirlo de otra manera?"


def procesar_mensaje(pregunta, contexto=None):
    """Asocia cada consulta con su intención y sus especies antes de generar."""
    contexto = contexto or contexto_inicial()
    frase_original, detectadas = extraer_multiples_dinosaurios(pregunta)
    frase = limpiar_texto(frase_original)
    especies = detectadas or list(contexto["especies"])
    disponibles = [especie for especie in especies if especie in ALIAS]
    no_disponibles = [especie for especie in especies if especie not in ALIAS]
    intencion = "consultar_tamano" if medida_general(frase) else clasificar_intencion(frase)
    consulta = pregunta.strip()
    if intencion is None and detectadas and not frase:
        intencion = contexto.get("intencion_pendiente")
        consulta = contexto.get("pregunta_pendiente") or consulta
        if intencion is None and contexto.get("ultima_consulta"):
            intencion, consulta = contexto["ultima_consulta"]

    nuevo_contexto = contexto_inicial()
    nuevo_contexto["especies"] = especies
    generacion = []
    historial = contexto.get("historial_preguntas", [])
    tipo, rasgo = resolver_seguimiento(frase_original, especies, contexto)
    if rasgo:
        consulta = pregunta_con_rasgo(tipo, rasgo)
        intencion = "consultar_anatomia" if tipo == "uso" else "consultar_habitos"
    consultas = _consultas_del_turno(consulta, intencion, especies)
    rechazo = False
    if no_disponibles and not disponibles and (detectadas or intencion or tipo):
        # Una especie reconocida puede carecer de libro. No enviarla al modelo
        # ni confundir esa ausencia con una consulta sin evidencia suficiente.
        respuesta = ""
        if len(consultas) == 1 and len(especies) == 1 and intencion:
            reutilizable, _ = extraer_multiples_dinosaurios(consulta)
            nuevo_contexto["ultima_consulta"] = (intencion, reutilizable)
    elif tipo and not rasgo:
        nuevo_contexto["seguimiento_pendiente"] = tipo
        respuesta = ("¿A qué parte del cuerpo te refieres?" if len(especies) == 1
                     else "¿De qué dinosaurio y de qué parte del cuerpo hablas?")
        consultas = [(pregunta, None, especies)]
    elif all(tema is None for _, tema, _ in consultas):
        if detectadas and not frase:
            temas = [i.removeprefix("consultar_").replace("_", " ") for i in modelo.classes_]
            respuesta = f"¿Qué te gustaría saber sobre {', '.join(disponibles)}?\n" + "\n".join(
                f"- {tema}" for tema in temas
            )
        else:
            rechazo = True
            respuesta = _pedir_aclaracion(contexto)
    elif not especies:
        nuevo_contexto.update(intencion_pendiente=intencion, pregunta_pendiente=consulta)
        respuesta = "Lo siento no entendi que dinosaurio buscas. Por el momento solo dispongo de los siguientes dinosaruios:\n" + "\n".join(f"- {d}" for d in ALIAS)
    else:
        respuestas = []
        for texto, tema, nombres in consultas:
            if any(nombre not in ALIAS for nombre in nombres):
                if any(nombre in ALIAS for nombre in nombres):
                    respuestas.append(
                        "No puedo resolver la consulta conjunta porque no dispongo "
                        "de información sobre todos los dinosaurios mencionados. "
                        "Puedes preguntar por separado sobre los disponibles."
                    )
                continue
            if tema is None:
                respuestas.append(f"{', '.join(nombres)}: {_pedir_aclaracion(contexto)}")
                continue
            resultado, detalle = responder_consulta(texto, tema, nombres)
            if len(consultas) > 1 and len(nombres) == 1:
                resultado = f"{nombres[0]}: {resultado}"
            respuestas.append(resultado)
            generacion.extend(detalle)
            if len(consultas) == 1 and len(nombres) == 1:
                # Guardar la pregunta además del tema: peso y longitud
                # comparten intención. Quitar la especie que se reemplazará.
                reutilizable, _ = extraer_multiples_dinosaurios(texto)
                nuevo_contexto["ultima_consulta"] = (tema, reutilizable)
        respuesta = "\n\n".join(respuestas)
        if all(tema for _, tema, _ in consultas) and not no_disponibles:
            completa = generacion and all(d.get("estado") in {"generada", "extractiva"} for d in generacion)
            nuevo_contexto["ultima_respuesta"] = {
                "pregunta": consultas[0][0] if len(consultas) == 1 else pregunta.strip(),
                "especies": list(especies), "respuesta": respuesta if completa else None,
            }

    if no_disponibles and not rechazo:
        aviso = respuesta_sin_libro(no_disponibles)
        respuesta = aviso + ("\n\n" + respuesta if respuesta else "")
        generacion.extend(
            {"especie": especie, "estado": "especie_no_disponible", "evidencia": []}
            for especie in no_disponibles
        )

    # El historial pertenece a este chat. Una pregunta autónoma abre un tema
    # nuevo; un pronombre solo retoma el último referente inequívoco.
    referentes = []
    if (len(consultas) == 1 and len(especies) == 1 and generacion
            and any(g.get("evidencia") for g in generacion)):
        texto_resuelto, _ = extraer_multiples_dinosaurios(consultas[0][0])
        referentes = rasgos(texto_resuelto)
        if not referentes and consultas[0][1] == "consultar_anatomia":
            referentes = rasgos(respuesta)
    turno = {"pregunta": pregunta.strip(), "consultas": [texto for texto, _, _ in consultas],
             "especies": list(especies), "rasgos": referentes}
    nuevo_contexto["historial_preguntas"] = [*historial[-9:], turno]

    if rechazo:
        # El texto rechazado queda en el chat visible. Conservar el tema y
        # los referentes permite reformular incluso tras varios rechazos.
        nuevo_contexto = contexto
    elif "ultima_respuesta" not in nuevo_contexto and contexto.get("ultima_respuesta"):
        nuevo_contexto["ultima_respuesta"] = contexto["ultima_respuesta"]

    diagnostico = {
        "texto_sin_especies": frase_original,
        "texto_clasificado": frase,
        "intencion": consultas[0][1] if len({tema for _, tema, _ in consultas}) == 1 else None,
        "consultas": [
            {"pregunta": texto, "intencion": tema, "especies": nombres}
            for texto, tema, nombres in consultas
        ],
        "especies_detectadas": detectadas,
        "especies_contexto": nuevo_contexto["especies"],
        "especies_disponibles": disponibles,
        "especies_no_disponibles": no_disponibles,
        "generacion": generacion,
    }
    return respuesta, nuevo_contexto, diagnostico
