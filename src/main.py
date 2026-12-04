from interfaz.interfaz import demo


if __name__ == "__main__":
    demo.launch(
        share=False,
        css="""
        #lista-chats label:has(input[type="radio"]) {
            width: 100%;
            overflow-wrap: anywhere;
        }
        """,
    )
