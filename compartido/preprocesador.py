import re
import unicodedata
from pathlib import Path

from nltk.stem import SnowballStemmer

# Stemmer reutilizado de la Práctica 2 
_stemmer = SnowballStemmer("english")

# Ruta por defecto al fichero externo de stopwords
RUTA_STOPWORDS_DEFECTO = Path(__file__).parent / "stopwords_en.txt"


def cargar_stopwords(ruta: str | Path = RUTA_STOPWORDS_DEFECTO) -> set[str]:
    """Carga el fichero externo de palabras vacías (una por línea)."""
    ruta = Path(ruta)
    with ruta.open(encoding="utf-8") as f:
        return {
            linea.strip().lower()
            for linea in f
            if linea.strip() and not linea.startswith("#")
        }


def quitar_tildes(texto: str) -> str:
    """Normaliza caracteres acentuados a su forma sin tilde (ej. á -> a)."""
    normalizado = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in normalizado if not unicodedata.combining(c))


def limpiar_texto(texto: str) -> str:
 
    texto = quitar_tildes(texto.lower()) #minúsculas y quitar tildes

    # Separar palabras unidas por guion o barra 
    texto = re.sub(r"[-/]+", " ", texto)

    # Eliminar símbolos y signos de puntuación (no alfanuméricos)
    texto = re.sub(r"[^a-z0-9\s]", " ", texto)

    # Eliminar números sueltos (similar a un ej Práctica 1)
    texto = re.sub(r"(?<!\S)\d+(?!\S)", " ", texto)

    # quita espacios dobles o saltos de línea
    texto = re.sub(r"\s+", " ", texto).strip()
    return texto


def preprocesar_texto(
    texto: str,
    stopwords: set[str],
    min_len: int = 2,
    usar_stemming: bool = True,
) -> list[str]:
   
    texto_limpio = limpiar_texto(texto)
    if not texto_limpio:
        return []

    tokens = texto_limpio.split(" ")

    # Filtrar stopwords y palabras por debajo de la longitud mínima
    filtrados = [
        tok for tok in tokens
        if len(tok) >= min_len and tok not in stopwords
    ]

    if usar_stemming:
        return [_stemmer.stem(tok) for tok in filtrados]

    return filtrados


if __name__ == "__main__":
    stopwords = cargar_stopwords()

    ejemplos = {
        "doc1": "The formation and early evolution of the Milky Way Galaxy",
        "doc2": (
            "A mammalian H+ channel generated through alternative splicing of the NADPH oxidase homolog NOH-1\n"
            "Voltage-gated proton (H+) channels are found in many human and animal tissues and play an important "
            "role in cellular defense against acidic stress."
        ),
        "doc3": (
            "Cross-species interactions between malaria parasites in humans\n"
            "The dynamics of multiple Plasmodium infections in asymptomatic children living under intense "
            "malaria transmission pressure provide evidence for a density-dependent regulation."
        ),
    }

    for doc_id, contenido in ejemplos.items():
        con_stem = preprocesar_texto(contenido, stopwords, min_len=2, usar_stemming=True)
        sin_stem = preprocesar_texto(contenido, stopwords, min_len=2, usar_stemming=False)
        print(f"\n=== {doc_id} ===")
        print("Con stemming:", con_stem)
        print("Sin stemming:", sin_stem)