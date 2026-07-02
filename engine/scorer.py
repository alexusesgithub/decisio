"""
Monday Clarity AI — Scoring Engine
===================================
Framework: RCTMD (Revenue, Cost, Team, Market, Decision)
Priority:  PRICE (Profit Impact + Risk + Immediacy + Confidence - Effort)

Each PRICE component is scored 1–5.
Priority Score = P + R + I + C - E  (max = 20, min = -1)
"""

# ─────────────────────────────────────────────
#  RCTMD SCORING — rule-based, no AI needed
# ─────────────────────────────────────────────

def score_business(data: dict) -> dict:
    """
    Input: form data dict
    Output: dict with scores, diagnosis text, action plan
    """

    revenue_status   = data.get("revenue_status", "Flat")
    biggest_problem  = data.get("biggest_problem", "")
    competitor_info  = data.get("competitor_info", "")
    team_struggle    = data.get("team_struggle", "")
    decision_needed  = data.get("decision_needed", "")
    available_data   = data.get("available_data", [])
    recent_change    = data.get("recent_change", "")

    # ── PRICE scores for each RCTMD dimension ──────────────────────────────

    scores = {
        "Revenue":   _score_revenue(revenue_status, biggest_problem, available_data),
        "Cost":      _score_cost(biggest_problem, recent_change),
        "Team":      _score_team(team_struggle, biggest_problem),
        "Market":    _score_market(competitor_info, biggest_problem),
        "Decision":  _score_decision(decision_needed, biggest_problem),
    }

    # ── Sort by priority score descending ──────────────────────────────────
    ranked = sorted(scores.items(), key=lambda x: x[1]["priority_score"], reverse=True)

    top3 = ranked[:3]
    top_area = ranked[0][0]

    # ── Monday action plan based on top priority ──────────────────────────
    monday_plan   = _monday_actions(top_area, data)
    day7_checklist = _week1_checklist(ranked)
    day30_roadmap  = _day30_roadmap(ranked)
    what_not_todo  = _what_not_to_do(data)
    missing_data   = _missing_data_warnings(available_data)
    confidence     = _overall_confidence(scores)

    return {
        "scores":         scores,
        "ranked":         ranked,
        "top3":           top3,
        "top_area":       top_area,
        "monday_plan":    monday_plan,
        "day7_checklist": day7_checklist,
        "day30_roadmap":  day30_roadmap,
        "what_not_todo":  what_not_todo,
        "missing_data":   missing_data,
        "confidence":     confidence,
    }


# ─────────────────────────────────────────────
#  INDIVIDUAL DIMENSION SCORERS
# ─────────────────────────────────────────────

def _score_revenue(revenue_status, biggest_problem, available_data):
    # P — Profit Impact
    P = 5 if revenue_status == "Declining" else 4 if revenue_status == "Flat" else 2
    # R — Risk if ignored
    R = 5 if revenue_status == "Declining" else 4 if revenue_status == "Flat" else 2
    # I — Immediacy
    I = 5 if revenue_status == "Declining" else 4 if revenue_status == "Flat" else 2
    # C — Confidence (higher if sales data available)
    C = 4 if "Sales" in available_data else 3
    # E — Effort to fix (revenue problems need medium–high effort)
    E = 3

    diagnosis = {
        "Declining": "Revenue is actively shrinking. This is a survival-level threat. Immediate focus on top accounts and conversion pipeline is critical.",
        "Flat":      "Revenue has plateaued. Growth engine is stalled. Root cause is likely in positioning, offer clarity, or lead quality — not effort.",
        "Growing":   "Revenue is growing. Protect growth levers. Avoid cost cuts that reduce momentum."
    }.get(revenue_status, "Revenue status unclear.")

    return {
        "P": P, "R": R, "I": I, "C": C, "E": E,
        "priority_score": P + R + I + C - E,
        "diagnosis": diagnosis,
        "icon": "bi-graph-up-arrow",
        "color": "danger" if revenue_status == "Declining" else "warning" if revenue_status == "Flat" else "success",
    }


def _score_cost(biggest_problem, recent_change):
    is_cost_problem = "Cost" in biggest_problem or "cost" in recent_change.lower()

    P = 4 if is_cost_problem else 2
    R = 3 if is_cost_problem else 1
    I = 3 if is_cost_problem else 2
    C = 4 if is_cost_problem else 2
    E = 2  # Cost analysis is relatively low effort

    diagnosis = (
        "Rising costs are squeezing margin. The accountant's instinct to cut may be right — but cut strategically, not across the board. Identify the top 3 cost lines first."
        if is_cost_problem else
        "Cost structure appears stable. Do not let cost anxiety distract from the revenue and market opportunity. Protect investment in growth activities."
    )

    return {
        "P": P, "R": R, "I": I, "C": C, "E": E,
        "priority_score": P + R + I + C - E,
        "diagnosis": diagnosis,
        "icon": "bi-cash-stack",
        "color": "warning" if is_cost_problem else "success",
    }


