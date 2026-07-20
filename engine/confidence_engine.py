"""
Confidence Engine
=================
Calculates confidence per business domain and computes Decision Confidence.

Domain confidence is seeded from intake data so the dashboard is never empty.
Decision Confidence = weighted average of critical domain confidence scores.
"""
from typing import Dict, List

# Domains tracked by the investigation engine
DOMAINS = ["Revenue", "Finance", "Marketing", "Operations", "Team", "Customers", "Inventory", "Strategy"]

# Domain importance weights for Decision Confidence calculation
DOMAIN_WEIGHTS: Dict[str, float] = {
    "Revenue":    1.0,
    "Finance":    0.90,
    "Marketing":  0.85,
    "Strategy":   0.80,
    "Customers":  0.75,
    "Operations": 0.65,
    "Team":       0.60,
    "Inventory":  0.55,
}

# Intake signals that seed initial domain confidence (before any questions are asked)
INTAKE_SEED_RULES: List[tuple] = [
    # (category, metric_substring, domain, seed_confidence)
    ("Revenue",  "Revenue Trend",        "Revenue",    45),
    ("Revenue",  "Revenue Range",        "Revenue",    30),
    ("Finance",  "Supplier Cost",        "Finance",    40),
    ("Finance",  "Margin Compression",   "Finance",    35),
    ("Finance",  "Cash Flow",            "Finance",    40),
    ("Marketing","Lead Volume",          "Marketing",  35),
    ("Marketing","CAC",                  "Marketing",  30),
    ("Marketing","Acquisition Channel",  "Marketing",  25),
    ("Strategy", "Problem Area",         "Strategy",   20),
    ("Strategy", "Competitive Threat",   "Strategy",   35),
    ("Strategy", "Industry",             "Strategy",   15),
    ("Team",     "Burnout",              "Team",       40),
    ("Team",     "Turnover",             "Team",       35),
    ("Customers","Churn",                "Customers",  40),
    ("Inventory","Dead Stock",           "Inventory",  40),
    ("Inventory","Stockout",             "Inventory",  35),
    ("Operations","Bottleneck",          "Operations", 35),
    ("Operations","Delivery Quality",    "Operations", 30),
]


def calculate_domain_confidence(evidence_db: list) -> Dict[str, int]:
    """
    Calculates confidence per domain as a 0–100 integer percentage.

    Algorithm:
    1. Start each domain at base_seed (0) 
    2. For each piece of evidence, add (confidence × weight) to domain score
    3. Cap at 100%

    Returns: {"Revenue": 65, "Finance": 40, ...}
    """
    domain_raw: Dict[str, float] = {d: 0.0 for d in DOMAINS}
    domain_count: Dict[str, int] = {d: 0 for d in DOMAINS}

    for ev in evidence_db:
        cat = ev.category
        if cat in domain_raw:
            domain_raw[cat] += float(ev.confidence)
            domain_count[cat] += 1

    result: Dict[str, int] = {}
    for d in DOMAINS:
        count = domain_count[d]
        raw = domain_raw[d]
        if count == 0:
            # Unknown domain — shown as 0 (will glow in UI)
            result[d] = 0
        else:
            # Normalize: 3+ pieces of strong evidence ≈ 85% confidence
            # Scales as: 1 piece ≈ 35%, 2 pieces ≈ 60%, 3 pieces ≈ 80%, 5+ ≈ 95%
            norm = min(int((raw / 3.0) * 100), 97)
            # Penalize if only 1 piece of evidence (could be unreliable)
            if count == 1:
                norm = int(norm * 0.7)
            result[d] = norm

    return result


def seed_domain_confidence_from_intake(evidence_db: list) -> Dict[str, int]:
    """
    Calculates domain confidence and ensures intake signals seed baseline values.
    This prevents the dashboard from showing 0% on all domains initially.
    """
    base = calculate_domain_confidence(evidence_db)

    # Apply seed boosts from intake evidence
    for ev in evidence_db:
        if ev.source in ("intake", "intake_change", "excel"):
            for seed_cat, seed_met, domain, seed_val in INTAKE_SEED_RULES:
                if ev.category == seed_cat and seed_met.lower() in ev.metric.lower():
                    if base[domain] < seed_val:
                        base[domain] = seed_val

    return base


def calculate_decision_confidence(domain_confidence: Dict[str, int], active_hypotheses: list) -> int:
    """
    Global Decision Confidence — the single number driving when the interview ends.
    
    Algorithm:
    1. Weighted average of all domain confidence scores
    2. Boost from hypothesis confidence (confirmed hypotheses add certainty)
    3. Penalize if critical domains (Revenue, Finance) are unknown
    
    Returns: integer 0–100 (interview ends at >= 90)
    """
    if not domain_confidence:
        return 0

    # Weighted sum
    weighted_sum = 0.0
    weight_total = 0.0
    for domain, score in domain_confidence.items():
        w = DOMAIN_WEIGHTS.get(domain, 0.5)
        weighted_sum += score * w
        weight_total += w

    base_conf = (weighted_sum / weight_total) if weight_total > 0 else 0.0

    # Hypothesis confirmation boost
    hyp_bonus = 0.0
    if active_hypotheses:
        confirmed = [h for h in active_hypotheses if h.status == "Confirmed"]
        supported = [h for h in active_hypotheses if h.status == "Supported"]
        hyp_bonus = min(len(confirmed) * 8 + len(supported) * 3, 20)

    # Critical domain penalty (unknown Revenue or Finance = must investigate)
    rev_score = domain_confidence.get("Revenue", 0)
    fin_score = domain_confidence.get("Finance", 0)
    penalty = 0
    if rev_score < 20:
        penalty += 15
    if fin_score < 20:
        penalty += 10

    final = int(base_conf + hyp_bonus - penalty)
    return max(0, min(final, 100))


def get_weak_domains(domain_confidence: Dict[str, int], threshold: int = 40) -> List[str]:
    """Returns domains with confidence below threshold — should be investigated next."""
    return [d for d, score in domain_confidence.items() if score < threshold]


def get_domain_status(score: int) -> str:
    """Returns display status for a domain score."""
    if score >= 80:
        return "CERTAIN"
    elif score >= 50:
        return "PARTIAL"
    elif score >= 20:
        return "EXPLORING"
    else:
        return "UNKNOWN"
