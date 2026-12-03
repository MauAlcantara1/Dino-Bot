# DinoBot

DinoBot es un chatbot educativo en desarrollo para orientar a visitantes de una exposición sobre dinosaurios. El proyecto es académico y lo realiza un equipo de tres integrantes.

## Objetivo del proyecto

La versión final busca reconocer preguntas sobre un catálogo de 8–10 dinosaurios, identificar al menos 10 intenciones y responder con información revisada. También debe manejar preguntas de seguimiento, pedir aclaraciones cuando haya ambigüedad, responder cuando la consulta esté fuera del tema y permitir reiniciar la conversación.

Estos son los objetivos del proyecto; todavía no están implementados por completo.

## Cómo responde el chat

DinoBot detecta las especies y clasifica la intención con el clasificador supervisado guardado en `models/clasificador_intenciones.joblib`. Si falta la especie, conserva la pregunta hasta que el visitante la indique. En los mensajes siguientes puede reutilizar la especie de la conversación.

Con la especie y la intención resueltas, el generador busca fragmentos en el capítulo correspondiente del libro. Usa la pregunta original, el recuperador TF-IDF de caracteres y los límites guardados en la exportación de Colab. El paquete v9 recupera hasta tres fragmentos y conserva los que caben completos en 512 tokens. El mT5 ajustado genera la respuesta con un máximo de 128 tokens. El panel de diagnóstico muestra los códigos de los fragmentos que entraron al modelo. Si se mencionan varias especies, el chat consulta cada libro por separado.

## Instalación y ejecución de la interfaz

Ejecuta estos comandos desde la carpeta raíz del repositorio:

```bash
python -m venv .venv
```

Activa el entorno virtual:

```powershell
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
```

```bash
# macOS o Linux
source .venv/bin/activate
```

Instala las dependencias (entorno probado con Python 3.12):

```bash
python -m pip install -r requirements.txt
```

Descomprime el archivo `paquete_ajustado.zip` que genera la celda de exportación de Colab. Desde la raíz del repositorio, si el ZIP está en esa carpeta, ejecuta:

```bash
python -m zipfile -e paquete_ajustado.zip models/paquete_ajustado
```

También puedes indicar una carpeta ya descomprimida con la variable de entorno `DINOBOT_PAQUETE`. La ruta debe contener `dinobot_config.json`, `modelo/` (pesos y tokenizer) y `resultados/conocimiento_extraido.json`. Los pesos se cargan al recibir la primera consulta resuelta. La aplicación usa CUDA si está disponible y CPU en los demás casos.

Inicia la aplicación:

```bash
python src/main.py
```

Gradio mostrará en la terminal la dirección local para abrir el chatbot. La aplicación se inicia con `share=False`, por lo que no solicita crear un enlace público.

Para comprobar la instalación, pregunta «¿Qué comía el T-rex?» y luego «¿Cuánto medía?». En ambas respuestas el diagnóstico debe indicar `generada` y mostrar evidencia del libro de Tyrannosaurus rex. El botón **Limpiar conversación** reinicia la especie y la pregunta pendiente.

## Datos de prueba

El archivo `data/prueba.xlsx` tiene una hoja llamada `Ejemplos` y estas columnas:

| Columna | Uso actual |
|---|---|
| `id` | Identificador del ejemplo |
| `texto` | Pregunta que recibe el clasificador |
| `intencion` | Etiqueta que el clasificador intenta predecir |
| `especie` | Dinosaurio relacionado con el ejemplo |
| `periodo` | Periodo geológico asociado |

El clasificador usa las columnas `texto` e `intencion`. En `data/prueba.xlsx` hay 324 preguntas de desarrollo repartidas entre diez intenciones. El Excel `data/DinoBot_dataset_prueba.xlsx` contiene 100 preguntas adicionales de evaluación histórica. El generador usa en inferencia el corpus incluido en su propio paquete de ajuste.

## Comparación de clasificadores

Desde la raíz del repositorio y con el entorno virtual activo, ejecuta `python models/clasificador_intenciones.py` para reproducir el ajuste y guardar el clasificador seleccionado. El proceso guarda el ganador en `models/clasificador_intenciones.joblib` y el otro clasificador en `models/clasificador_alternativo.joblib`. Reinicia el chat para cargarlo.

Para inspeccionar las métricas, las matrices de confusión y las predicciones erróneas de cada familia, instala `python -m pip install -r requirements-experimentos.txt` y abre `python -m notebook models/clasificador_intenciones.ipynb`. El notebook usa las mismas funciones que el entrenamiento por consola. La búsqueda emplea validación cruzada anidada sobre el Excel de desarrollo. El archivo de 100 preguntas se usa únicamente en la comprobación posterior de este experimento. Ya había sido consultado en iteraciones anteriores.

## Módulos principales

| Ruta | Responsabilidad |
|---|---|
| `src/main.py` | Inicia Gradio. |
| `src/interfaz/interfaz.py` | Gestiona el historial y muestra el diagnóstico. |
| `src/intenciones/dialogo.py` | Conserva el contexto y dirige las consultas al generador. |
| `src/intenciones/pruebaDeteccionDino.py` | Reconoce especies y alias. |
| `src/intenciones/deteccion_intencion.py` | Carga el clasificador y predice la intención. |
| `src/intenciones/generacion.py` | Carga el paquete, selecciona evidencia y genera la respuesta. |
| `models/clasificador_intenciones.py` | Ajusta SVM y Naive Bayes y guarda el ganador por F1 macro. |

## Pendientes para la versión final

- Documentar el etiquetado y las particiones de los datos.
- Evaluar la precisión científica de las respuestas y el manejo de preguntas fuera de dominio.
- Completar la documentación y las métricas del equipo.

## Equipo

Proyecto académico de tres integrantes. Añadir los nombres y las responsabilidades acordadas por el equipo.
