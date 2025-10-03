def pre_process_signature(user_data: dict, request_data: dict) -> dict:
    print(f"   🔧 Pre-procesamiento para {user_data.get('nombre')}")
    
    request_data['x'] = 450
    request_data['y'] = 650
    print(f"   📝 Firma en posición central inferior: (450, 650)")
    
    return request_data

def post_process_signature(user_data: dict, result: dict, additional_data: dict) -> dict:
    print(f"   🔧 Post-procesamiento para {user_data.get('nombre')}")
    
    result['signature_metadata'] = {
        'user_role': 'viewer',
        'auto_approved': True
    }
    
    return result
