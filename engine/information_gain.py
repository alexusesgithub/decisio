"""
Information Gain Engine (Question Engine)
==========================================
Scores and selects the highest-value question to ask next.

Every question is linked to:
  - One or more hypotheses it helps confirm/reject
  - A target domain + metric it fills
  - An expected confidence gain

The question with the highest information gain score is selected.
Score = (domain_uncertainty × domain_weight) + (hypothesis_gap_bonus)
"""
from typing import List, Dict, Optional

# ─────────────────────────────────────────────────────────────────────────────
# QUESTION BANK — 45 dynamically scored investigation questions
# ─────────────────────────────────────────────────────────────────────────────
QUESTION_BANK: List[Dict] = [

    # ── Revenue & Sales ──────────────────────────────────────────────────────
    {
        "id": "q_rev_duration",
        "text": "How long has your revenue been declining or stagnating?",
        "why": "Duration tells us whether this is a temporary dip or a structural trend.",
        "target_category": "Revenue", "target_metric": "Revenue Trend",
        "related_hypothesis": "H_REV_ACQ",
        "type": "select",
        "options": ["Less than 3 months", "3–6 months", "6–12 months", "Over 1 year"],
        "expected_gain": 12,
    },
    {
        "id": "q_rev_segments",
        "text": "Which product lines, customer segments, or regions are most affected by the revenue decline?",
        "why": "Isolating affected segments reveals whether this is a broad or localized problem.",
        "target_category": "Revenue", "target_metric": "Sales Trend",
        "related_hypothesis": "H_REV_MIX",
        "type": "textarea",
        "placeholder": "e.g. Premium tier lost 40%, basic tier stable. North region down 30%.",
        "expected_gain": 15,
    },
    {
        "id": "q_orders_trend",
        "text": "Are you receiving fewer orders, smaller orders, or both?",
        "why": "Distinguishes volume decline from basket-size decline — different root causes.",
        "target_category": "Revenue", "target_metric": "Order Trend",
        "related_hypothesis": "H_REV_ACQ",
        "type": "select",
        "options": ["Fewer orders (less frequent)", "Smaller order value", "Both fewer and smaller", "Orders are stable"],
        "expected_gain": 13,
    },

    # ── Finance & Margins ────────────────────────────────────────────────────
    {
        "id": "q_margin_current",
        "text": "What is your current gross margin percentage, and how has it changed over the past year?",
        "why": "Direct margin data allows us to calculate the exact value at stake.",
        "target_category": "Finance", "target_metric": "Gross Margin %",
        "related_hypothesis": "H_FIN_COGS",
        "type": "textarea",
        "placeholder": "e.g. Margins are around 28%, down from 35% last year.",
        "expected_gain": 20,
    },
    {
        "id": "q_pricing_response",
        "text": "After your supplier costs increased, did you raise your selling prices?",
        "why": "If costs went up but prices didn't, the margin gap is fully identifiable.",
        "target_category": "Finance", "target_metric": "Pricing Action",
        "related_hypothesis": "H_FIN_COGS",
        "type": "select",
        "options": ["Yes, by the full amount", "Yes, partially", "No — we couldn't", "No — we haven't decided yet"],
        "expected_gain": 18,
    },
    {
        "id": "q_cashflow",
        "text": "Is your business generating positive cash flow right now, and do you have enough runway for the next 6 months?",
        "why": "Cash position determines decision urgency — a cash crisis requires different actions.",
        "target_category": "Finance", "target_metric": "Cash Flow",
        "related_hypothesis": "H_FIN_CASH",
        "type": "select",
        "options": ["Positive cash flow, 6+ months runway", "Positive but tight (2–4 months)", "Breaking even", "Negative — burning cash"],
        "expected_gain": 22,
    },
    {
        "id": "q_fixed_costs",
        "text": "What are your three largest fixed cost items (e.g. rent, payroll, debt)? Have any increased recently?",
        "why": "Fixed cost structure determines breakeven point and leverage options.",
        "target_category": "Finance", "target_metric": "Overhead",
        "related_hypothesis": "H_FIN_OVERHEAD",
        "type": "textarea",
        "placeholder": "e.g. Rent ₹3L/mo, payroll ₹8L/mo, equipment loan ₹1.5L/mo.",
        "expected_gain": 16,
    },
    {
        "id": "q_receivables",
        "text": "Do you have outstanding receivables from customers? How many days does it typically take to collect payment?",
        "why": "Long receivable cycles are a hidden cash flow drain — critical for manufacturing businesses.",
        "target_category": "Finance", "target_metric": "Cash Flow",
        "related_hypothesis": "H_FIN_CASH",
        "type": "textarea",
        "placeholder": "e.g. 60-90 day payment terms, ~₹15L outstanding.",
        "expected_gain": 14,
    },

    # ── Marketing & Acquisition ───────────────────────────────────────────────
    {
        "id": "q_cac_trend",
        "text": "Has your Customer Acquisition Cost increased over the last 6 months? If yes, by approximately how much?",
        "why": "Rising CAC signals channel saturation — a core revenue blocker.",
        "target_category": "Marketing", "target_metric": "CAC",
        "related_hypothesis": "H_MKT_CHANNEL",
        "type": "select",
        "options": ["Yes, significantly (>30% higher)", "Yes, slightly (10–30%)", "About the same", "Actually lower"],
        "expected_gain": 17,
    },
    {
        "id": "q_lead_volume",
        "text": "How many qualified leads or prospects are you generating per month, and how has this changed?",
        "why": "Lead volume is the leading indicator of revenue — before revenue falls, leads fall.",
        "target_category": "Marketing", "target_metric": "Lead Volume",
        "related_hypothesis": "H_REV_ACQ",
        "type": "textarea",
        "placeholder": "e.g. Used to get 20 enquiries/month, now getting 8.",
        "expected_gain": 18,
    },
    {
        "id": "q_conversion_rate",
        "text": "What percentage of your leads or enquiries convert to paying customers? Has this changed?",
        "why": "If leads are stable but conversion falls, the problem is in the sales process, not marketing.",
        "target_category": "Marketing", "target_metric": "Conversion Rate",
        "related_hypothesis": "H_MKT_CONVERSION",
        "type": "textarea",
        "placeholder": "e.g. About 1 in 5 leads converts. Used to be 1 in 3.",
        "expected_gain": 19,
    },
    {
        "id": "q_marketing_spend",
        "text": "How much do you spend on marketing per month? Has this budget changed recently?",
        "why": "Marketing budget changes are a direct lever — cuts reduce leads with a 2–3 month delay.",
        "target_category": "Marketing", "target_metric": "Marketing Spend",
        "related_hypothesis": "H_MKT_CHANNEL",
        "type": "textarea",
        "placeholder": "e.g. ₹50K/month on ads, recently cut to ₹20K.",
        "expected_gain": 14,
    },
    {
        "id": "q_channel_roi",
        "text": "Which of your marketing channels is currently producing the best ROI? Any that are clearly not working?",
        "why": "Identifying dead channels allows immediate budget reallocation to winners.",
        "target_category": "Marketing", "target_metric": "ROAS",
        "related_hypothesis": "H_MKT_CHANNEL",
        "type": "textarea",
        "placeholder": "e.g. Trade shows give best leads, Google Ads are expensive with low quality.",
        "expected_gain": 15,
    },

    # ── Customers & Retention ─────────────────────────────────────────────────
    {
        "id": "q_churn_rate",
        "text": "Are existing customers ordering less frequently or cancelling? Do you know why they are leaving?",
        "why": "Retention is 5x cheaper than acquisition — identifying churn cause is high leverage.",
        "target_category": "Customers", "target_metric": "Churn",
        "related_hypothesis": "H_REV_CHURN",
        "type": "textarea",
        "placeholder": "e.g. 3 long-term customers switched to a competitor who has a lower price.",
        "expected_gain": 20,
    },
    {
        "id": "q_repeat_orders",
        "text": "What percentage of your revenue comes from repeat customers vs. new customers?",
        "why": "Reveals dependency on new acquisition vs. stable recurring base.",
        "target_category": "Customers", "target_metric": "Repeat Purchase",
        "related_hypothesis": "H_REV_CHURN",
        "type": "textarea",
        "placeholder": "e.g. About 60% repeat, 40% new.",
        "expected_gain": 16,
    },
    {
        "id": "q_customer_ltv",
        "text": "What is the average lifetime value (LTV) of a customer, and has it changed?",
        "why": "Declining LTV is a silent revenue killer — often invisible in monthly reports.",
        "target_category": "Customers", "target_metric": "LTV",
        "related_hypothesis": "H_REV_CHURN",
        "type": "textarea",
        "placeholder": "e.g. Average customer buys for about 18 months and spends ₹3L total.",
        "expected_gain": 14,
    },
    {
        "id": "q_customer_feedback",
        "text": "What do your best customers say about why they buy from you? And what do lost customers say about why they left?",
        "why": "Win/loss analysis reveals the real competitive differentiator and weakness.",
        "target_category": "Customers", "target_metric": "Customer Satisfaction",
        "related_hypothesis": "H_STR_DIFFERENTIATION",
        "type": "textarea",
        "placeholder": "e.g. Existing customers love quality. Lost customers went to cheaper competitor.",
        "expected_gain": 18,
    },

    # ── Competition & Strategy ─────────────────────────────────────────────────
    {
        "id": "q_competitor_moves",
        "text": "What specific moves have your competitors made in the last 6 months? Price changes, new products, new geographies?",
        "why": "Competitor actions reveal external causality — what we can't control directly.",
        "target_category": "Strategy", "target_metric": "Competitive Threat",
        "related_hypothesis": "H_STR_COMPETITION",
        "type": "textarea",
        "placeholder": "e.g. Competitor launched a bundled offer at 15% lower price last quarter.",
        "expected_gain": 16,
    },
    {
        "id": "q_differentiation",
        "text": "If a customer asks 'Why should I buy from you instead of your competitor?', what is your honest answer?",
        "why": "Weak differentiation means you're competing on price — a losing strategy for most SMBs.",
        "target_category": "Strategy", "target_metric": "Differentiation",
        "related_hypothesis": "H_STR_DIFFERENTIATION",
        "type": "textarea",
        "placeholder": "e.g. We have faster delivery and better after-sales support.",
        "expected_gain": 17,
    },
    {
        "id": "q_price_elasticity",
        "text": "Have you tested any price increases in the last 12 months? What happened to demand when you did?",
        "why": "Understanding price elasticity reveals whether pricing power exists — critical for margin recovery.",
        "target_category": "Finance", "target_metric": "Pricing Action",
        "related_hypothesis": "H_REV_PRICING",
        "type": "textarea",
        "placeholder": "e.g. Raised prices 10% on product A — lost 2 customers, gained 3 new ones.",
        "expected_gain": 19,
    },

    # ── Operations ─────────────────────────────────────────────────────────────
    {
        "id": "q_delivery_time",
        "text": "What is your average delivery or fulfillment time, and has it worsened recently?",
        "why": "Delivery delays are a silent churn driver — customers leave quietly before complaining.",
        "target_category": "Operations", "target_metric": "Delivery Quality",
        "related_hypothesis": "H_OPS_BOTTLENECK",
        "type": "textarea",
        "placeholder": "e.g. Used to deliver in 3 days, now taking 7-10 days.",
        "expected_gain": 13,
    },
    {
        "id": "q_capacity_limit",
        "text": "Are you at full production or service capacity? Is there demand you cannot currently fulfill?",
        "why": "Capacity constraints mean revenue is being left on the table.",
        "target_category": "Operations", "target_metric": "Capacity",
        "related_hypothesis": "H_OPS_SCALE",
        "type": "select",
        "options": ["Yes — turning away orders", "Close to limit (>80% utilized)", "About 60-70% capacity", "Underutilized (<50%)"],
        "expected_gain": 15,
    },
    {
        "id": "q_process_bottleneck",
        "text": "Where in your process does work pile up or slow down the most? What is the single biggest operational constraint?",
        "why": "Identifying the constraint is the first step to eliminating it (Theory of Constraints).",
        "target_category": "Operations", "target_metric": "Bottleneck",
        "related_hypothesis": "H_OPS_BOTTLENECK",
        "type": "textarea",
        "placeholder": "e.g. Quality inspection is the bottleneck — one person checks all parts.",
        "expected_gain": 16,
    },
    {
        "id": "q_quality_complaints",
        "text": "Have you received more quality complaints or returns than usual recently?",
        "why": "Quality issues are often tied to rushed production under cost-cutting pressure.",
        "target_category": "Operations", "target_metric": "Quality",
        "related_hypothesis": "H_OPS_QUALITY",
        "type": "select",
        "options": ["Yes — significantly more", "Slightly more than before", "About the same", "Actually fewer"],
        "expected_gain": 13,
    },

    # ── Team ───────────────────────────────────────────────────────────────────
    {
        "id": "q_team_health",
        "text": "How is your team's morale and energy right now? Are key people showing signs of burnout or disengagement?",
        "why": "Burned-out execution teams fail even the best strategies.",
        "target_category": "Team", "target_metric": "Team Health",
        "related_hypothesis": "H_TEAM_BURNOUT",
        "type": "textarea",
        "placeholder": "e.g. Sales team is demoralized after missing targets 3 months in a row.",
        "expected_gain": 14,
    },
    {
        "id": "q_team_turnover",
        "text": "Has any key person left the business in the last 6 months? How has their departure affected operations?",
        "why": "Key person departures create invisible knowledge gaps that cripple execution.",
        "target_category": "Team", "target_metric": "Turnover",
        "related_hypothesis": "H_TEAM_TURNOVER",
        "type": "textarea",
        "placeholder": "e.g. Our head of sales left 3 months ago and we haven't replaced him.",
        "expected_gain": 16,
    },
    {
        "id": "q_team_skills",
        "text": "Are there any critical skills your team currently lacks that are blocking growth?",
        "why": "Skill gaps are often the hidden constraint behind every operational failure.",
        "target_category": "Team", "target_metric": "Team Size",
        "related_hypothesis": "H_TEAM_HIRING",
        "type": "textarea",
        "placeholder": "e.g. We need a strong digital marketing person. We can't hire at our budget.",
        "expected_gain": 12,
    },

    # ── Inventory ─────────────────────────────────────────────────────────────
    {
        "id": "q_dead_stock",
        "text": "Do you have any inventory that hasn't sold in over 3 months? How much capital is tied up in it?",
        "why": "Dead stock is cash trapped in the warehouse — often recoverable immediately.",
        "target_category": "Inventory", "target_metric": "Dead Stock",
        "related_hypothesis": "H_INV_DEADSTOCK",
        "type": "textarea",
        "placeholder": "e.g. About ₹8L of stock sitting for 6+ months — old product line.",
        "expected_gain": 17,
    },
    {
        "id": "q_stockout",
        "text": "Have you ever had to turn down an order because you ran out of stock?",
        "why": "Stockouts are direct revenue leaks — each turned-down order is money lost.",
        "target_category": "Inventory", "target_metric": "Stockout",
        "related_hypothesis": "H_INV_STOCKOUT",
        "type": "select",
        "options": ["Yes — frequently", "Occasionally", "Rarely", "Never"],
        "expected_gain": 15,
    },
    {
        "id": "q_inventory_days",
        "text": "How many days of inventory do you typically carry? And has it been increasing or decreasing?",
        "why": "High inventory days means working capital is trapped — low means stockout risk.",
        "target_category": "Inventory", "target_metric": "Inventory Level",
        "related_hypothesis": "H_INV_DEADSTOCK",
        "type": "textarea",
        "placeholder": "e.g. About 45 days of stock. It's been building up the last 3 months.",
        "expected_gain": 14,
    },

    # ── High-value open discovery ────────────────────────────────────────────
    {
        "id": "q_biggest_bottleneck",
        "text": "If you could fix ONE thing in your business this week, what would have the highest immediate impact?",
        "why": "Founder intuition often points directly at the real constraint when asked simply.",
        "target_category": "Strategy", "target_metric": "Founder Signal",
        "related_hypothesis": "H_GEN_DECISION",
        "type": "textarea",
        "placeholder": "Think about what is holding back the business most right now...",
        "expected_gain": 20,
    },
    {
        "id": "q_last_good_period",
        "text": "When was the last time the business was performing at its best? What was different then?",
        "why": "Identifying the last healthy state reveals exactly what changed — the root cause signal.",
        "target_category": "Strategy", "target_metric": "Founder Signal",
        "related_hypothesis": "H_GEN_DECISION",
        "type": "textarea",
        "placeholder": "e.g. About 18 months ago. We had a strong sales head and 3 anchor clients.",
        "expected_gain": 18,
    },
    {
        "id": "q_decision_paralysis",
        "text": "What is the one decision you have been avoiding making, even though you know it's needed?",
        "why": "Avoided decisions are often the highest-leverage actions hiding behind discomfort.",
        "target_category": "Strategy", "target_metric": "Founder Signal",
        "related_hypothesis": "H_GEN_DECISION",
        "type": "textarea",
        "placeholder": "Be honest — this is the most important question.",
        "expected_gain": 22,
    },
]


