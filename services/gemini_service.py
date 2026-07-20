"""
Decisio — AI Service Layer
=============================
Wraps the Groq API (OpenAI-compatible) to provide LLM capabilities.
Falls back to static mock responses if no API key is configured.
"""

import os
import json
from dotenv import load_dotenv

load_dotenv()

GROK_API_KEY = os.environ.get("GROK_API_KEY") or os.environ.get("GEMINI_API_KEY")


class MockResponse:
    """Mimics the GenerativeAI response object with a .text attribute."""
    def __init__(self, text):
        self.text = text


# ── Real Groq Client ────────────────────────────────────────────────────────

class GroqModel:
    """Wraps the OpenAI SDK pointed at Groq's endpoint."""

    def __init__(self, model_name="llama-3.3-70b-versatile"):
        from openai import OpenAI
        self.client = OpenAI(
            api_key=GROK_API_KEY,
            base_url="https://api.groq.com/openai/v1",
        )
        self.model_name = model_name

    def generate_content(self, prompt, generation_config=None):
        messages = [
            {"role": "system", "content": "You are a helpful AI business consultant. Always respond with valid JSON when the user asks for JSON output. Do not wrap your response in markdown code fences."},
            {"role": "user", "content": prompt},
        ]
        try:
            completion = self.client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                temperature=0.4,
            )
            content = completion.choices[0].message.content.strip()
            # Strip markdown JSON fences if present
            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]
            return MockResponse(content.strip())
        except Exception as e:
            print(f"[Decisio] Groq API error: {e}")
            raise


# ── Fallback Mock Client (no API key) ───────────────────────────────────────

