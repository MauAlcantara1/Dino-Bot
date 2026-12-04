import re
from rapidfuzz import fuzz
from unicodedata import normalize, combining


ALIAS = {
    "Tyrannosaurus rex": (
        "tyrannosaurus rex",
        "tyrannosaurus",
        "tyranosaurus rex",
        "tyranosaurus",
        "tiranosaurus rex",
        "tiranosaurus",
        "tiranosaurio rex",
        "tiranosaurio",
        "tyranosaurio",
        "tiranosaurius",
        "tirannosaurio",
        "tirano saurio",
        "t-rex",
        "t rex",
        "trex",
        "t reks",
        "treks",
        "t rexx",
        "rex",
        "tiranosaurio reks"
    ),

    "Triceratops": (
        "triceratops",
        "triceratop",
        "triseratops",
        "triseratop",
        "trizeratops",
        "trizeratop",
        "triceraptos",
        "tricerapto",
        "triceratopses",
        "tricerato",
        "triceratopo",
        "tricertops",
        "el de tres cuernos",
        "el de los tres cuernos",
        "el dinosaurio de tres cuernos",
        "el dinosaurio con tres cuernos",
        "el dino de tres cuernos",
        "el que tiene tres cuernos"
    ),

    "Stegosaurus": (
        "stegosaurus",
        "stegosaurio",
        "estegosaurio",
        "estegosaurus",
        "estegosauro",
        "stegosauro",
        "stegosaur",
        "estegosaur",
        "estegozauro",
        "estegoz aurio",
        "stegosauros",
        "estegosauros",
        "stego",
        "estego",
        "el de las placas",
        "el dinosaurio de las placas",
        "el de las placas en la espalda",
        "el dinosaurio con placas en la espalda"
    ),

    "Brachiosaurus": (
        "brachiosaurus",
        "brachiosaurio",
        "brachiosauro",
        "braquiosaurio",
        "braquiosaurus",
        "braquiosauro",
        "brachiosaur",
        "braquiosaur",
        "brakiosaurio",
        "brakiosaurus",
        "brachiosauros",
        "braquiosauros",
        "brachiosarus",
        "brachiosaurius",
        "braquiosario",
        "brachio",
        "braquio",
        "el de cuello largo"
    ),

    "Ankylosaurus": (
        "ankylosaurus",
        "ankylosaurio",
        "ankylosauro",
        "ankilosaurio",
        "ankilosaurus",
        "anquilosaurio",
        "anquilosaurus",
        "anquilosauro",
        "ankilosauro",
        "ankylosaur",
        "anquilosaur",
        "anquilosaudio",
        "ankilosauros",
        "anquilosario",
        "anky",
        "anki",
        "el del mazo",
        "el de la maza",
        "el de la cola con maza",
        "el dinosaurio con maza en la cola",
        "el dinosaurio con un mazo en la cola",
        "el de la cola con un mazo"
    ),

    "Velociraptor": (
        "velociraptor",
        "velocirraptor",
        "velosiraptor",
        "velosirraptor",
        "veloziraptor",
        "velozirraptor",
        "velocirator",
        "velociraptro",
        "velocirapto",
        "velosirapto",
        "velociraptorr",
        "velociraptores",
        "velocirraptores",
        "velosiraptores",
        "velociraptor mongoliensis",
        "veloci raptor",
        "veloci",
        "raptor",
        "raptores"
    ),

    "Spinosaurus": (
        "spinosaurus",
        "spinosaurio",
        "espinosaurio",
        "espinosaurus",
        "espinosaur",
        "spinosaur",
        "espinosauro",
        "spinosauro",
        "espinosauros",
        "spinosauros",
        "espino saurio",
        "espinozaurio",
        "spinozaurio",
        "spinosaurius",
        "espinosario",
        "spino",
        "espino",
        "el de la vela dorsal",
        "el dinosaurio con vela dorsal",
        "el dinosaurio con una vela en la espalda",
        "el de la vela en la espalda"
    ),

    "Parasaurolophus": (
        "parasaurolophus",
        "parasaurolofo",
        "parasaurolofos",
        "parasaurolophos",
        "parasaurolofus",
        "parasaurolopus",
        "parasaurolopuhs",
        "parasaurolufus",
        "parasaurolo",
        "parasaurolopo",
        "parasaulophus",
        "parasaur olophus",
        "parasauro",
        "el de la cresta larga",
        "el de la cresta tubular",
        "el dinosaurio con cresta tubular",
        "el dinosaurio con cresta hacia atras"
    ),

    "Diplodocus": (
        "diplodocus",
        "diplodoco",
        "diplodok",
        "diplodokus",
        "diplodokos",
        "diplodocuses",
        "diplodocos",
        "diploducus",
        "diploducos",
        "diploodocus",
        "diplodocuz",
        "diplodocus carnegii",
        "diplo docus",
        "diplo",
        "el de la cola muy larga",
        "el dinosaurio de la cola muy larga"
    ),

    "Allosaurus": (
        "allosaurus",
        "alosaurus",
        "alosaurio",
        "allosaurio",
        "allosauro",
        "alosauro",
        "allosautus",
        "allosaur",
        "alosaur",
        "alozaurio",
        "allozaurio",
        "alosauros",
        "allosauros",
        "allosarus",
        "alosario",
        "allo saurio",
        "allosaurus fragilis",
        "allo"
    )
}

