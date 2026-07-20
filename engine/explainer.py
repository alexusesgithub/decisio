"""
Decisio — Explainable AI Layer
==========================================
Every recommendation this platform produces MUST pass through this module.

Core principle: Never guess. Never fabricate. Never output without evidence.

Structure of every output:
  {
    "claim":           str   — What the AI is saying
    "evidence":        list  — Specific data points that support it
    "confidence":      int   — 0–100 score
    "confidence_level": str  — "high" | "medium" | "low" | "insufficient"
    "source":          list  — Where each evidence came from
    "reasoning":       str   — Why this conclusion follows from the evidence
    "expected_outcome": str  — What happens if action is taken
    "risk_if_ignored": str   — What happens if nothing changes
    "requires_data":   list  — What additional data would improve confidence
    "ready":           bool  — False if confidence < THRESHOLD
  }

If confidence < THRESHOLD (60), the system must NOT output recommendations.
Instead it must generate targeted questions to fill the gap.
"""

from typing import Optional

# Minimum confidence to output a recommendation
CONFIDENCE_THRESHOLD = 60

# Minimum evidence count to trust a claim
MIN_EVIDENCE_COUNT = 2


def make_claim(
    claim: str,
    evidence: list,
    reasoning: str,
    expected_outcome: str,
    risk_if_ignored: str,
    sources: Optional[list] = None,
    requires_data: Optional[list] = None,
    confidence_override: Optional[int] = None,
) -> dict:
    """
    Wrap a recommendation in the evidence/confidence/reasoning structure.

    Args:
        claim: The core statement being made ("Revenue is declining due to X")
        evidence: List of specific data points supporting this claim
        reasoning: The logical chain from evidence to claim
        expected_outcome: What happens if the recommended action is taken
        risk_if_ignored: The cost of inaction
        sources: Where each evidence point came from (file, questionnaire, etc.)
        requires_data: What data would raise confidence further
        confidence_override: Manually set confidence (for deterministic scoring)

    Returns:
        Fully structured explainable claim dict
    """
    if sources is None:
        sources = ["questionnaire"] * len(evidence)
    if requires_data is None:
        requires_data = []

    # Calculate confidence from evidence quality
    if confidence_override is not None:
        confidence = max(0, min(100, confidence_override))
    else:
        confidence = _calculate_confidence(evidence, sources)

    level = _confidence_level(confidence)
    ready = confidence >= CONFIDENCE_THRESHOLD and len(evidence) >= MIN_EVIDENCE_COUNT

    return {
        "claim":            claim,
        "evidence":         evidence,
        "confidence":       confidence,
        "confidence_level": level,
        "source":           sources,
        "reasoning":        reasoning,
        "expected_outcome": expected_outcome,
        "risk_if_ignored":  risk_if_ignored,
        "requires_data":    requires_data,
        "ready":            ready,
    }


def insufficient_data_claim(what_is_missing: list, area: str) -> dict:
    """
    Return a structured 'insufficient data' response instead of fabricating.
    Templates should render this as 'Additional data required.'
    """
    return {
        "claim":            f"Insufficient data to diagnose {area}.",
        "evidence":         [],
        "confidence":       0,
        "confidence_level": "insufficient",
        "source":           [],
        "reasoning":        "Not enough data collected to form a reliable conclusion.",
        "expected_outcome": None,
        "risk_if_ignored":  None,
        "requires_data":    what_is_missing,
        "ready":            False,
    }


