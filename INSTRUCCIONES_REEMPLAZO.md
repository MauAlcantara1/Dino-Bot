# Reemplazo de DinoBot para Python 3.14.6 y scikit-learn 1.9.0

Este paquete corrige el problema de instalación del reemplazo anterior. Conserva el entorno que ya tienes: Python 3.14.6 y scikit-learn 1.9.0.

## Aplicar en Windows

1. Detén DinoBot con Ctrl+C.
2. Extrae este ZIP en C:\Users\japon\DinoBot, conservando las carpetas y aceptando reemplazar los archivos. Las carpetas models y src deben quedar directamente dentro de DinoBot.
3. Con el entorno .venv que ya utilizas activado, ejecuta:

```powershell
python -m pip install -r requirements.txt
python src/main.py
```

El nuevo requirements.txt solicita scikit-learn==1.9.0 e incorpora nltk==3.10.4. La instalación anterior que falló no reemplazó tu scikit-learn 1.9.0, según la salida que compartiste.

## Modelo incluido

Se regeneró el clasificador con los 324 ejemplos de desarrollo y la representación seleccionada en el notebook: raíces españolas, TF-IDF de caracteres de 2 a 5 y SVM lineal con C=1. Se fijó random_state=42 para reproducir el entrenamiento.

El archivo se entrenó y guardó con scikit-learn 1.9.0. El conjunto histórico de 100 preguntas se utilizó después para evaluación; no se ajustaron los parámetros para mejorar sus resultados.

Coincide con las predicciones del modelo original en las 424 preguntas comparadas. Las puntuaciones de decisión cambian al regenerarlo; no se afirma que sus coeficientes sean idénticos.

## Archivos

| Archivo | Función |
|---|---|
| models/clasificador_intenciones.joblib | Clasificador guardado con scikit-learn 1.9.0. |
| models/clasificador_intenciones.py | Entrenamiento reproducible de la configuración seleccionada. |
| src/intenciones/representacion.py | Clase VocabularioStem importable fuera de Colab. |
| src/intenciones/deteccion_intencion.py | Cargador compatible con la representación combinada. |
| requirements.txt | Dependencias ajustadas al entorno del usuario. |
| tests/test_carga_clasificador.py | Prueba de carga desde otro proceso y directorio. |
| tests/test_especies_sin_libro.py | Regresiones para Iguanodon y otras especies sin libro. |
| validation/compatibilidad_python314/ | Métricas, versiones y resultados de las pruebas. |

## Verificaciones

- Python 3.14.6, pandas 3.1.1 y scikit-learn 1.9.0: 21/21 pruebas del diálogo, especies sin libro y carga independiente.
- Suite completa con scikit-learn 1.9.0 en Python 3.12: 32/32 pruebas aprobadas, incluida la interfaz y recuperación de fragmentos.
- Predicciones coincidentes en las 424 preguntas comparadas.
- Evaluación histórica: 72/100 aciertos; F1 macro 0,7135.

Las pruebas se realizaron en Linux. El paquete contiene código Python y un modelo para el entorno indicado; no incluye extensiones compiladas propias del proyecto. El usuario ya tiene scikit-learn 1.9.0 instalado en Windows.

Se mantiene la limitación conocida del rechazo de consultas fuera del dominio. Los resultados históricos no sustituyen una evaluación final con preguntas nuevas.

Los archivos se prepararon sobre el commit 98f91c3 (version final). Este ZIP actualiza tu copia local; no publica cambios en GitHub.
