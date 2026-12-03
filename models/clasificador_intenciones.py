"""Selección reproducible de los dos clasificadores usando solo desarrollo."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import joblib
import pandas as pd
from sklearn.base import clone
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.model_selection import GridSearchCV, StratifiedKFold, cross_val_predict
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.svm import LinearSVC

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR / "src"))
from intenciones.preprocesamiento import limpiar_texto
from intenciones.representacion import raices_de_contenido, texto_con_conceptos, texto_con_raices

RUTA_EXCEL = BASE_DIR / "data" / "prueba.xlsx"
RUTA_MODELO = Path(__file__).with_name("clasificador_intenciones.joblib")
RUTA_ALTERNATIVO = Path(__file__).with_name("clasificador_alternativo.joblib")
SEMILLA = 42


def intenciones(ruta_excel):
    datos = pd.read_excel(ruta_excel, sheet_name="Ejemplos")
    return datos["texto"].map(limpiar_texto), datos["intencion"].str.strip()


def representaciones():
    caracteres = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5))
    palabras = TfidfVectorizer(ngram_range=(1, 2))
    raices = TfidfVectorizer(preprocessor=texto_con_raices, ngram_range=(1, 2))
    conceptos = TfidfVectorizer(preprocessor=texto_con_conceptos, ngram_range=(1, 2))
    return [
        caracteres,
        TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5)),
        palabras,
        raices,
        TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), preprocessor=texto_con_raices),
        FeatureUnion([("raices", raices), ("caracteres", caracteres)]),
        TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), preprocessor=raices_de_contenido),
        TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), max_df=0.30, sublinear_tf=True),
        TfidfVectorizer(analyzer="char", ngram_range=(3, 5)),
        conceptos,
        FeatureUnion([("conceptos", conceptos), ("caracteres", caracteres)]),
    ]


def _modelos():
    return {
        "SVM": (LinearSVC(class_weight="balanced", random_state=0),
                {"clf__C": [0.3, 1, 4], "clf__class_weight": [None, "balanced"]}),
        "Naive Bayes": (MultinomialNB(),
                        {"clf__alpha": [0.01, 0.03, 0.3, 1], "clf__fit_prior": [True, False]}),
    }


def metricas(y, pred):
    return {
        "Accuracy": accuracy_score(y, pred),
        "Precisión macro": precision_score(y, pred, average="macro", zero_division=0),
        "Recall macro": recall_score(y, pred, average="macro", zero_division=0),
        "F1 macro": f1_score(y, pred, average="macro", zero_division=0),
    }


def _pliegues(n):
    return StratifiedKFold(n_splits=n, shuffle=True, random_state=SEMILLA)


def experimentar(X, y):
    """OOF externo para comparar familias. Cada búsqueda interna usa solo su fold."""
    resultados, predicciones, mejores, parametros = {}, {}, {}, {}
    externos = list(_pliegues(5).split(X, y))
    representaciones_tfidf = representaciones()
    with TemporaryDirectory() as cache:
        for nombre, (estimador, rejilla) in _modelos().items():
            base = Pipeline([("tfidf", clone(representaciones_tfidf[0])), ("clf", estimador)],
                            memory=cache)
            busqueda = GridSearchCV(
                base, {"tfidf": representaciones_tfidf, **rejilla},
                scoring="f1_macro", cv=_pliegues(5), n_jobs=1, error_score="raise",
            )
            for etapa, metodo in [("Base", base), ("Ajustado", busqueda)]:
                pred = cross_val_predict(metodo, X, y, cv=externos)
                predicciones[nombre, etapa] = pred
                resultados[nombre, etapa] = metricas(y, pred)
            # El ajuste que se conserva usa todo el conjunto de desarrollo.
            busqueda.fit(X, y)
            # Mantener la referencia si la búsqueda no mejora su validación externa.
            usar_ajuste = resultados[nombre, "Ajustado"]["F1 macro"] > resultados[nombre, "Base"]["F1 macro"]
            modelo = busqueda.best_estimator_ if usar_ajuste else base.fit(X, y)
            modelo.set_params(memory=None)
            modelo.vocabulario_palabras_ = frozenset(TfidfVectorizer().fit(X).vocabulary_)
            mejores[nombre] = modelo
            parametros[nombre] = {
                "mejor_busqueda": busqueda.best_params_,
                "conservado": "Ajustado" if usar_ajuste else "Base",
            }
    tabla = pd.DataFrame(resultados).T.rename_axis(["Familia", "Etapa"])
    ganador = max(mejores, key=lambda n: tabla.loc[n, "F1 macro"].max())
    return tabla, predicciones, mejores, parametros, ganador


def guardar_modelos(modelos, ganador):
    alternativo = next(nombre for nombre in modelos if nombre != ganador)
    joblib.dump(modelos[alternativo], RUTA_ALTERNATIVO, compress=3)
    joblib.dump(modelos[ganador], RUTA_MODELO, compress=3)


def entrenar_clasificador(ruta_excel):
    X, y = intenciones(ruta_excel)
    tabla, _, modelos, parametros, ganador = experimentar(X, y)
    print(tabla.round(4))
    print(f"Mejor configuración por familia: {parametros}")
    print(f"Modelo seleccionado por F1 macro externo: {ganador}")
    guardar_modelos(modelos, ganador)
    return modelos[ganador]


if __name__ == "__main__":
    entrenar_clasificador(RUTA_EXCEL)
