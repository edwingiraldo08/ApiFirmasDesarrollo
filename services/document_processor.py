import requests
import logging
from io import BytesIO
import fitz  # PyMuPDF

# Usamos el mismo logger que el resto de la aplicación para mantener la consistencia
logger = logging.getLogger("firma_api_prod")

def download_file(url: str) -> BytesIO:
    """
    Descarga un archivo desde una URL y lo carga en un objeto BytesIO en memoria.

    Args:
        url: La URL pública del archivo a descargar.

    Returns:
        Un objeto BytesIO que contiene los datos binarios del archivo.

    Raises:
        requests.RequestException: Si ocurre un error de red o HTTP.
    """
    try:
        logger.info(f"⬇️ Descargando archivo desde: {url[:80]}...") # Muestra solo los primeros 80 caracteres de la URL
        # Se establece un timeout para evitar que la solicitud se quede colgada indefinidamente
        response = requests.get(url, timeout=45)
        # Lanza una excepción si el código de estado no es 200 (ej. 404 No Encontrado, 403 Prohibido)
        response.raise_for_status()
        logger.info("✅ Archivo descargado exitosamente.")
        return BytesIO(response.content)
    except requests.RequestException as e:
        logger.exception(f"❌ Fallo al descargar el archivo desde {url}. Error: {e}")
        # Relanza la excepción para que el endpoint principal la capture y maneje
        raise

def place_signature_on_pdf(pdf_file: BytesIO, signature_file: BytesIO, coordinates: tuple[int, int]) -> BytesIO:
    """
    Abre un PDF desde un objeto en memoria, estampa una imagen de firma en la primera página
    y devuelve el nuevo PDF como un objeto en memoria.

    Args:
        pdf_file: BytesIO con el contenido del PDF original.
        signature_file: BytesIO con el contenido de la imagen de la firma.
        coordinates: Una tupla (x, y) que define la esquina superior izquierda donde se colocará la firma.

    Returns:
        Un objeto BytesIO que contiene los datos binarios del PDF ya firmado.

    Raises:
        Exception: Si ocurre cualquier error durante la manipulación del PDF.
    """
    try:
        # Abre el documento PDF directamente desde el buffer de memoria
        pdf_document = fitz.open(stream=pdf_file, filetype="pdf")

        # Selecciona la primera página del documento
        page = pdf_document[0]

        # Define el área rectangular para la firma.
        # Comienza en las 'coordinates' y tiene un tamaño fijo de 150x75 puntos.
        # Puedes hacer este tamaño dinámico si lo necesitas.
        signature_rect = fitz.Rect(
            coordinates[0], 
            coordinates[1], 
            coordinates[0] + 150, 
            coordinates[1] + 75
        )

        # Inserta la imagen de la firma en el rectángulo definido
        page.insert_image(signature_rect, stream=signature_file)
        logger.info(f"✍️ Firma estampada en las coordenadas {coordinates}.")

        # Guarda el PDF modificado en un nuevo buffer de memoria
        output_buffer = BytesIO()
        pdf_document.save(output_buffer)
        pdf_document.close()

        # Importante: Mueve el cursor del buffer al inicio para que pueda ser leído
        output_buffer.seek(0)

        logger.info("✅ PDF firmado y guardado en memoria.")
        return output_buffer
    except Exception as e:
        logger.exception(f"❌ Error crítico al estampar la firma en el PDF: {e}")
        # Relanza la excepción para que el endpoint principal la capture
        raise