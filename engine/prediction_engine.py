"""
Decisio — Gemini Prediction Engine
==============================================
Generates dynamic business predictions using Gemini based on 
the requested prediction type and Company Knowledge Base.
"""

import json
from services.gemini_service import get_gemini_model
from engine.knowledge_base import CompanyKnowledgeBase

PREDICTION_TYPES = [
    "Revenue Forecast",
    "Profit Forecast",
    "Customer Growth",
    "Customer Churn",
    "Marketing ROI",
    "Operational Risk",
    "Team Productivity",
    "Inventory Demand",
    "Expansion Success",
    "Cash Flow",
    "Market Share",
    "Pricing Impact",
]

def generate_predictions(
    prediction_type: str,
    knowledge_base: CompanyKnowledgeBase
) -> dict:
    model = get_gemini_model()
    kb_context = knowledge_base.to_llm_context()

    prompt = f"""
You are a predictive analytics AI for a business intelligence platform.
Generate a forecast/prediction for "{prediction_type}" based on the following business context:

{kb_context}

If the context completely lacks numerical data related to {prediction_type}, you can set "insufficient_data": true and provide a message.
Otherwise, use industry benchmarks and the provided data to generate a highly realistic prediction.

Return STRICTLY as a JSON object matching this format:
{{
  "prediction_type": "string",
  "insufficient_data": boolean,
  "message": "string (only if insufficient_data is true)",
  "missing": ["string (only if insufficient_data is true)"],
  "current_situation": "string",
  "prediction": "string",
  "confidence": int (0-100),
  "supporting_evidence": ["string", "string"],
  "key_variables": ["string", "string"],
  "expected_timeline": "string",
  "best_case": "string",
  "expected_case": "string",
  "worst_case": "string",
  "business_impact": "string",
  "recommended_actions": ["string", "string"]
}}
"""
    try:
        response = model.generate_content(
            prompt,
            generation_config={"response_mime_type": "application/json"}
        )
        return json.loads(response.text)
    except Exception as e:
        print("Error in prediction_engine:", e)
        return {
            "prediction_type": prediction_type,
            "insufficient_data": True,
            "message": "An error occurred while generating the prediction.",
            "missing": ["System connectivity"]
        }
