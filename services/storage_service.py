# services/storage_service.py
import os
import logging
from datetime import datetime

logger = logging.getLogger("firma_api_prod")

USE_GOOGLE_DRIVE = os.getenv("USE_GOOGLE_DRIVE", "false").lower() == "true"

class BaseStorageService:
    def upload_to_cloud_storage(self, file_bytes, user_id, radicacion_id):
        raise NotImplementedError

class LocalStorageService(BaseStorageService):
    def upload_to_cloud_storage(self, file_bytes, user_id, radicacion_id):
        logger.warning("Usando almacenamiento local de desarrollo. NO APTO PARA PRODUCCIÓN.")
        return f"local_file_for_{radicacion_id}.pdf"

class GoogleStorageService(BaseStorageService):
    def __init__(self):
        from services.google_drive_service import GoogleDriveService
        self.drive_service = GoogleDriveService()
        self.folder_name = os.getenv("GOOGLE_DRIVE_FOLDER_NAME")
        if not self.folder_name:
            raise ValueError("La variable de entorno 'GOOGLE_DRIVE_FOLDER_NAME' no está definida.")

    def upload_to_cloud_storage(self, file_bytes, user_id, radicacion_id):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"firmado_{radicacion_id}_{user_id}_{timestamp}.pdf"
        return self.drive_service.upload_file(file_bytes, filename, self.folder_name)

# --- Punto de exportación ---
if USE_GOOGLE_DRIVE:
    logger.info("☁️ MODO PRODUCCIÓN: Usando Google Drive para almacenamiento.")
    storage_service = GoogleStorageService()
else:
    storage_service = LocalStorageService()
