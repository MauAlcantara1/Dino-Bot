import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import gradio as gr

from intenciones.dialogo import contexto_inicial, procesar_mensaje


def conversacion_vacia():
    return {"historial": [], "contexto": contexto_inicial(), "diagnostico": None}


def mostrar_chat(chats, seleccionado):
    opciones = []
    for clave, chat in reversed(chats.items()):
        titulo = f"Chat {clave}"
        if chat["historial"]:
            pregunta = " ".join(chat["historial"][0]["content"].split())
            titulo += " · " + (pregunta if len(pregunta) <= 38 else pregunta[:37] + "…")
        opciones.append((titulo, clave))
    activo = chats[seleccionado]
    return (
        chats, gr.Radio(choices=opciones, value=seleccionado),
        activo["historial"], "", activo["diagnostico"],
    )


def nuevo_chat(chats):
    clave = str(len(chats) + 1)
    return mostrar_chat({**chats, clave: conversacion_vacia()}, clave)


def limpiar_chat(chats, seleccionado):
    return mostrar_chat({**chats, seleccionado: conversacion_vacia()}, seleccionado)


def enviar(pregunta, chats, seleccionado):
    pregunta = pregunta.strip()
    if not pregunta:
        return mostrar_chat(chats, seleccionado)
    activo = chats[seleccionado]
    respuesta, contexto, diagnostico = procesar_mensaje(pregunta, activo["contexto"])
    actualizado = {
        "historial": [
            *activo["historial"],
            {"role": "user", "content": pregunta},
            {"role": "assistant", "content": respuesta},
        ],
        "contexto": contexto,
        "diagnostico": diagnostico,
    }
    return mostrar_chat({**chats, seleccionado: actualizado}, seleccionado)


with gr.Blocks(title="DinoBot") as demo:
    chats = gr.State({"1": conversacion_vacia()})
    with gr.Sidebar(label="Conversaciones", width=290):
        gr.Markdown("## Conversaciones")
        crear = gr.Button("Nuevo chat", variant="primary")
        selector = gr.Radio(
            choices=[("Chat 1", "1")], value="1", label="Mis chats",
            interactive=True, elem_id="lista-chats",
        )
    conversacion = gr.Chatbot(label="DinoBot", height="52vh",
                              placeholder="¿Qué te gustaría saber sobre los dinosaurios?")
    mensaje = gr.Textbox(label="Tu pregunta", placeholder="Escribe una pregunta…", submit_btn=True)
    with gr.Accordion("Diagnóstico de la respuesta", open=False):
        diagnostico = gr.JSON(label="Especies, intención y fragmentos usados")
    limpiar = gr.Button("Limpiar conversación", size="sm")

    salidas = [chats, selector, conversacion, mensaje, diagnostico]
    # Procesar la navegación y los envíos en orden, incluso mientras se genera texto.
    eventos = {"outputs": salidas, "concurrency_id": "conversaciones", "concurrency_limit": 1}
    mensaje.submit(enviar, inputs=[mensaje, chats, selector], **eventos)
    crear.click(nuevo_chat, inputs=[chats], **eventos)
    selector.input(mostrar_chat, inputs=[chats, selector], **eventos)
    limpiar.click(limpiar_chat, inputs=[chats, selector], **eventos)
