"""
Hypothesis Engine
=================
Generates, evaluates, and prioritizes business hypotheses.

A hypothesis describes a possible root cause or strategic explanation for what is happening
in the business. Multiple hypotheses are always maintained simultaneously.

Each hypothesis specifies:
  - Which evidence it needs to be confirmed
  - Which evidence it already has
  - Its current confidence (0.0 - 1.0)
  - Its status: "Investigating", "Supported", "Confirmed", "Rejected"
"""
from typing import List, Dict, Tuple, Optional

DOMAIN_WEIGHTS = {
    "Revenue": 1.0,
    "Finance": 0.9,
    "Marketing": 0.85,
    "Strategy": 0.8,
    "Customers": 0.8,
    "Operations": 0.7,
    "Team": 0.65,
    "Inventory": 0.6,
}


class Hypothesis:
    """A falsifiable business hypothesis that the investigation engine tries to confirm or reject."""

    def __init__(
        self,
        id: str,
        description: str,
        short_label: str,
        required_evidence: List[Tuple[str, str]],
        related_domain: str,
        trigger_signals: Optional[List[Tuple[str, str]]] = None,
        priority_weight: float = 1.0,
        investigation_focus: str = "",
    ):
        self.id = id
        self.description = description
        self.short_label = short_label
        self.required_evidence = required_evidence        # [(category, metric), ...]
        self.related_domain = related_domain
        self.trigger_signals = trigger_signals or []      # Intake signals that activate this hypothesis
        self.priority_weight = priority_weight
        self.investigation_focus = investigation_focus or description

        # Runtime state
        self.confidence: float = 0.0
        self.status: str = "Investigating"                # "Investigating", "Supported", "Confirmed", "Rejected"
        self.supporting_evidence: List = []
        self.missing_evidence: List[Tuple[str, str]] = required_evidence.copy()

    def evaluate(self, context_evidence: list) -> None:
        """Re-evaluate confidence and status based on current evidence pool."""
        self.supporting_evidence = []
        self.missing_evidence = []
        matched = set()
        confidence_sum = 0.0

        for req_cat, req_met in self.required_evidence:
            found = False
            for ev in context_evidence:
                if ev.category == req_cat and (
                    req_met.lower() in ev.metric.lower() or ev.metric.lower() in req_met.lower()
                ):
                    self.supporting_evidence.append(ev)
                    matched.add((req_cat, req_met))
                    confidence_sum += ev.confidence
                    found = True
                    break
            if not found:
                self.missing_evidence.append((req_cat, req_met))

        total = len(self.required_evidence)
        if total > 0 and matched:
            match_ratio = len(matched) / total
            avg_ev_conf = confidence_sum / len(matched)
            raw_conf = match_ratio * avg_ev_conf * self.priority_weight
        else:
            raw_conf = 0.0

        self.confidence = min(raw_conf, 1.0)

        # Status transitions
        if self.confidence >= 0.85:
            self.status = "Confirmed"
        elif self.confidence >= 0.5:
            self.status = "Supported"
        elif self.confidence >= 0.15:
            self.status = "Investigating"
        else:
            self.status = "Insufficient Evidence"

    def is_triggered_by_intake(self, intake_evidence: list) -> bool:
        """Returns True if any intake signal matches a trigger for this hypothesis."""
        if not self.trigger_signals:
            return True  # No trigger restriction = always active
        for trig_cat, trig_met in self.trigger_signals:
            for ev in intake_evidence:
                if ev.category == trig_cat and trig_met.lower() in ev.metric.lower():
                    return True
        return False

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "description": self.description,
            "short_label": self.short_label,
            "related_domain": self.related_domain,
            "confidence": round(self.confidence * 100, 1),
            "status": self.status,
            "investigation_focus": self.investigation_focus,
            "priority": "High" if self.confidence > 0.4 else "Medium" if self.confidence > 0.15 else "Low",
            "supporting_evidence": [f"{e.metric}: {e.value}" for e in self.supporting_evidence],
            "missing_evidence": [f"{cat} → {met}" for cat, met in self.missing_evidence[:3]],
            "missing_count": len(self.missing_evidence),
            "color": "#10b981" if self.status == "Confirmed" else "#f59e0b" if self.status == "Supported" else "#3b82f6",
        }


# ─────────────────────────────────────────────────────────────────────────────
# HYPOTHESIS DATABASE — 22 Strategic Hypotheses
# ─────────────────────────────────────────────────────────────────────────────

