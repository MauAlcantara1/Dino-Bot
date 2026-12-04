"""Transformador importable para el clasificador entrenado en el notebook."""
import re
import unicodedata
from collections import Counter

from nltk.stem.snowball import SnowballStemmer
from scipy.sparse import csr_matrix
from sklearn.base import BaseEstimator, TransformerMixin


_stemmer = SnowballStemmer("spanish")


def normalizar(texto):
    texto = unicodedata.normalize("NFKD", texto.lower())
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return re.sub(r"[^a-zñ0-9 ]", " ", texto)


def tokenizar_stem(texto):
    return [_stemmer.stem(palabra) for palabra in normalizar(texto).split()]


class VocabularioStem(BaseEstimator, TransformerMixin):
    """Cuenta las raíces españolas usando el vocabulario aprendido al entrenar."""

    def __init__(self, frecuencia_minima=1):
        self.frecuencia_minima = frecuencia_minima

    def fit(self, X, y=None):
        self.conteo_ = Counter()
        for texto in X:
            self.conteo_.update(tokenizar_stem(texto))
        self.vocabulario_ = [r for r, n in self.conteo_.most_common() if n >= self.frecuencia_minima]
        self.indice_ = {raiz: i for i, raiz in enumerate(self.vocabulario_)}
        return self

    def transform(self, X):
        filas, columnas, valores = [], [], []
        for fila, texto in enumerate(X):
            for raiz, n in Counter(tokenizar_stem(texto)).items():
                if raiz in self.indice_:
                    filas.append(fila)
                    columnas.append(self.indice_[raiz])
                    valores.append(n)
        return csr_matrix((valores, (filas, columnas)), shape=(len(X), len(self.indice_)), dtype=float)