def _score_team(team_struggle, biggest_problem):
    is_team_problem = (
        "Team" in biggest_problem or
        bool(team_struggle and len(team_struggle.strip()) > 10)
    )
    struggle_lower = team_struggle.lower() if team_struggle else ""
    is_severe = any(w in struggle_lower for w in ["tired", "burnt", "slow", "morale", "leaving", "quit"])

    P = 4 if is_severe else 3 if is_team_problem else 1
    R = 5 if is_severe else 3 if is_team_problem else 1
    I = 4 if is_severe else 3 if is_team_problem else 2
    C = 3  # Team issues are harder to quantify without HR data
    E = 4  # Team problems take longer to fix

    diagnosis = (
        "Team burnout is a hidden business risk. When the team is tired and slow, execution suffers across ALL areas. Fix team clarity before adding more pressure."
        if is_severe else (
        "Team is showing strain. Prioritise role clarity and quick wins to rebuild momentum."
        if is_team_problem else
        "Team performance appears adequate. Monitor but do not over-invest here right now.")
    )

    return {
        "P": P, "R": R, "I": I, "C": C, "E": E,
        "priority_score": P + R + I + C - E,
        "diagnosis": diagnosis,
        "icon": "bi-people",
        "color": "danger" if is_severe else "warning" if is_team_problem else "success",
    }


def _score_market(competitor_info, biggest_problem):
    has_competitor_threat = (
        "Competition" in biggest_problem or
        bool(competitor_info and len(competitor_info.strip()) > 10)
    )
    info_lower = competitor_info.lower() if competitor_info else ""
    is_packaging = any(w in info_lower for w in ["package", "offer", "bundle", "price", "launched", "new"])

    P = 5 if is_packaging else 4 if has_competitor_threat else 2
    R = 5 if has_competitor_threat else 2
    I = 5 if has_competitor_threat else 2
    C = 4 if has_competitor_threat else 2
    E = 3  # Repositioning takes moderate effort

    diagnosis = (
        "A competitor has improved their offer or packaging. This is a direct threat to your sales pipeline. You must respond with repositioning — not just marketing spend. Understand what they changed and why customers find it attractive."
        if has_competitor_threat else
        "No significant competitor threat identified. Stay alert but focus internal energy on revenue recovery."
    )

    return {
        "P": P, "R": R, "I": I, "C": C, "E": E,
        "priority_score": P + R + I + C - E,
        "diagnosis": diagnosis,
        "icon": "bi-shop",
        "color": "danger" if has_competitor_threat else "success",
    }


def _score_decision(decision_needed, biggest_problem):
    has_confusion = (
        "Decision Confusion" in biggest_problem or
        bool(decision_needed and len(decision_needed.strip()) > 10)
    )
    decision_lower = decision_needed.lower() if decision_needed else ""
    is_paralyzed = any(w in decision_lower for w in [
        "don't know", "not sure", "confused", "unclear", "which one", "both", "either"
    ])

    P = 4 if is_paralyzed else 3 if has_confusion else 2
    R = 5 if is_paralyzed else 4 if has_confusion else 2
    I = 5 if is_paralyzed else 4 if has_confusion else 2
    C = 3 if has_confusion else 4
    E = 2  # Decision clarity is relatively quick to achieve with a framework

    diagnosis = (
        "Decision paralysis is actively costing you. Every week without a clear priority choice means competitors gain ground and team morale drops further. This tool's output IS your decision — act on the top priority first."
        if is_paralyzed else (
        "There is a key decision pending. This tool will help you sequence it correctly."
        if has_confusion else
        "Decision clarity is relatively high. Execute on known priorities.")
    )

    return {
        "P": P, "R": R, "I": I, "C": C, "E": E,
        "priority_score": P + R + I + C - E,
        "diagnosis": diagnosis,
        "icon": "bi-bullseye",
        "color": "danger" if is_paralyzed else "warning" if has_confusion else "success",
    }


# ─────────────────────────────────────────────
#  OUTPUT GENERATORS
# ─────────────────────────────────────────────

