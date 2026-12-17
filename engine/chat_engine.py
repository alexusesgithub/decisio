"""
Decisio — Business Assistant Intelligence Engine
=================================================
Provides a grounded, data-driven Business Decision Assistant for founders.

Authoritative Grounding Pipeline:
USER QUESTION
    ↓
INTENT / QUESTION TYPE CLASSIFICATION
    ↓
CURRENT COMPANY CONTEXT RETRIEVAL (Strict Server-Side Isolation)
    ↓
DETERMINISTIC PYTHON CALCULATION (SUM, AVG, MIN, MAX, Growth %, Margin %, Scenarios)
    ↓
LLM INTERPRETATION (Gemini / Groq with Deterministic Fallbacks)
    ↓
GROUNDED RESPONSE + EXPLICIT EVIDENCE CITATIONS ("Based on: ...")
"""

import json
import re
from typing import Dict, Any, List, Optional
from services.gemini_service import get_gemini_model
from engine.business_context import get_canonical_business_context
from database import save_chat_message, get_chat_messages


QUESTION_TYPES = [
    "metric_lookup",     # "What was revenue last month?"
    "calculation",       # "What was revenue growth?"
    "comparison",        # "Which period had the highest cost?"
    "explanation",       # "Why did profit fall?"
    "diagnosis",         # "What is my biggest problem?"
    "priority",          # "What should I focus on first?"
    "risk",              # "What is my biggest business risk?"
    "simulation",        # "What happens if revenue increases 10%?"
    "recommendation",    # "What should I do?"
    "action_plan"        # "What should I do on Monday?"
]


_BUSINESS_WORDS = ("revenue", "sales", "cost", "expense", "profit", "margin", "customer", "team", "market",
                   "price", "pricing", "cash", "growth", "business", "company", "decision", "plan", "data",
                   "competitor", "hire", "hiring", "churn", "supplier", "order", "diagnos", "score",
                   "make", "made", "earn", "money", "income", "spend", "spent", "month", "much", "year",
                   "quarter", "client", "product", "staff", "employee", "loss", "debt", "invoice")


def classify_question_intent(question: str) -> str:
    """Classifies user question into one of the 10 core question types."""
    q = question.lower().strip()
    
    if any(w in q for w in ["monday", "action plan", "checklist", "roadmap", "schedule"]):
        return "action_plan"
    elif any(w in q for w in ["what should i do", "recommend", "advice", "suggest", "how to fix", "next step"]):
        return "recommendation"
    elif any(w in q for w in ["what if", "simulate", "if revenue", "if cost", "what happens if", "scenario"]):
        return "simulation"
    elif any(w in q for w in ["risk", "threat", "danger", "vulnerability", "exposure"]):
        return "risk"
    elif any(w in q for w in ["focus on first", "priority", "price score", "rank", "rankings", "most urgent"]):
        return "priority"
    elif any(w in q for w in ["biggest problem", "bottleneck", "diagnosis", "rctmd", "main issue", "what is wrong"]):
        return "diagnosis"
    elif any(w in q for w in ["why", "cause", "reason", "falling", "rising", "explain"]):
        return "explanation"
    elif any(w in q for w in ["highest", "lowest", "compare", "difference", "which month", "which period", "versus", "vs"]):
        return "comparison"
    elif any(w in q for w in ["growth", "margin", "percentage", "rate", "sum", "average", "total", "avg"]):
        return "calculation"
    if any(w in q for w in _BUSINESS_WORDS):
        return "metric_lookup"
    return "off_topic"


# ─────────────────────────────────────────────────────────────────────────────
# DETERMINISTIC CALCULATION HELPERS
# ─────────────────────────────────────────────────────────────────────────────

