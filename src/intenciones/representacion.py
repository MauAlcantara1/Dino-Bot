"""Transformación usada por los candidatos TF-IDF con raíces españolas."""
from functools import lru_cache

from nltk.stem.snowball import SpanishStemmer


_stemmer = SpanishStemmer()


@lru_cache(maxsize=8192)
def _raiz(palabra):
    return _stemmer.stem(palabra)


def texto_con_raices(texto):
    return " ".join(_raiz(palabra) for palabra in texto.split())


# Esta variante conserva interrogativos, negaciones y vocabulario temático.
_FUNCIONALES = frozenset("a al de del en por para con su sus se lo le les esta este estos estas esa ese es era eran son".split())


def raices_de_contenido(texto):
    return " ".join(_raiz(palabra) for palabra in texto.split() if palabra not in _FUNCIONALES)


# Léxico fijo del dominio. Un concepto es una característica adicional:
# por ejemplo, "diente" puede aparecer en anatomía y alimentación.
_GRUPOS = {
    "comida": "comer comia comian alimento alimentarse dieta nutrirse presa carnivoro herbivoro omnivoro ingerir consumir",
    "medida": "tamaño longitud altura ancho largo medir magnitud dimension alto grande pequeño enorme",
    "masa": "pesar pesaba peso masa toneladas kilogramos",
    "entorno": "habitat habitar vivir vivia vivian residir ambiente entorno ecosistema paisaje bioma territorio",
    "clima": "clima temperatura humedo arido tropical vegetacion",
    "coleccion": "museo exhibir exhibicion exponer exposicion sala coleccion conservan custodia visitar replica",
    "yacimiento": "yacimiento excavar excavacion aflorar localidad procedencia",
    "conducta": "habito comportamiento conducta costumbre rutina",
    "social": "grupo manada solitario social sociable cooperar agresivo defender atacar",
    "periodo": "epoca periodo jurasico cretacico triasico mesozoico contemporaneo coexistir",
    "estructura": "anatomia anatomico cuerpo corporal craneo brazo mano pata cuerno cresta placa garra diente dentadura cola",
    "marcha": "caminar caminaba caminaban andar marcha desplazarse locomocion moverse mover correr nadar volar",
    "rapidez": "velocidad veloz rapido lentitud lento ritmo",
    "desarrollo": "crecer crecia crecimiento desarrollo madurar madurez juvenil adulto cria eclosion",
    "duracion": "longevidad edad envejecimiento",
    "hallazgo": "descubrir descubrio descubrimiento descubridor identificar identificacion paleontologo expedicion",
    "nombre": "nombrar nombre bautizar denominacion describio descripcion holotipo",
}
_POR_PALABRA = {
    palabra: concepto
    for concepto, palabras in _GRUPOS.items()
    for palabra in palabras.split()
}
_POR_RAIZ = {}
for palabra, concepto in _POR_PALABRA.items():
    raiz = _raiz(palabra)
    if _POR_RAIZ.setdefault(raiz, concepto) != concepto:
        # «mano» y «manada» pueden compartir raíz y designan cosas distintas.
        _POR_RAIZ[raiz] = None


def texto_con_conceptos(texto):
    palabras = [p for p in texto.split() if p not in _FUNCIONALES]
    raices = [_raiz(p) for p in palabras]
    conceptos = []
    for palabra, raiz in zip(palabras, raices):
        concepto = _POR_PALABRA.get(palabra, _POR_RAIZ.get(raiz))
        if concepto:
            conceptos.append("tema" + concepto)
    return " ".join(raices + conceptos)
