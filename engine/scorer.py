"""
Decisio — Gemini Diagnosis Engine
=============================================
Replaces the static rule-based RCTMD framework with 
dynamic Gemini-powered diagnostics.
"""

import json
from services.gemini_service import get_gemini_model
from engine.knowledge_base import CompanyKnowledgeBase


def normalize_action_item(item, default_priority="High", default_time="", default_owner="Founder"):
    """Normalizes an action item into a consistent dictionary structure."""
    if isinstance(item, str):
        return {
            "action": item,
            "task": item,
            "reason": "Direct diagnostic intervention for root bottleneck.",
            "expected_outcome": "Immediate operational clarity and bottleneck relief.",
            "priority": default_priority,
            "time": default_time or "Morning",
            "owner": default_owner,
            "week": default_time,
            "quarter": default_time,
            "milestone": item
        }
    elif isinstance(item, dict):
        action_text = item.get("action") or item.get("task") or item.get("goal") or item.get("milestone") or ""
        reason_text = item.get("reason") or "Targeted mitigation for identified bottleneck."
        outcome_text = item.get("expected_outcome") or item.get("outcome") or "Measurable operational progress."
        priority_val = item.get("priority") or default_priority
        time_val = item.get("time") or item.get("day") or item.get("week") or item.get("quarter") or item.get("month") or default_time
        owner_val = item.get("owner") or default_owner
        
        return {
            "action": action_text,
            "task": action_text,
            "goal": item.get("goal") or action_text,
            "milestone": item.get("milestone") or action_text,
            "reason": reason_text,
            "expected_outcome": outcome_text,
            "priority": priority_val,
            "time": time_val,
            "day": item.get("day") or time_val,
            "week": item.get("week") or time_val,
            "month": item.get("month") or time_val,
            "quarter": item.get("quarter") or time_val,
            "owner": owner_val
        }
    return {
        "action": str(item),
        "task": str(item),
        "reason": "Diagnostic intervention.",
        "expected_outcome": "Progress on core business metrics.",
        "priority": default_priority,
        "time": default_time,
        "owner": default_owner
    }