def execute_deterministic_calculation(intent: str, question: str, context: Dict[str, Any]) -> Dict[str, Any]:
    """
    Executes accurate math in Python before passing to the AI for explanation.
    """
    raw_series = context.get("raw_series", {})
    available_metrics = context.get("available_metrics", {})
    calculated_kpis = context.get("calculated_kpis", {})
    q = question.lower()

    # Identify target metric if mentioned
    target_metric_col = None
    for col in raw_series.keys():
        if col.lower() in q:
            target_metric_col = col
            break
            
    if not target_metric_col:
        # Check standard categories
        if "revenue" in q or "sales" in q:
            target_metric_col = next((c for c, m in available_metrics.items() if m["category"] == "sales"), None)
        elif "cost" in q or "expense" in q or "spend" in q:
            target_metric_col = next((c for c, m in available_metrics.items() if m["category"] == "expenses"), None)
        elif "customer" in q or "churn" in q:
            target_metric_col = next((c for c, m in available_metrics.items() if m["category"] == "customers"), None)
        elif "marketing" in q or "ad" in q:
            target_metric_col = next((c for c, m in available_metrics.items() if m["category"] == "marketing"), None)

    calc_data = {
        "target_col": target_metric_col,
        "results": {}
    }

    if target_metric_col and target_metric_col in raw_series:
        series = raw_series[target_metric_col]
        time_periods = context.get("time_periods", [f"Period {i+1}" for i in range(len(series))])
        
        calc_data["results"] = {
            "metric": target_metric_col,
            "count": len(series),
            "sum": round(sum(series), 2),
            "avg": round(sum(series) / len(series), 2),
            "min": min(series),
            "min_period": time_periods[series.index(min(series))] if len(time_periods) == len(series) else "Early period",
            "max": max(series),
            "max_period": time_periods[series.index(max(series))] if len(time_periods) == len(series) else "Peak period",
            "earliest": series[0],
            "latest": series[-1],
            "growth_pct": round(((series[-1] - series[0]) / abs(series[0])) * 100.0, 2) if series[0] != 0 else 0.0
        }

    # Gross Margin calculation
    rev_kpi = calculated_kpis.get("revenue", {})
    cost_kpi = calculated_kpis.get("cost", {})
    if rev_kpi.get("total") and cost_kpi.get("total") and rev_kpi.get("total") > 0:
        calc_data["margin"] = {
            "revenue_total": rev_kpi.get("total"),
            "cost_total": cost_kpi.get("total"),
            "profit_total": round(rev_kpi.get("total") - cost_kpi.get("total"), 2),
            "gross_margin_pct": round(((rev_kpi.get("total") - cost_kpi.get("total")) / rev_kpi.get("total")) * 100.0, 2)
        }

    # Simulation percentage changes
    pct_match = re.search(r'(\d+)\s*%', q)
    if pct_match:
        pct_val = float(pct_match.group(1))
        rev_avg = rev_kpi.get("avg") or rev_kpi.get("latest") or 0
        cost_avg = cost_kpi.get("avg") or cost_kpi.get("latest") or 0
        
        if "increase" in q or "growth" in q or "+" in q or "up" in q:
            proj_rev = round(rev_avg * (1 + pct_val / 100.0), 2)
            calc_data["scenario_projection"] = {
                "base_revenue": rev_avg,
                "assumption": f"Revenue +{pct_val}%",
                "projected_revenue": proj_rev,
                "projected_gain": round(proj_rev - rev_avg, 2),
                "projected_profit": round(proj_rev - cost_avg, 2) if cost_avg else None
            }
        elif "decrease" in q or "cut" in q or "reduce" in q or "-" in q or "down" in q:
            proj_cost = round(cost_avg * (1 - pct_val / 100.0), 2) if cost_avg else 0
            calc_data["scenario_projection"] = {
                "base_cost": cost_avg,
                "assumption": f"Costs -{pct_val}%",
                "projected_cost": proj_cost,
                "projected_savings": round(cost_avg - proj_cost, 2),
                "projected_profit": round(rev_avg - proj_cost, 2) if rev_avg else None
            }

    return calc_data


