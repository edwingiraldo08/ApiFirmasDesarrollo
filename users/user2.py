def pre_process_signature(user_data: dict, request_data: dict) -> dict:
    print(f"   🔧 Pre-procesamiento para {user_data.get('nombre')}")
    
    request_data['x'] = 50
    request_data['y'] = 50
    print(f"   📝 Firma en esquina superior: (50, 50)")
    
    return request_data

def post_process_signature(user_data: dict, result: dict, additional_data: dict) -> dict:
    print(f"   🔧 Post-procesamiento para {user_data.get('nombre')}")
    
    result['signature_metadata'] = {
        'user_role': 'editor',
        'requires_approval': True
    }
    
    return result
