import os
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from services.appsheet_service import AppSheetService
from services.router_factory import RouterFactory

load_dotenv()

app = FastAPI(
    title="Sistema de Firma de PDFs",
    description="API para firma digital de documentos PDF con módulos personalizados por usuario",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

print("\n" + "="*70)
print("📄 Sistema de Firma de PDFs - MODO DESARROLLO")
print("="*70)

use_google_drive = os.getenv("USE_GOOGLE_DRIVE", "false").lower() == "true"

if use_google_drive:
    print("☁️  MODO: PRODUCCIÓN (Google Drive)")
    print("   Los PDFs firmados se guardan en Google Drive")
else:
    print("💾 MODO: DESARROLLO (Almacenamiento local)")
    storage_path = os.getenv("STORAGE_PATH", "firmados")
    print(f"   Los PDFs firmados se guardan en: {storage_path}/")
    print("   Para activar Drive: USE_GOOGLE_DRIVE=true")

storage_path = os.getenv("STORAGE_PATH", "firmados")
os.makedirs(storage_path, exist_ok=True)
print(f"📁 Carpeta '{storage_path}' creada")

app.mount("/files", StaticFiles(directory=storage_path), name="files")
print(f"📁 Carpeta '{storage_path}' montada en /files")

appsheet_service = AppSheetService()
configured_users = appsheet_service.get_configured_users()

print(f"👥 Usuarios: {len(configured_users)}")
for user_id in configured_users:
    user_router = RouterFactory.create_user_router(user_id, appsheet_service)
    app.include_router(user_router)
    print(f"   - POST /{user_id}/firmar-pdf")
    print(f"   - POST /{user_id}/firmar-pdf-test")

print("="*70)
base_url = os.getenv("BASE_URL", "http://localhost:8000")
print(f"📚 Documentación: {base_url}/docs")
print("="*70 + "\n")

@app.get("/")
async def root():
    """Endpoint raíz con información del sistema"""
    return {
        "sistema": "API de Firma de PDFs",
        "version": "1.0.0",
        "modo": "DESARROLLO (sin Google Cloud)" if not use_google_drive else "PRODUCCIÓN (Google Drive)",
        "usuarios_configurados": configured_users,
        "storage_path": storage_path,
        "endpoints": {
            "documentacion": f"{base_url}/docs",
            "health": f"{base_url}/health",
            "config": f"{base_url}/config"
        }
    }

@app.get("/health")
async def health():
    """Endpoint de salud del sistema"""
    return {
        "status": "healthy",
        "mode": "production" if use_google_drive else "development",
        "users": len(configured_users),
        "storage": "Google Drive" if use_google_drive else "Local"
    }

@app.get("/config")
async def config():
    """Endpoint de configuración del sistema"""
    return {
        "configured_users": configured_users,
        "storage_mode": "Google Drive" if use_google_drive else "Local",
        "storage_path": storage_path if not use_google_drive else "Google Drive",
        "base_url": base_url,
        "use_google_drive": use_google_drive
    }
