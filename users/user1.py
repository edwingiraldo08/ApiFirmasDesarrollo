def pre_process_signature(user_data: dict, request_data: dict) -> dict:
    print(f"   🔧 Pre-procesamiento para {user_data.get('nombre')}")
    
    document_name = request_data.get('document_name', '').lower()
    
    if 'contrato' in document_name:
        request_data['x'] = 400
        request_data['y'] = 700
        print(f"   📝 Contrato detectado: firma en (400, 700)")
    
    return request_data

def post_process_signature(user_data: dict, result: dict, additional_data: dict) -> dict:
    print(f"   🔧 Post-procesamiento para {user_data.get('nombre')}")
    
    result['signature_metadata'] = {
        'user_role': 'admin',
        'processed_by': 'user1_module'
    }
    
    return result
