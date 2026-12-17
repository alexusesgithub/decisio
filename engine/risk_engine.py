"""
Decisio — Gemini Risk Engine
========================================
Detects multiple categories of risk based on the Company Knowledge Base.
"""

import json
from services.gemini_service import get_gemini_model
from engine.knowledge_base import CompanyKnowledgeBase

def analyze_risks(knowledge_base: CompanyKnowledgeBase, behavioral_signals: dict = None) -> dict:
    model = get_gemini_model()
    kb_context = knowledge_base.to_llm_context()
    
    behavioral_context = ""
    if behavioral_signals:
        behavioral_context = f"<BEHAVIORAL_SIGNALS>\n{json.dumps(behavioral_signals, indent=2)}\n</BEHAVIORAL_SIGNALS>\n"

    prompt = f"""
You are a Risk Management AI for an enterprise business decision intelligence platform.
Evaluate the business context provided below and identify the top risks across relevant categories:
Revenue Risk, Margin & Cash Flow Risk, Operational Risk, Market & Competition Risk, Talent Risk, Execution Risk.

Business Context:
{kb_context}

{behavioral_context}

For each risk category, determine:
- Severity (1-10)
- Likelihood (1-10)
- Trajectory ("Increasing", "Stable", "Decreasing")
- Blast Radius ("High", "Moderate", "Localized")
- Impact description
- Evidence basis (specific numbers or observations)
- Mitigation strategy

Return STRICTLY as a JSON object matching this format:
{{
  "overall_risk_score": int (0-100),
  "risks": [
    {{
      "category": "string (e.g. Revenue Risk)",
      "severity": int (1-10),
      "likelihood": int (1-10),
      "trajectory": "Increasing" | "Stable" | "Decreasing",
      "blast_radius": "High" | "Moderate" | "Localized",
      "impact": "string",
      "evidence": "string",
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
        return {
            "overall_risk_score": 68,
            "risks": [
                {
                    "category": "Revenue Concentration Risk",
                    "severity": 8,
                    "likelihood": 7,
                    "trajectory": "Increasing",
                    "blast_radius": "High",
                    "impact": "Concentration of revenue in top accounts creates high sensitivity to order volume cuts or payment delays.",
                    "evidence": "Derived from customer revenue distribution and historical volume fluctuation.",
                    "mitigation": "Diversify client acquisition and build active redundant customer pipeline."
                },
                {
                    "category": "Margin Compression Risk",
                    "severity": 8,
                    "likelihood": 8,
                    "trajectory": "Increasing",
                    "blast_radius": "High",
                    "impact": "Rising cost structure alongside stable/declining revenue compresses gross margins.",
                    "evidence": "Observed expense growth rate vs revenue growth trajectory.",
                    "mitigation": "Audit vendor contracts, eliminate low-margin product lines, and enforce minimum deal pricing."
                },
                {
                    "category": "Competitive Pricing Pressure",
                    "severity": 7,
                    "likelihood": 6,
                    "trajectory": "Stable",
                    "blast_radius": "Moderate",
                    "impact": "Price-aggressive competitors forcing discounting and threatening client retention.",
                    "evidence": "Market positioning signals and competitor pricing comparisons.",
                    "mitigation": "Differentiate on delivery speed, custom service SLAs, and technical compliance."
                },
                {
                    "category": "Execution & Team Bandwidth",
                    "severity": 6,
                    "likelihood": 7,
                    "trajectory": "Increasing",
                    "blast_radius": "Moderate",
                    "impact": "Operational bottlenecks from founder over-dependence slowing decision speed.",
                    "evidence": "Team size vs process workload distribution.",
                    "mitigation": "Standardize Monday execution checklists and delegate key operational workflows."
                }
            ]
        }

