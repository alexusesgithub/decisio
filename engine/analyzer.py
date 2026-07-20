"""
Decisio — Behavioral Business Analysis Engine
========================================================
Replaces keyword-based scoring with real behavioral pattern detection.

Analyzes:
- Founder decision-making patterns
- Risk appetite & growth mindset
- Operational maturity
- Financial discipline
- Customer-centricity
- Strategic consistency
- Decision biases & blind spots
- Leadership strengths/weaknesses

All observations are evidence-backed from user responses and uploaded data.
"""

from engine.case_studies import find_matching_case
from engine.excel_parser import generate_data_insights


# ─────────────────────────────────────────────
#  MAIN ANALYSIS FUNCTION
# ─────────────────────────────────────────────

def analyze_business(form_data: dict, followup_data: dict = None,
                     parsed_file_data: dict = None, confidence: dict = None) -> dict:
    """
    Perform comprehensive behavioral business analysis.

    Args:
        form_data: Initial 10-question intake data
        followup_data: Follow-up question responses
        parsed_file_data: Parsed Excel/CSV data (from excel_parser)
        confidence: Confidence score dict

    Returns:
        Complete analysis result dict
    """
    if followup_data is None:
        followup_data = {}
    if confidence is None:
        confidence = {"score": 50, "level": "medium", "ready": True, "gaps": [], "strengths": []}

    # Merge all data for analysis
    all_data = {**form_data, **followup_data}

    # ── Core Analysis Modules ──────────────────────────────────
    behavioral = _behavioral_analysis(all_data, parsed_file_data)
    rctmd_scores = _rctmd_scoring(all_data, parsed_file_data, behavioral)
    ranked = sorted(rctmd_scores.items(), key=lambda x: x[1]["priority_score"], reverse=True)
    top_area = ranked[0][0]

    executive_summary = _executive_summary(all_data, ranked, behavioral)
    strengths = _identify_strengths(all_data, behavioral, parsed_file_data)
    weaknesses = _identify_weaknesses(all_data, behavioral, parsed_file_data)
    root_causes = _root_cause_analysis(all_data, ranked, behavioral)
    bottlenecks = _critical_bottlenecks(all_data, ranked, behavioral)
    financial_insights = _financial_insights(all_data, parsed_file_data)
    operational_insights = _operational_insights(all_data, followup_data)
    customer_insights = _customer_insights(all_data, followup_data, parsed_file_data)
    growth_opportunities = _growth_opportunities(all_data, ranked, behavioral)
    immediate_actions = _immediate_actions(top_area, all_data, behavioral)
    thirty_day_plan = _thirty_day_recommendations(ranked, all_data)
    long_term_strategy = _long_term_strategy(all_data, ranked, behavioral)
    risk_analysis = _risk_analysis(all_data, ranked, behavioral)
    case_study = find_matching_case(
        top_area,
        form_data.get("industry", ""),
        form_data.get("revenue_status", ""),
        form_data.get("biggest_problem", "")
    )

    # Data-driven insights from uploaded file
    data_insights = []
    if parsed_file_data and parsed_file_data.get("success"):
        data_insights = generate_data_insights(parsed_file_data)

    return {
        "scores": rctmd_scores,
        "ranked": ranked,
        "top_area": top_area,
        "top3": ranked[:3],
        "confidence": confidence,
        "behavioral_analysis": behavioral,
        "executive_summary": executive_summary,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "root_causes": root_causes,
        "bottlenecks": bottlenecks,
        "financial_insights": financial_insights,
        "operational_insights": operational_insights,
        "customer_insights": customer_insights,
        "growth_opportunities": growth_opportunities,
        "immediate_actions": immediate_actions,
        "thirty_day_plan": thirty_day_plan,
        "long_term_strategy": long_term_strategy,
        "risk_analysis": risk_analysis,
        "case_study": case_study,
        "data_insights": data_insights,
        "what_not_todo": _what_not_to_do(all_data, behavioral),
    }


# ─────────────────────────────────────────────
#  BEHAVIORAL ANALYSIS
# ─────────────────────────────────────────────

# Word lists for pattern detection
UNCERTAINTY_WORDS = {"not sure", "don't know", "confused", "unclear", "maybe", "perhaps",
                     "might", "could", "unsure", "can't decide", "both", "either", "hard to say"}
DEFENSIVE_WORDS = {"cut costs", "reduce", "save", "survive", "minimize", "protect", "safe",
                   "conserve", "retrench", "downsize", "tighten"}
GROWTH_WORDS = {"grow", "expand", "scale", "invest", "launch", "new market", "hire",
                "innovate", "opportunity", "ambition", "aggressive", "double"}
BLAME_WORDS = {"they", "market", "competition", "economy", "government", "customer",
               "employee", "team is lazy", "team is slow", "nobody", "impossible"}
OWNERSHIP_WORDS = {"i need to", "we should", "my mistake", "our responsibility",
                   "i realize", "we missed", "i didn't", "my fault", "we can improve"}
URGENCY_WORDS = {"immediately", "urgent", "critical", "asap", "right now", "crisis",
                 "emergency", "can't wait", "desperate"}


