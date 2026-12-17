"""
Decisio — Investigation Engine
==============================
Runs the founder interview that follows a data upload, without needing an LLM.

1. ``next_step``      picks the single most useful question to ask next, from
                      the curated bank in ``information_gain.QUESTION_BANK``,
                      aimed at the company's highest-ranked RCTMD dimensions.
2. ``apply_answers``  folds the founder's answers back into the RCTMD scores.
                      Each answer nudges the PRICE factors of the dimension it
                      speaks to, so the final ranking reflects both the data and
                      what the founder knows that the data can't show.

Everything here is deterministic: the same data and answers always produce the
same questions and scores, and every adjustment is recorded as evidence.
"""
from typing import Any, Dict, List, Optional

try:
    from engine.information_gain import QUESTION_BANK
except ImportError:  # engine/ is also put on sys.path directly by app.py
    from information_gain import QUESTION_BANK

MAX_QUESTIONS = 3
DIMENSIONS = ("Revenue", "Cost", "Team", "Market", "Decision")

# Which RCTMD dimension each question-bank category informs.
CATEGORY_DIMENSION = {
    "Revenue": "Revenue",
    "Marketing": "Revenue",
    "Finance": "Cost",
    "Inventory": "Cost",
    "Operations": "Team",
    "Team": "Team",
    "Customers": "Market",
    "Strategy": "Decision",
}
# Strategy questions that are really about the market.
QUESTION_DIMENSION_OVERRIDES = {
    "q_competitor_moves": "Market",
    "q_differentiation": "Market",
}

# Questions whose wording assumes something about the business. They are only
# asked when that assumption holds, e.g. "How long has revenue been declining?"
# is never put to a company whose revenue is growing.
PRECONDITIONS = {
    "q_rev_duration": lambda f: f["revenue_trend"] == "decreasing" or f["stated_revenue_problem"],
    "q_rev_segments": lambda f: f["revenue_trend"] == "decreasing" or f["stated_revenue_problem"],
    "q_pricing_response": lambda f: f["cost_trend"] == "increasing" or f["stated_cost_problem"],
    "q_churn_rate": lambda f: f["customer_trend"] == "decreasing" or f["top"] == "Market",
}

# Severity of each option for multiple-choice questions, in option order:
# +1 = makes the problem look worse, 0 = neutral, -1 = reassuring.
OPTION_SEVERITY = {
    "q_rev_duration": [-1, 0, 1, 1],
    "q_orders_trend": [1, 1, 1, -1],
    "q_pricing_response": [-1, 0, 1, 1],
    "q_cashflow": [-1, 0, 1, 1],
    "q_cac_trend": [1, 0, 0, -1],
    "q_capacity_limit": [1, 0, 0, 0],
    "q_quality_complaints": [1, 1, 0, -1],
    "q_stockout": [1, 0, -1, -1],
}

_WORSE = (
    "declin", "drop", "fell", "fall", "down", "lost", "losing", "worse", "churn",
    "cancel", "left", "resign", "quit", "burn", "negative", "late", "delay",
    "complain", "stuck", "avoid", "overdue", "unpaid", "shrink", "cut", "behind",
    "struggl", "tight", "pressure", "undercut", "cheaper",
)
_BETTER = (
    "stable", "growing", "grew", "improv", "increas", "strong", "healthy",
    "no issue", "fine", "good", "better", "ahead", "positive", "loyal", "happy",
)
_UNKNOWN = ("don't know", "dont know", "not sure", "unsure", "not tracked", "no idea", "n/a")


def _question(qid: str) -> Optional[Dict[str, Any]]:
    return next((q for q in QUESTION_BANK if q["id"] == qid), None)


def dimension_for(question: Dict[str, Any]) -> str:
    return QUESTION_DIMENSION_OVERRIDES.get(
        question["id"], CATEGORY_DIMENSION.get(question["target_category"], "Decision")
    )


def _facts(context: Dict[str, Any]) -> Dict[str, Any]:
    kpis = context.get("calculated_kpis", {}) or {}
    profile = context.get("company_profile", {}) or {}
    problem = str(profile.get("biggest_problem", "")).lower()
    return {
        "revenue_trend": (kpis.get("revenue") or {}).get("trend"),
        "cost_trend": (kpis.get("cost") or {}).get("trend"),
        "customer_trend": (kpis.get("customers") or {}).get("trend"),
        "stated_revenue_problem": any(w in problem for w in ("revenue", "sales")),
        "stated_cost_problem": any(w in problem for w in ("cost", "margin", "expense")),
        "top": (context.get("rctmd_diagnosis") or {}).get("top_area"),
    }


def _ranked_dimensions(context: Dict[str, Any]) -> List[str]:
    scores = (context.get("rctmd_diagnosis") or {}).get("scores", {}) or {}
    return sorted(scores, key=lambda d: scores[d].get("priority_score", 0), reverse=True)


