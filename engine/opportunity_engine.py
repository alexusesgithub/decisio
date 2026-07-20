"""
Opportunity Engine
==================
Discovers positive business levers from the current evidence pool.

The investigation should not only find problems — it must find opportunities.
Every interview should surface at least one concrete opportunity with an ROI estimate.
"""
from typing import List, Dict


class Opportunity:
    """A concrete, actionable business opportunity with ROI estimate."""

    def __init__(
        self,
        id: str,
        title: str,
        description: str,
        impact: str,
        difficulty: str,
        roi: str,
        confidence: int,
        timeframe: str = "30 days",
        category: str = "Growth",
    ):
        self.id = id
        self.title = title
        self.description = description
        self.impact = impact          # "High", "Medium", "Low"
        self.difficulty = difficulty  # "High", "Medium", "Low"
        self.roi = roi                # Human-readable ROI
        self.confidence = confidence  # 0–100 %
        self.timeframe = timeframe
        self.category = category

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "impact": self.impact,
            "difficulty": self.difficulty,
            "roi": self.roi,
            "confidence": self.confidence,
            "timeframe": self.timeframe,
            "category": self.category,
            "impact_color": "#10b981" if self.impact == "High" else "#f59e0b" if self.impact == "Medium" else "#6b7280",
        }


# ─────────────────────────────────────────────────────────────────────────────
# OPPORTUNITY DETECTION RULES
# Each rule: (evidence_matcher_fn, Opportunity constructor)
# ─────────────────────────────────────────────────────────────────────────────