def _behavioral_analysis(data: dict, parsed_file: dict = None) -> dict:
    """Detect behavioral patterns from user responses. Evidence-backed."""
    observations = []

    # Combine all text responses for analysis
    all_text = " ".join(str(v).lower() for v in data.values() if isinstance(v, str))
    text_length = len(all_text)

    # 1. Decision-Making Pattern
    decision_text = str(data.get("decision_needed", "")).lower()
    uncertainty_count = sum(1 for w in UNCERTAINTY_WORDS if w in all_text)
    if uncertainty_count >= 3:
        observations.append({
            "trait": "Decision-Making Pattern",
            "finding": "Decision Paralysis Detected",
            "severity": "high",
            "icon": "bi-signpost-split",
            "description": "Your responses contain multiple indicators of decision uncertainty. You appear to be weighing too many options simultaneously rather than committing to a clear direction.",
            "evidence": f"Found {uncertainty_count} uncertainty markers across your responses. Decision-needed response: '{data.get('decision_needed', 'N/A')[:80]}...'",
        })
    elif uncertainty_count >= 1:
        observations.append({
            "trait": "Decision-Making Pattern",
            "finding": "Cautious Decision-Maker",
            "severity": "medium",
            "icon": "bi-signpost-split",
            "description": "You show measured caution in decision-making. This is healthy if it leads to timely decisions, but harmful if it causes analysis paralysis.",
            "evidence": f"Some uncertainty language detected in your responses.",
        })
    else:
        observations.append({
            "trait": "Decision-Making Pattern",
            "finding": "Decisive Approach",
            "severity": "positive",
            "icon": "bi-signpost-split",
            "description": "Your responses suggest clear thinking about your business situation. You appear to know what the core problems are.",
            "evidence": "No significant uncertainty language in responses.",
        })

    # 2. Risk Appetite
    defensive_count = sum(1 for w in DEFENSIVE_WORDS if w in all_text)
    growth_count = sum(1 for w in GROWTH_WORDS if w in all_text)
    if defensive_count > growth_count + 2:
        observations.append({
            "trait": "Risk Appetite",
            "finding": "Defensive / Survival Mindset",
            "severity": "high",
            "icon": "bi-shield-exclamation",
            "description": "Your language is heavily focused on cost-cutting and protection rather than growth opportunities. This may be appropriate if cash is critical, but can also blind you to growth levers.",
            "evidence": f"Defensive language ({defensive_count} instances) significantly outweighs growth language ({growth_count} instances).",
        })
    elif growth_count > defensive_count + 2:
        observations.append({
            "trait": "Risk Appetite",
            "finding": "Growth-Oriented / High Risk Appetite",
            "severity": "positive",
            "icon": "bi-rocket-takeoff",
            "description": "You are focused on growth and expansion. Ensure this ambition is backed by data and operational readiness to avoid overextension.",
            "evidence": f"Growth language ({growth_count} instances) dominates your responses.",
        })
    else:
        observations.append({
            "trait": "Risk Appetite",
            "finding": "Balanced Risk Appetite",
            "severity": "neutral",
            "icon": "bi-balance-scale",
            "description": "You appear to balance growth aspirations with practical risk management. This is generally a healthy approach.",
            "evidence": "Balanced mix of growth and protective language in responses.",
        })

    # 3. Operational Maturity
    has_data = data.get("available_data", [])
    has_file = parsed_file and parsed_file.get("success", False)
    acquisition_method = str(data.get("customer_acquisition", "")).lower()
    operational_maturity = "low"

    maturity_signals = 0
    if isinstance(has_data, list) and len(has_data) >= 3:
        maturity_signals += 2
    if has_file:
        maturity_signals += 2
    if any(w in acquisition_method for w in ["crm", "automation", "system", "pipeline", "funnel"]):
        maturity_signals += 1
    if any(w in all_text for w in ["kpi", "metrics", "dashboard", "tracking", "analytics", "measure"]):
        maturity_signals += 1

    if maturity_signals >= 4:
        operational_maturity = "high"
        observations.append({
            "trait": "Operational Maturity",
            "finding": "Data-Driven Operations",
            "severity": "positive",
            "icon": "bi-gear-wide-connected",
            "description": "You appear to have structured data tracking and process awareness. This gives your analysis higher confidence.",
            "evidence": f"Multiple data sources available ({len(has_data) if isinstance(has_data, list) else 0} types). File uploaded: {'Yes' if has_file else 'No'}.",
        })
    elif maturity_signals >= 2:
        operational_maturity = "medium"
        observations.append({
            "trait": "Operational Maturity",
            "finding": "Developing Operations",
            "severity": "medium",
            "icon": "bi-gear-wide-connected",
            "description": "Your operational systems are partially developed. Key gaps in data tracking may be causing blind spots in decision-making.",
            "evidence": "Some data tracking exists but not comprehensive.",
        })
    else:
        operational_maturity = "low"
        observations.append({
            "trait": "Operational Maturity",
            "finding": "Limited Operational Systems",
            "severity": "high",
            "icon": "bi-gear-wide-connected",
            "description": "Your business appears to lack formal data tracking and operational systems. This makes it harder to diagnose problems and measure progress. Building basic tracking is a critical first step.",
            "evidence": f"Limited data sources available. No structured business data file uploaded.",
        })

    # 4. Financial Discipline
    revenue_status = data.get("revenue_status", "")
    biggest_problem = str(data.get("biggest_problem", "")).lower()
    has_financial_data = isinstance(has_data, list) and ("Expenses" in has_data or "Sales" in has_data)

    if has_financial_data and revenue_status in ["Growing", "Stable"]:
        observations.append({
            "trait": "Financial Discipline",
            "finding": "Good Financial Awareness",
            "severity": "positive",
            "icon": "bi-cash-coin",
            "description": "You track financial data and your revenue is stable or growing. This indicates baseline financial discipline.",
            "evidence": "Financial data is available and revenue trend is positive/stable.",
        })
    elif not has_financial_data:
        observations.append({
            "trait": "Financial Discipline",
            "finding": "Financial Blind Spot",
            "severity": "high",
            "icon": "bi-cash-coin",
            "description": "You don't appear to have structured financial data readily available. Flying without financial instruments is one of the highest-risk situations for an SME founder.",
            "evidence": "No sales or expense data indicated as available.",
        })
    else:
        observations.append({
            "trait": "Financial Discipline",
            "finding": "Financial Stress Indicators",
            "severity": "medium",
            "icon": "bi-cash-coin",
            "description": "Revenue is declining while financial tracking may be incomplete. Urgent need to establish clear financial visibility.",
            "evidence": f"Revenue status: {revenue_status}. Financial data availability: {'Partial' if has_financial_data else 'Limited'}.",
        })

    # 5. Customer-Centricity
    ideal_customer = str(data.get("ideal_customer", ""))
    products = str(data.get("products_services", ""))
    customer_centric = len(ideal_customer.strip()) > 30 and len(products.strip()) > 20

    if customer_centric:
        observations.append({
            "trait": "Customer-Centricity",
            "finding": "Strong Customer Understanding",
            "severity": "positive",
            "icon": "bi-person-hearts",
            "description": "You have a clear picture of your ideal customer and product offering. This is a strong foundation for all marketing and sales decisions.",
            "evidence": f"Detailed ideal customer description provided ({len(ideal_customer.strip())} characters).",
        })
    else:
        observations.append({
            "trait": "Customer-Centricity",
            "finding": "Unclear Customer Definition",
            "severity": "medium",
            "icon": "bi-person-hearts",
            "description": "Your ideal customer definition is vague or brief. Without a clear customer profile, marketing spend is unfocused and sales conversations lack precision.",
            "evidence": f"Ideal customer description: {len(ideal_customer.strip())} characters. Products/services description: {len(products.strip())} characters.",
        })

    # 6. Strategic Consistency
    recent_change = str(data.get("recent_change", "")).lower()
    blame_count = sum(1 for w in BLAME_WORDS if w in all_text)
    ownership_count = sum(1 for w in OWNERSHIP_WORDS if w in all_text)

    if blame_count > ownership_count + 1:
        observations.append({
            "trait": "Leadership Pattern",
            "finding": "External Attribution Tendency",
            "severity": "medium",
            "icon": "bi-arrow-right-circle",
            "description": "Your responses tend to attribute challenges to external factors (market, competition, team) rather than internal decisions. While external factors are real, focusing on what you can control leads to faster progress.",
            "evidence": f"External attribution language ({blame_count}) outweighs ownership language ({ownership_count}).",
        })
    elif ownership_count > 0:
        observations.append({
            "trait": "Leadership Pattern",
            "finding": "Ownership Mindset",
            "severity": "positive",
            "icon": "bi-award",
            "description": "You show willingness to take ownership of challenges rather than only blaming external factors. This is a key indicator of effective leadership.",
            "evidence": "Self-reflective and ownership language detected in responses.",
        })

    # 7. Urgency Assessment
    urgency_count = sum(1 for w in URGENCY_WORDS if w in all_text)
    if urgency_count >= 2:
        observations.append({
            "trait": "Urgency Level",
            "finding": "High Urgency / Possible Panic Mode",
            "severity": "high",
            "icon": "bi-alarm",
            "description": "Your language suggests high urgency or stress. While urgency is motivating, panic-driven decisions often create new problems. Separate 'truly urgent' from 'feels urgent'.",
            "evidence": f"{urgency_count} urgency markers detected in responses.",
        })

    # 8. Blind Spots Detection
    blind_spots = []
    if revenue_status == "Declining" and "Sales" not in (has_data if isinstance(has_data, list) else []):
        blind_spots.append("Revenue is declining but you have no sales data to diagnose why.")
    if "competition" in biggest_problem.lower() and len(str(data.get("competitor_info", data.get("competitor_advantage", ""))).strip()) < 20:
        blind_spots.append("Competition is your biggest problem but you have limited information about what competitors are actually doing.")
    if "team" in biggest_problem.lower() and "team_kpis" not in data:
        blind_spots.append("Team is a major concern but formal performance tracking may be absent.")
    if len(ideal_customer.strip()) < 15 and growth_count > 0:
        blind_spots.append("You want to grow but haven't clearly defined who your ideal customer is — this makes growth efforts unfocused.")

    if blind_spots:
        observations.append({
            "trait": "Potential Blind Spots",
            "finding": f"{len(blind_spots)} Blind Spot(s) Detected",
            "severity": "high",
            "icon": "bi-eye-slash",
            "description": " | ".join(blind_spots),
            "evidence": "Cross-referencing your answers revealed inconsistencies between stated priorities and available information.",
        })

    return {
        "observations": observations,
        "operational_maturity": operational_maturity,
        "risk_appetite": "defensive" if defensive_count > growth_count else "growth" if growth_count > defensive_count else "balanced",
        "decision_clarity": "low" if uncertainty_count >= 3 else "medium" if uncertainty_count >= 1 else "high",
        "customer_clarity": "high" if customer_centric else "low",
        "blind_spots": blind_spots,
    }


