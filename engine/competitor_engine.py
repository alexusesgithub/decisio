"""
Decisio — Gemini Competitor Intelligence
====================================================
Uses Gemini to generate real-world insights on competitors.
"""

import json
from services.gemini_service import get_gemini_model
from engine.knowledge_base import CompanyKnowledgeBase

def generate_competitor_analysis(
    competitor_name: str,
    competitor_website: str,
    knowledge_base: CompanyKnowledgeBase
) -> dict:
    model = get_gemini_model()
    kb_context = knowledge_base.to_llm_context()
    
    prompt = f"""
You are a competitive intelligence analyst.
Analyze the following competitor against the provided business context.

Competitor Name: {competitor_name}
Competitor Website: {competitor_website}

Your client's business:
{kb_context}

Provide a deep-dive analysis. You must return your response STRICTLY as a JSON object matching this structure:
{{
  "success": true,
  "overview": {{
    "name": "string",
    "website": "string",
    "industry": "string",
    "type": "string",
    "market_position": "string"
  }},
  "products": ["string"],
  "pricing_strategy": "string",
  "swot": {{
    "strengths": ["string"],
    "weaknesses": ["string"],
    "opportunities": ["string"],
    "threats": ["string"]
  }},
  "digital_presence": {{
    "content_strategy": "string",
    "seo_snapshot": "string",
    "social_media": "string"
  }},
  "customer_reviews": "string",
  "counter_strategies": ["string"],
  "confidence": int,
  "evidence_sources": ["string"]
}}
"""
    try:
        response = model.generate_content(
            prompt,
            generation_config={"response_mime_type": "application/json"}
        )
        return json.loads(response.text)
    except Exception as e:
        print("Error in competitor_engine:", e)
        return {"success": False, "error": str(e)}