def normalize_diagnosis(result: dict) -> dict:
    """
    Ensures that any diagnosis dict (new AI output, fallback mock, or legacy DB record)
    strictly complies with the expected contract for all templates.
    Guarantees: scores, ranked, top3, top_area, confidence, action_plan (Monday, Weekly, Quarterly).
    """
    if not isinstance(result, dict) or "error" in result:
        # Build safe fallback structure
        top_area = "Revenue"
        scores = {
            "Revenue": {"P": 4, "R": 4, "I": 4, "C": 4, "E": 3, "priority_score": 13, "diagnosis": "Revenue growth requires strategic focus and execution.", "icon": "bi-graph-up", "color": "danger", "evidence": ["Derived from intake profile"]},
            "Cost": {"P": 3, "R": 3, "I": 3, "C": 4, "E": 2, "priority_score": 11, "diagnosis": "Operational expenses should be monitored and optimized.", "icon": "bi-cash-stack", "color": "warning", "evidence": []},
            "Team": {"P": 3, "R": 2, "I": 3, "C": 3, "E": 3, "priority_score": 8, "diagnosis": "Team capacity and alignment can be strengthened.", "icon": "bi-people", "color": "success", "evidence": []},
            "Market": {"P": 3, "R": 3, "I": 3, "C": 3, "E": 3, "priority_score": 9, "diagnosis": "Competitive positioning should be defended.", "icon": "bi-globe", "color": "warning", "evidence": []},
            "Decision": {"P": 4, "R": 3, "I": 4, "C": 4, "E": 2, "priority_score": 13, "diagnosis": "Decision clarity needed on primary strategic bets.", "icon": "bi-lightning-charge", "color": "danger", "evidence": []}
        }
        result = {
            "scores": scores,
            "top_area": top_area,
            "confidence": 75,
            "missing_data": ["Detailed unit economics"],
            "what_not_todo": ["Avoid fragmented initiatives", "Do not delay core pricing or distribution decisions"],
            "metrics": {
                "expected_roi": "2x – 4x",
                "business_impact": "High",
                "estimated_effort": "Medium",
                "priority_level": "Immediate",
                "dependencies": "Founder Execution"
            }
        }

    # Ensure scores dict exists and has 5 dimensions
    scores = result.get("scores") or {}
    default_icons = {
        "Revenue": "bi-graph-up",
        "Cost": "bi-cash-stack",
        "Team": "bi-people",
        "Market": "bi-globe",
        "Decision": "bi-lightning-charge",
        "Decision Clarity": "bi-lightning-charge"
    }
    
    for dim in ["Revenue", "Cost", "Team", "Market", "Decision"]:
        if dim not in scores:
            scores[dim] = {
                "P": 3, "R": 3, "I": 3, "C": 3, "E": 3, "priority_score": 9,
                "diagnosis": f"Assessment for {dim} in progress.",
                "icon": default_icons.get(dim, "bi-bullseye"),
                "color": "warning",
                "evidence": []
            }
        else:
            s = scores[dim]
            s.setdefault("P", 3)
            s.setdefault("R", 3)
            s.setdefault("I", 3)
            s.setdefault("C", 3)
            s.setdefault("E", 3)
            s.setdefault("priority_score", s.get("P", 3) + s.get("R", 3) + s.get("I", 3) + s.get("C", 3) - s.get("E", 3))
            s.setdefault("diagnosis", f"Analysis of {dim} bottleneck.")
            s.setdefault("icon", default_icons.get(dim, "bi-bullseye"))
            s.setdefault("color", "danger" if s.get("priority_score", 0) >= 12 else "warning" if s.get("priority_score", 0) >= 8 else "success")
            s.setdefault("evidence", [])

    result["scores"] = scores

    # Compute ranked and top3
    ranked = sorted(scores.items(), key=lambda x: x[1].get("priority_score", 0), reverse=True)
    result["ranked"] = ranked
    result["top3"] = ranked[:3]
    if not result.get("top_area") and ranked:
        result["top_area"] = ranked[0][0]

    # Normalize confidence
    conf = result.get("confidence", 80)
    if isinstance(conf, dict):
        conf_score = conf.get("score", 80)
    else:
        try:
            conf_score = int(conf)
        except (ValueError, TypeError):
            conf_score = 80
    result["confidence"] = conf_score

    # Normalize Action Plan (Extract from nested action_plan or root keys)
    raw_ap = result.get("action_plan") or {}
    
    # 1. Immediate actions
    raw_imm = raw_ap.get("immediate_items") or raw_ap.get("immediate") or result.get("immediate") or result.get("immediate_actions") or []
    if isinstance(raw_imm, str): raw_imm = [raw_imm]
    norm_immediate = [normalize_action_item(x, default_priority="Immediate", default_time="Today") for x in raw_imm]
    if not norm_immediate:
        top_name = result.get("top_area", "Core")
        norm_immediate = [
            normalize_action_item(f"Audit current {top_name.lower()} pipeline and remove active blockers.", default_priority="Immediate", default_time="Today")
        ]

    # 2. Monday Plan (Immediate start on Monday)
    raw_mon = raw_ap.get("monday_plan") or raw_ap.get("monday") or result.get("monday_plan") or result.get("monday") or []
    if not raw_mon:
        raw_mon = raw_ap.get("day7_checklist") or result.get("day7_checklist") or []
    norm_monday = [normalize_action_item(x, default_priority="High", default_time="9:00 AM", default_owner="Founder") for x in raw_mon]
    if not norm_monday:
        norm_monday = [
            normalize_action_item(f"Review root-cause evidence for {result.get('top_area')} with department leads.", default_priority="High", default_time="9:00 AM", default_owner="Founder"),
            normalize_action_item(f"Set quantitative weekly milestone targets to relieve {result.get('top_area')} pressure.", default_priority="High", default_time="2:00 PM", default_owner="Team Lead")
        ]

    # 3. Weekly Plan (Priorities & milestones for following weeks)
    raw_week = raw_ap.get("weekly_plan") or raw_ap.get("weekly") or raw_ap.get("day30_roadmap") or result.get("day30_roadmap") or result.get("thirty_day_plan") or []
    norm_weekly = [normalize_action_item(x, default_priority="Medium", default_time="Week 1", default_owner="Core Team") for x in raw_week]
    if not norm_weekly:
        norm_weekly = [
            normalize_action_item(f"Implement streamlined process for {result.get('top_area')} tracking.", default_priority="High", default_time="Week 1"),
            normalize_action_item(f"Evaluate initial outcomes against baseline metrics.", default_priority="Medium", default_time="Week 2")
        ]

    # 4. Quarterly Plan (Strategic initiatives & longer-term objectives)
    raw_qtr = raw_ap.get("quarterly_plan") or raw_ap.get("quarterly") or raw_ap.get("day90_strategy") or result.get("day90_strategy") or result.get("long_term_strategy") or []
    norm_quarterly = [normalize_action_item(x, default_priority="Strategic", default_time="Q1", default_owner="Leadership") for x in raw_qtr]
    if not norm_quarterly:
        norm_quarterly = [
            normalize_action_item(f"Scale validated fixes across all operational units.", default_priority="Strategic", default_time="Q1"),
            normalize_action_item(f"Conduct comprehensive quarterly performance and margin review.", default_priority="Strategic", default_time="Q2")
        ]

    # Legacy array for backward compatibility
    day7_compat = [{"day": item.get("day") or item.get("time") or f"Day {i+1}", "task": item.get("action") or item.get("task")} for i, item in enumerate(norm_monday)]
    day30_compat = [{"week": item.get("week") or f"Week {i+1}", "goal": item.get("action") or item.get("task") or item.get("goal")} for i, item in enumerate(norm_weekly)]
    day90_compat = [{"month": item.get("month") or item.get("quarter") or f"Month {i+1}", "milestone": item.get("action") or item.get("milestone") or item.get("task")} for i, item in enumerate(norm_quarterly)]

    # Attach fully structured and backwards-compatible action plan
    result["action_plan"] = {
        "immediate": [item["action"] for item in norm_immediate],
        "immediate_items": norm_immediate,
        "monday_plan": norm_monday,
        "monday": norm_monday,
        "weekly_plan": norm_weekly,
        "weekly": norm_weekly,
        "quarterly_plan": norm_quarterly,
        "quarterly": norm_quarterly,
        # Legacy backward-compatible keys
        "day7_checklist": day7_compat,
        "day30_roadmap": day30_compat,
        "day90_strategy": day90_compat
    }

    # Ensure top-level legacy keys are also populated safely
    result["immediate"] = result["action_plan"]["immediate"]
    result["monday_plan"] = norm_monday
    result["day7_checklist"] = day7_compat
    result["day30_roadmap"] = day30_compat
    result["day90_strategy"] = day90_compat

    # Ensure metrics
    if "metrics" not in result or not isinstance(result["metrics"], dict):
        result["metrics"] = {
            "expected_roi": "3x – 5x",
            "business_impact": "High",
            "estimated_effort": "Medium",
            "priority_level": "Immediate",
            "dependencies": "Founder Alignment"
        }

    # Ensure what_not_todo
    if "what_not_todo" not in result or not isinstance(result["what_not_todo"], list):
        result["what_not_todo"] = [
            f"Do not launch unrelated initiatives before resolving {result.get('top_area')}.",
            "Avoid making decisions without reviewing recent customer and financial signals."
        ]

    return result


