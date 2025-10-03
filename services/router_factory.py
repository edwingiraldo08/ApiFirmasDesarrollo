import io
import importlib
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from pydantic import BaseModel, EmailStr
from typing import Optional
import requests

from services.storage_service_dev import StorageService
from services.pdf_processor import PDFProcessor
from services.appsheet_service import AppSheetService

class SignatureRequest(BaseModel):
    user_id: str
    user_name: str
    user_email: EmailStr
    document_url: str
    signature_url: str
    x: int
    y: int
    page_number: int = 0
    width: Optional[int] = None
    height: Optional[int] = None
    document_name: Optional[str] = None

class RouterFactory:
    """Fábrica de Routers Dinámicos por Usuario"""
    
    @staticmethod
    def create_user_router(user_id: str, appsheet_service: AppSheetService) -> APIRouter:
        router = APIRouter(prefix=f"/{user_id}", tags=[f"Usuario: {user_id}"])
        
        storage_service = StorageService()
        pdf_processor = PDFProcessor()
        
        try:
            user_module = importlib.import_module(f"users.{user_id}")
            pre_process = getattr(user_module, "pre_process_signature", None)
            post_process = getattr(user_module, "post_process_signature", None)
        except ImportError:
            print(f"   ⚠️  Módulo users/{user_id}.py no encontrado, usando funciones por defecto")
            pre_process = None
            post_process = None
        
        @router.post("/firmar-pdf")
        async def firmar_pdf(request: SignatureRequest):
            """Firma PDF con imagen de firma desde URLs"""
            
            print(f"\n{'='*70}")
            print(f"📝 Procesando firma para {user_id}")
            print(f"{'='*70}")
            
            user_data = appsheet_service.get_user_data(user_id)
            appsheet_service.register_user_data(user_id, {
                "user_id": user_id,
                "nombre": request.user_name,
                "email": request.user_email
            })
            
            request_dict = request.model_dump()
            
            if pre_process:
                print(f"   🔧 Ejecutando pre-procesamiento...")
                request_dict = pre_process(user_data, request_dict)
                request = SignatureRequest(**request_dict)
            
            pdf_bytes = RouterFactory._download_file(request.document_url)
            signature_bytes = RouterFactory._download_file(request.signature_url)
            
            print(f"   ✍️  Aplicando firma en página {request.page_number} en ({request.x}, {request.y})")
            signed_pdf_bytes = pdf_processor.add_signature_to_pdf(
                pdf_bytes=pdf_bytes,
                signature_bytes=signature_bytes,
                x=request.x,
                y=request.y,
                page_number=request.page_number,
                width=request.width,
                height=request.height
            )
            
            original_filename = request.document_name or "documento.pdf"
            
            print(f"   💾 Guardando PDF firmado...")
            storage_result = storage_service.upload_signed_pdf(
                pdf_bytes=signed_pdf_bytes,
                original_filename=original_filename,
                user_id=user_id,
                document_name=request.document_name
            )
            
            result = {
                "success": True,
                "user_id": user_id,
                "signed_document_url": storage_result["file_url"],
                "file_name": storage_result["file_name"],
                "storage_mode": storage_result["storage_mode"]
            }
            
            if post_process:
                print(f"   🔧 Ejecutando post-procesamiento...")
                result = post_process(user_data, result, request_dict)
            
            print(f"   ✅ Firma completada exitosamente")
            print(f"   📄 URL: {result['signed_document_url']}")
            print(f"{'='*70}\n")
            
            return result
        
        @router.post("/firmar-pdf-test")
        async def firmar_pdf_test(
            pdf_file: UploadFile = File(...),
            signature_file: UploadFile = File(...),
            user_name: str = Form(...),
            user_email: EmailStr = Form(...),
            x: int = Form(...),
            y: int = Form(...),
            page_number: int = Form(0),
            width: Optional[int] = Form(None),
            height: Optional[int] = Form(None)
        ):
            """Firma PDF con archivos subidos directamente (para pruebas)"""
            
            print(f"\n{'='*70}")
            print(f"📝 TEST: Procesando firma para {user_id}")
            print(f"{'='*70}")
            
            user_data = appsheet_service.get_user_data(user_id)
            appsheet_service.register_user_data(user_id, {
                "user_id": user_id,
                "nombre": user_name,
                "email": user_email
            })
            
            pdf_bytes = await pdf_file.read()
            signature_bytes = await signature_file.read()
            
            request_dict = {
                "x": x,
                "y": y,
                "page_number": page_number,
                "document_name": pdf_file.filename
            }
            
            if pre_process:
                print(f"   🔧 Ejecutando pre-procesamiento...")
                request_dict = pre_process(user_data, request_dict)
            
            print(f"   ✍️  Aplicando firma en página {request_dict['page_number']} en ({request_dict['x']}, {request_dict['y']})")
            signed_pdf_bytes = pdf_processor.add_signature_to_pdf(
                pdf_bytes=pdf_bytes,
                signature_bytes=signature_bytes,
                x=request_dict['x'],
                y=request_dict['y'],
                page_number=request_dict['page_number'],
                width=width,
                height=height
            )
            
            print(f"   💾 Guardando PDF firmado...")
            storage_result = storage_service.upload_signed_pdf(
                pdf_bytes=signed_pdf_bytes,
                original_filename=pdf_file.filename,
                user_id=user_id,
                document_name=request_dict.get('document_name')
            )
            
            result = {
                "success": True,
                "user_id": user_id,
                "signed_document_url": storage_result["file_url"],
                "file_name": storage_result["file_name"],
                "storage_mode": storage_result["storage_mode"]
            }
            
            if post_process:
                print(f"   🔧 Ejecutando post-procesamiento...")
                result = post_process(user_data, result, request_dict)
            
            print(f"   ✅ Firma completada exitosamente")
            print(f"   📄 URL: {result['signed_document_url']}")
            print(f"{'='*70}\n")
            
            return result
        
        return router
    
    @staticmethod
    def _download_file(url: str) -> bytes:
        """Descarga archivo desde URL o lo lee del sistema local"""
        
        if url.startswith("file://"):
            file_path = url.replace("file://", "")
            with open(file_path, 'rb') as f:
                return f.read()
        
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        return response.content
