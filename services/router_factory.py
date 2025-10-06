import importlib
import os
import logging
import requests
from fastapi import APIRouter, HTTPException, Body
from pydantic import BaseModel, Field
from fastapi.responses import JSONResponse
from io import BytesIO
import fitz  # PyMuPDF
from datetime import datetime

# Importamos los servicios que necesitamos
from services.storage_service import storage_service

logger = logging.getLogger("firma_api_prod")

# --- Modelo de Entrada ---
# Define la estructura de datos que esperamos recibir de AppSheet.
class SigningRequest(BaseModel):
    row_id: str = Field(..., description="ID de la fila en la tabla 'SolicitudesDeFirma'.")

# --- Funciones de Lógica de Negocio ---
# Estas son funciones de ayuda que el router utilizará.

def _download_file(url: str) -> BytesIO:
    """Descarga un archivo desde una URL y lo devuelve como un objeto en memoria."""
    try:
        response = requests.get(url, timeout=45)
        response.raise_for_status()  # Lanza un error si la solicitud HTTP falla
        return BytesIO(response.content)
    except requests.RequestException as e:
        logger.exception(f"Error descargando el archivo desde {url}: {e}")
        raise

def _place_signature_on_pdf(pdf_file: BytesIO, signature_file: BytesIO, coordinates: tuple[int, int]) -> BytesIO:
    """Coloca una imagen de firma en la primera página de un PDF."""
    try:
        pdf_document = fitz.open(stream=pdf_file, filetype="pdf")
        page = pdf_document[0]  # Trabaja sobre la primera página

        # Define el rectángulo donde se insertará la firma (150x75 puntos de tamaño)
        signature_rect = fitz.Rect(coordinates[0], coordinates[1], coordinates[0] + 150, coordinates[1] + 75)

        # Inserta la imagen de la firma
        page.insert_image(signature_rect, stream=signature_file)

        # Guarda el PDF modificado en un buffer de memoria
        output_buffer = BytesIO()
        pdf_document.save(output_buffer)
        pdf_document.close()
        output_buffer.seek(0)  # Rebobina el buffer al inicio para su lectura
        return output_buffer
    except Exception as e:
        logger.exception(f"Error crítico al estampar la firma en el PDF: {e}")
        raise

def _get_appsheet_data(row_id: str) -> dict:
    """Busca en AppSheet la fila de la solicitud de firma usando el row_id."""
    app_id = os.getenv("APP_ID")
    api_key = os.getenv("APPSHEET_API_KEY")
    url = f"https://api.appsheet.com/api/v2/apps/{app_id}/tables/SolicitudesDeFirma/Action"
    headers = {"ApplicationAccessKey": api_key, "Content-Type": "application/json"}
    data = {"Action": "Find", "Properties": {"Locale": "es-CO"}, "Rows": [{"ID_Solicitud": row_id}]}

    try:
        logger.info(f"📡 Buscando datos de firma para la solicitud: {row_id}")
        response = requests.post(url, headers=headers, json=data, timeout=30)
        response.raise_for_status()
        results = response.json()
        if not results:
            logger.warning(f"⚠️ No se encontró ninguna solicitud con el ID: {row_id}")
            return None
        return results[0]
    except requests.RequestException as e:
        logger.exception(f"❌ Error al conectar con AppSheet para obtener datos: {e}")
        return None

def _update_appsheet_status(row_id: str, url_firmada: str, estado: str, error_msg: str = ""):
    """Actualiza la fila original en AppSheet."""
    app_id = os.getenv("APP_ID")
    api_key = os.getenv("APPSHEET_API_KEY")
    url = f"https://api.appsheet.com/api/v2/apps/{app_id}/tables/SolicitudesDeFirma/Action"
    headers = {"ApplicationAccessKey": api_key, "Content-Type": "application/json"}
    data = {
        "Action": "Edit",
        "Rows": [{"ID_Solicitud": row_id, "URL_Documento_Firmado": url_firmada, "Estado_Firma": estado, "Mensaje_Error": error_msg}]
    }

    try:
        logger.info(f"📡 Actualizando estado de la solicitud {row_id} a '{estado}'")
        response = requests.post(url, headers=headers, json=data, timeout=30)
        response.raise_for_status()
        logger.info(f"✅ Solicitud {row_id} actualizada exitosamente.")
    except requests.RequestException as e:
        logger.exception(f"❌ Error al actualizar la fila en AppSheet: {e}")