def score_business(knowledge_base: CompanyKnowledgeBase, followup_data: dict = None, behavioral_signals: dict = None) -> dict:
    """
    Evaluates the company using the RCTMD and PRICE framework via Gemini / Groq.
    Grounded strictly in company profile, data trends, and behavioral signals.
    """
    model = get_gemini_model()
    kb_context = knowledge_base.to_llm_context() if knowledge_base else ""
    
    behavioral_context = ""
    if behavioral_signals:
        behavioral_context = f"<BEHAVIORAL_SIGNALS>\n{json.dumps(behavioral_signals, indent=2)}\n</BEHAVIORAL_SIGNALS>\n"
    
    qa_context = ""
    if followup_data:
        qa_context = "<FOLLOW_UP_ANSWERS>\n"
        for q_id, q_data in followup_data.items():
            qa_context += f"Q: {q_data.get('question')}\nA: {q_data.get('answer')}\n\n"
        qa_context += "</FOLLOW_UP_ANSWERS>\n"

    prompt = f"""
You are the Lead AI Business Architect for Decision Clarity AI.
Analyze the following business context, behavioral signals, and follow-up answers to diagnose the company's core bottleneck.

{kb_context}

{behavioral_context}

{qa_context}

Requirements:
1. Score the 5 RCTMD dimensions: Revenue, Cost, Team, Market, Decision Clarity.
   For each dimension, generate an exact PRICE score:
   - Profit Impact (1-5)
   - Risk (1-5)
   - Immediacy (1-5)
   - Confidence (1-5)
   - Effort (1-5)
   Formula: Priority Score = P + R + I + C - E (Max 20).
   Provide diagnosis, icon ('bi-graph-up', 'bi-cash-stack', 'bi-people', 'bi-globe', 'bi-lightning-charge'), color ('danger', 'warning', 'success'), and data-backed evidence.

2. Generate an actionable Action Plan grounded strictly in the #1 Priority Area:
   - monday_plan: Immediate actions to execute on Monday. Include: action, reason, expected_outcome, priority ('Immediate'/'High'), time, owner.
   - weekly_plan: Priorities and milestones for the next 2-4 weeks. Include: action, reason, expected_outcome, priority, week, milestone.
   - quarterly_plan: Strategic initiatives and measurable longer-term objectives for the quarter. Include: action, reason, expected_outcome, priority, quarter, milestone.
   - what_not_todo: Critical mistakes / distraction traps to avoid.

Respond STRICTLY in valid JSON matching this schema:
{{
  "scores": {{
    "Revenue": {{"P": 5, "R": 4, "I": 5, "C": 4, "E": 2, "priority_score": 16, "diagnosis": "string", "icon": "bi-graph-up", "color": "danger", "evidence": ["string"]}},
    "Cost": {{"P": 3, "R": 3, "I": 3, "C": 4, "E": 2, "priority_score": 11, "diagnosis": "string", "icon": "bi-cash-stack", "color": "warning", "evidence": ["string"]}},
    "Team": {{"P": 2, "R": 2, "I": 2, "C": 3, "E": 3, "priority_score": 6, "diagnosis": "string", "icon": "bi-people", "color": "success", "evidence": ["string"]}},
    "Market": {{"P": 4, "R": 3, "I": 4, "C": 3, "E": 3, "priority_score": 11, "diagnosis": "string", "icon": "bi-globe", "color": "warning", "evidence": ["string"]}},
    "Decision": {{"P": 4, "R": 4, "I": 5, "C": 4, "E": 2, "priority_score": 15, "diagnosis": "string", "icon": "bi-lightning-charge", "color": "danger", "evidence": ["string"]}}
  }},
  "top_area": "Revenue",
  "confidence": 85,
  "missing_data": ["string"],
  "action_plan": {{
    "immediate": ["string"],
    "monday_plan": [
      {{"action": "string", "reason": "string", "expected_outcome": "string", "priority": "Immediate", "time": "9:00 AM", "owner": "Founder"}}
    ],
    "weekly_plan": [
      {{"action": "string", "reason": "string", "expected_outcome": "string", "priority": "High", "week": "Week 1", "milestone": "string"}}
    ],
    "quarterly_plan": [
      {{"action": "string", "reason": "string", "expected_outcome": "string", "priority": "Strategic", "quarter": "Q1", "milestone": "string"}}
    ]
  }},
  "metrics": {{
    "expected_roi": "string",
    "business_impact": "string",
    "estimated_effort": "string",
    "priority_level": "string",
    "dependencies": "string"
  }},
  "what_not_todo": ["string"]
}}
"""

    try:
        response = model.generate_content(
            prompt,
            generation_config={"response_mime_type": "application/json"}
        )
        result = json.loads(response.text)
        return normalize_diagnosis(result)
    except Exception as e:
        print("[Decisio] AI scoring unavailable, executing dynamic deterministic scoring:", e)
        return _dynamic_deterministic_score(knowledge_base, behavioral_signals)


