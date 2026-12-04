# Dataset supervisado de DinoBot v3

Los diez archivos JSONL contienen 1,400 preguntas y respuestas en español, fundamentadas únicamente en los capítulos de los diez libros Word adjuntos. Cada registro identifica dinosaurio, intención, partición, familia semántica y evidencia. Los Word no se modificaron.

## Cantidades y particiones

| Dinosaurio | Total | Train | Validation | Test | Grupos | Fragmentos |
|---|---:|---:|---:|---:|---:|---:|
| Allosaurus | 140 | 100 | 20 | 20 | 59 | 55 |
| Ankylosaurus | 140 | 100 | 20 | 20 | 55 | 55 |
| Brachiosaurus | 140 | 100 | 20 | 20 | 56 | 56 |
| Diplodocus | 140 | 100 | 20 | 20 | 53 | 53 |
| Parasaurolophus | 140 | 100 | 20 | 20 | 53 | 52 |
| Spinosaurus | 140 | 100 | 20 | 20 | 59 | 58 |
| Stegosaurus | 140 | 100 | 20 | 20 | 58 | 58 |
| Triceratops | 140 | 100 | 20 | 20 | 58 | 58 |
| Tyrannosaurus rex | 140 | 100 | 20 | 20 | 62 | 58 |
| Velociraptor | 140 | 100 | 20 | 20 | 55 | 54 |
| **Total** | **1,400** | **1,000** | **200** | **200** | **568** | **557** |

Cada intención tiene 14 ejemplos por dinosaurio: 10 train, 2 validation y 2 test. En el conjunto completo hay 140 ejemplos por intención: 100 train, 20 validation y 20 test.

Las intenciones son `consultar_alimentacion`, `consultar_tamano`, `consultar_habitat`, `consultar_ubicacion_actual`, `consultar_habitos`, `consultar_epoca`, `consultar_anatomia`, `consultar_locomocion`, `consultar_crecimiento` y `consultar_descubrimiento`.

## Dificultad y tipo de pregunta

| Dificultad | Ejemplos |
|---|---:|
| basica | 498 |
| intermedia | 854 |
| avanzada | 48 |

| Tipo | Ejemplos |
|---|---:|
| general | 319 |
| cientifica | 468 |
| explicativa | 236 |
| incertidumbre | 198 |
| correccion | 179 |

En los diez ejemplos train de cada intención se mantuvo la distribución 3 generales, 3 científicas, 2 explicativas, 1 de incertidumbre y 1 de corrección. La dificultad se asignó según la tarea: recordar un dato, explicar una relación o interpretar métodos y evidencias. No se impuso una proporción de dificultad que el prompt no solicitaba.

## Trazabilidad y prevención de fugas

Se utilizaron los 557 fragmentos codificados de los diez libros. Los códigos se interpretan dentro de cada dinosaurio: por ejemplo, ALIM-01 de Allosaurus no es el mismo fragmento que ALIM-01 de Triceratops. `Validacion_DinoBot_pares_v3.json` incluye la lista exacta por libro e intención.

Hay 568 grupos semánticos. Ningún grupo cruza particiones. Como medida conservadora adicional, ningún fragmento de un mismo libro se utiliza en particiones distintas. Las preguntas de una misma familia pueden exigir tareas diferentes, como reconocer un hallazgo, explicar su interpretación o corregir una conclusión que no permite.

Los capítulos pueden tratar temas relacionados con hechos distintos. La evaluación utiliza el corpus documental compartido y mide respuestas a preguntas nuevas; no demuestra generalización a conocimientos ausentes de los libros.

## Incertidumbres científicas representadas

| Dinosaurio | Ejemplos de incertidumbre conservada |
|---|---|
| Allosaurus | Canibalismo probable, proporción de carroñeo, causa de muerte de Big Al, A. anax y velocidad real. |
| Ankylosaurus | Comparaciones con Zuul y Borealopelta, función de la maza, disposición de armadura, crecimiento y reproducción propios de la especie. |
| Brachiosaurus | Identificación del juvenil SMA 0009 y cráneo USNM 5730, altura máxima, masas de modelos diferentes y vida social. |
| Diplodocus | Reconstrucción de D. hallorum, identificación de cráneos, espinas dérmicas, longevidad individual y cola no supersónica. |
| Parasaurolophus | Sonido experimental frente a llamada real, funciones de cresta, vida social, crecimiento y causas de desaparición. |
| Spinosaurus | Debate de buceo y flotación, neotipo propuesto, dieta no exclusivamente piscívora y diferencias entre S. aegyptiacus y S. mirabilis. |
| Stegosaurus | Función principal de placas, velocidad y golpes de cola, edad de Sophie y distinción entre género y Stegosauria. |
| Triceratops | Identidad de atacantes, agrupaciones frente a manadas permanentes, edad histológica y relación con Torosaurus. |
| Tyrannosaurus rex | Depredación frente a captura exitosa, plumaje, labios reconstruidos, crecimiento frente a esperanza de vida y Nanotyrannus. |
| Velociraptor | Asignación del cúbito con inserciones de plumas y de V. osmolskae, actividad nocturna, edades geológicas discrepantes y caza cooperativa. |

También se conservan los límites de exhibición pública verificada, las diferencias entre fósil, molde, réplica y montaje compuesto, y la distinción entre hallazgos de la especie y comparaciones con sus parientes.

## Validación y limitaciones

Se comprobaron mediante código: JSON y UTF-8, esquema exacto, 1,400 ID únicos, 1,400 preguntas únicas tras normalización, conteos por dinosaurio/intención/partición, tipos de entrenamiento, grupos sin cruces, existencia y capítulo de cada evidencia, y cobertura de todos los fragmentos. Se revisaron respuestas y citas durante la redacción; comprobar los códigos automáticamente no demuestra por sí solo la sustentación semántica.

Las respuestas tienen entre 2 y 31 palabras. El tokenizador de mT5 no estuvo disponible; **no se verificó el límite de 128 tokens**. La longitud en palabras no sustituye esa medición.

No se adjuntó un conjunto independiente de preguntas de diagnóstico, por lo que no pudo comprobarse su exclusión ni la de sus paráfrasis. Las afirmaciones y fechas se conservaron según los documentos: no se contrastaron con fuentes externas ni se actualizaron las ubicaciones de exhibiciones. La validez científica del dataset queda limitada por la de los libros de origen.

## Contenido del paquete

Diez archivos `DinoBot_[DINOSAURIO]_pares_v3.jsonl`, este resumen y `Validacion_DinoBot_pares_v3.json`. Los JSONL contienen exclusivamente un objeto JSON por línea, sin encabezados ni comentarios. No se incluye código de entrenamiento.