def _monday_actions(top_area: str, data: dict) -> list:
    """Return 4–5 specific Monday morning actions based on top priority."""

    competitor_info = data.get("competitor_info", "competitor")
    revenue_status  = data.get("revenue_status", "Flat")

    actions_map = {
        "Revenue": [
            {"task": "Pull last 90 days of sales data and identify your top 3 revenue-generating products/clients.", "time": "2 hrs", "owner": "Founder"},
            {"task": "Call your top 5 customers and ask one question: 'What would make you buy more from us?'", "time": "3 hrs", "owner": "Founder + Sales Head"},
            {"task": "Map your current sales pipeline — count leads, conversion rate, and average deal size.", "time": "1 hr", "owner": "Sales Head"},
            {"task": "Identify one product or offer that can be re-launched with stronger positioning this week.", "time": "2 hrs", "owner": "Marketing/Founder"},
        ],
        "Market": [
            {"task": "Buy or study your competitor's offer in detail. Create a side-by-side comparison table.", "time": "2 hrs", "owner": "Founder"},
            {"task": "Host a 30-minute team session: 'Why would a customer choose them over us today?'", "time": "1 hr", "owner": "Founder + Sales"},
            {"task": "Draft a new one-page offer summary that addresses the competitor's advantage directly.", "time": "2 hrs", "owner": "Founder"},
            {"task": "Share the updated positioning with your top 3 sales reps and get their feedback.", "time": "1 hr", "owner": "Sales Head"},
        ],
        "Team": [
            {"task": "Meet each direct report 1-on-1 (15 min each). Ask: 'What one thing is slowing you down?'", "time": "2 hrs", "owner": "Founder"},
            {"task": "Clarify the #1 team priority for this week in writing — share it with everyone by 10 AM Monday.", "time": "30 min", "owner": "Founder"},
            {"task": "Remove one recurring meeting or process that adds no value. Announce the change today.", "time": "30 min", "owner": "Founder"},
            {"task": "Identify your 2 highest-performing team members and give them a visible quick win to own.", "time": "1 hr", "owner": "Founder"},
        ],
        "Cost": [
            {"task": "Pull last month's P&L. Highlight top 5 cost lines. Mark each as 'Growth', 'Fixed', or 'Cut'.", "time": "2 hrs", "owner": "Founder + CFO/Accountant"},
            {"task": "Do NOT cut marketing or sales costs this week — protect growth investment.", "time": "–", "owner": "Founder decision"},
            {"task": "Identify one vendor or cost that can be renegotiated or deferred within 30 days.", "time": "1 hr", "owner": "Operations Head"},
            {"task": "Set a monthly cost review ritual: 30 minutes every month-end with your accountant.", "time": "30 min setup", "owner": "Founder"},
        ],
        "Decision": [
            {"task": "Write down the one decision you have been avoiding. Put it on paper. This tool's diagnosis IS your answer.", "time": "30 min", "owner": "Founder"},
            {"task": "Share this diagnosis report with your management team. Ask for one input from each person.", "time": "1 hr", "owner": "Founder"},
            {"task": "Set a decision deadline: 'By Wednesday EOD, I will commit to Option A or B — not both.'", "time": "–", "owner": "Founder"},
            {"task": "Block 2 hours on Monday afternoon for deep work — no meetings, no WhatsApp. Think and decide.", "time": "2 hrs", "owner": "Founder"},
        ],
    }

    return actions_map.get(top_area, actions_map["Decision"])


def _week1_checklist(ranked: list) -> list:
    """7-day checklist based on top 3 priorities."""
    items = []
    day = 1
    for area, score_data in ranked[:3]:
        if area == "Revenue":
            items.append({"day": f"Day {day}–{day+1}", "task": "Audit sales pipeline and top customer conversations.", "area": area})
        elif area == "Market":
            items.append({"day": f"Day {day}–{day+1}", "task": "Complete competitor analysis and draft new positioning.", "area": area})
        elif area == "Team":
            items.append({"day": f"Day {day}–{day+1}", "task": "1-on-1 check-ins + communicate this week's #1 priority.", "area": area})
        elif area == "Cost":
            items.append({"day": f"Day {day}–{day+1}", "task": "Review P&L and categorise top cost lines.", "area": area})
        elif area == "Decision":
            items.append({"day": f"Day {day}–{day+1}", "task": "Commit to primary action. Communicate decision to team.", "area": area})
        day += 2
    items.append({"day": "Day 7", "task": "Review week results. What moved? What is still blocked? Set next week's priority.", "area": "Review"})
    return items


