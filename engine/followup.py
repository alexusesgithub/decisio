"""
Decisio — Gemini Follow-up Engine
=============================================
Replaces the massive rule-based orchestration engine.
Uses Gemini 2.5 Flash to dynamically generate follow-up questions 
based on the Company Knowledge Base and conversation history.
"""

import json
from services.gemini_service import get_gemini_model
from engine.knowledge_base import CompanyKnowledgeBase

def generate_dynamic_followup(knowledge_base: CompanyKnowledgeBase, past_qa: list) -> dict:
    """
    Prompts Gemini to evaluate current knowledge and generate the next best question.
    past_qa is a list of dicts: [{"q": "...", "a": "..."}]
    """
    model = get_gemini_model()
    
    kb_context = knowledge_base.to_llm_context()
    
    qa_context = ""
    if past_qa:
        qa_context = "<PREVIOUS_Q_AND_A>\n"
        for i, qa in enumerate(past_qa):
            qa_context += f"Q{i+1}: {qa['q']}\nA{i+1}: {qa['a']}\n\n"
        qa_context += "</PREVIOUS_Q_AND_A>\n"

    prompt = f"""
You are the AI engine for Decisio, an expert business consultant.
Your job is to investigate a business to find the root cause of its primary bottleneck.

{kb_context}

{qa_context}

Evaluate the information you have. 
1. What anomalies exist between the financial KPIs and the founder's stated goals?
2. What critical data is missing?
3. Calculate your confidence (0-100) in accurately diagnosing the root cause.
4. If confidence < 90, generate the SINGLE MOST IMPORTANT next question to ask the founder.

Provide the question with a brief explanation of WHY you are asking it, and 2-4 multiple-choice options (with an implicit 'Other' allowed by the UI).

Respond STRICTLY in JSON format:
{{
  "confidence_score": int,
  "anomalies_detected": ["string"],
  "missing_kpis": ["string"],
  "next_question": {{
    "question": "string",
    "why": "string",
    "options": ["string", "string"]
  }}
}}
If confidence is >= 90, you may set "next_question" to null.
"""

    response = model.generate_content(
        prompt,
        generation_config={"response_mime_type": "application/json"}
    )
    
    try:
        result = json.loads(response.text)
        return result
    except Exception as e:
        # Fallback if Gemini fails to return JSON
        return {
            "confidence_score": 0,
            "anomalies_detected": [],
            "missing_kpis": [],
            "next_question": {
                "question": "Could you provide more context about your biggest challenge?",
                "why": "We encountered an error processing your data.",
                "options": ["It's a revenue issue", "It's a cost issue", "It's a team issue"]
            }
        }