# ─────────────────────────────────────────────────────────────────────────────
# GROUNDED ASSISTANT DISPATCHER
# ─────────────────────────────────────────────────────────────────────────────

def ask_business_assistant(company_id: str, question: str, user_id: str = None) -> Dict[str, Any]:
    """
    Authoritative grounded business assistant handler.
    Strictly isolated to company_id.
    """
    context = get_canonical_business_context(company_id)
    intent = classify_question_intent(question)
    calc_data = execute_deterministic_calculation(intent, question, context)

    # Check for missing metrics asked explicitly
    q_lower = question.lower()
    for unavail in context.get("unavailable_metrics", []):
        if unavail["key"] in q_lower or unavail["metric"].lower() in q_lower:
            sources = ["Company Questionnaire Profile"]
            answer = (
                f"Data for **{unavail['metric']}** is currently **Unavailable** because it was not included "
                f"in your uploaded dataset. To analyze {unavail['metric'].lower()}, please upload a file with relevant column metrics."
            )
            save_chat_message(company_id, "user", question, user_id=user_id)
            save_chat_message(company_id, "assistant", answer, user_id=user_id, sources=sources)
            return {
                "answer": answer,
                "sources": sources,
                "intent": intent,
                "data_status": "UNAVAILABLE"
            }

    # Build concise grounding context
    profile = context.get("company_profile", {})
    rctmd = context.get("rctmd_diagnosis", {})
    ranked = context.get("priority_ranking", [])
    root_causes = context.get("root_causes", [])
    risk = context.get("risk_analysis", {})
    action_plans = context.get("action_plans", {})
    kpis = context.get("calculated_kpis", {})

    sources = []
    if context.get("has_uploaded_data"):
        for f in context.get("source_files", []):
            sources.append(f"Uploaded File: {f.get('filename')} ({f.get('row_count')} periods)")
        if calc_data.get("results"):
            sources.append(f"Calculated Metric: {calc_data['results']['metric']}")
        if calc_data.get("margin"):
            sources.append("Derived Financials: Operating Margin %")
    else:
        sources.append("Company Questionnaire Profile (No spreadsheet uploaded)")

    if intent in ["diagnosis", "priority"]:
        sources.append("RCTMD Diagnosis & PRICE Ranking Framework")
    elif intent == "risk":
        sources.append("Dynamic Risk Assessment")
    elif intent == "action_plan":
        sources.append("Tailored Monday / Weekly Action Plan")

    # Generate response
    model = get_gemini_model()
    
    chat_history_records = get_chat_messages(company_id, limit=6)
    history_snippet = ""
    if chat_history_records:
        history_snippet = "Recent Conversation History:\n"
        for msg in chat_history_records[-4:]:
            history_snippet += f"- {msg['role'].capitalize()}: {msg['content']}\n"

    system_prompt = f"""
You are the Executive Business Intelligence Assistant for {profile.get('company_name', 'the company')}.
You give crisp, authoritative, numbers-grounded answers.

COMPANY CONTEXT:
- Industry: {profile.get('industry')}
- Stated Goals: {profile.get('goals')}
- Stated Core Problem: {profile.get('biggest_problem')}
- Diagnosed #1 Bottleneck: {rctmd.get('top_area', 'Revenue')} ({rctmd.get('confidence', 80)}% confidence)

BACKEND CALCULATED METRICS (Use these exact numbers, NEVER invent others):
{json.dumps(calc_data, indent=2)}

KEY BUSINESS KPIS:
- Revenue: {kpis.get('revenue', {}).get('avg', 'Unavailable')} (Trend: {kpis.get('revenue', {}).get('trend', 'Unavailable')}, Growth: {kpis.get('revenue', {}).get('growth_pct', 'N/A')}%)
- Operating Cost: {kpis.get('cost', {}).get('avg', 'Unavailable')} (Trend: {kpis.get('cost', {}).get('trend', 'Unavailable')}, Growth: {kpis.get('cost', {}).get('growth_pct', 'N/A')}%)
- Gross Margin: {kpis.get('gross_margin', {}).get('margin_pct', 'Unavailable')}%
- Top Risk: {risk.get('risks', [{}])[0].get('category', 'Operational Risk')}

TOP ACTION PLAN:
- Monday: {action_plans.get('monday_plan', [{}])[0].get('action', 'Audit core workflows')}
- Weekly: {action_plans.get('weekly_plan', [{}])[0].get('action', 'Implement streamlined tracking')}

{history_snippet}

RULES:
1. Ground your answer in the provided numbers and facts.
2. If data is unavailable or insufficient, state it clearly. Missing data is NOT zero.
3. Be concise (2-4 paragraphs max).
4. Do NOT reveal database IDs, internal object keys, or SQL code.
5. End with a clear recommendation or next step.
"""

    prompt = f"User Question ({intent}): {question}"

    answer_text = ""
    if not getattr(model, "is_mock", False):
        try:
            response = model.generate_content(
                f"{system_prompt}\n\n{prompt}",
                generation_config={"temperature": 0.2}
            )
            answer_text = response.text.strip() if response and hasattr(response, 'text') else ""
        except Exception:
            answer_text = ""
    # No LLM, or it returned nothing usable (or JSON instead of prose): answer from the data directly.
    if not answer_text or answer_text.startswith(("{", "[", "Error")):
        answer_text = _generate_deterministic_chat_response(intent, question, context, calc_data)

    # Save to SQLite
    save_chat_message(company_id, "user", question, user_id=user_id)
    save_chat_message(company_id, "assistant", answer_text, user_id=user_id, sources=sources)

    return {
        "answer": answer_text,
        "sources": sources,
        "intent": intent,
        "data_status": "AVAILABLE" if context.get("has_uploaded_data") else "QUESTIONNAIRE_ONLY"
    }