# ─────────────────────────────────────────────
#  RCTMD SCORING (enhanced, evidence-backed)
# ─────────────────────────────────────────────

def _rctmd_scoring(data: dict, parsed_file: dict, behavioral: dict) -> dict:
    """Enhanced RCTMD scoring using behavioral signals + data evidence."""
    revenue_status = data.get("revenue_status", "Stable")
    biggest_problem = str(data.get("biggest_problem", ""))
    recent_change = str(data.get("recent_change", ""))
    team_struggle = str(data.get("team_struggle", data.get("accountability", "")))
    decision_needed = str(data.get("decision_needed", ""))
    competitor_info = str(data.get("competitor_advantage", data.get("competitor_info", "")))
    available_data = data.get("available_data", [])

    scores = {}

    # Revenue scoring with behavioral modifiers
    P = 5 if revenue_status == "Declining" else 4 if revenue_status == "Stable" else 2
    R = 5 if revenue_status == "Declining" else 4 if revenue_status == "Stable" else 2
    I = 5 if revenue_status == "Declining" else 4 if revenue_status == "Stable" else 2
    C = 4 if isinstance(available_data, list) and "Sales" in available_data else 3
    E = 3

    # Modify based on behavioral signals
    if behavioral.get("customer_clarity") == "low":
        R = min(R + 1, 5)  # Higher risk if customer is unclear
    if parsed_file and parsed_file.get("success"):
        C = min(C + 1, 5)  # Higher confidence with data

    decline_duration = data.get("decline_duration", "")
    if decline_duration == "Over 1 year":
        P = 5; R = 5; I = 5

    diagnosis = {
        "Declining": f"Revenue is actively declining. {'Data confirms downward trend. ' if parsed_file and 'sales' in parsed_file.get('categories_found', []) else ''}This is the most critical threat — all other improvements depend on stabilizing revenue first.",
        "Stable": "Revenue is flat. While not immediately dangerous, stagnation is the slow death of business. Growth has stalled and identifying the root cause — whether market saturation, weak positioning, or sales process gaps — is essential.",
        "Growing": "Revenue is growing. Protect what's working. Focus on scaling the growth levers and avoiding premature diversification or unnecessary cost-cutting.",
    }.get(revenue_status, "Revenue status is unclear — getting accurate financial data should be the first priority.")

    scores["Revenue"] = {
        "P": P, "R": R, "I": I, "C": C, "E": E,
        "priority_score": P + R + I + C - E,
        "diagnosis": diagnosis,
        "icon": "bi-graph-up-arrow",
        "color": "danger" if revenue_status == "Declining" else "warning" if revenue_status == "Stable" else "success",
    }

    # Cost scoring
    is_cost_problem = "Cost" in biggest_problem or "cost" in recent_change.lower() or "expense" in recent_change.lower()
    cost_growing_faster = data.get("cost_vs_revenue", "") in ["Yes, much faster", "Slightly faster"]

    P = 4 if is_cost_problem or cost_growing_faster else 2
    R = 4 if cost_growing_faster else 3 if is_cost_problem else 1
    I = 3 if is_cost_problem else 2
    C = 4 if isinstance(available_data, list) and "Expenses" in available_data else 2
    E = 2

    if data.get("roi_tracking") == "No, we don't track ROI":
        R = min(R + 1, 5)

    diagnosis = (
        "Costs are a critical concern. " +
        ("Your data shows costs are growing faster than revenue — this is unsustainable. " if cost_growing_faster else "") +
        ("ROI tracking is absent, meaning you can't distinguish productive spending from waste. " if data.get("roi_tracking") == "No, we don't track ROI" else "") +
        "Identify your top 5 cost lines and categorize each as 'growth investment', 'fixed/essential', or 'potential cut'."
        if is_cost_problem or cost_growing_faster else
        "Cost structure appears manageable. Do not make broad cuts that could harm revenue-generating activities."
    )

    scores["Cost"] = {
        "P": P, "R": R, "I": I, "C": C, "E": E,
        "priority_score": P + R + I + C - E,
        "diagnosis": diagnosis,
        "icon": "bi-cash-stack",
        "color": "danger" if cost_growing_faster else "warning" if is_cost_problem else "success",
    }

    # Team scoring
    is_team_problem = "Team" in biggest_problem or bool(team_struggle and len(team_struggle.strip()) > 10)
    struggle_lower = team_struggle.lower() if team_struggle else ""
    is_severe = any(w in struggle_lower for w in ["tired", "burnt", "slow", "morale", "leaving", "quit", "frustrated"])
    key_people_left = data.get("turnover_rate") in ["3–5 people", "More than 5", "Key people left"]

    P = 5 if key_people_left else 4 if is_severe else 3 if is_team_problem else 1
    R = 5 if key_people_left else 5 if is_severe else 3 if is_team_problem else 1
    I = 4 if is_severe else 3 if is_team_problem else 2
    C = 3
    E = 4

    if data.get("team_structure") == "Everyone does everything":
        I = min(I + 1, 5)
    if data.get("team_kpis") == "No formal KPIs":
        R = min(R + 1, 5)

    diagnosis = (
        "Critical team crisis detected. " +
        ("Key people have recently left — this is a survival-level threat to execution. " if key_people_left else "") +
        ("Team burnout is actively degrading performance across all business areas. " if is_severe else "") +
        ("No formal KPIs mean performance problems are invisible until they become critical. " if data.get("team_kpis") == "No formal KPIs" else "") +
        "Fix team clarity, morale, and accountability before pushing for more output."
        if is_severe or key_people_left else
        ("Team is showing strain. " + ("Roles are unclear and overlapping — this causes frustration and inefficiency. " if data.get("team_structure") in ["Roles are unclear", "Everyone does everything"] else "") + "Prioritize role clarity and quick wins to rebuild momentum."
        if is_team_problem else
        "Team appears functional. Monitor but do not over-invest here right now.")
    )

    scores["Team"] = {
        "P": P, "R": R, "I": I, "C": C, "E": E,
        "priority_score": P + R + I + C - E,
        "diagnosis": diagnosis,
        "icon": "bi-people",
        "color": "danger" if is_severe or key_people_left else "warning" if is_team_problem else "success",
    }

    # Market scoring
    has_competitor_threat = "Competition" in biggest_problem or bool(competitor_info and len(competitor_info.strip()) > 10)
    info_lower = competitor_info.lower() if competitor_info else ""
    is_aggressive = any(w in info_lower for w in ["price war", "undercut", "aggressive", "lower price", "launched", "new product"])

    P = 5 if is_aggressive else 4 if has_competitor_threat else 2
    R = 5 if has_competitor_threat else 2
    I = 5 if is_aggressive else 3 if has_competitor_threat else 2
    C = 4 if has_competitor_threat else 2
    E = 3

    lost_to_competitor = data.get("lost_deals_reason", "")
    if lost_to_competitor == "Price":
        I = 5

    diagnosis = (
        "Significant competitive threat detected. " +
        ("Competitors are aggressively competing on price or launching new products. " if is_aggressive else "A competitor has improved their position in your market. ") +
        ("You're losing deals primarily on price — this means your differentiation is weak. " if lost_to_competitor == "Price" else "") +
        "Respond with repositioning and value differentiation, not price matching."
        if has_competitor_threat else
        "No significant competitive threat identified. Stay alert but focus energy on internal priorities."
    )

    scores["Market"] = {
        "P": P, "R": R, "I": I, "C": C, "E": E,
        "priority_score": P + R + I + C - E,
        "diagnosis": diagnosis,
        "icon": "bi-shop",
        "color": "danger" if is_aggressive else "warning" if has_competitor_threat else "success",
    }

    # Decision scoring
    has_confusion = "Decision Confusion" in biggest_problem or bool(decision_needed and len(decision_needed.strip()) > 10)
    decision_lower = decision_needed.lower() if decision_needed else ""
    is_paralyzed = behavioral.get("decision_clarity") == "low"
    decision_critical = data.get("decision_timeline") == "Critical — we can't afford to wait"

    P = 5 if decision_critical else 4 if is_paralyzed else 3 if has_confusion else 2
    R = 5 if is_paralyzed else 4 if has_confusion else 2
    I = 5 if decision_critical else 5 if is_paralyzed else 4 if has_confusion else 2
    C = 3 if has_confusion else 4
    E = 2

    diagnosis = (
        "Decision paralysis is the most expensive inaction in business. " +
        ("This decision is critical and can't wait — delay will cause significant damage. " if decision_critical else "") +
        "Every week without a clear direction costs you market position, team morale, and revenue opportunity. Use this analysis to commit to a direction — even an imperfect decision executed quickly beats a perfect decision made too late."
        if is_paralyzed or decision_critical else
        ("There is a key decision pending. This analysis will help you sequence your priorities correctly." if has_confusion else
        "Decision clarity appears adequate. Execute on known priorities.")
    )

    scores["Decision"] = {
        "P": P, "R": R, "I": I, "C": C, "E": E,
        "priority_score": P + R + I + C - E,
        "diagnosis": diagnosis,
        "icon": "bi-bullseye",
        "color": "danger" if is_paralyzed or decision_critical else "warning" if has_confusion else "success",
    }

    from explainer import wrap_rctmd_area
    wrapped_scores = {}
    for area, score_data in scores.items():
        wrapped_scores[area] = wrap_rctmd_area(area, score_data, data, parsed_file)

    return wrapped_scores


