import os
import re
from compartido.preprocesador import preprocesar_texto

# Códigos ANSI para resaltar en terminal
RESALTE_INICIO = "\033[1;93m"  # Negrita + Amarillo brillante
RESALTE_FIN = "\033[0m"

def generar_snippet(
    ruta_doc: str,
    terminos_consulta: list,
    usar_stemming: bool = True,
    ventana_palabras: int = 13
) -> str:
    """
    Extrae el primer fragmento de texto (entre 10 y 15 palabras) donde aparece
    alguno de los términos buscados y lo resalta.
    """
    try:
        with open(ruta_doc, "r", encoding="utf-8", errors="ignore") as f:
            texto = f.read()
    except FileNotFoundError:
        return "[Documento no disponible en disco]"

    palabras = texto.split()
    if not palabras:
        return "[Documento vacío]"

    set_objetivo = set(terminos_consulta)
    indice_match = -1

    # Localizar la primera palabra del texto cuya forma preprocesada coincida con la consulta
    for idx, palabra in enumerate(palabras):
        tokens_palabra = preprocesar_texto(palabra, usar_stemming=usar_stemming)
        if any(t in set_objetivo for t in tokens_palabra):
            indice_match = idx
            break

    # Si no hubo coincidencia exacta por token (ej. frase), arrancamos desde el principio
    if indice_match == -1:
        inicio = 0
    else:
        mitad = ventana_palabras // 2
        inicio = max(0, indice_match - mitad)

    fin = min(len(palabras), inicio + ventana_palabras)
    # Ajustar inicio si estamos al final del documento para mantener ~10-15 palabras
    if fin - inicio < 10 and inicio > 0:
        inicio = max(0, fin - ventana_palabras)

    fragmento = palabras[inicio:fin]
    fragmento_resaltado = []

    for palabra in fragmento:
        tokens_palabra = preprocesar_texto(palabra, usar_stemming=usar_stemming)
        if any(t in set_objetivo for t in tokens_palabra):
            fragmento_resaltado.append(f"{RESALTE_INICIO}{palabra}{RESALTE_FIN}")
        else:
            fragmento_resaltado.append(palabra)

    prefijo = "... " if inicio > 0 else ""
    sufijo = " ..." if fin < len(palabras) else ""
    return f"{prefijo}{' '.join(fragmento_resaltado)}{sufijo}"