def score_questions(
    active_hypotheses: list,
    asked_questions: List[str],
    domain_uncertainty: Dict[str, float],
    form_data: dict = None,
) -> Optional[Dict]:
    """
    Scores every question in the bank and returns the single highest-value question.

    Score formula:
      base = domain_uncertainty × 10
      hypothesis_bonus = Σ(50 × hyp.confidence) for each hypothesis where this fills a gap
      expected_gain = question.expected_gain × 0.3 (calibration weight)
    
    Questions already asked are excluded.
    Returns None if no good questions remain (triggers report generation).
    """
    scored = []
    asked_set = set(asked_questions)

    for q in QUESTION_BANK:
        if q["id"] in asked_set:
            continue

        score = 0.0

        # 1. Domain uncertainty bonus
        target_cat = q["target_category"]
        target_met = q["target_metric"]
        domain_uncert = domain_uncertainty.get(target_cat, 1.0)
        score += domain_uncert * 10

        # 2. Hypothesis gap bonus — massive boost if this fills a missing evidence slot
        for hyp in active_hypotheses:
            for missing_cat, missing_met in hyp.missing_evidence:
                if missing_cat == target_cat and (
                    target_met.lower() in missing_met.lower() or missing_met.lower() in target_met.lower()
                ):
                    score += 50 * max(hyp.confidence, 0.1)
                    break  # Only count once per hypothesis

        # 3. Expected gain calibration
        score += q.get("expected_gain", 10) * 0.3

        if score > 0:
            scored.append({"question": q, "score": score})

    if not scored:
        return None  # Signal: interview should end

    scored.sort(key=lambda x: x["score"], reverse=True)
    best = scored[0]["question"].copy()
    best["score"] = round(scored[0]["score"], 1)
    best["expected_confidence_gain"] = f"+{best.get('expected_gain', 10)}%"
    return best