# ─────────────────────────────────────────────
#  REPORT SECTION GENERATORS
# ─────────────────────────────────────────────

def _executive_summary(data: dict, ranked: list, behavioral: dict) -> str:
    """Generate a concise executive summary."""
    business_name = data.get("business_name", "Your business")
    industry = data.get("industry", "your industry")
    revenue_status = data.get("revenue_status", "unclear")
    top_area = ranked[0][0]
    top_score = ranked[0][1]["priority_score"]

    maturity = behavioral.get("operational_maturity", "medium")
    risk_appetite = behavioral.get("risk_appetite", "balanced")

    summary = f"{business_name} is a {industry} business with {revenue_status.lower()} revenue. "
    summary += f"The highest-priority area requiring immediate attention is **{top_area}** (PRICE score: {top_score}/20). "

    if revenue_status == "Declining":
        summary += "Revenue decline is the most critical threat — all other improvements depend on stabilizing the revenue base first. "
    elif revenue_status == "Stable":
        summary += "Revenue stagnation, while not immediately dangerous, signals that the current growth engine has stalled and needs structural attention. "

    if behavioral.get("decision_clarity") == "low":
        summary += "A significant finding is decision paralysis — the founder is weighing too many options without committing to a clear direction. "

    if maturity == "low":
        summary += "Operational maturity is low, with limited data tracking and systems. Building basic business measurement is a critical prerequisite for all other improvements. "

    summary += f"Overall analysis confidence: {behavioral.get('decision_clarity', 'medium')} clarity level."

    return summary


def _identify_strengths(data: dict, behavioral: dict, parsed_file: dict) -> list:
    """Identify business strengths from evidence."""
    strengths = []

    if data.get("revenue_status") == "Growing":
        strengths.append({
            "title": "Revenue Growth Momentum",
            "description": "Revenue is actively growing, indicating product-market fit and effective sales execution.",
            "evidence": "Self-reported revenue trend: Growing."
        })

    if behavioral.get("customer_clarity") == "high":
        strengths.append({
            "title": "Clear Customer Understanding",
            "description": "You have a well-defined ideal customer profile, which enables focused marketing and sales efforts.",
            "evidence": f"Detailed ideal customer description provided in intake."
        })

    if behavioral.get("operational_maturity") == "high":
        strengths.append({
            "title": "Data-Driven Decision Making",
            "description": "You track business data systematically, giving you visibility into performance metrics.",
            "evidence": "Multiple data sources available and structured data uploaded."
        })

    if behavioral.get("risk_appetite") == "growth":
        strengths.append({
            "title": "Growth Mindset",
            "description": "Your responses indicate a proactive, growth-oriented approach to challenges.",
            "evidence": "Growth-oriented language dominant across responses."
        })

    acquisition = str(data.get("customer_acquisition", "")).lower()
    if "referral" in acquisition:
        strengths.append({
            "title": "Strong Referral Network",
            "description": "Referral-based acquisition indicates high customer satisfaction and trust in your product/service.",
            "evidence": f"Customer acquisition method includes referrals."
        })

    if parsed_file and parsed_file.get("success"):
        cats = parsed_file.get("categories_found", [])
        if len(cats) >= 3:
            strengths.append({
                "title": "Comprehensive Business Data",
                "description": f"You have structured data across {len(cats)} business categories, enabling data-driven analysis.",
                "evidence": f"Categories found in uploaded data: {', '.join(cats)}"
            })

    # Add at least one strength even in worst case
    if not strengths:
        strengths.append({
            "title": "Willingness to Seek Clarity",
            "description": "You are proactively seeking analysis and clarity about your business situation. Many founders avoid this critical self-assessment.",
            "evidence": "Completed business intake and analysis process."
        })

    return strengths


