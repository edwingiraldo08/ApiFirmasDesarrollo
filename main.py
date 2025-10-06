from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Request
import os
import logging
from services.router_factory import RouterFactory
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from io import BytesIO
from services.document_processor import place_signature_on_pdf, download_file

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger("firma_api_prod")

app = FastAPI(
    title="API de Firma de Documentos (Producción)",
    version="3.0.0"
)

logger.info("🚀 Iniciando API en Modo Producción...")
os.makedirs("firmados", exist_ok=True)
app.mount("/firmados", StaticFiles(directory="firmados"), name="firmados")
configured_users_str = os.getenv("CONFIGURED_USERS", "user1")
configured_users = [user.strip() for user in configured_users_str.split(',')]

for user_id in configured_users:
    if user_id:
        user_router = RouterFactory.create_user_router(user_id)
        app.include_router(user_router, prefix=f"/firmas/{user_id}")
        logger.info(f"✔️ Endpoint de producción creado: /firmas/{user_id}/procesar")

@app.get("/", tags=["Root"])
def read_root():
    google_drive_enabled = os.getenv("USE_GOOGLE_DRIVE", "false").lower() == "true"
    storage_mode = "PRODUCCIÓN (Google Drive)" if google_drive_enabled else "DESARROLLO (sin Google Cloud)"
    return {
        "message": "Sistema de Firma de PDFs - API en ejecución.",
        "modo": storage_mode,
        "usuarios_configurados": configured_users
    }


@app.get("/config", tags=["Config"])
def get_config():
    google_drive_enabled = os.getenv("USE_GOOGLE_DRIVE", "false").lower() == "true"
    mode = "PRODUCCIÓN (Google Drive)" if google_drive_enabled else "DESARROLLO (sin Google Cloud)"
    return {
        "modo": mode,
        "storage_path": "firmados",
        "google_drive_enabled": google_drive_enabled,
    }


class SignPdfRequest(BaseModel):
    user_id: str | None = None
    user_name: str | None = None
    user_email: str | None = None
    document_url: str
    signature_url: str
    x: int
    y: int
    page_number: int = 0
    document_name: str | None = None


def _load_bytes_from_url(url: str) -> BytesIO:
    if url.startswith("file://"):
        local_path = url[len("file://"):]
        with open(local_path, "rb") as f:
            return BytesIO(f.read())
    # Fallback a descarga HTTP(s)
    return download_file(url)


def _save_signed_pdf(buffer: BytesIO, request: Request, user_id: str, document_name: str | None) -> str:
    safe_user = user_id.strip().replace(" ", "_")
    os.makedirs(os.path.join("firmados", safe_user), exist_ok=True)
    timestamp = os.getenv("SIGN_TS_OVERRIDE") or __import__("datetime").datetime.now().strftime("%Y%m%d_%H%M%S")
    base_name = document_name or f"signed_{safe_user}_{timestamp}.pdf"
    base_name = base_name.replace(" ", "_")
    file_rel_path = os.path.join("firmados", safe_user, base_name)
    with open(file_rel_path, "wb") as f:
        f.write(buffer.getvalue())
    # Construye URL absoluta para que requests.get funcione
    base_url = str(request.base_url).rstrip("/")
    return f"{base_url}/firmados/{safe_user}/{base_name}"


@app.post("/{user_id}/firmar-pdf", tags=["Dev"], summary="Firma un PDF desde URLs (dev)")
async def sign_pdf_from_urls(user_id: str, request: Request, payload: SignPdfRequest):
    try:
        pdf_bytes = _load_bytes_from_url(payload.document_url)
        sig_bytes = _load_bytes_from_url(payload.signature_url)
        signed_pdf = place_signature_on_pdf(pdf_bytes, sig_bytes, (payload.x, payload.y))
        signed_url = _save_signed_pdf(signed_pdf, request, user_id, payload.document_name)
        return {
            "success": True,
            "user_id": user_id,
            "signed_document_url": signed_url,
        }
    except Exception as e:
        logger.exception("Error firmando PDF desde URLs: %s", e)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/{user_id}/firmar-pdf-test", tags=["Dev"], summary="Firma un PDF subiendo archivos (dev)")
async def sign_pdf_with_upload(
    user_id: str,
    request: Request,
    pdf_file: UploadFile = File(...),
    signature_file: UploadFile = File(...),
    user_name: str | None = Form(None),
    user_email: str | None = Form(None),
    x: int = Form(100),
    y: int = Form(500),
    page_number: int = Form(0),
):
    try:
        pdf_bytes = BytesIO(await pdf_file.read())
        sig_bytes = BytesIO(await signature_file.read())
        signed_pdf = place_signature_on_pdf(pdf_bytes, sig_bytes, (x, y))
        signed_url = _save_signed_pdf(signed_pdf, request, user_id, pdf_file.filename or None)
        return {
            "success": True,
            "user_id": user_id,
            "signed_document_url": signed_url,
        }
    except Exception as e:
        logger.exception("Error firmando PDF con archivos subidos: %s", e)
        raise HTTPException(status_code=500, detail=str(e))