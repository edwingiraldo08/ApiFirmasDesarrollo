import os
import re
from datetime import datetime
from pathlib import Path
from typing import Optional

class StorageService:
    """Servicio de Almacenamiento Local - Modo Desarrollo"""
    
    def __init__(self):
        self.storage_path = os.getenv("STORAGE_PATH", "firmados")
        self.base_url = os.getenv("BASE_URL", "http://localhost:8000")
        os.makedirs(self.storage_path, exist_ok=True)
        print(f"📁 Carpeta '{self.storage_path}' creada")
    
    def upload_signed_pdf(
        self,
        pdf_bytes: bytes,
        original_filename: str,
        user_id: str,
        document_name: Optional[str] = None
    ) -> dict:
        """Guarda PDF firmado localmente y retorna URL de acceso"""
        
        clean_original = self._clean_filename(original_filename)
        base_name = Path(clean_original).stem
        
        doc_folder = self._clean_filename(document_name) if document_name else base_name
        
        user_folder = os.path.join(self.storage_path, user_id, doc_folder)
        os.makedirs(user_folder, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        new_filename = f"{base_name}_firmagestor_{timestamp}.pdf"
        
        file_path = os.path.join(user_folder, new_filename)
        
        with open(file_path, 'wb') as f:
            f.write(pdf_bytes)
        
        relative_path = os.path.join(user_id, doc_folder, new_filename)
        file_url = f"{self.base_url}/files/{relative_path}"
        
        return {
            "success": True,
            "file_id": file_path,
            "file_url": file_url,
            "file_name": new_filename,
            "storage_mode": "local"
        }
    
    def _clean_filename(self, filename: str) -> str:
        """Limpia nombre de archivo para uso seguro"""
        filename = re.sub(r'[^\w\s.-]', '', filename)
        filename = re.sub(r'\s+', '_', filename)
        return filename[:100]
