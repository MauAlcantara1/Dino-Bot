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

def respuesta_sin_libro(especie):
    return (
        f"Actualmente no dispongo de información sobre {especie}. "
        "Puedes preguntarme sobre alguno de los dinosaurios disponibles."
    )
def procesar_mensaje(pregunta, contexto=None):
    """Asocia cada consulta con su intención y especies antes de generar."""

    contexto = contexto or contexto_inicial()

    frase_original, detectadas = extraer_multiples_dinosaurios(pregunta)
    frase = limpiar_texto(frase_original)

    # Recuperar contexto únicamente si no se menciona otro dinosaurio.
    especies = detectadas or list(contexto["especies"])

    # Identificar disponibilidad de conocimiento.
    disponibles = [
        especie for especie in especies
        if especie in ALIAS
    ]

    no_disponibles = [
        especie for especie in especies
        if especie not in ALIAS
    ]

    intencion = (
        "consultar_tamano"
        if medida_general(frase)
        else clasificar_intencion(frase)
    )

    consulta = pregunta.strip()

    if intencion is None and detectadas and not frase:
        intencion = contexto.get("intencion_pendiente")
        consulta = contexto.get("pregunta_pendiente") or consulta

        if intencion is None and contexto.get("ultima_consulta"):
            intencion, consulta = contexto["ultima_consulta"]

    nuevo_contexto = contexto_inicial()

    # Guardar también los dinosaurios sin libro.
    nuevo_contexto["especies"] = especies

    generacion = []
    consultas = _consultas_del_turno(consulta, intencion, especies)
    if len(consultas) == 1 and intencion is None:
        if especies:
            temas = [i.removeprefix("consultar_").replace("_", " ") for i in modelo.classes_]
            respuesta = f"¿Qué te gustaría saber sobre {', '.join(especies)}?\n" + "\n".join(
                f"- {tema}" for tema in temas
            )

        respuesta = (
            "\n\n".join(respuestas)
            if respuestas
            else "¿Qué te gustaría saber sobre los dinosaurios?"
        )

    # Caso 2: Existe intención, pero no dinosaurio.
    elif not especies:

        nuevo_contexto.update(
            intencion_pendiente=intencion,
            pregunta_pendiente=consulta
        )

        respuesta = (
            "¿Sobre qué dinosaurio quieres saber?\n"
            + "\n".join(f"- {d}" for d in ALIAS)
        )

    # Caso 3: Procesar las consultas.
    else:

        respuestas = []

        for texto, tema, nombres in consultas:

            especies_validas = [
                nombre for nombre in nombres
                if nombre in ALIAS
            ]

            especies_sin_libro = [
                nombre for nombre in nombres
                if nombre not in ALIAS
            ]

            # Informar sobre dinosaurios sin conocimiento.
            for especie in especies_sin_libro:

                respuestas.append(
                    respuesta_sin_libro(especie)
                )

                generacion.append({
                    "especie": especie,
                    "estado": "especie_no_disponible",
                    "evidencia": []
                })

            # Procesar únicamente dinosaurios disponibles.
            if especies_validas:

                if tema is None:

                    respuestas.append(
                        f"¿Qué te gustaría saber sobre "
                        f"{', '.join(especies_validas)}?"
                    )

                elif especies_sin_libro:

                    # Evitar comparaciones sin evidencia suficiente.
                    respuestas.append(
                        "No puedo resolver la consulta conjunta "
                        "porque no dispongo de información sobre "
                        "todos los dinosaurios mencionados. "
                        f"Puedes preguntarme por separado sobre "
                        f"{', '.join(especies_validas)}."
                    )

                else:

                    resultado, detalle = responder_consulta(
                        texto,
                        tema,
                        especies_validas
                    )

                    if len(consultas) > 1 and len(especies_validas) == 1:
                        resultado = (
                            f"{especies_validas[0]}: {resultado}"
                        )

                    respuestas.append(resultado)
                    generacion.extend(detalle)

            # Conservar la última consulta incluso si no hay libro.
            if len(consultas) == 1 and len(nombres) == 1 and tema:

                reutilizable, _ = extraer_multiples_dinosaurios(texto)

                nuevo_contexto["ultima_consulta"] = (
                    tema,
                    reutilizable
                )

        respuesta = "\n\n".join(respuestas)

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

    diagnostico = {
        "texto_sin_especies": frase_original,
        "texto_clasificado": frase,

        "intencion": (
            consultas[0][1]
            if len({tema for _, tema, _ in consultas}) == 1
            else None
        ),

        "consultas": [
            {
                "pregunta": texto,
                "intencion": tema,
                "especies": nombres
            }
            for texto, tema, nombres in consultas
        ],

        "especies_detectadas": detectadas,
        "especies_contexto": especies,

        # Nuevos campos del diagnóstico.
        "especies_disponibles": disponibles,
        "especies_no_disponibles": no_disponibles,

        "generacion": generacion,
    }

    return respuesta, nuevo_contexto, diagnostico