HYPOTHESIS_DATABASE: List[Hypothesis] = [

    # ── Revenue ──────────────────────────────────────────────────────────────
    Hypothesis(
        id="H_REV_ACQ",
        description="Customer acquisition breakdown: Fewer new customers are being acquired, directly causing revenue decline.",
        short_label="Acquisition Breakdown",
        required_evidence=[("Revenue", "Revenue Trend"), ("Marketing", "Lead Volume"), ("Marketing", "CAC")],
        related_domain="Revenue",
        trigger_signals=[("Revenue", "Revenue Trend"), ("Marketing", "Lead Volume")],
        priority_weight=1.0,
        investigation_focus="Customer Acquisition",
    ),
    Hypothesis(
        id="H_REV_CHURN",
        description="Customer churn: Existing customers are leaving faster than new ones are acquired.",
        short_label="Customer Churn",
        required_evidence=[("Revenue", "Revenue Trend"), ("Customers", "Churn"), ("Customers", "Retention")],
        related_domain="Revenue",
        trigger_signals=[("Revenue", "Revenue Trend"), ("Customers", "Churn")],
        priority_weight=0.95,
        investigation_focus="Customer Churn & Retention",
    ),
    Hypothesis(
        id="H_REV_PRICING",
        description="Pricing pressure: Prices are too low relative to value, or a competitor price war is eroding revenue.",
        short_label="Pricing Problem",
        required_evidence=[("Strategy", "Competitive Pricing"), ("Finance", "Pricing Action"), ("Finance", "Gross Margin %")],
        related_domain="Revenue",
        trigger_signals=[("Strategy", "Competitive Pricing"), ("Strategy", "Problem Area")],
        priority_weight=0.85,
        investigation_focus="Pricing Strategy",
    ),
    Hypothesis(
        id="H_REV_MIX",
        description="Product mix shift: High-margin products are declining while low-margin products grow, shrinking overall profitability.",
        short_label="Product Mix Shift",
        required_evidence=[("Revenue", "Revenue Trend"), ("Finance", "Gross Margin %"), ("Revenue", "Sales Trend")],
        related_domain="Revenue",
        trigger_signals=[("Revenue", "Revenue Trend"), ("Finance", "Margin Compression")],
        priority_weight=0.75,
        investigation_focus="Product Mix & Margin",
    ),

    # ── Finance / Margins ─────────────────────────────────────────────────────
    Hypothesis(
        id="H_FIN_COGS",
        description="COGS inflation: Supplier costs have risen and are not being passed to customers, compressing margins.",
        short_label="Supplier Cost Inflation",
        required_evidence=[("Finance", "Supplier Cost"), ("Finance", "Margin Compression"), ("Finance", "Pricing Action")],
        related_domain="Finance",
        trigger_signals=[("Finance", "Supplier Cost"), ("Finance", "Margin Compression")],
        priority_weight=1.0,
        investigation_focus="Cost Structure & Margins",
    ),
    Hypothesis(
        id="H_FIN_CASH",
        description="Cash flow crisis: Business is operationally profitable but cash flow is negative due to receivables or debt service.",
        short_label="Cash Flow Problem",
        required_evidence=[("Finance", "Cash Flow"), ("Finance", "Debt Level"), ("Finance", "Profit Trend")],
        related_domain="Finance",
        trigger_signals=[("Finance", "Cash Flow")],
        priority_weight=0.95,
        investigation_focus="Cash Flow & Liquidity",
    ),
    Hypothesis(
        id="H_FIN_OVERHEAD",
        description="Fixed cost burden: Overhead and payroll are too high relative to revenue, killing profitability.",
        short_label="Fixed Cost Overload",
        required_evidence=[("Finance", "Overhead"), ("Finance", "Payroll Cost"), ("Finance", "Profit Trend")],
        related_domain="Finance",
        trigger_signals=[("Finance", "Problem Area"), ("Finance", "Overhead")],
        priority_weight=0.80,
        investigation_focus="Fixed Cost Structure",
    ),

    # ── Marketing ─────────────────────────────────────────────────────────────
    Hypothesis(
        id="H_MKT_CHANNEL",
        description="Marketing channel exhaustion: Current acquisition channels are saturated, causing CAC to rise while leads fall.",
        short_label="Channel Exhaustion",
        required_evidence=[("Marketing", "CAC"), ("Marketing", "Lead Volume"), ("Marketing", "Acquisition Channel")],
        related_domain="Marketing",
        trigger_signals=[("Marketing", "CAC"), ("Marketing", "Lead Volume")],
        priority_weight=0.90,
        investigation_focus="Marketing Channel Performance",
    ),
    Hypothesis(
        id="H_MKT_BRAND",
        description="Brand/awareness gap: Target customers do not know this business exists or trust it enough to buy.",
        short_label="Awareness Gap",
        required_evidence=[("Marketing", "Traffic"), ("Marketing", "Marketing Activity"), ("Customers", "New Customers")],
        related_domain="Marketing",
        trigger_signals=[("Marketing", "Traffic"), ("Marketing", "Marketing Activity")],
        priority_weight=0.75,
        investigation_focus="Brand Awareness & Traffic",
    ),
    Hypothesis(
        id="H_MKT_CONVERSION",
        description="Conversion failure: Traffic and leads exist but are not converting to paying customers.",
        short_label="Conversion Problem",
        required_evidence=[("Marketing", "Lead Volume"), ("Marketing", "Conversion Rate"), ("Revenue", "Sales Trend")],
        related_domain="Marketing",
        trigger_signals=[("Marketing", "Conversion Rate")],
        priority_weight=0.85,
        investigation_focus="Sales Conversion Process",
    ),

    # ── Operations ────────────────────────────────────────────────────────────
    Hypothesis(
        id="H_OPS_BOTTLENECK",
        description="Operational bottleneck: A key process step is rate-limiting throughput, causing delays and customer dissatisfaction.",
        short_label="Ops Bottleneck",
        required_evidence=[("Operations", "Bottleneck"), ("Operations", "Delivery Quality"), ("Customers", "Customer Complaints")],
        related_domain="Operations",
        trigger_signals=[("Operations", "Bottleneck"), ("Operations", "Delivery Quality")],
        priority_weight=0.80,
        investigation_focus="Operational Throughput",
    ),
    Hypothesis(
        id="H_OPS_QUALITY",
        description="Quality degradation: Product or service quality has declined, causing customer complaints and churn.",
        short_label="Quality Decline",
        required_evidence=[("Operations", "Quality"), ("Customers", "Customer Complaints"), ("Customers", "Churn")],
        related_domain="Operations",
        trigger_signals=[("Operations", "Quality"), ("Customers", "Customer Complaints")],
        priority_weight=0.75,
        investigation_focus="Product/Service Quality",
    ),
    Hypothesis(
        id="H_OPS_SCALE",
        description="Scaling failure: The business has grown but systems/processes haven't scaled with it.",
        short_label="Scaling Failure",
        required_evidence=[("Operations", "Capacity"), ("Operations", "Bottleneck"), ("Team", "Team Size")],
        related_domain="Operations",
        trigger_signals=[("Operations", "Capacity"), ("Operations", "Bottleneck")],
        priority_weight=0.70,
        investigation_focus="Operational Scalability",
    ),

    # ── Team ──────────────────────────────────────────────────────────────────
    Hypothesis(
        id="H_TEAM_BURNOUT",
        description="Team burnout: Core team members are exhausted and underperforming, creating execution failures.",
        short_label="Team Burnout",
        required_evidence=[("Team", "Burnout"), ("Team", "Team Health"), ("Team", "Performance")],
        related_domain="Team",
        trigger_signals=[("Team", "Burnout"), ("Team", "Team Health")],
        priority_weight=0.80,
        investigation_focus="Team Health & Execution",
    ),
    Hypothesis(
        id="H_TEAM_TURNOVER",
        description="Key person departure: A critical team member has left, creating an irreplaceable skill/knowledge gap.",
        short_label="Key Person Risk",
        required_evidence=[("Team", "Turnover"), ("Team", "Key Person Risk"), ("Operations", "Bottleneck")],
        related_domain="Team",
        trigger_signals=[("Team", "Turnover"), ("Team", "Key Person Risk")],
        priority_weight=0.85,
        investigation_focus="Key Person Dependency",
    ),
    Hypothesis(
        id="H_TEAM_HIRING",
        description="Hiring bottleneck: Inability to hire the right talent is constraining growth and execution.",
        short_label="Hiring Gap",
        required_evidence=[("Team", "Hiring Difficulty"), ("Team", "Team Size"), ("Operations", "Capacity")],
        related_domain="Team",
        trigger_signals=[("Team", "Hiring Difficulty")],
        priority_weight=0.65,
        investigation_focus="Talent Acquisition",
    ),

    # ── Strategy / Competition ────────────────────────────────────────────────
    Hypothesis(
        id="H_STR_COMPETITION",
        description="Competitive displacement: A competitor has launched a better product, offer, or price point, actively stealing market share.",
        short_label="Competitive Threat",
        required_evidence=[("Strategy", "Competitive Threat"), ("Strategy", "Market Share Loss"), ("Revenue", "Revenue Trend")],
        related_domain="Strategy",
        trigger_signals=[("Strategy", "Competitive Threat"), ("Strategy", "Problem Area")],
        priority_weight=0.90,
        investigation_focus="Competitive Position",
    ),
    Hypothesis(
        id="H_STR_DIFFERENTIATION",
        description="Differentiation failure: The business offers no clear advantage over competitors, leading to commoditization.",
        short_label="Differentiation Failure",
        required_evidence=[("Strategy", "Differentiation"), ("Strategy", "Competitive Pricing"), ("Customers", "Churn")],
        related_domain="Strategy",
        trigger_signals=[("Strategy", "Differentiation"), ("Strategy", "Problem Area")],
        priority_weight=0.80,
        investigation_focus="Unique Value Proposition",
    ),
    Hypothesis(
        id="H_STR_MARKET_SHRINK",
        description="Market contraction: The total addressable market is shrinking, making growth structurally difficult.",
        short_label="Market Shrinkage",
        required_evidence=[("Strategy", "Market Conditions"), ("Revenue", "Revenue Trend"), ("Marketing", "Lead Volume")],
        related_domain="Strategy",
        trigger_signals=[("Strategy", "Market Conditions")],
        priority_weight=0.70,
        investigation_focus="Market Size & Trends",
    ),

    # ── Inventory ─────────────────────────────────────────────────────────────
    Hypothesis(
        id="H_INV_DEADSTOCK",
        description="Inventory trap: Capital is locked in dead or slow-moving inventory, starving the business of working capital.",
        short_label="Dead Stock Trap",
        required_evidence=[("Inventory", "Dead Stock"), ("Finance", "Cash Flow"), ("Inventory", "Inventory Level")],
        related_domain="Inventory",
        trigger_signals=[("Inventory", "Dead Stock"), ("Inventory", "Inventory Buildup")],
        priority_weight=0.85,
        investigation_focus="Inventory & Working Capital",
    ),
    Hypothesis(
        id="H_INV_STOCKOUT",
        description="Stockout losses: Inability to fulfill demand due to insufficient inventory is causing direct revenue loss.",
        short_label="Stockout Revenue Loss",
        required_evidence=[("Inventory", "Stockout"), ("Revenue", "Order Trend"), ("Operations", "Fulfillment Time")],
        related_domain="Inventory",
        trigger_signals=[("Inventory", "Stockout")],
        priority_weight=0.80,
        investigation_focus="Inventory Availability",
    ),

    # ── Catch-all ─────────────────────────────────────────────────────────────
    Hypothesis(
        id="H_GEN_DECISION",
        description="Strategic confusion: The founder faces decision paralysis from too many perceived options without data-driven clarity.",
        short_label="Decision Confusion",
        required_evidence=[("Strategy", "Problem Area"), ("Strategy", "Founder Signal")],
        related_domain="Strategy",
        trigger_signals=[("Strategy", "Problem Area")],
        priority_weight=0.60,
        investigation_focus="Strategic Prioritization",
    ),
]


