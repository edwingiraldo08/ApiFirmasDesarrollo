import os
import requests
import time

# --- Configuración de la Prueba ---
# Obtiene la URL base de los Secrets de Replit.
# ¡Asegúrate de que la variable BASE_URL esté configurada en tus Secrets!
BASE_URL = os.getenv("BASE_URL")
if not BASE_URL:
    raise ValueError("La variable de entorno 'BASE_URL' no está configurada en los Secrets de Replit.")

# Usuarios que se van a probar (deben coincidir con tus CONFIGURED_USERS)
USERS_TO_TEST = ["user1", "user2", "user3"]

# Nombres de los archivos locales de prueba
TEST_PDF_PATH = "test.pdf"
TEST_SIGNATURE_PATH = "firma_test.png"

# --- Clases para Colores en la Consola ---
class bcolors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'

# --- Funciones de Ayuda para Pruebas ---
def print_header(message):
    print(f"\n{bcolors.HEADER}{'='*50}\n{message}\n{'='*50}{bcolors.ENDC}")

def run_test(test_name, func, *args, **kwargs):
    """Ejecuta una función de prueba y muestra el resultado."""
    print(f"{bcolors.OKBLUE}▶️  Ejecutando Test: {test_name}...{bcolors.ENDC}", end="")
    try:
        result = func(*args, **kwargs)
        if result:
            print(f" {bcolors.OKGREEN}✅ PASSED{bcolors.ENDC}")
            return True
        else:
            print(f" {bcolors.FAIL}❌ FAILED{bcolors.ENDC}")
            return False
    except Exception as e:
        print(f" {bcolors.FAIL}❌ FAILED (Error: {e}){bcolors.ENDC}")
        return False

# --- Definición de las Pruebas ---

def test_api_is_running():
    """Prueba 1: Verifica que la API está en línea y responde."""
    response = requests.get(BASE_URL)
    assert response.status_code == 200
    assert "Sistema de Firma de PDFs" in response.json()["message"]
    return True

def test_config_endpoint():
    """Prueba 2: Verifica que el modo de configuración sea 'DESARROLLO'."""
    response = requests.get(f"{BASE_URL}/config")
    data = response.json()
    assert response.status_code == 200
    assert data["modo"] == "DESARROLLO (sin Google Cloud)"
    assert data["storage_path"] == "firmados"
    assert not data["google_drive_enabled"]
    return True

def test_file_upload_and_sign():
    """Prueba 3: Prueba el endpoint de carga local para un usuario."""
    user_id = "user1"
    url = f"{BASE_URL}/{user_id}/firmar-pdf-test"

    with open(TEST_PDF_PATH, "rb") as pdf_file, open(TEST_SIGNATURE_PATH, "rb") as sig_file:
        files = {
            "pdf_file": (TEST_PDF_PATH, pdf_file, "application/pdf"),
            "signature_file": (TEST_SIGNATURE_PATH, sig_file, "image/png"),
        }
        # Datos adicionales que se envían en el formulario
        payload = {
            "user_name": "Test User",
            "user_email": "test@example.com",
            "x": 400, "y": 700, "page_number": 0
        }
        response = requests.post(url, files=files, data=payload)

    data = response.json()
    assert response.status_code == 200
    assert data["success"] is True
    assert data["user_id"] == user_id
    assert "signed_document_url" in data
    # Verifica que la URL del documento firmado sea accesible
    signed_doc_response = requests.get(data["signed_document_url"])
    assert signed_doc_response.status_code == 200
    return True

def test_appsheet_simulation_for_all_users():
    """Prueba 4: Simula la llamada de AppSheet para cada usuario configurado."""
    all_passed = True
    for user in USERS_TO_TEST:
        print(f"\n   {bcolors.OKCYAN}Simulando para el usuario: {user}{bcolors.ENDC}")
        url = f"{BASE_URL}/{user}/firmar-pdf"

        # Este payload simula el JSON que enviaría el webhook de AppSheet
        payload = {
            "user_id": user,
            "user_name": f"Usuario de AppSheet {user}",
            "user_email": f"{user}@appsheet.com",
            "document_url": f"file://{TEST_PDF_PATH}", # Usamos file:// para simular una URL local
            "signature_url": f"file://{TEST_SIGNATURE_PATH}",
            "x": 100,
            "y": 200,
            "page_number": 0,
            "document_name": "contrato_anual.pdf" if user == "user1" else "reporte_mensual.pdf"
        }

        response = requests.post(url, json=payload)
        data = response.json()

        # Verificamos los resultados
        assert response.status_code == 200
        assert data["success"] is True
        assert data["user_id"] == user
        assert f"{user}" in data["signed_document_url"]
        print(f"   {bcolors.OKGREEN}-> Simulación para {user} exitosa.{bcolors.ENDC}")

    return all_passed


# --- Ejecutor Principal de la Suite de Pruebas ---
def main():
    print_header("INICIANDO SUITE DE PRUEBAS AUTOMATIZADAS")

    # Espera a que el servidor de Replit inicie
    print("Esperando 3 segundos a que el servidor inicie...")
    time.sleep(3)

    results = []
    results.append(run_test("API está en línea", test_api_is_running))
    results.append(run_test("Endpoint de Configuración", test_config_endpoint))
    results.append(run_test("Firma con Carga de Archivos (Swagger)", test_file_upload_and_sign))
    results.append(run_test("Simulación de Webhook de AppSheet", test_appsheet_simulation_for_all_users))

    print_header("RESULTADOS FINALES DE LA SUITE DE PRUEBAS")

    passed_count = sum(results)
    total_count = len(results)

    if passed_count == total_count:
        print(f"{bcolors.OKGREEN}{bcolors.BOLD}✅ ¡ÉXITO! Todas las {total_count} pruebas pasaron.{bcolors.ENDC}")
    else:
        print(f"{bcolors.FAIL}{bcolors.BOLD}❌ FALLO: {total_count - passed_count} de {total_count} pruebas fallaron.{bcolors.ENDC}")

    print(f"{bcolors.HEADER}{'='*50}{bcolors.ENDC}")


if __name__ == "__main__":
    main()