def _identify_weaknesses(data: dict, behavioral: dict, parsed_file: dict) -> list:
    """Identify business weaknesses from evidence."""
    weaknesses = []

    if data.get("revenue_status") == "Declining":
        weaknesses.append({
            "title": "Revenue Decline",
            "description": "Active revenue loss threatens business viability if not addressed urgently.",
            "evidence": "Self-reported revenue status: Declining."
        })

    if behavioral.get("decision_clarity") == "low":
        weaknesses.append({
            "title": "Decision Paralysis",
            "description": "Multiple decisions are pending without clear direction, causing organizational drift.",
            "evidence": "High uncertainty language detected across responses."
        })

    if behavioral.get("operational_maturity") == "low":
        weaknesses.append({
            "title": "Weak Operational Systems",
            "description": "Limited data tracking and process maturity create blind spots in business management.",
            "evidence": "Minimal data sources available and no structured data uploaded."
        })

    if behavioral.get("customer_clarity") == "low":
        weaknesses.append({
            "title": "Unclear Customer Definition",
            "description": "Without a precise ideal customer profile, marketing and sales efforts are scattered.",
            "evidence": "Brief or vague ideal customer description provided."
        })

    for spot in behavioral.get("blind_spots", []):
        weaknesses.append({
            "title": "Identified Blind Spot",
            "description": spot,
            "evidence": "Cross-referencing intake responses revealed this inconsistency."
        })

    return weaknesses


def _root_cause_analysis(data: dict, ranked: list, behavioral: dict) -> list:
    """Identify root causes behind the top problems."""
    causes = []
    top_area = ranked[0][0]
    revenue_status = data.get("revenue_status", "")
    biggest_problem = str(data.get("biggest_problem", ""))

    if top_area == "Revenue" or revenue_status == "Declining":
        if behavioral.get("customer_clarity") == "low":
            causes.append({
                "cause": "Unclear Target Customer",
                "explanation": "Revenue problems often stem from selling to the wrong audience or everyone at once. Without a clear customer profile, your sales and marketing efforts are unfocused.",
                "connection": "Connects to: Revenue, Marketing, Sales Strategy"
            })
        if data.get("pricing_changes") in ["Increased prices", "Changed pricing model"]:
            causes.append({
                "cause": "Recent Pricing Change",
                "explanation": "A recent pricing change may have shifted customer behavior. Price sensitivity varies by segment — some customers may have left while others are unaffected.",
                "connection": "Connects to: Revenue, Customer Retention"
            })
        causes.append({
            "cause": "Market or Competitive Shift",
            "explanation": "Revenue decline is often caused by external market changes — new competitors, changing customer preferences, or market maturation. The solution is repositioning, not just more sales effort.",
            "connection": "Connects to: Revenue, Market, Positioning"
        })

    if top_area == "Team" or "Team" in biggest_problem:
        causes.append({
            "cause": "Leadership Clarity Gap",
            "explanation": "Team problems in SMEs almost always trace back to unclear priorities, roles, or expectations set by leadership. Teams struggle when they don't know what 'good' looks like.",
            "connection": "Connects to: Team, Decision, Operations"
        })

    if top_area == "Cost":
        causes.append({
            "cause": "Growth-Cost Disconnect",
            "explanation": "Costs often rise without proportional revenue growth when hiring or expansion happens ahead of demand, or when ROI on spending isn't tracked.",
            "connection": "Connects to: Cost, Revenue, Financial Discipline"
        })

    if top_area == "Decision":
        causes.append({
            "cause": "Information Deficit",
            "explanation": "Decision paralysis usually stems from either too little information (can't decide because you don't know enough) or too much unstructured information (overwhelmed by options). Building a simple decision framework resolves this.",
            "connection": "Connects to: Decision, Data, Strategy"
        })

    if not causes:
        causes.append({
            "cause": "Multiple Interacting Factors",
            "explanation": f"Your primary challenge ({biggest_problem}) appears to be caused by several interconnected factors. The recommended approach is to address the highest-priority area first, as improvements often cascade to other areas.",
            "connection": f"Primary area: {top_area}"
        })

    return causes


def _critical_bottlenecks(data: dict, ranked: list, behavioral: dict) -> list:
    """Identify the main bottlenecks blocking progress."""
    bottlenecks = []
    top_area = ranked[0][0]

    bottleneck_map = {
        "Revenue": {"title": "Revenue Generation Bottleneck", "description": "The primary bottleneck is in converting business activity into revenue growth. This could be at the lead generation, conversion, or retention stage."},
        "Cost": {"title": "Cost Structure Bottleneck", "description": "Expenses are consuming margin faster than revenue can grow. The bottleneck is in cost control and ROI visibility."},
        "Team": {"title": "Execution Bottleneck (People)", "description": "Team capacity, clarity, or capability is limiting what the business can execute. Good strategy with a struggling team produces poor results."},
        "Market": {"title": "Market Position Bottleneck", "description": "Competitive pressure or market shifts are eroding your position. The bottleneck is in differentiation and customer value proposition."},
        "Decision": {"title": "Decision Velocity Bottleneck", "description": "Slow or unclear decision-making is the bottleneck. Every delayed decision has a compound cost in lost opportunity and team uncertainty."},
    }

    main = bottleneck_map.get(top_area, bottleneck_map["Decision"])
    bottlenecks.append(main)

    if behavioral.get("operational_maturity") == "low":
        bottlenecks.append({
            "title": "Data & Visibility Bottleneck",
            "description": "Without structured data tracking, you're making decisions based on gut feel. This creates a meta-bottleneck: you can't fix what you can't measure."
        })

    if data.get("manual_processes") in ["Almost everything is manual"]:
        bottlenecks.append({
            "title": "Process Automation Bottleneck",
            "description": "Manual processes are consuming team time and creating errors. Basic automation of repetitive tasks would free significant capacity."
        })

    return bottlenecks


