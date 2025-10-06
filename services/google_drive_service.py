# services/google_drive_service.py
import os
import logging
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload
from io import BytesIO

logger = logging.getLogger("firma_api_prod")

SCOPES = ['https://www.googleapis.com/auth/drive']
SERVICE_ACCOUNT_FILE = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")

class GoogleDriveService:
    def __init__(self):
        if not SERVICE_ACCOUNT_FILE:
            raise ValueError("La variable de entorno 'GOOGLE_APPLICATION_CREDENTIALS' no está definida.")
        try:
            creds = service_account.Credentials.from_service_account_file(SERVICE_ACCOUNT_FILE, scopes=SCOPES)
            self.service = build('drive', 'v3', credentials=creds)
            logger.info("✅ Conexión con Google Drive establecida.")
        except Exception as e:
            logger.exception(f"❌ No se pudo conectar a Google Drive. Error: {e}")
            self.service = None

    def _find_folder_id(self, folder_name):
        if not self.service: return None
        try:
            query = f"mimeType='application/vnd.google-apps.folder' and name='{folder_name}' and trashed=false"
            response = self.service.files().list(q=query, spaces='drive', fields='files(id, name)').execute()
            files = response.get('files', [])
            if files:
                logger.info(f"📁 Carpeta de destino encontrada: '{folder_name}' (ID: {files[0].get('id')})")
                return files[0].get('id')
            else:
                logger.warning(f"⚠️ No se encontró la carpeta '{folder_name}'. Verifica el nombre y los permisos.")
                return None
        except Exception as e:
            logger.exception(f"❌ Error buscando la carpeta en Google Drive: {e}")
            return None

    def upload_file(self, file_bytes, filename, folder_name):
        if not self.service:
            raise ConnectionError("El servicio de Google Drive no está disponible.")

        parent_folder_id = self._find_folder_id(folder_name)
        if not parent_folder_id:
            raise FileNotFoundError(f"La carpeta '{folder_name}' no existe en Google Drive.")

        file_metadata = {'name': filename, 'parents': [parent_folder_id]}
        media = MediaIoBaseUpload(BytesIO(file_bytes), mimetype='application/pdf', resumable=True)

        try:
            file = self.service.files().create(body=file_metadata, media_body=media, fields='id, webViewLink').execute()
            logger.info(f"🚀 Archivo '{filename}' subido exitosamente a Google Drive.")
            return file.get('webViewLink')
        except Exception as e:
            logger.exception(f"❌ Error al subir el archivo a Google Drive: {e}")
            raise