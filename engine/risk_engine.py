"""
Decisio — Gemini Risk Engine
========================================
Detects multiple categories of risk based on the Company Knowledge Base.
"""

import json
from services.gemini_service import get_gemini_model
from engine.knowledge_base import CompanyKnowledgeBase

def analyze_risks(knowledge_base: CompanyKnowledgeBase) -> dict:
    model = get_gemini_model()
    kb_context = knowledge_base.to_llm_context()

    prompt = f"""
You are a Risk Management AI for an enterprise SaaS platform.
Evaluate the business context provided below and identify the top risks across 6 categories:
Revenue Risk, Cash Flow Risk, Operational Risk, Competition Risk, Hiring Risk, Execution Risk.

Business Context:
{kb_context}

For each risk category, determine:
- Severity (1-10)
- Likelihood (1-10)
- Impact description
- Mitigation strategy

Return STRICTLY as a JSON object matching this format:
{{
  "overall_risk_score": int (0-100),
  "risks": [
    {{
      "category": "string (e.g. Revenue Risk)",
      "severity": int (1-10),
      "likelihood": int (1-10),
      "impact": "string",
      "mitigation": "string"
    }}
  ]
}}
"""
    try:
        response = model.generate_content(
            prompt,
            generation_config={"response_mime_type": "application/json"}
        )
        return json.loads(response.text)
    except Exception as e:
        print("Error in risk_engine:", e)
        return {"overall_risk_score": 0, "risks": []}