def _day30_roadmap(ranked: list) -> list:
    """30-day roadmap with 3 phases."""
    top_area = ranked[0][0]

    roadmap = {
        "Revenue": [
            {"week": "Week 1", "goal": "Diagnose revenue leak — where exactly are leads or deals dropping off?"},
            {"week": "Week 2", "goal": "Re-launch one core offer with stronger positioning and urgency trigger."},
            {"week": "Week 3", "goal": "Run outreach to 20 lapsed or warm customers. Measure response rate."},
            {"week": "Week 4", "goal": "Review results. Set new revenue target. Identify what to double down on."},
        ],
        "Market": [
            {"week": "Week 1", "goal": "Deep-dive competitor offer. Build comparison table. Brief sales team."},
            {"week": "Week 2", "goal": "Redesign product/offer packaging. Test with 3 existing customers for feedback."},
            {"week": "Week 3", "goal": "Re-launch repositioned offer to new leads. Track early signals."},
            {"week": "Week 4", "goal": "Measure conversion impact. Adjust pricing or packaging based on feedback."},
        ],
        "Team": [
            {"week": "Week 1", "goal": "1-on-1s done. Blockers identified. Top priority communicated clearly."},
            {"week": "Week 2", "goal": "Reassign roles or tasks based on blockers. Remove at least 1 process burden."},
            {"week": "Week 3", "goal": "Run first team check-in. Celebrate small wins. Measure output, not effort."},
            {"week": "Week 4", "goal": "Assess team energy and output. Set next month's team goal."},
        ],
        "Cost": [
            {"week": "Week 1", "goal": "P&L review done. Top 5 costs categorised. Growth costs protected."},
            {"week": "Week 2", "goal": "Negotiate or defer 1–2 non-essential costs. Track savings."},
            {"week": "Week 3", "goal": "Set monthly cost budget per department. Introduce cost accountability."},
            {"week": "Week 4", "goal": "Review cost vs. output ratio. Ensure cuts did not harm revenue activities."},
        ],
        "Decision": [
            {"week": "Week 1", "goal": "Primary decision made and communicated. Team aligned on direction."},
            {"week": "Week 2", "goal": "First action from decision executed. Early feedback collected."},
            {"week": "Week 3", "goal": "Mid-course check: Is the direction working? What needs adjustment?"},
            {"week": "Week 4", "goal": "30-day retrospective. Document what you learned. Set next decision point."},
        ],
    }

    return roadmap.get(top_area, roadmap["Decision"])


def _what_not_to_do(data: dict) -> list:
    """Generate 'What NOT to do' warnings based on situation."""
    items = []
    revenue_status  = data.get("revenue_status", "")
    biggest_problem = data.get("biggest_problem", "")

    if revenue_status in ["Flat", "Declining"]:
        items.append("❌ Do NOT cut marketing or sales budgets right now — it will accelerate the decline.")

    if "Cost" in biggest_problem:
        items.append("❌ Do NOT make broad cost cuts without knowing which costs are linked to revenue generation.")

    items.append("❌ Do NOT try to fix all 5 RCTMD areas at the same time — you will make no progress on any.")
    items.append("❌ Do NOT wait for perfect data before deciding — act on the 80% confidence you already have.")
    items.append("❌ Do NOT add new products, services, or initiatives until the top priority is resolved.")
    items.append("❌ Do NOT ignore your team's energy level — a tired team executing a great plan will still fail.")

    return items


def _missing_data_warnings(available_data: list) -> list:
    """Warn about data gaps that reduce diagnosis confidence."""
    warnings = []
    if "Sales" not in available_data:
        warnings.append("⚠️ No sales data provided — revenue diagnosis confidence is reduced. Pull last 90 days of sales data.")
    if "Leads" not in available_data:
        warnings.append("⚠️ No lead/pipeline data — cannot confirm if revenue issue is a lead problem or conversion problem.")
    if "Expenses" not in available_data:
        warnings.append("⚠️ No expense data — cost diagnosis is based on your description only. Pull P&L before acting.")
    if "Customer Data" not in available_data:
        warnings.append("⚠️ No customer data — repeat purchase and churn patterns are unknown. This is a blind spot.")
    if not warnings:
        warnings.append("✅ Good data coverage. Diagnosis confidence is high.")
    return warnings


def _overall_confidence(scores: dict) -> int:
    """Calculate overall confidence % as average of C scores."""
    c_scores = [v["C"] for v in scores.values()]
    avg_c = sum(c_scores) / len(c_scores)
    # C is 1–5, map to 40%–95%
    return int(40 + (avg_c - 1) * (55 / 4))


# ─────────────────────────────────────────────
#  DEMO DATA
# ─────────────────────────────────────────────

DEMO_DATA = {
    "business_name":   "ABC Manufacturing",
    "industry":        "Manufacturing",
    "revenue_range":   "₹5 Cr – ₹10 Cr",
    "revenue_status":  "Flat",
    "biggest_problem": "Competition",
    "recent_change":   "Accountant advised to cut costs. No other major structural change.",
    "competitor_info": "Competitor launched a better packaged offer with bundled services at similar price.",
    "team_struggle":   "Team is tired and slow. Morale is low. Sales team is demotivated after losing a few deals.",
    "decision_needed": "Not sure whether to cut costs, increase marketing, change pricing, or improve team execution.",
    "available_data":  ["Sales", "Expenses"],
}