class _FallbackMockModel:
    """Returns static JSON when no API key is available."""

    def __init__(self, model_name="mock"):
        self.model_name = model_name
        self._call_count = 0

    def generate_content(self, prompt, generation_config=None):
        self._call_count += 1
        prompt_lower = prompt.lower()

        # Followup Engine
        if "confidence_score" in prompt_lower and "anomalies_detected" in prompt_lower:
            if self._call_count <= 1:
                data = {
                    "confidence_score": 55,
                    "anomalies_detected": ["Revenue is flat despite increased marketing spend."],
                    "missing_kpis": ["Customer Acquisition Cost (CAC)"],
                    "next_question": {
                        "question": "Do you currently track your Customer Acquisition Cost (CAC)?",
                        "why": "CAC is critical to understanding whether your marketing spend is efficient.",
                        "options": ["Yes, it's under ₹500", "Yes, it's over ₹2,000", "No, we don't track it", "We're setting it up"]
                    }
                }
            else:
                data = {
                    "confidence_score": 95,
                    "anomalies_detected": ["Revenue flat despite marketing increase."],
                    "missing_kpis": [],
                    "next_question": None
                }
            return MockResponse(json.dumps(data))

        # Scorer / Diagnosis Engine
        if "priority score" in prompt_lower or "rctmd" in prompt_lower:
            data = {
                "scores": {
                    "Revenue": {"P": 5, "R": 5, "I": 5, "C": 5, "E": 3, "priority_score": 17, "diagnosis": "Revenue generation is stalled. Core bottleneck identified in lead conversion.", "icon": "bi-graph-up", "color": "danger", "evidence": ["Flat revenue reported"]},
                    "Cost": {"P": 3, "R": 3, "I": 3, "C": 4, "E": 3, "priority_score": 10, "diagnosis": "Costs are stable but could be optimized.", "icon": "bi-cash", "color": "success", "evidence": []},
                    "Team": {"P": 2, "R": 2, "I": 2, "C": 3, "E": 4, "priority_score": 5, "diagnosis": "Team productivity is adequate.", "icon": "bi-people", "color": "success", "evidence": []},
                    "Market": {"P": 4, "R": 4, "I": 4, "C": 3, "E": 3, "priority_score": 12, "diagnosis": "Market competition is increasing.", "icon": "bi-globe", "color": "warning", "evidence": []},
                    "Decision": {"P": 1, "R": 1, "I": 1, "C": 5, "E": 1, "priority_score": 7, "diagnosis": "Decision-making is fast but needs more data.", "icon": "bi-lightning", "color": "success", "evidence": []}
                },
                "top_area": "Revenue",
                "confidence": 88,
                "missing_data": ["Detailed churn metrics"],
                "immediate": ["Audit sales pipeline", "Review pricing tiers"],
                "monday_plan": [
                    {"task": "Analyze bottom 20% of customer base", "time": "9:00 AM", "owner": "Founder"},
                    {"task": "Halt underperforming ad campaigns", "time": "11:00 AM", "owner": "Marketing"}
                ],
                "day7_checklist": [
                    {"day": "Day 1", "task": "Consolidate financial data"},
                    {"day": "Day 3", "task": "Interview top 3 lost deals"}
                ],
                "day30_roadmap": [
                    {"week": "Week 1", "goal": "Implement new CRM tracking"},
                    {"week": "Week 2", "goal": "Launch revised pricing page"}
                ],
                "day90_strategy": [
                    {"month": "Month 1", "milestone": "Stabilize MRR"},
                    {"month": "Month 3", "milestone": "Achieve 15% growth MoM"}
                ],
                "metrics": {
                    "expected_roi": "3x – 5x",
                    "business_impact": "Critical / High",
                    "estimated_effort": "Medium",
                    "priority_level": "Immediate",
                    "dependencies": "Founder Bandwidth"
                },
                "what_not_todo": ["Do not hire more sales reps yet", "Do not run top-of-funnel brand awareness ads"]
            }
            return MockResponse(json.dumps(data))

        # Competitor Engine
        if "competitive intelligence analyst" in prompt_lower:
            data = {
                "success": True,
                "overview": {"name": "Incumbent Enterprise", "website": "incumbent.com", "industry": "Software", "type": "Direct Competitor", "market_position": "Legacy Market Leader"},
                "products": ["Core Enterprise Suite", "Basic Tier"],
                "pricing_strategy": "High upfront costs with 12-month lock-in.",
                "swot": {"strengths": ["Brand recognition", "Large budget"], "weaknesses": ["Slow iteration", "Poor support"], "opportunities": ["Capture unhappy customers"], "threats": ["Could acquire a startup"]},
                "digital_presence": {"content_strategy": "Enterprise whitepapers", "seo_snapshot": "DR 85, ranks #1 for core keywords", "social_media": "Active on LinkedIn"},
                "customer_reviews": "3.8/5 — users complain about the UI.",
                "counter_strategies": ["Position as the fast alternative", "Offer month-to-month billing"],
                "confidence": 92,
                "evidence_sources": ["G2 Reviews", "Public Pricing Page"]
            }
            return MockResponse(json.dumps(data))

        # BI Engine
        if "business intelligence analyst" in prompt_lower or "similar business cases" in prompt_lower:
            data = {
                "success": True,
                "cases": [{"company_type": "B2B SaaS Startup", "problem": "Plateauing growth and high churn.", "solutions": ["Annual upfront contracts", "Fired bottom 20% of clients"], "outcome": "Increased net retention by 14%.", "lessons_learned": "Focus on retention before acquisition.", "similarity_score": 91}],
                "ai_interpretation": {"relevance": "Highly relevant — pricing models affect churn.", "recommended_actions": ["Audit bottom 20% of customers", "Consider 10% price increase"], "expected_outcome": "15-20% margin improvement within 2 quarters.", "confidence": 85}
            }
            return MockResponse(json.dumps(data))

        # Prediction Engine
        if "predictive analytics" in prompt_lower:
            data = {
                "prediction_type": "General Forecast", "insufficient_data": False, "message": "", "missing": [],
                "current_situation": "Business at a critical inflection point.",
                "prediction": "Positive trajectory expected with targeted interventions.",
                "confidence": 78, "supporting_evidence": ["Historical trends", "Industry benchmarks"],
                "key_variables": ["Execution speed", "Market conditions"], "expected_timeline": "90-120 days",
                "best_case": "Significant upside if execution is flawless.",
                "expected_case": "Moderate improvement tracking historical averages.",
                "worst_case": "Continued stagnation.",
                "business_impact": "High impact on enterprise valuation.",
                "recommended_actions": ["Align team KPIs", "Review unit economics"]
            }
            return MockResponse(json.dumps(data))

        # Risk Engine
        if "risk management" in prompt_lower:
            data = {
                "overall_risk_score": 62,
                "risks": [
                    {"category": "Revenue Concentration", "severity": 8, "likelihood": 6, "impact": "Major client loss could devastate cash flow.", "mitigation": "Diversify acquisition channels."},
                    {"category": "Operational Risk", "severity": 5, "likelihood": 8, "impact": "Key-person dependency on founder.", "mitigation": "Document SOPs and hire dedicated AE."}
                ]
            }
            return MockResponse(json.dumps(data))

        return MockResponse("{}")


# ── Public Interface ────────────────────────────────────────────────────────

def get_gemini_model(model_name="llama-3.3-70b-versatile"):
    """
    Returns a model instance. Uses Groq if an API key is available,
    otherwise falls back to a static mock model.
    """
    if GROK_API_KEY:
        try:
            return GroqModel(model_name)
        except Exception as e:
            print(f"[Decisio] Failed to initialize Groq client: {e}")
            return _FallbackMockModel(model_name)
    else:
        print("[Decisio] No API key found — using fallback mock model.")
        return _FallbackMockModel(model_name)