def generate_hypotheses(context_evidence: list) -> List[Hypothesis]:
    """
    Evaluates all hypotheses against the current evidence pool.
    Returns active hypotheses sorted by confidence, excluding irrelevant ones.
    """
    active: List[Hypothesis] = []
    for base_hyp in HYPOTHESIS_DATABASE:
        hyp = Hypothesis(
            id=base_hyp.id,
            description=base_hyp.description,
            short_label=base_hyp.short_label,
            required_evidence=base_hyp.required_evidence,
            related_domain=base_hyp.related_domain,
            trigger_signals=base_hyp.trigger_signals,
            priority_weight=base_hyp.priority_weight,
            investigation_focus=base_hyp.investigation_focus,
        )
        hyp.evaluate(context_evidence)

        # Include if triggered by any evidence signal
        is_triggered = hyp.is_triggered_by_intake(context_evidence)
        has_evidence = hyp.confidence > 0.0

        # Include triggered hypotheses OR any with non-zero confidence
        if is_triggered or has_evidence:
            active.append(hyp)

    # Sort: Confirmed > Supported > Investigating, then by confidence
    def sort_key(h: Hypothesis):
        status_rank = {"Confirmed": 0, "Supported": 1, "Investigating": 2, "Insufficient Evidence": 3}
        return (status_rank.get(h.status, 4), -h.confidence)

    active.sort(key=sort_key)
    return active


def get_top_hypotheses(context_evidence: list, n: int = 6) -> List[Hypothesis]:
    """Returns top N hypotheses for display."""
    return generate_hypotheses(context_evidence)[:n]
