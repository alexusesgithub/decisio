"""
Decisio — AI Service Layer
=============================
Wraps a local Ollama model (preferred — no API key required) or the Groq API
(OpenAI-compatible) to provide LLM capabilities. Falls back to static mock
responses only if neither backend is reachable.
"""

import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()

# GROQ_API_KEY is the documented name; GROK_API_KEY / GEMINI_API_KEY are accepted for older .env files.
GROK_API_KEY = os.environ.get("GROQ_API_KEY") or os.environ.get("GROK_API_KEY") or os.environ.get("GEMINI_API_KEY")
GROQ_MODEL = os.environ.get("DECISIO_GROQ_MODEL", "llama-3.3-70b-versatile")

# Note: intentionally NOT named OLLAMA_HOST — Ollama itself uses that variable
# for its own server bind address (e.g. "0.0.0.0"), which would collide here.
OLLAMA_HOST = os.environ.get("DECISIO_OLLAMA_URL", "http://localhost:11434").rstrip("/")
OLLAMA_MODEL = os.environ.get("DECISIO_OLLAMA_MODEL", "qwen2.5:3b")


class MockResponse:
    """Mimics the GenerativeAI response object with a .text attribute."""
    def __init__(self, text):
        self.text = text


# ── Real Groq Client ────────────────────────────────────────────────────────

class GroqModel:
    """Wraps the OpenAI SDK pointed at Groq's endpoint."""

    def __init__(self, model_name=None):
        from openai import OpenAI
        self.client = OpenAI(
            api_key=GROK_API_KEY,
            base_url="https://api.groq.com/openai/v1",
        )
        self.model_name = model_name or GROQ_MODEL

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
            print(f"[Decisio] Groq API error: {e}. Falling back to deterministic model.")
            return _FallbackMockModel().generate_content(prompt, generation_config)


# ── Local Ollama Client (preferred — free, no API key needed) ───────────────

_OLLAMA_STATUS = {"checked": False, "available": False}


def _ollama_available() -> bool:
    """Pings the local Ollama server once per process and caches the result."""
    if _OLLAMA_STATUS["checked"]:
        return _OLLAMA_STATUS["available"]
    try:
        resp = requests.get(f"{OLLAMA_HOST}/api/tags", timeout=2)
        _OLLAMA_STATUS["available"] = resp.status_code == 200
    except requests.RequestException:
        _OLLAMA_STATUS["available"] = False
    _OLLAMA_STATUS["checked"] = True
    return _OLLAMA_STATUS["available"]


class OllamaModel:
    """Talks to a local Ollama server (e.g. qwen2.5:3b) via its chat API."""

    def __init__(self, model_name=None):
        self.model_name = model_name or OLLAMA_MODEL

    def generate_content(self, prompt, generation_config=None):
        generation_config = generation_config or {}
        wants_json = generation_config.get("response_mime_type") == "application/json"

        system_content = "You are a helpful AI business consultant."
        if wants_json:
            system_content += (
                " Always respond with valid JSON only — no prose, no markdown code "
                "fences, no explanation before or after the JSON object."
            )
        else:
            system_content += (
                " Respond in clear, natural prose (not JSON, not a code block)."
            )

        payload = {
            "model": self.model_name,
            "messages": [
                {"role": "system", "content": system_content},
                {"role": "user", "content": prompt},
            ],
            "stream": False,
            "options": {"temperature": generation_config.get("temperature", 0.4)},
        }
        if wants_json:
            payload["format"] = "json"

        try:
            resp = requests.post(f"{OLLAMA_HOST}/api/chat", json=payload, timeout=180)
            resp.raise_for_status()
            content = resp.json().get("message", {}).get("content", "").strip()
            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]
            return MockResponse(content.strip())
        except Exception as e:
            print(f"[Decisio] Ollama error: {e}. Falling back to deterministic model.")
            return _FallbackMockModel().generate_content(prompt, generation_config)


# ── Fallback Mock Client (no API key) ───────────────────────────────────────

