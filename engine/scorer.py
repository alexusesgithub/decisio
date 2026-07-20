"""
Decisio — Gemini Diagnosis Engine
=============================================
Replaces the static rule-based RCTMD framework with 
dynamic Gemini-powered diagnostics.
"""

import json
from services.gemini_service import get_gemini_model
from engine.knowledge_base import CompanyKnowledgeBase

def score_business(knowledge_base: CompanyKnowledgeBase, followup_data: dict = None) -> dict:
    """
    Evaluates the company using the RCTMD and PRICE framework via Gemini.
    """
    model = get_gemini_model()
    kb_context = knowledge_base.to_llm_context()
    
    qa_context = ""
    if followup_data:
        qa_context = "<FOLLOW_UP_ANSWERS>\n"
        for q_id, q_data in followup_data.items():
            qa_context += f"Q: {q_data.get('question')}\nA: {q_data.get('answer')}\n\n"
        qa_context += "</FOLLOW_UP_ANSWERS>\n"

    prompt = f"""
You are the Lead AI Business Architect for Decisio.
Analyze the following business context and follow-up answers to diagnose the company's core bottleneck.

{kb_context}

{qa_context}

1. Score the 5 RCTMD dimensions (Revenue, Cost, Team, Market, Decision).
For each, generate a PRICE score (Profit Impact, Risk, Immediacy, Confidence, Effort) from 1-5.
Priority Score = P + R + I + C - E (Max 20).
Also provide a diagnosis, an icon (e.g. bi-graph-up, bi-people), and a color ('success', 'warning', 'danger').
Provide supporting evidence (observation from data).

2. Generate an Action Plan based on the #1 Priority Area.
Includes: immediate actions, monday morning plan, 7-day checklist, 30-day roadmap, 90-day strategy, and what NOT to do.

Respond STRICTLY in this JSON format:
{{
  "scores": {{
    "Revenue": {{"P": int, "R": int, "I": int, "C": int, "E": int, "priority_score": int, "diagnosis": "string", "icon": "string", "color": "string", "evidence": ["string"]}},
    "Cost": {{ ... }},
    "Team": {{ ... }},
    "Market": {{ ... }},
    "Decision": {{ ... }}
  }},
  "top_area": "string",
  "confidence": int,
  "missing_data": ["string"],
  "immediate": ["string", "string"],
  "monday_plan": [
    {{"task": "string", "time": "string", "owner": "string"}}
  ],
  "day7_checklist": [
    {{"day": "Day X", "task": "string"}}
  ],
  "day30_roadmap": [
    {{"week": "Week X", "goal": "string"}}
  ],
  "day90_strategy": [
    {{"month": "Month X", "milestone": "string"}}
  ],
  "metrics": {{
    "expected_roi": "string",
    "business_impact": "string",
    "estimated_effort": "string",
    "priority_level": "string",
    "dependencies": "string"
  }},
  "what_not_todo": ["string", "string"]
}}
"""

    response = model.generate_content(
        prompt,
        generation_config={"response_mime_type": "application/json"}
    )
    
    try:
        result = json.loads(response.text)
        
        # We must add 'ranked' and 'top3' for the templates
        scores = result.get('scores', {})
        ranked = sorted(scores.items(), key=lambda x: x[1].get("priority_score", 0), reverse=True)
        result['ranked'] = ranked
        result['top3'] = ranked[:3]
        
        return result
    except Exception as e:
        print("Error in score_business:", e)
        return {"error": "Failed to generate diagnosis"}
