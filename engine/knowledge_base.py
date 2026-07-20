"""
Decisio — Company Knowledge Base
============================================
A centralized object that aggregates all business data,
parsed KPIs, historical diagnoses, and uploads to pass to Gemini.
"""

from typing import Dict, Any

class CompanyKnowledgeBase:
    def __init__(self, company_data: Dict[str, Any], kpis: Dict[str, Any] = None):
        self.company_id = company_data.get('id')
        self.profile = {
            "company_name": company_data.get('company_name', ''),
            "industry": company_data.get('industry', ''),
            "revenue_range": company_data.get('revenue_range', ''),
            "team_size": company_data.get('team_size', ''),
            "country": company_data.get('country', ''),
            "business_type": company_data.get('business_type', ''),
            "business_age": company_data.get('business_age', ''),
            "goals": company_data.get('goals', '')
        }
        self.kpis = kpis or {}
        
    def to_dict(self) -> Dict[str, Any]:
        return {
            "business_profile": self.profile,
            "financial_and_operational_kpis": self.kpis
        }
        
    def to_llm_context(self) -> str:
        """Returns a formatted string representing the business context for Gemini prompts."""
        import json
        return f"""
<BUSINESS_PROFILE>
{json.dumps(self.profile, indent=2)}
</BUSINESS_PROFILE>

<EXTRACTED_KPIS>
{json.dumps(self.kpis, indent=2)}
</EXTRACTED_KPIS>
"""