def discover_opportunities(evidence_db: list) -> List[Opportunity]:
    """
    Scans evidence database for positive leverage opportunities.
    Returns deduplicated list of opportunities, sorted by impact and confidence.
    """
    opportunities: List[Opportunity] = []
    added_ids = set()

    def has_ev(category: str, metric_kw: str, value_kw: str = None) -> bool:
        for ev in evidence_db:
            if ev.category == category and metric_kw.lower() in ev.metric.lower():
                if value_kw is None:
                    return True
                if value_kw.lower() in str(ev.value).lower():
                    return True
        return False

    def add(opp: Opportunity):
        if opp.id not in added_ids:
            opportunities.append(opp)
            added_ids.add(opp.id)

    # ── Pricing opportunities ─────────────────────────────────────────────────
    if has_ev("Finance", "Supplier Cost", "Rising") and not has_ev("Finance", "Pricing Action", "Yes"):
        add(Opportunity(
            id="OPP_PRICE_INCREASE",
            title="Immediate Price Increase",
            description="Supplier costs have risen but prices haven't changed. A 5-10% price increase would restore margins without significant customer loss if demand is inelastic.",
            impact="High", difficulty="Low",
            roi="Pure margin expansion — could add ₹15–40L annually",
            confidence=87, timeframe="This week",
            category="Margin Recovery"
        ))

    if has_ev("Strategy", "Pricing Position", "Underpriced"):
        add(Opportunity(
            id="OPP_REPRICE",
            title="Value-Based Repricing",
            description="You appear to be underpricing your offering. Test a 10-15% price increase with a value narrative — justify it with quality, reliability, or expertise.",
            impact="High", difficulty="Low",
            roi="Immediate margin expansion with low churn risk",
            confidence=82, timeframe="2-4 weeks",
            category="Revenue Growth"
        ))

    # ── Retention opportunities ───────────────────────────────────────────────
    if has_ev("Marketing", "CAC") and not has_ev("Customers", "Retention"):
        add(Opportunity(
            id="OPP_RETENTION_LOOP",
            title="Customer Retention Program",
            description="With rising CAC, shifting focus to retention delivers 5x ROI vs acquisition. Implement a simple loyalty program or structured re-engagement sequence.",
            impact="High", difficulty="Medium",
            roi="30-40% reduction in blended CAC, extended LTV",
            confidence=79, timeframe="30–60 days",
            category="Revenue Protection"
        ))

    if has_ev("Customers", "Repeat Purchase", "Declining"):
        add(Opportunity(
            id="OPP_REACTIVATE",
            title="Dormant Customer Reactivation",
            description="Customers who bought before and stopped are your highest-probability leads. A targeted re-engagement campaign to lapsed customers typically delivers 20-40% conversion.",
            impact="High", difficulty="Low",
            roi="2-4x ROI vs cold outreach",
            confidence=85, timeframe="2 weeks",
            category="Revenue Recovery"
        ))

    # ── Inventory opportunities ───────────────────────────────────────────────
    if has_ev("Inventory", "Dead Stock"):
        add(Opportunity(
            id="OPP_LIQUIDATE_STOCK",
            title="Dead Stock Liquidation",
            description="Bundle slow-moving inventory with top-selling products or offer a clearance promotion. Unlocking trapped capital is immediate and low-effort.",
            impact="Medium", difficulty="Low",
            roi="Immediate cash injection — typically recovers 40-70% of stock value",
            confidence=90, timeframe="2 weeks",
            category="Cash Recovery"
        ))

    if has_ev("Inventory", "Inventory Buildup"):
        add(Opportunity(
            id="OPP_INVENTORY_OPTIMIZATION",
            title="Inventory Optimization",
            description="Implement demand-based ordering with a 30/60/90 day sell-through analysis. Reduce carrying costs by cutting slow-moving SKUs and re-investing in fast movers.",
            impact="Medium", difficulty="Medium",
            roi="10-20% working capital release",
            confidence=75, timeframe="60 days",
            category="Working Capital"
        ))

    # ── Operations opportunities ──────────────────────────────────────────────
    if has_ev("Operations", "Bottleneck"):
        add(Opportunity(
            id="OPP_THROUGHPUT",
            title="Throughput Doubling",
            description="Addressing the identified operational bottleneck (Theory of Constraints) can increase throughput 30-60% without adding headcount — just by redesigning the constraint.",
            impact="High", difficulty="Medium",
            roi="Revenue capacity increase without proportional cost increase",
            confidence=76, timeframe="60–90 days",
            category="Operational Leverage"
        ))

    if has_ev("Operations", "Automation", "Low"):
        add(Opportunity(
            id="OPP_AUTOMATION",
            title="Process Automation Quick Win",
            description="Identify 1-3 manual processes that take significant staff time and automate them with low-code tools. Can free 10-20% of team capacity.",
            impact="Medium", difficulty="Low",
            roi="Equivalent of 1-2 headcount freed up without new hires",
            confidence=72, timeframe="30 days",
            category="Efficiency"
        ))

    # ── Marketing opportunities ───────────────────────────────────────────────
    if has_ev("Marketing", "Acquisition Channel", "Referral"):
        add(Opportunity(
            id="OPP_REFERRAL_SYSTEM",
            title="Referral Systematization",
            description="Referrals are already working but they're informal. Formalizing a referral incentive program can increase referral volume 3-5x with minimal cost.",
            impact="High", difficulty="Low",
            roi="3-5x more referrals at near-zero acquisition cost",
            confidence=84, timeframe="30 days",
            category="Growth Lever"
        ))

    if has_ev("Marketing", "Marketing Spend", "Reduced") or has_ev("Marketing", "Marketing Activity", "None"):
        add(Opportunity(
            id="OPP_CONTENT_MOAT",
            title="Content-Led Organic Pipeline",
            description="With paid ads cut, building 4-6 high-quality content pieces (case studies, comparisons) creates a compounding SEO pipeline that generates free leads within 90 days.",
            impact="Medium", difficulty="Medium",
            roi="Sustainable lead pipeline at zero ongoing ad spend",
            confidence=70, timeframe="90 days",
            category="Marketing Efficiency"
        ))

    # ── Strategic opportunities ───────────────────────────────────────────────
    if has_ev("Strategy", "Market Conditions", "Growing"):
        add(Opportunity(
            id="OPP_MARKET_EXPANSION",
            title="Accelerated Market Capture",
            description="Your market is growing. This is the time to take share aggressively before competitors consolidate. Prioritize acquisition and scale now while conditions are favorable.",
            impact="High", difficulty="Medium",
            roi="1st-mover advantage in expanding segment",
            confidence=78, timeframe="60–90 days",
            category="Strategic Growth"
        ))

    if has_ev("Customers", "Customer Satisfaction", "High"):
        add(Opportunity(
            id="OPP_UPSELL",
            title="Premium Tier / Upsell Launch",
            description="Satisfied customers are the best prospects for premium offerings. A 20% premium tier launched to existing customers typically converts at 15-25%.",
            impact="High", difficulty="Low",
            roi="15-25% revenue increase from existing base",
            confidence=80, timeframe="45 days",
            category="Revenue Expansion"
        ))

    # ── Universal fallback (always present if nothing specific triggers) ───────
    if not opportunities:
        add(Opportunity(
            id="OPP_ANCHOR_CLIENT",
            title="Anchor Client Strategy",
            description="Identify your 3 best-fit potential clients and pursue them with a tailored, high-touch offer. One anchor client can de-risk the business for 12-24 months.",
            impact="High", difficulty="Medium",
            roi="Revenue stability and reference credibility",
            confidence=73, timeframe="30–60 days",
            category="Revenue Foundation"
        ))
        add(Opportunity(
            id="OPP_PRICING_AUDIT",
            title="Pricing Model Audit",
            description="Review all price points against competitor pricing and customer willingness to pay. Most SMBs are underpriced by 10-20%.",
            impact="High", difficulty="Low",
            roi="Immediate margin improvement — pure profit",
            confidence=76, timeframe="1 week",
            category="Quick Win"
        ))

    # Sort: High impact first, then by confidence
    impact_rank = {"High": 0, "Medium": 1, "Low": 2}
    opportunities.sort(key=lambda o: (impact_rank.get(o.impact, 2), -o.confidence))

    return opportunities[:5]  # Return top 5