def wrap_rctmd_area(area: str, raw_score_data: dict, all_data: dict, parsed_file: Optional[dict] = None) -> dict:
    """
    Convert a raw RCTMD score into a fully explainable output.
    Builds evidence list from actual data points rather than hardcoded text.
    """
    evidence = []
    sources  = []

    # ── Revenue ────────────────────────────────────────────────────────
    if area == "Revenue":
        rev_status = all_data.get("revenue_status", "")
        rev_range  = all_data.get("revenue_range", all_data.get("revenue", ""))
        challenge  = all_data.get("biggest_challenge", "")

        if rev_status in ("Declining", "Below Target"):
            evidence.append(f"Founder reports revenue is '{rev_status}'")
            sources.append("questionnaire")

        if parsed_file and parsed_file.get("success"):
            summary = parsed_file.get("summary", {})
            for col, stats in summary.get("sales", {}).items():
                trend = stats.get("trend", "")
                avg   = stats.get("avg")
                if avg:
                    evidence.append(f"Uploaded data: {col} average = {avg:,.0f} | trend: {trend}")
                    sources.append("uploaded_file")
                    break

        if "revenue" in challenge.lower() or "sales" in challenge.lower():
            evidence.append(f"Founder identifies revenue as primary challenge: '{challenge[:80]}'")
            sources.append("questionnaire")

        missing = []
        if not parsed_file or not parsed_file.get("success"):
            missing.append("Monthly revenue data (CSV or Excel)")
        if not rev_status:
            missing.append("Current revenue trend (growing / flat / declining)")

    # ── Cost ───────────────────────────────────────────────────────────
    elif area == "Cost":
        profit_concern = all_data.get("profit_concern", "")
        challenge      = all_data.get("biggest_challenge", "")

        if profit_concern:
            evidence.append(f"Founder reports profit concern: '{profit_concern[:80]}'")
            sources.append("questionnaire")

        if parsed_file and parsed_file.get("success"):
            summary = parsed_file.get("summary", {})
            for col, stats in summary.get("expenses", {}).items():
                trend = stats.get("trend", "")
                avg   = stats.get("avg")
                if avg:
                    evidence.append(f"Uploaded data: {col} average = {avg:,.0f} | trend: {trend}")
                    sources.append("uploaded_file")
                    break

        if "cost" in challenge.lower() or "expense" in challenge.lower() or "margin" in challenge.lower():
            evidence.append(f"Founder identifies cost as primary challenge: '{challenge[:80]}'")
            sources.append("questionnaire")

        missing = []
        if not parsed_file or not parsed_file.get("success"):
            missing.append("Monthly expense data (CSV or Excel)")
        missing.append("Current gross margin percentage")

    # ── Team ───────────────────────────────────────────────────────────
    elif area == "Team":
        team_struggle = all_data.get("team_struggle", "")
        team_size     = all_data.get("team_size", "")
        challenge     = all_data.get("biggest_challenge", "")

        if team_struggle:
            evidence.append(f"Team struggle reported: '{team_struggle[:80]}'")
            sources.append("questionnaire")

        if team_size:
            evidence.append(f"Team size: {team_size}")
            sources.append("questionnaire")

        if "team" in challenge.lower() or "people" in challenge.lower() or "hire" in challenge.lower():
            evidence.append(f"Founder identifies team as primary challenge: '{challenge[:80]}'")
            sources.append("questionnaire")

        missing = ["Team turnover rate", "Number of open positions", "Employee satisfaction indicator"]

    # ── Market ─────────────────────────────────────────────────────────
    elif area == "Market":
        competitor_info = all_data.get("competitor_info", "")
        market_change   = all_data.get("market_change", "")
        challenge       = all_data.get("biggest_challenge", "")

        if competitor_info:
            evidence.append(f"Competitor context: '{competitor_info[:80]}'")
            sources.append("questionnaire")

        if market_change:
            evidence.append(f"Market change noted: '{market_change[:80]}'")
            sources.append("questionnaire")

        if "market" in challenge.lower() or "competitor" in challenge.lower() or "competition" in challenge.lower():
            evidence.append(f"Founder identifies market as primary challenge: '{challenge[:80]}'")
            sources.append("questionnaire")

        missing = ["Competitor names for intelligence analysis", "Current market share estimate", "Customer acquisition cost"]

    # ── Decision Clarity ───────────────────────────────────────────────
    else:
        decisions      = all_data.get("recent_decisions", "")
        decision_block = all_data.get("decision_block", "")
        challenge      = all_data.get("biggest_challenge", "")

        if decisions:
            evidence.append(f"Recent decisions noted: '{decisions[:80]}'")
            sources.append("questionnaire")

        if decision_block:
            evidence.append(f"Decision block identified: '{decision_block[:80]}'")
            sources.append("questionnaire")

        if "decision" in challenge.lower() or "clarity" in challenge.lower() or "direction" in challenge.lower():
            evidence.append(f"Founder identifies decision clarity as primary challenge: '{challenge[:80]}'")
            sources.append("questionnaire")

        missing = ["Recent major decisions list", "Number of postponed strategic decisions", "Leadership alignment score"]

    # ── Build the claim ────────────────────────────────────────────────
    ps = raw_score_data.get("priority_score", 0)
    severity = raw_score_data.get("severity", "medium")

    if not evidence:
        return {**raw_score_data, **insufficient_data_claim(missing, area)}

    confidence_override = min(95, 40 + len(evidence) * 15 + (5 if parsed_file and parsed_file.get("success") else 0))

    diagnosis_text = raw_score_data.get("diagnosis", "")
    if not diagnosis_text:
        diagnosis_text = f"{area} requires attention based on collected responses."

    claim_dict = make_claim(
        claim            = diagnosis_text,
        evidence         = evidence,
        reasoning        = f"PRICE score of {ps}/20 in {area} indicates {severity} severity. "
                           f"Evidence from {len(sources)} source(s): {', '.join(set(sources))}.",
        expected_outcome = raw_score_data.get("opportunity", f"Addressing {area} is expected to improve business performance."),
        risk_if_ignored  = f"Without action on {area}, the current situation is likely to worsen. "
                           f"PRICE priority rank justifies immediate attention.",
        sources          = sources,
        requires_data    = missing if len(evidence) < 3 else [],
        confidence_override = confidence_override,
    )

    # Merge original scores so templates don't break
    return {**raw_score_data, **claim_dict}


