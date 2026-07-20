"""
Decisio — Database Layer (Mock/Bypass Mode)
==============================================
Supabase integration is currently bypassed per user request.
Everything succeeds instantly with mock data to allow UI testing.
"""

def create_user(email: str, password: str, name: str) -> dict:
    return {"success": True, "user_id": "demo-user-1234", "name": name or email.split('@')[0]}

def authenticate_user(email: str, password: str) -> dict:
    return {"success": True, "user_id": "demo-user-1234", "name": email.split('@')[0]}

def save_company(user_id: str, data: dict) -> dict:
    return {"success": True, "company_id": "mock-company-id"}

def get_company(user_id: str) -> dict | None:
    return {"id": "mock-company-id", "company_name": "Mock Company"}

def update_company_kpis(company_id: str, kpis: dict) -> dict:
    return {"success": True}

def save_diagnosis(company_id: str, results: dict) -> dict:
    return {"success": True}

def save_prediction(company_id: str, prediction_type: str, result: dict) -> dict:
    return {"success": True}

def save_competitor_analysis(company_id: str, comp_name: str, comp_url: str, result: dict) -> dict:
    return {"success": True}

def save_bi_search(company_id: str, problem: str, result: dict) -> dict:
    return {"success": True}