def _dynamic_deterministic_score(knowledge_base: CompanyKnowledgeBase, behavioral_signals: dict = None) -> dict:
    """Computes dynamic evidence-driven RCTMD and PRICE scores directly from ground-truth data."""
    profile = knowledge_base.profile if knowledge_base else {}
    kpis = knowledge_base.kpis if knowledge_base else {}
    signals = behavioral_signals.get("signals", []) if behavioral_signals else []
    patterns = behavioral_signals.get("patterns", []) if behavioral_signals else []

    # Detect trends
    sales_kpi = kpis.get("sales", {})
    exp_kpi = kpis.get("expenses", {})
    cust_kpi = kpis.get("customers", {})

    rev_trend = "stable"
    cost_trend = "stable"
    cust_trend = "stable"

    if sales_kpi:
        rev_col = list(sales_kpi.keys())[0]
        rev_trend = sales_kpi[rev_col].get("trend", "stable")
    if exp_kpi:
        cost_col = list(exp_kpi.keys())[0]
        cost_trend = exp_kpi[cost_col].get("trend", "stable")
    if cust_kpi:
        cust_col = list(cust_kpi.keys())[0]
        cust_trend = cust_kpi[cust_col].get("trend", "stable")

    scores = {}

    # Revenue
    if rev_trend == "decreasing":
        scores["Revenue"] = {
            "P": 5, "R": 5, "I": 5, "C": 5, "E": 2, "priority_score": 18,
            "diagnosis": "Revenue is actively declining across evaluated periods. Immediate commercial intervention required.",
            "icon": "bi-graph-up", "color": "danger", "evidence": ["Uploaded data confirms declining sales trend"]
        }
    elif rev_trend == "increasing":
        scores["Revenue"] = {
            "P": 3, "R": 2, "I": 2, "C": 4, "E": 3, "priority_score": 8,
            "diagnosis": "Revenue shows positive upward trajectory.",
            "icon": "bi-graph-up", "color": "success", "evidence": ["Sales growing across periods"]
        }
    else:
        stated_prob = str(profile.get("biggest_problem", "")).lower()
        if "revenue" in stated_prob or "sales" in stated_prob or "growth" in stated_prob:
            scores["Revenue"] = {
                "P": 4, "R": 4, "I": 4, "C": 3, "E": 3, "priority_score": 12,
                "diagnosis": "Revenue bottleneck identified in business intake questionnaire.",
                "icon": "bi-graph-up", "color": "danger", "evidence": ["Intake questionnaire cites revenue pressure"]
            }
        else:
            scores["Revenue"] = {
                "P": 3, "R": 3, "I": 3, "C": 3, "E": 3, "priority_score": 9,
                "diagnosis": "Revenue is stable within normal baseline operating variance.",
                "icon": "bi-graph-up", "color": "warning", "evidence": ["No significant revenue drop detected"]
            }

    # Cost
    if cost_trend == "increasing":
        scores["Cost"] = {
            "P": 5, "R": 5, "I": 4, "C": 4, "E": 2, "priority_score": 16,
            "diagnosis": "Operating expenses are surging and compressing gross margins.",
            "icon": "bi-cash-stack", "color": "danger", "evidence": ["Uploaded data confirms rising cost trend"]
        }
    elif cost_trend == "decreasing":
        scores["Cost"] = {
            "P": 2, "R": 2, "I": 2, "C": 4, "E": 3, "priority_score": 7,
            "diagnosis": "Operating costs are declining and well-controlled.",
            "icon": "bi-cash-stack", "color": "success", "evidence": ["Expenses declining across periods"]
        }
    else:
        stated_prob = str(profile.get("biggest_problem", "")).lower()
        if "cost" in stated_prob or "margin" in stated_prob or "expense" in stated_prob:
            scores["Cost"] = {
                "P": 4, "R": 4, "I": 4, "C": 3, "E": 2, "priority_score": 13,
                "diagnosis": "Cost structure pressure flagged in intake questionnaire.",
                "icon": "bi-cash-stack", "color": "danger", "evidence": ["Identified in intake responses"]
            }
        else:
            scores["Cost"] = {
                "P": 3, "R": 2, "I": 2, "C": 3, "E": 3, "priority_score": 7,
                "diagnosis": "Operational costs are tracking linearly with business operations.",
                "icon": "bi-cash-stack", "color": "success", "evidence": ["Cost trajectory stable"]
            }

    # Team
    stated_prob = str(profile.get("biggest_problem", "")).lower()
    if "team" in stated_prob or "hiring" in stated_prob or "talent" in stated_prob or "bandwidth" in stated_prob:
        scores["Team"] = {
            "P": 4, "R": 3, "I": 4, "C": 3, "E": 3, "priority_score": 11,
            "diagnosis": f"Team execution bandwidth is constrained for team size ({profile.get('team_size', 'SME')}).",
            "icon": "bi-people", "color": "warning", "evidence": ["Flagged in questionnaire responses"]
        }
    else:
        scores["Team"] = {
            "P": 3, "R": 2, "I": 2, "C": 3, "E": 3, "priority_score": 7,
            "diagnosis": f"Team alignment is structured for current team size ({profile.get('team_size', 'SME')}).",
            "icon": "bi-people", "color": "success", "evidence": ["No operational bandwidth failure detected"]
        }

    # Market
    if cust_trend == "decreasing":
        scores["Market"] = {
            "P": 4, "R": 4, "I": 5, "C": 4, "E": 2, "priority_score": 15,
            "diagnosis": "Customer retention and churn indicate market positioning vulnerability.",
            "icon": "bi-globe", "color": "danger", "evidence": ["Customer volume declining in uploaded metrics"]
        }
    elif "market" in stated_prob or "competitor" in stated_prob or "competition" in stated_prob:
        scores["Market"] = {
            "P": 4, "R": 3, "I": 4, "C": 3, "E": 3, "priority_score": 11,
            "diagnosis": "Market positioning and competitive pressure noted in founder assessment.",
            "icon": "bi-globe", "color": "warning", "evidence": ["Intake questionnaire highlighted market friction"]
        }
    else:
        scores["Market"] = {
            "P": 3, "R": 2, "I": 3, "C": 3, "E": 3, "priority_score": 8,
            "diagnosis": "Market demand signals are stable based on available data.",
            "icon": "bi-globe", "color": "success", "evidence": ["Baseline market stability"]
        }

    # Decision Clarity
    if profile.get("decision_needed") or not kpis:
        scores["Decision"] = {
            "P": 4, "R": 3, "I": 4, "C": 4, "E": 2, "priority_score": 13,
            "diagnosis": f"Decision block pending: '{profile.get('decision_needed') or 'Operational focus'}'.",
            "icon": "bi-lightning-charge", "color": "danger", "evidence": ["Pending strategic decision"]
        }
    else:
        scores["Decision"] = {
            "P": 3, "R": 2, "I": 3, "C": 4, "E": 2, "priority_score": 10,
            "diagnosis": "Decision framework supported by empirical multi-period data.",
            "icon": "bi-lightning-charge", "color": "success", "evidence": ["Data-backed decision baseline"]
        }

    ranked = sorted(scores.items(), key=lambda x: x[1].get("priority_score", 0), reverse=True)
    top_area = ranked[0][0]

    return normalize_diagnosis({
        "scores": scores,
        "top_area": top_area,
        "confidence": 85 if kpis else 65
    })


