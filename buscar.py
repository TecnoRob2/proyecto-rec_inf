import os
from busqueda.cargador_indice import cargar_indice_invertido, cargar_longitudes
from busqueda.analizador_consulta import parsear_consulta
from busqueda.motor_ranking import buscar_y_rankear
from busqueda.formateador_salida import generar_snippet

# Configuración del sistema (puedes mover esto a un config.py)
RUTA_INDICE = "salida_indice/indice_invertido.txt"
RUTA_LONGITUDES = "salida_indice/longitudes_docs.txt"
CARPETA_CORPUS = "corpus"
TOP_N = 5                 # Configurable según el punto 3.6 del enunciado
USAR_STEMMING = True      # Cambiar a False para la comparativa de la memoria (Sección 4)

def main():
    print("Cargando índice invertido y longitudes de documentos en memoria...")
    if not os.path.exists(RUTA_INDICE) or not os.path.exists(RUTA_LONGITUDES):
        print("Error: No se encontraron los ficheros del índice. Ejecuta primero el indexador.")
        return

    indice = cargar_indice_invertido(RUTA_INDICE)
    longitudes = cargar_longitudes(RUTA_LONGITUDES)
    print(f"Sistema listo ({len(indice)} términos indexados en {len(longitudes)} documentos).\n")

    while True:
        consulta = input("Introduce tu consulta (o escribe 'salir' para terminar): ").strip()
        if not consulta:
            continue
        if consulta.lower() in {"salir", "exit", "quit"}:
            print("Cerrando el motor de búsqueda.")
            break

        consulta_parsed = parsear_consulta(consulta, usar_stemming=USAR_STEMMING)
        
        if not consulta_parsed["todos_positivos"]:
            print("La consulta no contiene términos válidos tras aplicar los filtros.\n")
            continue

        resultados = buscar_y_rankear(
            consulta_parsed=consulta_parsed,
            indice=indice,
            longitudes=longitudes,
            carpeta_corpus=CARPETA_CORPUS,
            top_n=TOP_N
        )

        # Criterio 3.6.3: Mensaje si no existen documentos relevantes
        if not resultados:
            print("\nNo se encontraron documentos relevantes para la consulta realizada.\n")
            continue

        print(f"\nMostrando los {len(resultados)} documentos más relevantes:\n" + "-" * 60)
        for posicion, (doc, score) in enumerate(resultados, start=1):
            ruta_doc = os.path.join(CARPETA_CORPUS, doc)
            snippet = generar_snippet(
                ruta_doc=ruta_doc,
                terminos_consulta=consulta_parsed["todos_positivos"],
                usar_stemming=USAR_STEMMING
            )
            print(f"{posicion}. Documento: {doc} | Ranking: {score:.4f}")
            print(f"   Fragmento: {snippet}\n")
        print("-" * 60 + "\n")

if __name__ == "__main__":
    main()