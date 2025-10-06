from fastapi import FastAPI
import os
import logging
from services.router_factory import RouterFactory

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger("firma_api_prod")

app = FastAPI(
    title="API de Firma de Documentos (Producción)",
    version="3.0.0"
)

logger.info("🚀 Iniciando API en Modo Producción...")
configured_users_str = os.getenv("CONFIGURED_USERS", "user1")
configured_users = [user.strip() for user in configured_users_str.split(',')]

for user_id in configured_users:
    if user_id:
        user_router = RouterFactory.create_user_router(user_id)
        app.include_router(user_router, prefix=f"/firmas/{user_id}")
        logger.info(f"✔️ Endpoint de producción creado: /firmas/{user_id}/procesar")

@app.get("/", tags=["Root"])
def read_root():
    storage_mode = "Producción (Google Drive)" if os.getenv("USE_GOOGLE_DRIVE", "false").lower() == "true" else "Desarrollo"
    return {
        "message": "API de Firma de Documentos está activa.",
        "modo": storage_mode,
        "usuarios_configurados": configured_users
    }