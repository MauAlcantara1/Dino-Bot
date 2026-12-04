# DinoBot

DinoBot es una guía conversacional en español para una exposición de dinosaurios. Reconoce diez especies, clasifica la intención de la pregunta y busca evidencia en el libro correspondiente. El repositorio incluye el generador mT5 ya entrenado. Para usar el chat, descarga los pesos con Git LFS y ejecuta la aplicación local. Google Colab se utiliza cuando el equipo quiere modificar, evaluar o volver a entrenar el generador DinoBot v9.

## Ejecutar el chat

Necesitas Python 3.12, Git y Git LFS. Desde una terminal, clona el proyecto y descarga los pesos del generador (aproximadamente 1,2 GB).

```bash
git lfs install
git clone https://github.com/MauAlcantara1/Dino-Bot.git
cd Dino-Bot
git lfs pull
python -m venv .venv
```

Si ya tienes el repositorio, abre la terminal en su raíz y ejecuta `git lfs pull`. Activa el entorno virtual con el comando de tu sistema.

| Sistema | Comando |
|---|---|
| Windows PowerShell | `.\.venv\Scripts\Activate.ps1` |
| macOS o Linux | `source .venv/bin/activate` |

Instala las dependencias e inicia Gradio desde la raíz del proyecto.

```bash
python -m pip install -r requirements.txt
python src/main.py
```

Abre la dirección local que aparece en la terminal. La primera pregunta que requiere una respuesta carga los pesos en memoria. El generador usa CUDA si está disponible y también funciona en CPU.

## Probar una conversación

1. Pregunta **«¿Qué comían el T. rex y el Triceratops?»**. El chat debe distinguir la dieta carnívora del primero y la herbívora del segundo.
2. Continúa con **«¿Y dónde vivían?»**. El gestor conserva ambas especies y consulta el capítulo de hábitat de cada una.
3. Pulsa **Limpiar conversación** y pregunta **«¿Cuánto medía?»**. El chat debe pedirte que indiques un dinosaurio.

Desde el panel lateral **Conversaciones**, pulsa **Nuevo chat** o selecciona uno anterior para recuperar sus mensajes y su contexto. Los chats se conservan durante la sesión de la página. **Limpiar conversación** reinicia únicamente el chat seleccionado.

En cada chat, DinoBot conserva los últimos diez turnos para interpretar seguimientos sobre partes del cuerpo. Por ejemplo, después de «¿Tenía tres cuernos el Triceratops?», puedes preguntar «¿Para qué los usaba?» y «¿Atacaba con ellos?». El diagnóstico muestra la pregunta con el rasgo recuperado. Si hay varios rasgos posibles, DinoBot pregunta a cuál te refieres.

Si una pregunta carece de vocabulario temático conocido o el margen entre las dos mejores intenciones del SVM es inferior a 0.06, el chat pide una reformulación. Cuando hay una consulta anterior en ese chat, la recuerda y, si obtuvo una respuesta del libro, la muestra como referencia. Puedes continuar con la especie y el tema anteriores después de un rechazo.

Despliega **Diagnóstico de la respuesta** para consultar el análisis del último turno del chat activo. Vuelve a pulsarlo para ocultarlo. El panel muestra la intención, las especies detectadas o recuperadas del contexto y los códigos de los fragmentos utilizados. Si una respuesta confunde longitud con peso, revisa qué fragmento del capítulo de tamaño recibió el generador. Las puntuaciones de similitud indican coincidencia con la consulta y no miden la veracidad científica de la respuesta.

## Componentes y datos

| Componente | Archivos | Función |
|---|---|---|
| Clasificador de intenciones | `models/clasificador_intenciones.joblib`, `models/clasificador_intenciones.py`, `models/clasificador_intenciones.ipynb` | Identifica la intención con TF-IDF y un SVM lineal. |
| Datos del clasificador | `data/prueba.xlsx`, `data/DinoBot_dataset_prueba.xlsx` | El primer Excel contiene 324 ejemplos de desarrollo y el segundo, 100 de evaluación histórica. La hoja `Ejemplos` usa `texto` e `intencion` para clasificar. |
| Libros y pares de preguntas | `documentacion/` | Carpeta destinada a los libros Word y los JSONL por especie. Los Word aportan evidencia identificada por códigos y los JSONL contienen preguntas, respuestas y sus fragmentos esperados. |
| Generador publicado | `models/paquete_ajustado/` | Contiene la configuración, el tokenizer, los pesos mT5 y el corpus de inferencia en `resultados/conocimiento_extraido.json`. |
| Diálogo e interfaz | `src/intenciones/`, `src/interfaz/interfaz.py`, `src/main.py` | Reconocen especies y alias, mantienen el contexto, recuperan evidencia y presentan la respuesta en Gradio. |

Las diez intenciones cubren alimentación, tamaño, hábitat, ubicación actual de fósiles, hábitos, época, anatomía, locomoción, crecimiento y descubrimiento. Por ejemplo, «¿dónde vivía?» pregunta por el ambiente o la distribución en vida, mientras que «¿dónde se exhibe su esqueleto?» pregunta por la ubicación actual.

## Modificar el generador DinoBot v9 en Google Colab

1. Descarga el [notebook DinoBot v9](models/DinoBot_v9_carga_ZIP_%281%29.ipynb). En Google Colab elige **Subir cuaderno** y selecciona el archivo `.ipynb`.
2. Prepara **un solo ZIP** con los Word (`.docx`) y los JSONL de las especies que vayas a usar. Incluye una versión de cada libro y sus pares correspondientes. Ambos tipos de archivo pueden estar en la raíz del ZIP o en subcarpetas. Los identificadores de `evidencia_esperada` de cada JSONL deben corresponder a fragmentos del Word de esa especie.
3. Para entrenar, selecciona una GPU en Colab. Ejecuta las celdas en orden y deja `RUTA_ZIP_LOCAL = None`. En la **sección 3** aparecerá el selector para subir el ZIP. La **sección 6** lee los pares automáticamente.
4. La **sección 10** ajusta el generador y la **sección 11** compara sus respuestas antes y después del ajuste. Reserva la evaluación de `test` para el cierre del experimento.
5. Tras entrenar, la **sección 14** exporta `paquete_ajustado.zip`. Para probar esa versión en la aplicación, descomprímela en una carpeta propia y configura `DINOBOT_PAQUETE` con la ruta que contiene `dinobot_config.json`, `modelo/` y `resultados/`. Reinicia el chat para cargarla.

El chat usa el corpus incluido en el paquete activo. Al ampliar un Word en `documentacion/`, vuelve a procesar el ZIP en Colab para que la nueva versión del texto se incorpore al siguiente paquete.

## Pruebas del proyecto

Desde la raíz y con el entorno virtual activo, ejecuta:

```bash
python -m unittest discover -s tests -v
```

Las pruebas cubren reconocimiento de especies, contexto, división de consultas y selección de fragmentos. Para evaluar la respuesta científica, comprueba también que el texto generado responda a la pregunta y concuerde con los fragmentos del diagnóstico.

## Estado de la entrega académica

La comparación ajustada entre SVM y Naive Bayes está documentada en el [PR de los clasificadores](https://github.com/MauAlcantara1/Dino-Bot/pull/6). Para la entrega, las métricas del reporte deben corresponder al clasificador que carga la aplicación. El notebook DinoBot v9 documenta el experimento complementario de generación de respuestas.

Proyecto académico de un equipo de tres integrantes.
