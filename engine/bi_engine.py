"""
Decisio — Gemini Business Intelligence Engine
=========================================================
Searches (simulates) public business knowledge for similar 
companies that faced similar problems, detailing solutions 
used, business outcomes, and lessons learned using Gemini.
"""

import json
from services.gemini_service import get_gemini_model
from engine.knowledge_base import CompanyKnowledgeBase

def search_business_intelligence(
    problem: str, 
    industry: str, 
    company_size: str,
    knowledge_base: CompanyKnowledgeBase
) -> dict:
    model = get_gemini_model()
    kb_context = knowledge_base.to_llm_context()
    
    prompt = f"""
You are a Business Intelligence Analyst.
The client has described their primary problem: "{problem}".
Their industry: "{industry}".
Their size: "{company_size}".

Business Context:
{kb_context}

Search your knowledge base for 2 REAL-WORLD or HIGHLY REALISTIC similar business cases.
For each case, separate the Observed Facts from your AI Interpretation.

Return STRICTLY as a JSON object matching this format:
{{
  "success": true,
  "cases": [
    {{
      "company_type": "string",
      "problem": "string",
      "solutions": ["string", "string"],
      "outcome": "string",
      "lessons_learned": "string",
      "similarity_score": int
    }}
  ],
  "ai_interpretation": {{
    "relevance": "string",
    "recommended_actions": ["string", "string"],
    "expected_outcome": "string",
    "confidence": int
  }}
}}
"""
    try:
        response = model.generate_content(
            prompt,
            generation_config={"response_mime_type": "application/json"}
        )
        return json.loads(response.text)
    except Exception as e:
        print("Error in bi_engine:", e)
        return {"success": False, "error": str(e)}