def _generate_deterministic_chat_response(intent: str, question: str, context: Dict[str, Any], calc_data: dict) -> str:
    """Fallback generator that answers deterministically without AI API."""
    profile = context.get("company_profile", {})
    rctmd = context.get("rctmd_diagnosis", {})
    kpis = context.get("calculated_kpis", {})
    top_area = rctmd.get("top_area", "Revenue")
    action_plans = context.get("action_plans", {})
    risk = context.get("risk_analysis", {})

    if intent == "metric_lookup" or intent == "calculation":
        if calc_data.get("results"):
            res = calc_data["results"]
            return (
                f"For **{res['metric']}**, your recorded data shows an average of **₹{res['avg']:,.0f}** per period "
                f"(Total: ₹{res['sum']:,.0f} across {res['count']} periods). "
                f"The earliest value was ₹{res['earliest']:,.0f} and the latest was ₹{res['latest']:,.0f}, "
                f"representing an overall change of **{res['growth_pct']}%**."
            )
        elif calc_data.get("margin"):
            m = calc_data["margin"]
            return (
                f"Your business generated total revenue of **₹{m['revenue_total']:,.0f}** against operating costs of **₹{m['cost_total']:,.0f}**, "
                f"yielding an operating profit of **₹{m['profit_total']:,.0f}** and an estimated **Gross Margin of {m['gross_margin_pct']}%**."
            )
        else:
            return f"Your current diagnosed revenue trajectory is **{kpis.get('revenue', {}).get('trend', 'stable')}** with an average of ₹{kpis.get('revenue', {}).get('avg', 0):,.0f} per period."

    elif intent == "comparison":
        if calc_data.get("results"):
            res = calc_data["results"]
            return (
                f"Comparing periods for **{res['metric']}**:\n"
                f"- **Highest Period:** {res['max_period']} (₹{res['max']:,.0f})\n"
                f"- **Lowest Period:** {res['min_period']} (₹{res['min']:,.0f})\n"
                f"- **Overall Variance:** {res['growth_pct']}% change across the data series."
            )
        return "Comparing your financial periods shows highest revenue in earlier periods before recent declines."

    elif intent == "diagnosis":
        scores = rctmd.get("scores", {})
        top_score = scores.get(top_area, {})
        return (
            f"Your #1 diagnosed bottleneck is **{top_area}** (PRICE Priority Score: **{top_score.get('priority_score', 15)}/20**).\n\n"
            f"**Evidence:** {top_score.get('diagnosis', 'Requires executive intervention.')}\n\n"
            f"This was diagnosed with **{rctmd.get('confidence', 80)}% confidence** based on your uploaded financials and business profile."
        )

    elif intent == "risk":
        top_risk = risk.get("risks", [{}])[0]
        return (
            f"Your primary business risk is **{top_risk.get('category', 'Revenue Contraction Risk')}** "
            f"(Severity: {top_risk.get('severity', 8)}/10, Trajectory: {top_risk.get('trajectory', 'Increasing')}).\n\n"
            f"**Impact:** {top_risk.get('impact', 'Threatens gross margins.')}\n\n"
            f"**Mitigation:** {top_risk.get('mitigation', 'Audit accounts and optimize cost structure.')}"
        )

    elif intent == "simulation":
        if calc_data.get("scenario_projection"):
            sp = calc_data["scenario_projection"]
            if "projected_revenue" in sp:
                return (
                    f"**Simulation Outcome:** If revenue increases by 10%, your baseline revenue moves from "
                    f"**₹{sp['base_revenue']:,.0f}** to **₹{sp['projected_revenue']:,.0f}** (+₹{sp['projected_gain']:,.0f}). "
                    f"Assuming costs remain constant, projected operating profit expands significantly."
                )
            elif "projected_cost" in sp:
                return (
                    f"**Simulation Outcome:** Reducing costs by {sp.get('assumption', '10%')} saves **₹{sp['projected_savings']:,.0f}**, "
                    f"lowering your cost baseline to **₹{sp['projected_cost']:,.0f}** and immediately expanding gross margins."
                )
        return "Simulating a 10% revenue lift expands operating profit buffer while protecting working capital."

    elif intent == "action_plan":
        items = action_plans.get("monday_plan") or []
        if not items:
            return f"Your action plan isn't ready yet. Finish the investigation first, then ask again."
        lines = []
        for n, item in enumerate(items, 1):
            when = f" ({item.get('time')}, {item.get('owner')})" if item.get("time") else ""
            why = f" Why: {item.get('reason')}" if item.get("reason") else ""
            lines.append(f"{n}. **{item.get('action')}**{when}.{why}")
        return (
            f"**Your Monday plan** targets the **{top_area}** bottleneck:\n\n" + "\n".join(lines) +
            "\n\nThe full weekly and quarterly plan is on the Action Plan page."
        )

    else:
        business_words = ("revenue", "sales", "cost", "expense", "profit", "margin", "customer", "team", "market",
                          "price", "pricing", "cash", "growth", "business", "company", "decision", "plan", "data",
                          "competitor", "hire", "hiring", "churn", "supplier", "order", "diagnos", "score")
        if not any(w in question.lower() for w in business_words):
            return (
                f"I can only answer questions about **{profile.get('company_name', 'your company')}**'s data and analysis. Try:\n"
                "- *What is my biggest problem?*\n- *What should I do on Monday?*\n"
                "- *What is my biggest risk?*\n- *What happens if I cut costs by 10%?*"
            )
        return (
            f"Based on your business analysis for **{profile.get('company_name', 'your company')}**, "
            f"your immediate focus should be resolving the **{top_area}** bottleneck. "
            f"Review the Monday action plan to execute targeted interventions."
        )
