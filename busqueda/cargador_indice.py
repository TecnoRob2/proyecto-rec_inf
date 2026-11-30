def cargar_indice_invertido(ruta_indice: str) -> dict:
    """
    Lee el fichero del índice invertido.
    Formato esperado por línea: termino -> idf | doc1:peso1 doc2:peso2
    Devuelve: { 'termino': {'idf': float, 'postings': {'doc1': float, ...}} }
    """
    indice = {}
    with open(ruta_indice, "r", encoding="utf-8") as f:
        for linea in f:
            linea = linea.strip()
            if not linea or "->" not in linea:
                continue
            termino, resto = linea.split("->", 1)
            termino = termino.strip()
            idf_str, docs_str = resto.split("|", 1)
            
            postings = {}
            for par in docs_str.strip().split():
                if ":" in par:
                    doc, peso = par.rsplit(":", 1)
                    postings[doc] = float(peso)
                    
            indice[termino] = {
                "idf": float(idf_str.strip()),
                "postings": postings
            }
    return indice


def cargar_longitudes(ruta_longitudes: str) -> dict:
    """
    Lee el fichero con el módulo del vector de cada documento.
    Formato esperado por línea: nombre_doc -> longitud
    Devuelve: { 'nombre_doc': float }
    """
    longitudes = {}
    with open(ruta_longitudes, "r", encoding="utf-8") as f:
        for linea in f:
            linea = linea.strip()
            if not linea or "->" not in linea:
                continue
            doc, modulo = linea.split("->", 1)
            longitudes[doc.strip()] = float(modulo.strip())
    return longitudes