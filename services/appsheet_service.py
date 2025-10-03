import os
from typing import List, Optional, Dict

class AppSheetService:
    """Servicio AppSheet - Modo Desarrollo"""
    
    def __init__(self):
        self.configured_users = os.getenv("CONFIGURED_USERS", "user1,user2,user3").split(",")
        self.user_cache = {}
    
    def get_configured_users(self) -> List[str]:
        return self.configured_users
    
    def register_user_data(self, user_id: str, user_data: Dict):
        self.user_cache[user_id] = user_data
    
    def get_user_data(self, user_id: str) -> Optional[Dict]:
        if user_id in self.user_cache:
            return self.user_cache[user_id]
        
        return {
            "user_id": user_id,
            "nombre": f"Usuario {user_id}",
            "email": f"{user_id}@ejemplo.com",
            "cached": False
        }
