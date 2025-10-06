# users/user1.py
import logging
logger = logging.getLogger("firma_api_prod")

def pre_process_signature(datos_appsheet: dict) -> dict:
    """
    Modifica los datos ANTES de firmar para user1.
    Ejemplo: user1 siempre firma los contratos en una posición específica.
    """
    if "contrato" in datos_appsheet.get("Documento_Original", "").lower():
        logger.info(f"USER1: Contrato detectado. Coordenadas forzadas a (400, 750).")
        datos_appsheet["Coordenadas_Firma"] = "400,750"
    return datos_appsheet

def post_process_signature(resultado: dict) -> dict:
    """
    Modifica el resultado DESPUÉS de firmar para user1.
    Ejemplo: Añadir metadatos.
    """
    logger.info("USER1: Ejecutando post-procesamiento.")
    resultado["metadata_adicional"] = {"procesado_por": "modulo_user1"}
    return resultado