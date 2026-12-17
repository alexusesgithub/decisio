"""
Decision Clarity AI — Company Knowledge Base
============================================
A centralized object that aggregates all business data,
intake answers, parsed KPIs, historical diagnoses, and uploads to pass to LLM engines.
"""

from typing import Dict, Any
import json


class CompanyKnowledgeBase:
    def __init__(self, company_data: Dict[str, Any] = None, kpis: Dict[str, Any] = None):
        company_data = company_data or {}
        self.company_id = company_data.get('id', '')
        self.profile = {
            "company_name": company_data.get('company_name') or company_data.get('business_name', 'Unnamed Company'),
            "industry": company_data.get('industry', 'General SME'),
            "revenue_range": company_data.get('revenue_range', 'Unspecified'),
            "revenue_status": company_data.get('revenue_status', 'Stable'),
            "team_size": company_data.get('team_size', 'Unspecified'),
            "country": company_data.get('country', 'India'),
            "business_type": company_data.get('business_type', 'B2B'),
            "business_age": company_data.get('business_age', 'Unspecified'),
            "goals": company_data.get('goals', ''),
            "products_services": company_data.get('products_services', ''),
            "ideal_customer": company_data.get('ideal_customer', ''),
            "biggest_problem": company_data.get('biggest_problem') or company_data.get('biggest_challenge', ''),
            "recent_change": company_data.get('recent_change') or company_data.get('recent_decisions', ''),
            "decision_needed": company_data.get('decision_needed') or company_data.get('decision_block', ''),
            "success_outcome": company_data.get('success_outcome', '')
        }
        # Filter out empty string entries for clean prompt representation
        self.profile = {k: v for k, v in self.profile.items() if v}
        self.kpis = kpis or {}
        
    def to_dict(self) -> Dict[str, Any]:
        return {
            "business_profile": self.profile,
            "financial_and_operational_kpis": self.kpis
        }
        
    def to_llm_context(self) -> str:
        """Returns a formatted string representing the business context for AI prompts."""
        kpi_display = self.kpis if self.kpis else {
            "status": "No external spreadsheet uploaded. Grounded on intake responses and operational signals."
        }
        return f"""
<BUSINESS_PROFILE>
{json.dumps(self.profile, indent=2)}
</BUSINESS_PROFILE>

<EXTRACTED_KPIS>
{json.dumps(kpi_display, indent=2)}
</EXTRACTED_KPIS>
"""