# --- La Fábrica de Routers ---
class RouterFactory:
    @staticmethod
    def create_user_router(user_id: str) -> APIRouter:
        router = APIRouter()

        try:
            user_module = importlib.import_module(f"users.{user_id}")
            pre_process = getattr(user_module, "pre_process_signature", lambda data: data)
            post_process = getattr(user_module, "post_process_signature", lambda data: data)
            logger.info(f"✅ Módulo de usuario '{user_id}' cargado exitosamente.")
        except (ImportError, AttributeError):
            logger.warning(f"⚠️ No se encontró o es inválido el módulo para '{user_id}'. Se usará la lógica por defecto.")
            pre_process = lambda data: data
            post_process = lambda data: data

        @router.post("/procesar", tags=[f"Firma - {user_id.capitalize()}"])
        async def firmar_documento_endpoint(payload: SigningRequest):
            """
            Endpoint principal que orquesta todo el proceso de firma para un usuario.
            """
            try:
                # 1. OBTENER DATOS DE APPSHEET
                datos_firma = _get_appsheet_data(payload.row_id)
                if not datos_firma:
                    raise HTTPException(status_code=404, detail=f"No se encontraron datos para la solicitud con ID {payload.row_id}")

                # 2. PRE-PROCESAMIENTO (Lógica específica del usuario)
                logger.info(f"🔧 Ejecutando pre-procesamiento para '{user_id}'...")
                datos_firma = pre_process(datos_firma)

                documento_url = datos_firma.get("Documento_Original")
                firma_url = datos_firma.get("Firma_Guardada") # Asume que la firma está en la tabla de usuario relacionada
                coords_str = datos_firma.get("Coordenadas_Firma", "100,500")

                if not all([documento_url, firma_url]):
                    raise ValueError("La URL del documento o de la firma no se encontraron en los datos de AppSheet.")

                # 3. PROCESAMIENTO CENTRAL (Descarga y Firma)
                documento_bytes = _download_file(documento_url)
                firma_bytes = _download_file(firma_url)
                coords_tuple = tuple(map(int, coords_str.split(',')))

                logger.info("✍️ Estampando la firma en el PDF...")
                pdf_firmado_bytes = _place_signature_on_pdf(documento_bytes, firma_bytes, coords_tuple)

                # 4. ALMACENAMIENTO (Google Drive o Local)
                logger.info(f"☁️ Subiendo el documento firmado para la radicación {payload.row_id}...")
                url_documento_firmado = storage_service.upload_to_cloud_storage(
                    pdf_firmado_bytes.getvalue(), user_id, payload.row_id
                )

                # 5. ACTUALIZAR APPSHEET CON EL RESULTADO
                _update_appsheet_status(payload.row_id, url_documento_firmado, "Completado")

                resultado = {
                    "estado": "ok", 
                    "row_id": payload.row_id, 
                    "url_firmada": url_documento_firmado
                }

                # 6. POST-PROCESAMIENTO (Lógica específica del usuario)
                logger.info(f"🔧 Ejecutando post-procesamiento para '{user_id}'...")
                resultado = post_process(resultado)

                logger.info(f"🎉 Proceso completado para {payload.row_id}")
                return JSONResponse(content=resultado)

            except Exception as e:
                logger.exception(f"❌ Error fatal en el endpoint de '{user_id}' para {payload.row_id}: {e}")
                _update_appsheet_status(payload.row_id, "", "Error", str(e))
                raise HTTPException(status_code=500, detail=str(e))

        return router