def validate_prediction_readiness(rctmd_results: dict, parsed_file: Optional[dict]) -> dict:
    """
    Check whether there is sufficient evidence to generate predictions.
    Returns {'ready': bool, 'reason': str, 'confidence': int, 'missing': list}
    """
    has_file      = bool(parsed_file and parsed_file.get("success"))
    has_sales_data = has_file and bool(parsed_file.get("summary", {}).get("sales"))
    has_expense_data = has_file and bool(parsed_file.get("summary", {}).get("expenses"))

    missing = []
    score   = 30

    if has_file:       score += 30
    if has_sales_data: score += 20
    if has_expense_data: score += 10

    if rctmd_results:  score += 10

    if not has_file:
        missing.append("Upload your monthly revenue/expense data (CSV or Excel)")
    if not has_sales_data:
        missing.append("Revenue time series (month-by-month)")
    if not has_expense_data:
        missing.append("Expense breakdown by category")
    if score < CONFIDENCE_THRESHOLD:
        missing.append("Complete the business intake questionnaire")

    return {
        "ready":      score >= CONFIDENCE_THRESHOLD,
        "confidence": score,
        "reason":     "Sufficient data for prediction." if score >= CONFIDENCE_THRESHOLD
                      else "Prediction unavailable. Additional business data required.",
        "missing":    missing,
    }


# ── Internal helpers ───────────────────────────────────────────────────────────

def _calculate_confidence(evidence: list, sources: list) -> int:
    """Determine confidence from evidence quantity and source diversity."""
    if not evidence:
        return 0

    base = min(len(evidence) * 18, 70)

    # Bonus for having file data (more trustworthy than self-report)
    if "uploaded_file" in sources:
        base += 20
    elif "followup" in sources:
        base += 8

    return min(base, 95)


def _confidence_level(score: int) -> str:
    if score >= 80: return "high"
    if score >= 60: return "medium"
    if score >= 30: return "low"
    return "insufficient"
