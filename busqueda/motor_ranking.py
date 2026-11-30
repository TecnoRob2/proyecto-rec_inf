import math
import os
from collections import Counter

def verificar_frase_en_documento(ruta_doc: str, frase_bruta: str) -> bool:
    """Comprueba si la frase exacta aparece en el texto original del documento."""
    try:
        with open(ruta_doc, "r", encoding="utf-8", errors="ignore") as f:
            contenido = f.read().lower()
        return frase_bruta.lower() in contenido
    except FileNotFoundError:
        return False


def buscar_y_rankear(
    consulta_parsed: dict,
    indice: dict,
    longitudes: dict,
    carpeta_corpus: str,
    top_n: int = 10
) -> list:
    """
    Recupera documentos relevantes según operadores booleanos/frases
    y los ordena por similitud del coseno.
    """
    todos_docs = set(longitudes.keys())
    candidatos = None

    # 1. Filtrado AND (intersección)
    for term in consulta_parsed["and"]:
        docs_term = set(indice.get(term, {}).get("postings", {}).keys())
        candidatos = docs_term if candidatos is None else (candidatos & docs_term)

    # 2. Filtrado Frases (deben contener todos los términos y la frase exacta)
    for frase_bruta, frase_terms in zip(
        consulta_parsed["frases_brutas"], consulta_parsed["frases_procesadas"]
    ):
        docs_frase = None
        for term in frase_terms:
            docs_t = set(indice.get(term, {}).get("postings", {}).keys())
            docs_frase = docs_t if docs_frase is None else (docs_frase & docs_t)
        
        docs_frase = docs_frase or set()
        docs_frase_exacta = {
            doc for doc in docs_frase
            if verificar_frase_en_documento(os.path.join(carpeta_corpus, doc), frase_bruta)
        }
        candidatos = docs_frase_exacta if candidatos is None else (candidatos & docs_frase_exacta)

    # 3. Filtrado OR (unión)
    if consulta_parsed["or"]:
        docs_or = set()
        for term in consulta_parsed["or"]:
            docs_or |= set(indice.get(term, {}).get("postings", {}).keys())
        
        if candidatos is None:
            candidatos = docs_or
        else:
            # Si había AND/Frases y además términos OR, restringimos o unimos según convenga;
            # En consultas mixtas tipo "(A AND B) OR C" o "A AND B C", se intersecta si hay AND:
            candidatos = candidatos & docs_or if docs_or else set()

    if not candidatos:
        return []

    # 4. Filtrado NOT (exclusión)
    for term in consulta_parsed["not"]:
        docs_not = set(indice.get(term, {}).get("postings", {}).keys())
        candidatos -= docs_not

    if not candidatos:
        return []

    # 5. Cálculo de pesos de la consulta (TF-IDF) y norma del vector consulta
    tf_consulta = Counter(consulta_parsed["todos_positivos"])
    pesos_q = {}
    suma_cuadrados_q = 0.0

    for term, tf in tf_consulta.items():
        if term in indice:
            w_iq = tf * indice[term]["idf"]
            pesos_q[term] = w_iq
            suma_cuadrados_q += w_iq ** 2

    norma_q = math.sqrt(suma_cuadrados_q)
    if norma_q == 0:
        return []

    # 6. Cálculo de Similitud del Coseno para cada candidato
    resultados = []
    for doc in candidatos:
        norma_d = longitudes.get(doc, 0.0)
        if norma_d == 0:
            continue

        producto_escalar = 0.0
        for term, w_iq in pesos_q.items():
            w_id = indice[term]["postings"].get(doc, 0.0)
            producto_escalar += w_id * w_iq

        similitud = producto_escalar / (norma_d * norma_q)
        if similitud > 0:
            resultados.append((doc, similitud))

    # Ordenar de mayor a menor relevancia y devolver los top_n
    resultados.sort(key=lambda x: x[1], reverse=True)
    return resultados[:top_n]