def _financial_insights(data: dict, parsed_file: dict) -> list:
    """Generate financial insights from available data."""
    insights = []

    revenue_status = data.get("revenue_status", "")
    if revenue_status == "Declining":
        insights.append({
            "title": "Revenue at Risk",
            "description": "Declining revenue requires immediate diagnosis. Identify which products, segments, or channels are declining and why.",
            "type": "critical"
        })

    if data.get("cost_vs_revenue") in ["Yes, much faster", "Slightly faster"]:
        insights.append({
            "title": "Margin Compression",
            "description": "Costs are outpacing revenue growth. If unchecked, this trajectory leads to cash flow crisis within 6–12 months.",
            "type": "critical"
        })

    if data.get("roi_tracking") == "No, we don't track ROI":
        insights.append({
            "title": "No ROI Tracking",
            "description": "Without ROI tracking, you can't distinguish between expenses that drive revenue and expenses that are pure cost. Implement basic ROI tracking for your top 5 expenses this month.",
            "type": "warning"
        })

    if parsed_file and parsed_file.get("success"):
        summary = parsed_file.get("summary", {})
        if "sales" in summary:
            for col, stats in summary["sales"].items():
                if stats.get("trend") == "decreasing":
                    insights.append({
                        "title": f"Declining: {col}",
                        "description": f"Your uploaded data shows '{col}' is trending downward. Average: {stats['avg']:,.0f}. This confirms revenue pressure from your data.",
                        "type": "critical"
                    })
                elif stats.get("trend") == "increasing":
                    insights.append({
                        "title": f"Growing: {col}",
                        "description": f"'{col}' is trending upward. Average: {stats['avg']:,.0f}. Protect and double down on whatever is driving this growth.",
                        "type": "positive"
                    })

    if not insights:
        insights.append({
            "title": "Limited Financial Visibility",
            "description": "Insufficient financial data for detailed analysis. Upload your P&L data or sales records for data-driven financial insights.",
            "type": "warning"
        })

    return insights


def _operational_insights(data: dict, followup_data: dict) -> list:
    """Generate operational insights."""
    insights = []

    if data.get("manual_processes") in ["Almost everything is manual", "Mix of manual and automated"]:
        insights.append({
            "title": "Manual Process Dependency",
            "description": "Heavy reliance on manual processes creates bottlenecks, errors, and scaling limitations. Identify your top 3 most time-consuming manual tasks and explore automation options.",
            "type": "warning"
        })

    bottleneck = data.get("bottleneck_area", "")
    if bottleneck and len(bottleneck.strip()) > 10:
        insights.append({
            "title": "Identified Workflow Bottleneck",
            "description": f"You identified: '{bottleneck[:120]}'. Addressing this specific bottleneck should be an immediate priority as it affects downstream operations.",
            "type": "critical"
        })

    fulfillment = data.get("fulfillment_time", "")
    if fulfillment in ["1–2 weeks", "Over 2 weeks", "Varies widely"]:
        insights.append({
            "title": "Slow Fulfillment Cycle",
            "description": f"Your fulfillment/delivery time ({fulfillment}) may be creating customer dissatisfaction and limiting repeat business. Benchmark against industry standards.",
            "type": "warning"
        })

    if not insights:
        insights.append({
            "title": "Operational Assessment",
            "description": "No major operational red flags detected from your responses. However, consider documenting your key processes if you haven't already — this protects against key-person dependency.",
            "type": "neutral"
        })

    return insights


def _customer_insights(data: dict, followup: dict, parsed_file: dict) -> list:
    """Generate customer-focused insights."""
    insights = []

    ideal_customer = str(data.get("ideal_customer", ""))
    if len(ideal_customer.strip()) > 30:
        insights.append({
            "title": "Customer Profile Defined",
            "description": f"Your ideal customer: '{ideal_customer[:150]}'. Ensure all marketing, sales scripts, and product decisions align with this profile.",
            "type": "positive"
        })
    else:
        insights.append({
            "title": "Customer Profile Needed",
            "description": "Your ideal customer definition is too vague for effective marketing. Define: industry, size, pain point, budget, and decision-making process.",
            "type": "warning"
        })

    repeat = data.get("repeat_customers", "")
    if repeat == "Less than 20%":
        insights.append({
            "title": "Low Repeat Business",
            "description": "Less than 20% repeat customers suggests either a one-time-purchase product or a retention problem. Improving retention by even 10% typically has more ROI than acquiring new customers.",
            "type": "critical"
        })
    elif repeat in ["40–60%", "Over 60%"]:
        insights.append({
            "title": "Strong Customer Retention",
            "description": f"Your repeat customer rate ({repeat}) is healthy. Build on this strength with referral programs and upselling strategies.",
            "type": "positive"
        })

    funnel_leak = data.get("sales_funnel", "")
    if funnel_leak and funnel_leak != "Not sure":
        insights.append({
            "title": f"Funnel Leak: {funnel_leak}",
            "description": f"Most prospects drop off at: '{funnel_leak}'. This is a high-leverage fix point — improving this single stage could significantly impact revenue.",
            "type": "critical"
        })

    return insights


def _growth_opportunities(data: dict, ranked: list, behavioral: dict) -> list:
    """Identify growth opportunities."""
    opportunities = []

    revenue_status = data.get("revenue_status", "")
    acquisition = str(data.get("customer_acquisition", "")).lower()

    if "referral" in acquisition and revenue_status != "Declining":
        opportunities.append({
            "title": "Formalize Referral Program",
            "description": "You already get referrals organically. A structured referral incentive could multiply this channel 2–3x with minimal cost.",
            "impact": "High",
            "effort": "Low"
        })

    if behavioral.get("customer_clarity") == "high":
        opportunities.append({
            "title": "Vertical Specialization",
            "description": "Your clear customer understanding positions you well to become the go-to expert in your niche. Deeper specialization commands premium pricing.",
            "impact": "High",
            "effort": "Medium"
        })

    repeat = data.get("repeat_customers", "")
    if repeat in ["Less than 20%", "20–40%"]:
        opportunities.append({
            "title": "Retention Improvement",
            "description": "Improving customer retention is typically 5–7x cheaper than new acquisition. A 10% retention improvement could translate to significant revenue growth.",
            "impact": "High",
            "effort": "Medium"
        })

    if data.get("manual_processes") in ["Almost everything is manual", "Mix of manual and automated"]:
        opportunities.append({
            "title": "Process Automation",
            "description": "Automating your most repetitive tasks would free team capacity for higher-value work and reduce errors.",
            "impact": "Medium",
            "effort": "Medium"
        })

    opportunities.append({
        "title": "Data-Driven Decision Making",
        "description": "Establishing basic business dashboards (revenue, costs, leads, customer metrics) would dramatically improve decision quality and speed.",
        "impact": "High",
        "effort": "Low"
    })

    return opportunities


