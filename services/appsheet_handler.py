import os
import requests
import logging

# Configurar el logger para este módulo
logger = logging.getLogger("firma_api_prod")

# --- Constantes y Claves de API ---
# Leemos las credenciales desde las variables de entorno para mayor seguridad
APPSHEET_API_KEY = os.getenv("APPSHEET_API_KEY")
APP_ID = os.getenv("APP_ID")
BASE_URL_APPSHEET = f"https://api.appsheet.com/api/v2/apps/{APP_ID}"


def obtener_datos_de_firma(row_id: str) -> dict | None:
    """
    Busca en la tabla 'SolicitudesDeFirma' de AppSheet la fila correspondiente al ID proporcionado.

    Args:
        row_id: El ID único de la fila en la tabla 'SolicitudesDeFirma'.

    Returns:
        Un diccionario con todos los datos de la fila si se encuentra, o None si no se encuentra o hay un error.
    """
    if not all([APP_ID, APPSHEET_API_KEY]):
        logger.error("❌ Faltan las variables de entorno APP_ID o APPSHEET_API_KEY.")
        return None

    url = f"{BASE_URL_APPSHEET}/tables/SolicitudesDeFirma/Action"
    headers = {"ApplicationAccessKey": APPSHEET_API_KEY, "Content-Type": "application/json"}
    # El cuerpo (payload) para la acción "Find" de la API de AppSheet
    data = {
        "Action": "Find",
        "Properties": {"Locale": "es-CO"},
        "Rows": [{"ID_Solicitud": row_id}]  # IMPORTANTE: "ID_Solicitud" debe ser el nombre de tu columna clave
    }

    try:
        logger.info(f"📡 Buscando datos de la solicitud de firma: {row_id}")
        response = requests.post(url, headers=headers, json=data, timeout=30)
        response.raise_for_status()  # Lanza un error para códigos de estado 4xx/5xx

        results = response.json()
        if not results:
            logger.warning(f"⚠️ No se encontró ninguna solicitud de firma con el ID: {row_id}")
            return None

        datos_solicitud = results[0]
        logger.info(f"✅ Datos de la solicitud encontrados para {row_id}")
        return datos_solicitud

    except requests.RequestException as e:
        logger.exception(f"❌ Error al conectar con AppSheet para obtener datos de la solicitud: {e}")
        return None


def obtener_firma_de_usuario(email_usuario: str) -> str | None:
    """
    Busca en la tabla 'Usuarios' la firma guardada para un usuario específico.

    Args:
        email_usuario: El email del usuario cuya firma se necesita.

    Returns:
        La URL de la imagen de la firma si se encuentra, o None si no se encuentra o hay un error.
    """
    if not all([APP_ID, APPSHEET_API_KEY]):
        logger.error("❌ Faltan las variables de entorno APP_ID o APPSHEET_API_KEY.")
        return None

    url = f"{BASE_URL_APPSHEET}/tables/Usuarios/Action"
    headers = {"ApplicationAccessKey": APPSHEET_API_KEY, "Content-Type": "application/json"}
    data = {
        "Action": "Find",
        "Properties": {"Locale": "es-CO"},
        "Rows": [{"Email": email_usuario}]  # IMPORTANTE: "Email" debe ser el nombre de tu columna clave en la tabla Usuarios
    }

    try:
        logger.info(f"✍️ Buscando firma guardada para el usuario: {email_usuario}")
        response = requests.post(url, headers=headers, json=data, timeout=30)
        response.raise_for_status()

        results = response.json()
        if not results:
            logger.warning(f"⚠️ No se encontró ningún usuario con el email: {email_usuario}")
            return None

        firma_url = results[0].get("Firma_Guardada") # IMPORTANTE: "Firma_Guardada" debe ser el nombre de tu columna de firma
        if not firma_url:
            logger.warning(f"⚠️ El usuario {email_usuario} no tiene una firma guardada.")
            return None

        logger.info(f"✅ Firma de usuario encontrada.")
        return firma_url

    except requests.RequestException as e:
        logger.exception(f"❌ Error al conectar con AppSheet para obtener la firma del usuario: {e}")
        return None


def actualizar_solicitud_en_appsheet(row_id: str, url_firmada: str, estado: str, error_msg: str = ""):
    """
    Actualiza la fila original en 'SolicitudesDeFirma' con el resultado del proceso.

    Args:
        row_id: El ID de la fila a actualizar.
        url_firmada: La nueva URL del documento ya firmado.
        estado: El nuevo estado del proceso ("Completado" o "Error").
        error_msg: Un mensaje de error opcional para registrar en la tabla.
    """
    if not all([APP_ID, APPSHEET_API_KEY]):
        logger.error("❌ Faltan las variables de entorno APP_ID o APPSHEET_API_KEY para actualizar.")
        return

    url = f"{BASE_URL_APPSHEET}/tables/SolicitudesDeFirma/Action"
    headers = {"ApplicationAccessKey": APPSHEET_API_KEY, "Content-Type": "application/json"}
    # El cuerpo (payload) para la acción "Edit"
    data = {
        "Action": "Edit",
        "Rows": [{
            "ID_Solicitud": row_id,
            "URL_Documento_Firmado": url_firmada,
            "Estado_Firma": estado,
            "Mensaje_Error": error_msg
        }]
    }

    try:
        logger.info(f"📡 Actualizando estado de la solicitud {row_id} a '{estado}'")
        response = requests.post(url, headers=headers, json=data, timeout=30)
        response.raise_for_status()
        logger.info(f"✅ Solicitud {row_id} actualizada exitosamente en AppSheet.")
    except requests.RequestException as e:
        logger.exception(f"❌ Fallo crítico al actualizar la fila en AppSheet: {e}")