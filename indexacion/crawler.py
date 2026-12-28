import hashlib
import json
import logging
import sys
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urldefrag, urljoin, urlparse
from urllib.request import Request, urlopen

RUTA_INDEX_DEFECTO = Path("index.html")
RUTA_CORPUS_DEFECTO = Path("corpus")
RUTA_SALIDA_DEFECTO = Path("salida-indice")
RUTA_ESTADO_DEFECTO = RUTA_SALIDA_DEFECTO / "estado_crawler.json"
RUTA_LOG_DEFECTO = RUTA_SALIDA_DEFECTO / "crawler.log"

HEADERS = {"User-Agent": "RECINF-Crawler/1.0 (practica universitaria; Recuperacion de la Informacion)"}


def setup_logger(ruta_log: Path = RUTA_LOG_DEFECTO, name: str = "recinf_crawler") -> logging.Logger:
    """Configura el logger (INFO en fichero, WARNING+ en consola) sin duplicar handlers."""
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    ruta_log.parent.mkdir(parents=True, exist_ok=True)
    logger.setLevel(logging.INFO)
    formato = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s", "%H:%M:%S")

    file_handler = logging.FileHandler(ruta_log, encoding="utf-8")
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(formato)

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.WARNING)
    console_handler.setFormatter(formato)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    return logger


class _ExtractorEnlaces(HTMLParser):
    """Extrae los atributos href de todas las etiquetas <a> de un HTML."""

    def __init__(self) -> None:
        super().__init__()
        self.enlaces: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "a":
            for nombre, valor in attrs:
                if nombre.lower() == "href" and valor:
                    self.enlaces.append(valor.strip())


def calcular_hash_bytes(contenido: bytes) -> str:
    return hashlib.sha256(contenido).hexdigest()


