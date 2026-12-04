"""Referencias a rasgos anatómicos en preguntas cortas de seguimiento."""
import re

from .preprocesamiento import limpiar_texto


_RASGOS = re.compile(
    r"\b(?:maza de cola|maza|cuernos?|volante|crestas?|garras?|dientes?|placas?|"
    r"espinas?|cola|pico|plumas?|patas?|brazos?|alas?|vela|osteodermos?)\b"
)
_USO = re.compile(r"para que (?:(?:lo|la|los|las|le|les) )?(?:usaban?|utilizaban?|servian?)(?: (?:eso|estos|estas))?")
_COMBATE = re.compile(r"(?:atacaban?|peleaban?|luchaban?) con (?:ellos|ellas|eso|ella|ello)")


def rasgos(texto):
    return list(dict.fromkeys(_RASGOS.findall(limpiar_texto(texto))))


def _seguimiento_implicito(texto):
    frase = limpiar_texto(texto.lower().replace("con él", "con ello"))
    if _USO.fullmatch(frase):
        return "uso"
    if _COMBATE.fullmatch(frase):
        return "combate"
    return None


def resolver_seguimiento(texto, especies, contexto):
    tipo = _seguimiento_implicito(texto)
    if len(especies) != 1:
        return tipo, None
    if tipo:
        for turno in reversed(contexto.get("historial_preguntas", [])):
            if turno["especies"] != especies:
                break
            if limpiar_texto(turno["pregunta"]) in {"gracias", "muchas gracias", "ok", "vale"}:
                continue
            candidatos = turno["rasgos"]
            return tipo, candidatos[0] if len(candidatos) == 1 else None
        return tipo, None

    pendiente = contexto.get("seguimiento_pendiente")
    if pendiente:
        # Aceptar «sus cuernos» o «los cuernos del Triceratops» tras quitar el nombre.
        aclaracion = re.sub(r"^(?:su|sus) | (?:de|del)$", "", limpiar_texto(texto))
        if _RASGOS.fullmatch(aclaracion):
            return pendiente, aclaracion
    return None, None


def pregunta_con_rasgo(tipo, rasgo):
    posesivo = "sus" if rasgo.endswith("s") else "su"
    nombre = "maza de la cola" if rasgo == "maza de cola" else rasgo
    if tipo == "uso":
        return f"¿Para qué usaba {posesivo} {nombre}?"
    return f"¿Atacaba con {posesivo} {nombre}?"


def aspecto_del_rasgo(texto):
    """Solo reconoce preguntas completas de función o combate con un rasgo explícito."""
    frase = limpiar_texto(texto)
    partes = rasgos(frase)
    if len(partes) == 1:
        rasgo = partes[0]
        for tipo in ("uso", "combate"):
            canonica = limpiar_texto(pregunta_con_rasgo(tipo, rasgo))
            if frase in (canonica, canonica.replace(" sus ", " ").replace(" su ", " ")):
                return tipo, rasgo
    return None