class _FallbackMockModel:
    is_mock = True  # callers that need real language output should not rely on this model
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
                    "Revenue": {"P": 5, "R": 5, "I": 5, "C": 5, "E": 2, "priority_score": 18, "diagnosis": "Revenue generation is stalled. Core bottleneck identified in lead conversion and pricing realization.", "icon": "bi-graph-up", "color": "danger", "evidence": ["Flat revenue reported despite stable production", "Top customer volume contracted"]},
                    "Cost": {"P": 3, "R": 3, "I": 3, "C": 4, "E": 2, "priority_score": 11, "diagnosis": "Costs are relatively stable but fixed overhead requires volume absorption.", "icon": "bi-cash-stack", "color": "warning", "evidence": ["Fixed costs remained constant while revenue dipped"]},
                    "Team": {"P": 2, "R": 2, "I": 2, "C": 3, "E": 4, "priority_score": 5, "diagnosis": "Team productivity is adequate but sales engineering capacity is constrained.", "icon": "bi-people", "color": "success", "evidence": ["Sales headcount frozen"]},
                    "Market": {"P": 4, "R": 4, "I": 4, "C": 3, "E": 3, "priority_score": 12, "diagnosis": "Market competition is intensifying from low-cost import alternatives.", "icon": "bi-globe", "color": "warning", "evidence": ["Competitor price undercutting"]},
                    "Decision": {"P": 4, "R": 4, "I": 5, "C": 4, "E": 2, "priority_score": 15, "diagnosis": "Strategic hesitation on premium differentiation vs price matching.", "icon": "bi-lightning-charge", "color": "danger", "evidence": ["3-month delay in pricing decision"]}
                },
                "top_area": "Revenue",
                "confidence": 88,
                "missing_data": ["Detailed customer churn cohort metrics", "Unit economics per SKU tier"],
                "action_plan": {
                    "immediate": ["Audit sales pipeline and interview top 3 lost deal contacts."],
                    "monday_plan": [
                        {
                            "action": "Analyze customer concentration and audit accounts generating bottom 20% margin.",
                            "reason": "Top 3 accounts drive 78% of revenue; margin leakage in low-tier accounts compounds risk.",
                            "expected_outcome": "Immediate identification of unprofitable accounts to renegotiate or phase out.",
                            "priority": "Immediate",
                            "time": "9:00 AM",
                            "owner": "Founder & Finance"
                        },
                        {
                            "action": "Halt generic untargeted discounting and freeze unapproved price concessions.",
                            "reason": "Recent 15% discount failed to retain volume and eroded gross margins.",
                            "expected_outcome": "Stops immediate gross margin compression.",
                            "priority": "High",
                            "time": "11:30 AM",
                            "owner": "Sales Lead"
                        }
                    ],
                    "weekly_plan": [
                        {
                            "action": "Launch targeted outreach to Tier-1 OEM prospects leveraging IATF 16949 certification.",
                            "reason": "Certification is an unexploited competitive moat against low-cost import suppliers.",
                            "expected_outcome": "3 new qualified Tier-1 OEM RFP discussions.",
                            "priority": "High",
                            "week": "Week 1 - Week 2",
                            "milestone": "3 Tier-1 RFPs Submitted"
                        },
                        {
                            "action": "Implement payment term renegotiation (moving terms from 60 days to 30/45 days).",
                            "reason": "Cash buffer is down to ~45 days due to payment mismatch with suppliers.",
                            "expected_outcome": "Shortens cash conversion cycle by 15 days.",
                            "priority": "High",
                            "week": "Week 3",
                            "milestone": "Working Capital Extension"
                        }
                    ],
                    "quarterly_plan": [
                        {
                            "action": "Complete transition of product portfolio to high-spec differentiated automotive components.",
                            "reason": "Commodity components cannot compete with low-cost overseas manufacturers on unit price.",
                            "expected_outcome": "Blended gross margin recovery back to 16-18%.",
                            "priority": "Strategic",
                            "quarter": "Q1 - Q2",
                            "milestone": "18% Gross Margin Target"
                        },
                        {
                            "action": "Recruit and onboard 2 dedicated technical sales engineers for OEM account acquisition.",
                            "reason": "Technical consultative selling is required to win and retain high-ticket OEM accounts.",
                            "expected_outcome": "Expanded pipeline capacity to replace lost account volume.",
                            "priority": "Strategic",
                            "quarter": "Q2",
                            "milestone": "Sales Capacity Scaled"
                        }
                    ]
                },
                "metrics": {
                    "expected_roi": "3.5x – 5.0x",
                    "business_impact": "Critical / High",
                    "estimated_effort": "Medium",
                    "priority_level": "Immediate",
                    "dependencies": "Founder Execution Bandwidth"
                },
                "what_not_todo": [
                    "Do not engage in a price war against low-cost commodity suppliers.",
                    "Do not freeze marketing and sales outreach simultaneously.",
                    "Do not delay contractual payment collection follow-ups."
                ]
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

def get_gemini_model(model_name=None):
    """
    Returns a model instance. Prefers a local Ollama model (free, no API key),
    falls back to Groq if an API key is configured, and finally to a static
    mock model if neither backend is reachable.
    """
    if _ollama_available():
        try:
            return OllamaModel()
        except Exception as e:
            print(f"[Decisio] Failed to initialize Ollama client: {e}")

    if GROK_API_KEY:
        try:
            return GroqModel(model_name)
        except Exception as e:
            print(f"[Decisio] Failed to initialize Groq client: {e}")
            return _FallbackMockModel(model_name or "mock")

    print("[Decisio] No local Ollama server and no API key found — using fallback mock model.")
    return _FallbackMockModel(model_name or "mock")