def _select_question(context: Dict[str, Any], answers: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    asked = {a.get("qid") for a in answers}
    asked_dims = [a.get("dimension") for a in answers]
    ranked = _ranked_dimensions(context)
    weight = {dim: 30 - 10 * i for i, dim in enumerate(ranked[:3])}
    facts = _facts(context)

    best, best_score = None, float("-inf")
    for q in QUESTION_BANK:
        if q["id"] in asked:
            continue
        condition = PRECONDITIONS.get(q["id"])
        if condition and not condition(facts):
            continue
        dim = dimension_for(q)
        score = weight.get(dim, 0) + q.get("expected_gain", 10)
        # Spread the three questions across dimensions rather than drilling one.
        score -= 18 * asked_dims.count(dim)
        # Multiple-choice questions are quicker to answer and score precisely.
        if q.get("type") == "select":
            score += 3
        if score > best_score:
            best, best_score = q, score
    return best


def _reasoning(context: Dict[str, Any], answers: List[Dict[str, Any]]) -> Dict[str, Any]:
    """The analyst panel shown above the question, built from the real diagnosis."""
    rctmd = context.get("rctmd_diagnosis") or {}
    top = rctmd.get("top_area", "Revenue")
    top_score = (rctmd.get("scores") or {}).get(top, {})
    causes = context.get("root_causes") or []
    lead = causes[0] if causes else {}

    evidence = [c["observed_fact"] for c in causes if c.get("observed_fact")][:3]
    evidence += [f"Founder: {a['a']}" for a in answers if a.get("a")][-2:]
    if not evidence:
        evidence = top_score.get("evidence", [])[:2]

    risks = (context.get("risk_analysis") or {}).get("risks") or [{}]
    return {
        "observed": lead.get("observed_fact") or top_score.get("diagnosis")
        or "Company profile reviewed; no time-series data uploaded yet.",
        "why_it_matters": risks[0].get("impact")
        or f"{top} is the highest-priority dimension and drives the rest of the plan.",
        "possible_driver": lead.get("possible_cause") or top_score.get("diagnosis", ""),
        "evidence": evidence,
    }


def next_step(context: Dict[str, Any], answers: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    The investigation state after ``answers``: analyst reasoning, a confidence
    score, and the next question, or ``next_question=None`` when finished.
    """
    rctmd = context.get("rctmd_diagnosis") or {}
    base = rctmd.get("confidence", 70)
    if isinstance(base, dict):
        base = base.get("score", 70)
    confidence = min(97, int(base))

    step = _reasoning(context, answers)
    step["confidence_score"] = confidence

    question = None if len(answers) >= MAX_QUESTIONS else _select_question(context, answers)
    if question is None:
        step.update(next_question=None, missing_information="Nothing further needed to prioritise.")
        return step

    dim = dimension_for(question)
    step["missing_information"] = f"{question['target_metric']} ({dim}): {question['why']}"
    step["next_question"] = {
        "qid": question["id"],
        "dimension": dim,
        "question": question["text"],
        "why": question["why"],
        "type": question.get("type", "textarea"),
        "options": question.get("options") or [],
        "placeholder": question.get("placeholder", "Type your answer..."),
        "number": len(answers) + 1,
        "total": MAX_QUESTIONS,
    }
    return step


def answer_severity(qid: Optional[str], answer: str) -> Optional[int]:
    """+1 worse, 0 neutral, -1 better; ``None`` when the founder doesn't know."""
    text = (answer or "").strip().lower()
    if not text or any(u in text for u in _UNKNOWN):
        return None
    q = _question(qid) if qid else None
    if q and q.get("options") and qid in OPTION_SEVERITY:
        for option, severity in zip(q["options"], OPTION_SEVERITY[qid]):
            if option.lower() == text:
                return severity
    worse = sum(w in text for w in _WORSE)
    better = sum(w in text for w in _BETTER)
    return (worse > better) - (better > worse)


def apply_answers(rctmd: Dict[str, Any], answers: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Adjust RCTMD PRICE factors from the founder's answers, then re-rank.

    A worrying answer raises Risk and Immediacy for its dimension, a reassuring
    one lowers them, and any concrete answer raises Confidence (the founder has
    confirmed the evidence). Scores always equal P + R + I + C - E.
    """
    scores = rctmd.get("scores") or {}
    applied = 0
    for a in answers or []:
        dim = a.get("dimension")
        if dim not in scores:
            continue
        s = scores[dim]
        severity = answer_severity(a.get("qid"), a.get("a", ""))
        if severity is None:
            s["C"] = max(1, s.get("C", 3) - 1)
            note = "Founder could not confirm this, which lowers confidence"
        else:
            s["R"] = min(5, max(1, s.get("R", 3) + severity))
            s["I"] = min(5, max(1, s.get("I", 3) + severity))
            s["C"] = min(5, s.get("C", 3) + 1)
            s["confidence"] = min(97, s.get("confidence", 60) + 6)
            note = {1: "raises urgency", 0: "confirms the picture", -1: "lowers urgency"}[severity]
        answer_text = str(a.get("a", "")).strip()
        if len(answer_text) > 140:
            answer_text = answer_text[:137] + "..."
        s.setdefault("evidence", []).append(f"Founder: \"{answer_text}\" ({note})")
        applied += 1

    for s in scores.values():
        s["priority_score"] = s["P"] + s["R"] + s["I"] + s["C"] - s["E"]

    ranked = sorted(scores.items(), key=lambda x: x[1]["priority_score"], reverse=True)
    rctmd["ranked"] = ranked
    rctmd["top3"] = ranked[:3]
    rctmd["top_area"] = ranked[0][0] if ranked else rctmd.get("top_area")
    if scores:
        mean_conf = sum(s.get("confidence", 60) for s in scores.values()) / len(scores)
        rctmd["confidence"] = min(97, int(mean_conf) + 2 * applied)
    rctmd["founder_answers_applied"] = applied
    return rctmd