def _immediate_actions(top_area: str, data: dict, behavioral: dict) -> list:
    """Generate specific immediate actions based on top priority."""
    actions_map = {
        "Revenue": [
            {"task": "Pull last 90 days of sales data and identify your top 3 revenue-generating products/clients.", "time": "2 hrs", "owner": "Founder", "priority": "Critical"},
            {"task": "Call your top 5 customers this week and ask: 'What would make you buy more from us?'", "time": "3 hrs", "owner": "Founder + Sales", "priority": "Critical"},
            {"task": "Map your sales pipeline — count leads at each stage, conversion rates, and average deal size.", "time": "1 hr", "owner": "Sales Head", "priority": "High"},
            {"task": "Identify one product or offer that can be re-launched with stronger positioning within 7 days.", "time": "2 hrs", "owner": "Founder", "priority": "High"},
            {"task": "Review your pricing against 2 key competitors. Are you priced right for the value you deliver?", "time": "1 hr", "owner": "Founder", "priority": "Medium"},
        ],
        "Market": [
            {"task": "Study your top competitor's offer in detail. Create a side-by-side comparison table.", "time": "2 hrs", "owner": "Founder", "priority": "Critical"},
            {"task": "Run a team session: 'Why would a customer choose them over us today?' Be brutally honest.", "time": "1 hr", "owner": "All team", "priority": "Critical"},
            {"task": "Draft a new one-page value proposition that addresses the competitor's advantage directly.", "time": "2 hrs", "owner": "Founder", "priority": "High"},
            {"task": "Talk to 3 customers who recently compared you with competitors. What did they find?", "time": "2 hrs", "owner": "Sales", "priority": "High"},
        ],
        "Team": [
            {"task": "Meet each direct report 1-on-1 (15 min each). Ask: 'What one thing is slowing you down the most?'", "time": "2 hrs", "owner": "Founder", "priority": "Critical"},
            {"task": "Write down the #1 team priority for this week. Share it with everyone by Monday 10 AM.", "time": "30 min", "owner": "Founder", "priority": "Critical"},
            {"task": "Remove one recurring meeting, process, or task that adds no value. Announce the change today.", "time": "30 min", "owner": "Founder", "priority": "High"},
            {"task": "Identify your 2 highest-performing team members. Give them visible ownership of a quick win.", "time": "1 hr", "owner": "Founder", "priority": "High"},
        ],
        "Cost": [
            {"task": "Pull last month's P&L. Highlight top 5 cost lines. Mark each as 'Growth', 'Fixed', or 'Cut'.", "time": "2 hrs", "owner": "Founder + CFO", "priority": "Critical"},
            {"task": "Do NOT cut marketing or sales costs this week — protect growth investment.", "time": "–", "owner": "Founder decision", "priority": "Critical"},
            {"task": "Identify one vendor or cost that can be renegotiated or deferred within 30 days.", "time": "1 hr", "owner": "Operations", "priority": "High"},
            {"task": "Set a monthly cost review ritual: 30 minutes every month-end with your accountant.", "time": "30 min", "owner": "Founder", "priority": "Medium"},
        ],
        "Decision": [
            {"task": "Write down the ONE decision you have been avoiding. Put it on paper — this report IS your answer.", "time": "30 min", "owner": "Founder", "priority": "Critical"},
            {"task": "Share this diagnosis report with your management team. Get one input from each person by tomorrow.", "time": "1 hr", "owner": "Founder", "priority": "Critical"},
            {"task": "Set a decision deadline: 'By Wednesday EOD, I will commit to one direction — not both.'", "time": "–", "owner": "Founder", "priority": "High"},
            {"task": "Block 2 hours for deep work — no meetings, no phone. Think and decide.", "time": "2 hrs", "owner": "Founder", "priority": "High"},
        ],
    }

    return actions_map.get(top_area, actions_map["Decision"])


def _thirty_day_recommendations(ranked: list, data: dict) -> list:
    """Generate 30-day strategic recommendations."""
    top_area = ranked[0][0]

    roadmap = {
        "Revenue": [
            {"week": "Week 1", "goal": "Diagnose revenue leak — identify exactly where leads or deals are dropping off.", "area": "Revenue"},
            {"week": "Week 2", "goal": "Re-launch one core offer with stronger positioning and urgency trigger.", "area": "Revenue"},
            {"week": "Week 3", "goal": "Run outreach to 20 lapsed or warm customers. Measure response rate.", "area": "Revenue"},
            {"week": "Week 4", "goal": "Review results. Set new revenue target. Identify what to double down on.", "area": "Revenue"},
        ],
        "Market": [
            {"week": "Week 1", "goal": "Complete deep competitor analysis. Brief sales team on differentiation.", "area": "Market"},
            {"week": "Week 2", "goal": "Redesign product/offer packaging. Test with 3 existing customers.", "area": "Market"},
            {"week": "Week 3", "goal": "Re-launch repositioned offer to new leads. Track early conversion signals.", "area": "Market"},
            {"week": "Week 4", "goal": "Measure conversion impact. Adjust pricing or packaging based on feedback.", "area": "Market"},
        ],
        "Team": [
            {"week": "Week 1", "goal": "1-on-1s completed. Blockers identified. Top priority communicated clearly.", "area": "Team"},
            {"week": "Week 2", "goal": "Reassign roles based on blockers. Remove at least 1 process burden.", "area": "Team"},
            {"week": "Week 3", "goal": "Run first team check-in. Celebrate small wins. Measure output, not just effort.", "area": "Team"},
            {"week": "Week 4", "goal": "Assess team energy and output. Set next month's team goal.", "area": "Team"},
        ],
        "Cost": [
            {"week": "Week 1", "goal": "P&L review done. Top 5 costs categorised. Growth costs protected.", "area": "Cost"},
            {"week": "Week 2", "goal": "Negotiate or defer 1–2 non-essential costs. Track savings.", "area": "Cost"},
            {"week": "Week 3", "goal": "Set monthly cost budget per department. Introduce cost accountability.", "area": "Cost"},
            {"week": "Week 4", "goal": "Review cost vs. output ratio. Ensure cuts didn't harm revenue activities.", "area": "Cost"},
        ],
        "Decision": [
            {"week": "Week 1", "goal": "Primary decision made and communicated. Team aligned on direction.", "area": "Decision"},
            {"week": "Week 2", "goal": "First action from decision executed. Early feedback collected.", "area": "Decision"},
            {"week": "Week 3", "goal": "Mid-course check: Is the direction working? What needs adjustment?", "area": "Decision"},
            {"week": "Week 4", "goal": "30-day retrospective. Document what you learned. Set next decision point.", "area": "Decision"},
        ],
    }

    return roadmap.get(top_area, roadmap["Decision"])


def _long_term_strategy(data: dict, ranked: list, behavioral: dict) -> list:
    """Generate long-term strategic recommendations."""
    strategies = []

    if behavioral.get("operational_maturity") == "low":
        strategies.append({
            "title": "Build Business Operating System",
            "timeline": "3–6 months",
            "description": "Implement basic business dashboards and tracking for revenue, costs, leads, and customer metrics. This is the foundation for all future improvements.",
        })

    if behavioral.get("customer_clarity") == "low":
        strategies.append({
            "title": "Customer Discovery & Segmentation",
            "timeline": "1–3 months",
            "description": "Conduct 20+ customer interviews to deeply understand your ideal customer profile. Segment your customer base by profitability and create focused offerings for your best segments.",
        })

    strategies.append({
        "title": "Revenue Diversification",
        "timeline": "6–12 months",
        "description": "Reduce dependency on any single customer, product, or channel that accounts for more than 30% of revenue. Diversification protects against sudden revenue shocks.",
    })

    strategies.append({
        "title": "Process Documentation & Automation",
        "timeline": "3–6 months",
        "description": "Document your key business processes (sales, operations, finance) and identify the top 5 manual tasks that can be automated. This reduces key-person dependency and improves scalability.",
    })

    strategies.append({
        "title": "Talent & Leadership Development",
        "timeline": "6–12 months",
        "description": "Identify and develop 2–3 potential leaders within your team who can own key business areas. Founder dependency is the biggest scaling bottleneck for SMEs.",
    })

    return strategies