def cargar_estado(ruta_estado: Path) -> dict:
    if not ruta_estado.exists():
        return {}
    try:
        return json.loads(ruta_estado.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def guardar_estado(ruta_estado: Path, estado: dict) -> None:
    ruta_estado.parent.mkdir(parents=True, exist_ok=True)
    ruta_estado.write_text(
        json.dumps(estado, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def extraer_enlaces(html: str, url_base: str | None = None) -> list[str]:
    """Extrae enlaces únicos a documentos desde index.html (con o sin extensión .txt)."""
    parser = _ExtractorEnlaces()
    parser.feed(html)

    enlaces_limpios: list[str] = []
    vistos: set[str] = set()

    for href in parser.enlaces:
        if href.startswith(("#", "mailto:", "javascript:")):
            continue

        enlace = urljoin(url_base, href) if url_base else href
        enlace, _ = urldefrag(enlace)
        ruta_url = urlparse(enlace).path

        if not ruta_url or ruta_url.endswith("/"):
            continue

        if enlace not in vistos:
            vistos.add(enlace)
            enlaces_limpios.append(enlace)

    return enlaces_limpios


def obtener_nombre_archivo(enlace: str) -> str:
    ruta = unquote(urlparse(enlace).path)
    return Path(ruta).name


def descargar_documento(url: str, timeout: int = 15) -> tuple[str, bytes]:
    """Descarga un archivo HTTP/HTTPS y devuelve (url_final, contenido)."""
    req = Request(url, headers=HEADERS)
    with urlopen(req, timeout=timeout) as resp:
        url_final, _ = urldefrag(resp.geturl())
        return url_final, resp.read()


def ejecutar_crawler(
    ruta_index: str | Path = RUTA_INDEX_DEFECTO,
    ruta_corpus: str | Path = RUTA_CORPUS_DEFECTO,
    ruta_estado: str | Path = RUTA_ESTADO_DEFECTO,
    ruta_log: str | Path = RUTA_LOG_DEFECTO,
    url_base: str | None = None,
    modo_condicional: bool = True,
    forzar: bool = False,
) -> dict[str, int]:
    """Lee index.html y descarga/copia en corpus/ los documentos que aún no existan."""
    inicio = time.perf_counter()
    ruta_index = Path(ruta_index)
    ruta_corpus = Path(ruta_corpus)
    ruta_estado = Path(ruta_estado)
    logger = setup_logger(Path(ruta_log))

    resumen = {"encontrados": 0, "descargados": 0, "omitidos": 0, "errores": 0}

    if not ruta_index.exists():
        logger.warning(f"No se encontró {ruta_index}. No hay enlaces que procesar.")
        return resumen

    corpus_existia = ruta_corpus.exists() and any(ruta_corpus.iterdir())
    ruta_corpus.mkdir(parents=True, exist_ok=True)

    bytes_html = ruta_index.read_bytes()
    hash_actual = calcular_hash_bytes(bytes_html)
    estado = cargar_estado(ruta_estado)
    hash_anterior = estado.get("hash_index")

    if modo_condicional and not forzar and corpus_existia and hash_actual == hash_anterior:
        msg = "Sin cambios en index.html y corpus/ ya existe. Se omite el crawleo."
        print(f"[CRAWLER] {msg}")
        logger.info(msg)
        return resumen

    if not corpus_existia:
        logger.info("La carpeta corpus/ no existía o estaba vacía. Se inicia descarga.")
    elif hash_actual != hash_anterior:
        logger.info("Se detectaron cambios en index.html. Revisando enlaces...")

    html = bytes_html.decode("utf-8", errors="ignore")
    enlaces = extraer_enlaces(html, url_base=url_base)
    resumen["encontrados"] = len(enlaces)
    print(f"[CRAWLER] Enlaces encontrados en {ruta_index.name}: {len(enlaces)}")

    urls_finales: set[str] = set()

    for enlace in enlaces:
        nombre = obtener_nombre_archivo(enlace)
        destino = ruta_corpus / nombre

        if destino.exists():
            print(f"  [OMITIDO] {nombre} (ya existe en {ruta_corpus})")
            logger.info(f"Omitido (ya existe): {nombre}")
            resumen["omitidos"] += 1
            continue

        esquema = urlparse(enlace).scheme.lower()
        if esquema not in ("http", "https"):
            # Si es una ruta local relativa respecto a la carpeta de index.html
            origen_local = ruta_index.parent / enlace
            if origen_local.exists() and origen_local.is_file():
                destino.write_bytes(origen_local.read_bytes())
                print(f"  [COPIADO] {nombre}")
                logger.info(f"Copiado desde ruta local: {origen_local} -> {destino}")
                resumen["descargados"] += 1
            else:
                logger.warning(f"Enlace relativo/local no encontrado y sin url_base: {enlace}")
                resumen["errores"] += 1
            continue

        try:
            url_final, contenido = descargar_documento(enlace)
            nombre_final = obtener_nombre_archivo(url_final)
            destino_final = ruta_corpus / nombre_final

            if url_final in urls_finales or destino_final.exists():
                print(f"  [OMITIDO] {enlace} -> {nombre_final} (duplicado tras redirección)")
                logger.info(f"Duplicado tras redirección: {enlace} -> {url_final}")
                resumen["omitidos"] += 1
                continue

            urls_finales.add(url_final)
            destino_final.write_bytes(contenido)
            print(f"  [DESCARGADO] {nombre_final}")
            logger.info(f"Descargado: {nombre_final} ({url_final})")
            resumen["descargados"] += 1
        except (HTTPError, URLError, TimeoutError, OSError) as exc:
            logger.error(f"Error al descargar {enlace}: {exc}")
            resumen["errores"] += 1

    duracion = time.perf_counter() - inicio
    guardar_estado(
        ruta_estado,
        {
            "hash_index": hash_actual,
            "ultimo_resumen": resumen,
            "tiempo_s": round(duracion, 2),
        },
    )

    msg_resumen = (
        f"Encontrados: {resumen['encontrados']} | "
        f"Descargados: {resumen['descargados']} | "
        f"Omitidos: {resumen['omitidos']} | "
        f"Errores: {resumen['errores']} | "
        f"Tiempo: {duracion:.2f} s"
    )
    print(f"[CRAWLER] Resumen -> {msg_resumen}")
    logger.info(f"Resumen -> {msg_resumen}")
    return resumen


if __name__ == "__main__":
    ejecutar_crawler(
        url_base="https://raw.githubusercontent.com/andres-munoz/RECINF-Project/refs/heads/main/index.html",
        forzar=True,  # para que no se salte el crawleo por el hash guardado antes
    )