ALIAS_SIN_LIBRO = {
    "Iguanodon": (
        "iguanodon", "iguanodonte"
    ),
    "Carnotaurus": (
        "carnotaurus", "carnotauro"
    ),
    "Giganotosaurus": (
        "giganotosaurus", "giganotosaurio"
    ),
    "Carcharodontosaurus": (
        "carcharodontosaurus", "carcarodontosaurio"
    ),
    "Utahraptor": (
        "utahraptor", "utaraptor"
    ),
    "Deinonychus": (
        "deinonychus", "deinonico"
    ),
    "Dilophosaurus": (
        "dilophosaurus", "dilofosaurio"
    ),
    "Ceratosaurus": (
        "ceratosaurus", "ceratosaurio"
    ),
    "Megalosaurus": (
        "megalosaurus", "megalosaurio"
    ),
    "Albertosaurus": (
        "albertosaurus", "albertosaurio"
    ),
    "Tarbosaurus": (
        "tarbosaurus", "tarbosaurio"
    ),
    "Daspletosaurus": (
        "daspletosaurus", "daspletosaurio"
    ),
    "Gorgosaurus": (
        "gorgosaurus", "gorgosaurio"
    ),
    "Baryonyx": (
        "baryonyx", "barionix"
    ),
    "Suchomimus": (
        "suchomimus", "sucomimo"
    ),
    "Acrocanthosaurus": (
        "acrocanthosaurus", "acrocanthosaurio",
        "acro咧canthosaurio"
    ),
    "Mapusaurus": (
        "mapusaurus", "mapusaurio"
    ),
    "Compsognathus": (
        "compsognathus", "compsognato"
    ),
    "Oviraptor": (
        "oviraptor", "ovirraptor"
    ),
    "Microraptor": (
        "microraptor", "microrraptor"
    ),
    "Therizinosaurus": (
        "therizinosaurus", "terizinosaurio"
    ),
    "Gallimimus": (
        "gallimimus", "galimimo"
    ),
    "Ornithomimus": (
        "ornithomimus", "ornitomimo"
    ),
    "Pachycephalosaurus": (
        "pachycephalosaurus", "paquicefalosaurio"
    ),
    "Styracosaurus": (
        "styracosaurus", "estiracosaurio"
    ),
    "Protoceratops": (
        "protoceratops", "protoceratop"
    ),
    "Centrosaurus": (
        "centrosaurus", "centrosaurio"
    ),
    "Torosaurus": (
        "torosaurus", "torosaurio"
    ),
    "Psittacosaurus": (
        "psittacosaurus", "psitacosaurio"
    ),
    "Edmontosaurus": (
        "edmontosaurus", "edmontosaurio"
    ),
    "Corythosaurus": (
        "corythosaurus", "coritosaurio"
    ),
    "Maiasaura": (
        "maiasaura", "mayasaura"
    ),
    "Lambeosaurus": (
        "lambeosaurus", "lambeosaurio"
    ),
    "Apatosaurus": (
        "apatosaurus", "apatosaurio"
    ),
    "Brontosaurus": (
        "brontosaurus", "brontosaurio"
    ),
    "Argentinosaurus": (
        "argentinosaurus", "argentinosaurio"
    ),
    "Patagotitan": (
        "patagotitan",
        "patagotitan mayorum"
    ),
    "Dreadnoughtus": (
        "dreadnoughtus", "dreadnotus"
    ),
    "Mamenchisaurus": (
        "mamenchisaurus", "mamenquisaurio"
    ),
    "Euoplocephalus": (
        "euoplocephalus", "euoplocefalo"
    )
}

ALIAS_RECONOCIMIENTO = {
    **ALIAS,
    **ALIAS_SIN_LIBRO
}

def _normalizar(texto):
    return "".join(c for c in normalize("NFKD", texto.lower()) if not combining(c))

def extraer_multiples_dinosaurios(oracion):
    tokens = list(re.finditer(r"[^\W_]+", oracion, re.UNICODE))
    palabras = [_normalizar(t.group()) for t in tokens]
    aliases = sorted(
        [
            (a.split(), especie)
            for especie, nombres in ALIAS_RECONOCIMIENTO.items()
            for a in nombres
        ],
        key=lambda x: -len(x[0]),
    )
    encontrados, intervalos = [], []
    i = 0
    while i < len(tokens):
        coincidencia = next(((a, e) for a, e in aliases if palabras[i:i+len(a)] == a), None)
        if coincidencia:
            a, especie = coincidencia
            n = len(a)
        else:
            candidato = palabras[i]
            puntuaciones = sorted(
                [(max((fuzz.ratio(candidato, a[0]) for a, e in aliases
                       if e == especie and len(a) == 1 and len(a[0]) >= 7), default=0), especie)
                 for especie in ALIAS], reverse=True)
            if len(candidato) < 7 or puntuaciones[0][0] < 88 or puntuaciones[0][0] - puntuaciones[1][0] < 8:
                i += 1
                continue
            especie = puntuaciones[0][1]
            n = 1
        if especie not in encontrados:
            encontrados.append(especie)
        inicio = i
        if i > 0 and palabras[i-1] in {"el", "la", "los", "las", "un", "una"}:
            inicio -= 1
        intervalos.append((tokens[inicio].start(), tokens[i+n-1].end()))
        i += n
    if not encontrados:
        return oracion.strip(), []
    limpio = oracion
    for inicio, fin in reversed(intervalos):
        limpio = limpio[:inicio] + " " + limpio[fin:]
    limpio = re.sub(r"\s+", " ", limpio).strip()
    limpio = re.sub(r"\s+([?!.:,;])", r"\1", limpio)
    return limpio, encontrados

def actualizar_memoria(dinos_detectados, memoria):
    actuales, anteriores = memoria
    if dinos_detectados:
        return list(dinos_detectados), list(actuales)
    return list(actuales), list(anteriores)