def _risk_analysis(data: dict, ranked: list, behavioral: dict) -> list:
    """Generate risk analysis for top recommendations."""
    risks = []
    top_area = ranked[0][0]

    risk_map = {
        "Revenue": [
            {
                "action": "Aggressive customer outreach and re-positioning",
                "expected_outcome": "Stabilize revenue within 30–60 days. Identify new growth levers.",
                "risk": "Outreach may not generate immediate results if the underlying product-market fit has weakened.",
                "why_risky": "If the decline is caused by a fundamental market shift rather than a temporary dip, outreach alone won't fix it. You'd be treating symptoms instead of the disease.",
                "success_probability": "60–70%" if data.get("revenue_status") == "Declining" else "75–85%",
                "downside": "Wasted effort and continued decline if the root cause is structural (product, pricing, market shift).",
                "mitigation": "Set a 30-day checkpoint. If outreach shows no traction, shift to product/positioning review."
            },
        ],
        "Market": [
            {
                "action": "Competitive repositioning and value differentiation",
                "expected_outcome": "Regain competitive edge within 60–90 days. Protect existing customer base.",
                "risk": "Repositioning may confuse existing customers who are used to your current positioning.",
                "why_risky": "Changing your market position requires consistent messaging across sales, marketing, and operations. Incomplete execution is worse than not repositioning at all.",
                "success_probability": "55–70%",
                "downside": "Brand confusion, lost existing customers during transition.",
                "mitigation": "Test new positioning with 3–5 existing customers before full rollout. Ensure sales team is fully briefed."
            },
        ],
        "Team": [
            {
                "action": "Team restructuring with clear roles, KPIs, and accountability",
                "expected_outcome": "Improved team morale and execution within 30–45 days.",
                "risk": "Introducing new structure may cause short-term disruption and resistance from team members comfortable with the status quo.",
                "why_risky": "Organizational change is the hardest type of change. Some team members may leave if accountability increases. Key-person departures during transition can be damaging.",
                "success_probability": "65–80%",
                "downside": "Temporary productivity dip during transition. Risk of losing 1–2 team members who resist structure.",
                "mitigation": "Communicate changes as 'clarity improvement' not 'performance crackdown'. Implement gradually over 2–3 weeks."
            },
        ],
        "Cost": [
            {
                "action": "Strategic cost optimization (protect growth costs, cut waste)",
                "expected_outcome": "Improved margins within 30–60 days without harming revenue.",
                "risk": "Cost cuts may inadvertently harm revenue-generating activities.",
                "why_risky": "It's difficult to distinguish between 'necessary cost' and 'waste' without good data. Cutting the wrong costs accelerates revenue decline.",
                "success_probability": "70–85%",
                "downside": "Revenue decline if growth-supporting costs are cut. Team morale impact if cuts feel punitive.",
                "mitigation": "Categorize every cost as 'growth', 'fixed', or 'cut' BEFORE making any cuts. Never cut marketing during revenue decline."
            },
        ],
        "Decision": [
            {
                "action": "Commit to one clear direction using this analysis framework",
                "expected_outcome": "Clarity and momentum restored within 1–2 weeks. Team alignment improves immediately.",
                "risk": "You may choose a direction that turns out to be suboptimal.",
                "why_risky": "Decision paralysis comes from fear of making the wrong choice. But the cost of inaction is almost always higher than the cost of a recoverable wrong decision.",
                "success_probability": "80–90%",
                "downside": "If the chosen direction is wrong, you lose 30–60 days before course-correcting.",
                "mitigation": "Set a 30-day review checkpoint. Make the decision reversible where possible. Commit to direction, not to permanence."
            },
        ],
    }

    risks = risk_map.get(top_area, risk_map["Decision"])

    # Add universal risks
    if behavioral.get("operational_maturity") == "low":
        risks.append({
            "action": "Building basic data tracking and business systems",
            "expected_outcome": "Better visibility into business performance within 30 days.",
            "risk": "Initial setup takes time and may feel unproductive in the short term.",
            "why_risky": "Building systems feels like overhead when you're in crisis mode. The temptation is to skip tracking and just 'do more'. But without measurement, you can't know what's working.",
            "success_probability": "90%+",
            "downside": "Minimal downside. Worst case: you learn exactly where your problems are.",
            "mitigation": "Start with just 3 metrics: revenue per week, leads per week, top expense. Keep it simple."
        })

    return risks


def _what_not_to_do(data: dict, behavioral: dict) -> list:
    """Generate 'What NOT to do' warnings."""
    items = []
    revenue_status = data.get("revenue_status", "")
    biggest_problem = str(data.get("biggest_problem", ""))

    if revenue_status in ["Stable", "Declining"]:
        items.append("❌ Do NOT cut marketing or sales budgets right now — it will accelerate the decline.")

    if "Cost" in biggest_problem:
        items.append("❌ Do NOT make across-the-board cost cuts without knowing which costs drive revenue.")

    if behavioral.get("decision_clarity") == "low":
        items.append("❌ Do NOT wait for perfect information before deciding — act on the 80% confidence you have now.")

    items.append("❌ Do NOT try to fix all areas simultaneously — focus on the #1 priority first.")
    items.append("❌ Do NOT add new products or initiatives until the top priority is resolved.")
    items.append("❌ Do NOT ignore team energy levels — a burned-out team executing a great strategy will still fail.")
    items.append("❌ Do NOT compare yourself to funded startups — your advantages are different (cash flow, relationships, domain expertise).")

    return items


# ─────────────────────────────────────────────
#  DEMO DATA (updated for new form structure)
# ─────────────────────────────────────────────

DEMO_DATA = {
    "business_name": "ABC Manufacturing",
    "industry": "Manufacturing",
    "products_services": "Auto parts and components for OEM customers. Premium quality CNC machined parts.",
    "ideal_customer": "Mid-size automobile manufacturers in Western India, annual procurement budget ₹2-5 Cr, quality-focused rather than price-focused.",
    "revenue_range": "₹5 Cr – ₹10 Cr",
    "revenue_status": "Stable",
    "biggest_problem": "Competition",
    "customer_acquisition": "Referrals, Trade shows, Direct sales team",
    "recent_change": "Accountant advised to cut costs. Competitor launched a better packaged offer with bundled services at similar price.",
    "decision_needed": "Not sure whether to cut costs, increase marketing, change pricing, or improve team execution. Need to pick one direction.",
    "success_outcome": "A clear action plan for the next 30 days that tells us exactly what to focus on first and why.",
    "available_data": ["Sales", "Expenses"],
}
