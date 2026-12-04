import pandas as pd
from sklearn.feature_extraction.text import TfidfTransformer, TfidfVectorizer
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline, make_union
from sklearn.svm import LinearSVC
from pathlib import Path
import joblib
import sys

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR / "src"))
from intenciones.preprocesamiento import limpiar_texto
from intenciones.representacion import VocabularioStem

RUTA_EXCEL = BASE_DIR / "data" / "prueba.xlsx"
RUTA_MODELO = Path(__file__).resolve().with_name(
    "clasificador_intenciones.joblib"
)

def intenciones(ruta_excel):
        
    intenciones = pd.read_excel(ruta_excel, sheet_name="Ejemplos")
    x = intenciones["texto"].str.strip().map(limpiar_texto)
    y = intenciones["intencion"].str.strip()
    return x, y

def entrenar_clasificador(ruta_excel):
    X, y = intenciones(ruta_excel)

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=0,
        stratify=y,
    )

    modelo = make_pipeline(
        make_union(
            make_pipeline(VocabularioStem(), TfidfTransformer(sublinear_tf=True)),
            TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True),
        ),
        LinearSVC(C=1.0, random_state=42),
    )
    modelo.fit(X_train, y_train)
    exactitud = modelo.score(X_test, y_test)
    print(f"Accuracy de validacion: {exactitud:.2%}")
    modelo.fit(X, y)
    # La interfaz descarta consultas sin palabras conocidas antes de predecir.
    modelo.vocabulario_palabras_ = frozenset(TfidfVectorizer().fit(X).vocabulary_)
    joblib.dump(modelo, RUTA_MODELO, compress=3)
    return modelo

if __name__ == "__main__":
    entrenar_clasificador(RUTA_EXCEL)
