import re
from compartido.preprocesador import preprocesar_texto

def parsear_consulta(consulta_bruta: str, usar_stemming: bool = True) -> dict:
    """
    Analiza la consulta del usuario y aplica exactamente el mismo preprocesado
    que en la fase de indexación.
    """
    # 1. Extraer frases entre comillas (Opcional +0.5 pts)
    frases_brutas = re.findall(r'"([^"]+)"', consulta_bruta)
    frases_procesadas = [
        preprocesar_texto(f, usar_stemming=usar_stemming) for f in frases_brutas
    ]
    frases_procesadas = [f for f in frases_procesadas if f]

    # Eliminar las frases de la cadena para procesar operadores booleanos restantes
    sin_frases = re.sub(r'"[^"]+"', ' ', consulta_bruta)
    tokens = sin_frases.strip().split()

    terminos_and = []
    terminos_or = []
    terminos_not = []

    modo_actual = "OR"  # Por defecto, términos sueltos funcionan como OR

    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok == "AND":
            # Si había un término previo en OR, lo promovemos a AND
            if terminos_or:
                terminos_and.append(terminos_or.pop())
            modo_actual = "AND"
        elif tok == "OR":
            modo_actual = "OR"
        elif tok == "NOT":
            modo_actual = "NOT"
        else:
            procesados = preprocesar_texto(tok, usar_stemming=usar_stemming)
            for term in procesados:
                if modo_actual == "AND":
                    terminos_and.append(term)
                    modo_actual = "OR"  # Reset tras consumir el operando derecho
                elif modo_actual == "NOT":
                    terminos_not.append(term)
                    modo_actual = "OR"
                else:
                    terminos_or.append(term)
        i += 1

    # Todos los términos positivos (sirven para calcular el vector consulta TF-IDF)
    terminos_positivos = terminos_and + terminos_or + [t for f in frases_procesadas for t in f]

    return {
        "and": terminos_and,
        "or": terminos_or,
        "not": terminos_not,
        "frases_brutas": frases_brutas,
        "frases_procesadas": frases_procesadas,
        "todos_positivos": terminos_positivos
    }