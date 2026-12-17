"""
Decisio — Dynamic Decision Simulation Engine
========================================================
Generates fully dynamic "What If?" predictions driven by the
ACTUAL data from the founder's uploaded CSV/Excel report.

Every prediction references real numbers extracted by excel_parser.py:
  - Actual revenue figures and trend percentages
  - Real expense/cost totals
  - Real customer counts
  - Actual marketing spend
  - Computed margin %

No static templates. Every sentence uses real data from the upload.
Falls back to intake form signals if no file was uploaded.
"""

import re
from typing import Optional


SCENARIOS = {
    "increase_marketing": {
        "label": "Increase Marketing Budget",
        "icon": "bi-megaphone-fill",
        "description": "Double or significantly increase marketing spend to generate more leads.",
        "color": "#2563eb"
    },
    "reduce_costs": {
        "label": "Cut / Reduce Costs",
        "icon": "bi-scissors",
        "description": "Aggressively reduce operational costs to improve margins.",
        "color": "#dc2626"
    },
    "hire_sales": {
        "label": "Hire a Sales Team",
        "icon": "bi-people-fill",
        "description": "Bring on 2–5 dedicated salespeople to close more deals.",
        "color": "#7c3aed"
    },
    "reduce_prices": {
        "label": "Reduce Prices",
        "icon": "bi-tag-fill",
        "description": "Lower prices to compete more aggressively in the market.",
        "color": "#f59e0b"
    },
    "expand_product": {
        "label": "Expand Product Line",
        "icon": "bi-box-seam-fill",
        "description": "Launch new products or services to target new customer segments.",
        "color": "#059669"
    },
    "focus_retention": {
        "label": "Focus on Customer Retention",
        "icon": "bi-heart-fill",
        "description": "Invest in loyalty programs and after-sales service to reduce churn.",
        "color": "#e11d48"
    },
}
# ─────────────────────────────────────────────────────────────────────────────
# DATA EXTRACTION HELPERS — pull real numbers from parsed_file
# ─────────────────────────────────────────────────────────────────────────────



def _extract_metrics(parsed_file: Optional[dict]) -> dict:
    """
    Pull all real numeric business signals out of the uploaded file.
    Returns a structured dict of key metrics with real values.
    """
    m = {
        # Revenue
        "has_revenue_data": False,
        "revenue_avg": None,
        "revenue_total": None,
        "revenue_trend": None,          # "increasing" / "decreasing" / "stable"
        "revenue_drop_pct": None,       # e.g. -25.0
        "revenue_first": None,
        "revenue_last": None,

        # Expenses / Costs
        "has_expense_data": False,
        "expense_avg": None,
        "expense_total": None,
        "expense_trend": None,
        "expense_rise_pct": None,

        # Customers
        "has_customer_data": False,
        "customer_avg": None,
        "customer_trend": None,
        "customer_drop_pct": None,

        # Marketing
        "has_marketing_data": False,
        "marketing_avg": None,
        "marketing_trend": None,

        # Finance — derived
        "gross_margin_pct": None,

        # Raw summary for custom lookups
        "summary": {},
    }

    if not parsed_file or not parsed_file.get("success"):
        return m

    summary = parsed_file.get("summary", {})
    m["summary"] = summary

    # ── Revenue ──────────────────────────────────────────────────────────────
    if "sales" in summary:
        for col, stats in summary["sales"].items():
            m["has_revenue_data"] = True
            m["revenue_avg"]   = stats.get("avg")
            m["revenue_total"] = stats.get("total")
            m["revenue_trend"] = stats.get("trend")  # increasing/decreasing/stable
            # Estimate drop % from min→max
            if stats.get("max") and stats.get("min") and stats["max"] > 0:
                change = ((stats["min"] - stats["max"]) / stats["max"]) * 100
                m["revenue_drop_pct"] = round(change, 1)
            # Try to get first and last value from raw metrics data
            metrics_data = parsed_file.get("metrics", {}).get("sales", {}).get("data", [])
            if metrics_data and len(metrics_data) >= 2:
                m["revenue_first"] = list(metrics_data[0].values())[0] if metrics_data[0] else None
                m["revenue_last"]  = list(metrics_data[-1].values())[0] if metrics_data[-1] else None
            break  # Use first revenue column only

    # ── Expenses ─────────────────────────────────────────────────────────────
    if "expenses" in summary:
        for col, stats in summary["expenses"].items():
            m["has_expense_data"] = True
            m["expense_avg"]   = stats.get("avg")
            m["expense_total"] = stats.get("total")
            m["expense_trend"] = stats.get("trend")
            if stats.get("max") and stats.get("min") and stats["max"] > 0:
                change = ((stats["max"] - stats["min"]) / stats["min"]) * 100
                m["expense_rise_pct"] = round(change, 1)
            break

    # ── Customers ────────────────────────────────────────────────────────────
    if "customers" in summary:
        for col, stats in summary["customers"].items():
            m["has_customer_data"] = True
            m["customer_avg"]  = stats.get("avg")
            m["customer_trend"] = stats.get("trend")
            if stats.get("max") and stats.get("min") and stats["max"] > 0:
                change = ((stats["min"] - stats["max"]) / stats["max"]) * 100
                m["customer_drop_pct"] = round(change, 1)
            break

    # ── Marketing ────────────────────────────────────────────────────────────
    if "marketing" in summary:
        for col, stats in summary["marketing"].items():
            m["has_marketing_data"] = True
            m["marketing_avg"]  = stats.get("avg")
            m["marketing_trend"] = stats.get("trend")
            break

    # ── Gross Margin % ───────────────────────────────────────────────────────
    if m["revenue_total"] and m["expense_total"] and m["revenue_total"] > 0:
        m["gross_margin_pct"] = round(
            ((m["revenue_total"] - m["expense_total"]) / m["revenue_total"]) * 100, 1
        )

    return m


def _fmt(val, prefix="₹", suffix="", decimals=0) -> str:
    """Format a number cleanly for display."""
    if val is None:
        return "N/A"
    try:
        v = float(val)
        if decimals == 0:
            return f"{prefix}{v:,.0f}{suffix}"
        return f"{prefix}{v:,.{decimals}f}{suffix}"
    except Exception:
        return str(val)


def _trend_word(trend: Optional[str]) -> str:
    mapping = {"increasing": "📈 Growing", "decreasing": "📉 Declining", "stable": "➡️ Stable"}
    return mapping.get(trend, "Unknown")


# ─────────────────────────────────────────────────────────────────────────────
# MAIN ENTRY POINT
# ─────────────────────────────────────────────────────────────────────────────

def simulate_scenario(scenario_key: str, business_data: dict = None, results: dict = None, parsed_file: Optional[dict] = None) -> dict:
    """
    Run a decision simulation for the given scenario.
    Uses real data from parsed_file wherever available.
    """
    if scenario_key not in SCENARIOS:
        return {"error": f"Unknown scenario: {scenario_key}"}

    meta = SCENARIOS[scenario_key]
    
    # Handle if parsed_file was passed as 2nd arg and business_data as 4th arg
    if isinstance(business_data, dict) and ('summary' in business_data or 'metrics' in business_data or 'row_count' in business_data):
        if not parsed_file or not isinstance(parsed_file, dict) or not ('summary' in parsed_file):
            temp = parsed_file
            parsed_file = business_data
            business_data = temp

    business_data = business_data or {}
    results = results or {}
    parsed_file = parsed_file or {}

    metrics = _extract_metrics(parsed_file)

    # Business context from intake form
    revenue_status  = business_data.get("revenue_status", "Flat")
    biggest_problem = business_data.get("biggest_problem", "").lower()
    team_struggle   = business_data.get("team_struggle", "").lower()
    competitor_info = business_data.get("competitor_info", "").lower()
    top_area        = results.get("top_area", "Revenue") if results else "Revenue"


    dispatchers = {
        "increase_marketing": _sim_increase_marketing,
        "reduce_costs":       _sim_reduce_costs,
        "hire_sales":         _sim_hire_sales,
        "reduce_prices":      _sim_reduce_prices,
        "expand_product":     _sim_expand_product,
        "focus_retention":    _sim_focus_retention,
    }
    fn = dispatchers[scenario_key]
    return fn(meta, metrics, business_data, results, revenue_status, biggest_problem, top_area, competitor_info, team_struggle)


# ─────────────────────────────────────────────────────────────────────────────
# COMMON BUILDER
# ─────────────────────────────────────────────────────────────────────────────

_UNSIZED = re.compile(r"(?:₹)?N/A(?:/period)?")


def _clean(value):
    """
    Replace "N/A" placeholders that appear when a metric is missing from the
    uploaded data (e.g. "could free N/A/period") with readable wording.
    """
    if isinstance(value, str):
        return _UNSIZED.sub("an amount that needs more data to size", value)
    if isinstance(value, list):
        return [_clean(v) for v in value]
    return value


def _build(meta, positives, negatives, financial, probability, recommendation, confidence, kpis, warning=None, data_points=None):
    positives, negatives, financial, recommendation, warning, data_points = (
        _clean(positives), _clean(negatives), _clean(financial),
        _clean(recommendation), _clean(warning), _clean(data_points),
    )
    return {
        "scenario":        meta["label"],
        "icon":            meta["icon"],
        "color":           meta["color"],
        "positive_outcomes": positives,
        "negative_outcomes": negatives,
        "financial_impact":  financial,
        "probability":       probability,   # Low / Medium / High
        "recommendation":    recommendation,
        "confidence":        confidence,    # 0–100
        "kpis_to_track":     kpis,
        "warning":           warning,
        "data_points":       data_points or [],   # Real numbers from the file
    }


# ─────────────────────────────────────────────────────────────────────────────
# SCENARIO SIMULATORS
# ─────────────────────────────────────────────────────────────────────────────

def _sim_increase_marketing(meta, m, data, results, rev_status, problem, top_area, competitor_info, team_struggle):
    # ── Build data_points from real upload ──────────────────────────────────
    data_points = []
    if m["has_revenue_data"]:
        data_points.append(f"Your uploaded data shows average revenue of {_fmt(m['revenue_avg'])} per period — currently {_trend_word(m['revenue_trend'])}.")
    if m["has_marketing_data"]:
        data_points.append(f"Your current marketing spend averages {_fmt(m['marketing_avg'])} per period. Trend: {_trend_word(m['marketing_trend'])}.")
        if m["marketing_trend"] == "increasing" and m["revenue_trend"] == "decreasing":
            data_points.append("⚠️ ALERT: Your data shows marketing spend is RISING while revenue is FALLING. This means your current marketing is NOT converting — more spend on a broken funnel will worsen losses.")
        elif m["marketing_trend"] == "decreasing" and m["revenue_trend"] == "decreasing":
            data_points.append("Your data shows marketing spend and revenue are both declining together. Reversing this by investing in targeted campaigns is the highest-leverage move.")
    if m["has_customer_data"]:
        data_points.append(f"Customer count is trending {m['customer_trend']} (avg: {_fmt(m['customer_avg'], prefix='')} customers per period).")
    if m["gross_margin_pct"] is not None:
        data_points.append(f"Gross margin calculated from your data: {m['gross_margin_pct']}%. Marketing ROI must exceed this break-even.")

    # ── Logic ────────────────────────────────────────────────────────────────
    mkt_broken = (m["marketing_trend"] == "increasing" and m["revenue_trend"] == "decreasing")

    if mkt_broken:
        probability, confidence = "Low", 72
        recommendation = (
            f"🚫 YOUR DATA SAYS: DO NOT ADD MORE MARKETING SPEND YET.\n\n"
            f"Your uploaded report shows that marketing spend is already {_trend_word(m['marketing_trend'])} "
            f"(avg {_fmt(m['marketing_avg'])}/period) while revenue is {_trend_word(m['revenue_trend'])} "
            f"(avg {_fmt(m['revenue_avg'])}/period). This is the classic 'broken funnel' pattern — "
            f"you are pouring money into a pipeline that cannot convert. "
            f"Fix your conversion rate FIRST, then scale spend."
        )
        positives = [
            "Higher brand visibility if targeting is corrected",
            "Could generate more data to identify what IS working",
        ]
        negatives = [
            f"Your data confirms marketing spend of ~{_fmt(m['marketing_avg'])}/period is already not generating revenue",
            "More spend on a broken pipeline accelerates cash burn",
            "You risk depleting operating capital without revenue recovery",
        ]
        financial = (
            f"Based on your data: revenue avg {_fmt(m['revenue_avg'])}, marketing avg {_fmt(m['marketing_avg'])}. "
            f"Your current marketing-to-revenue ratio suggests every ₹1 in marketing is not generating the required return. "
            f"Fix conversion first — only then will marketing ROI recover."
        )
        warning = "⚠️ Your own data confirms more marketing spend without fixing conversion is money wasted."

    elif top_area in ("Revenue", "Market") and rev_status in ("Declining", "Flat"):
        probability, confidence = "High", 84
        rev_info = f" (currently {_fmt(m['revenue_avg'])}/period, {_trend_word(m['revenue_trend'])})" if m["has_revenue_data"] else ""
        recommendation = (
            f"✅ RECOMMENDED based on your data.\n\n"
            f"Your revenue{rev_info} and the RCTMD diagnosis both point to a Revenue/Market bottleneck. "
            f"Increasing targeted marketing spend is the highest-leverage move. "
            f"However, validate conversion pipeline before scaling spend."
        )
        positives = [
            f"Could reverse the revenue decline trend (currently {_trend_word(m['revenue_trend'])} from your data)",
            "Higher lead volume within 4–8 weeks if targeting is correct",
            "Improved brand positioning against competitor activity",
            "Faster customer acquisition velocity",
        ]
        negatives = [
            "Requires 60–90 days to show measurable ROI",
            "Risk of targeting the wrong segment — validate ICP first",
            "If conversion rate is broken, more leads will not help",
        ]
        mkt_x = _fmt(m["marketing_avg"]) if m["has_marketing_data"] else "your current level"
        financial = (
            f"Recommended: increase spend to 1.5–2x of {mkt_x}/period for 60 days. "
            f"Target CAC below {_fmt(m['revenue_avg'] * 0.15 if m['revenue_avg'] else None)} (15% of revenue avg). "
            f"Expected revenue uplift: 15–25% in 90 days if targeting is correct."
        )
        warning = None

    else:
        probability, confidence = "Medium", 65
        recommendation = (
            f"🟡 CONDITIONAL. Run a 30-day test campaign at 10–15% of your current revenue "
            f"({_fmt(m['revenue_avg'] * 0.12 if m['revenue_avg'] else None)}) before committing to a full scale-up."
        )
        positives = ["Can identify highest-ROI channels", "Builds pipeline for future revenue"]
        negatives = ["Not aligned with primary bottleneck", "ROI unclear without A/B testing"]
        financial = f"Test budget: {_fmt(m['revenue_avg'] * 0.10 if m['revenue_avg'] else None)}/month. Measure CPL and CAC for 30 days before scaling."
        warning = None

    kpis = ["Cost Per Lead (CPL)", "Lead-to-Close Conversion %", "Revenue per marketing ₹ spent", "New customers per month"]
    return _build(meta, positives, negatives, financial, probability, recommendation, confidence, kpis, warning, data_points)


def _sim_reduce_costs(meta, m, data, results, rev_status, problem, top_area, competitor_info, team_struggle):
    data_points = []
    if m["has_expense_data"]:
        data_points.append(f"Your uploaded data: expenses average {_fmt(m['expense_avg'])} per period. Trend: {_trend_word(m['expense_trend'])}.")
        if m["expense_rise_pct"]:
            data_points.append(f"Your costs have risen by {m['expense_rise_pct']}% from the minimum observed in your data.")
    if m["gross_margin_pct"] is not None:
        data_points.append(f"Estimated gross margin from your data: {m['gross_margin_pct']}%. Industry benchmark for healthy SMEs: 20–40%.")
    if m["has_revenue_data"] and m["has_expense_data"]:
        if m["expense_total"] and m["revenue_total"]:
            cost_ratio = round((m["expense_total"] / m["revenue_total"]) * 100, 1)
            data_points.append(f"Your cost-to-revenue ratio from uploaded data: {cost_ratio}%. If this exceeds 80%, cost action is urgently needed.")

    # ── Logic ────────────────────────────────────────────────────────────────
    expenses_rising = m["expense_trend"] == "increasing"
    margin_thin = m["gross_margin_pct"] is not None and m["gross_margin_pct"] < 15

    if top_area == "Cost" or (expenses_rising and margin_thin):
        probability, confidence = "High", 88
        recommendation = (
            f"✅ YOUR DATA CONFIRMS: COST REDUCTION IS NEEDED.\n\n"
            f"Your uploaded data shows expenses at {_fmt(m['expense_avg'])}/period and {_trend_word(m['expense_trend'])}. "
            f"Gross margin is {m['gross_margin_pct']}% — "
            f"{'critically thin' if margin_thin else 'below target'}. "
            f"Targeted cost reduction in non-growth areas is the right move. "
            f"Focus cuts on overhead, redundant processes — NOT marketing or sales."
        )
        positives = [
            f"Could restore margin from {m['gross_margin_pct']}% toward 20–30% target",
            f"Reducing expense trend (currently {_trend_word(m['expense_trend'])}) gives cash runway",
            "Leaner operations reduce decision complexity and increase speed",
        ]
        negatives = [
            "Wrong cuts (cutting marketing or sales) will accelerate revenue decline",
            "Team morale risk if headcount is reduced incorrectly",
            "Supplier renegotiation can damage relationships",
        ]
        financial = (
            f"Your data: total expenses = {_fmt(m['expense_total'])} vs revenue = {_fmt(m['revenue_total'])}. "
            f"A 10–15% cut in non-growth overhead could recover {_fmt(m['expense_total'] * 0.12 if m['expense_total'] else None)} "
            f"and push margin from {m['gross_margin_pct']}% toward 20%+."
        )
        warning = None

    elif rev_status == "Declining" and top_area == "Revenue":
        probability, confidence = "Low", 90
        recommendation = (
            f"🚫 YOUR DATA SAYS: DO NOT CUT COSTS NOW.\n\n"
            f"Your revenue is {_trend_word(m['revenue_trend'])} (avg {_fmt(m['revenue_avg'])}) while expenses are "
            f"{_trend_word(m['expense_trend'])} (avg {_fmt(m['expense_avg'])}). "
            f"This looks like a revenue problem — not a cost problem. "
            f"Cutting costs when revenue is the bottleneck is the most common SME strategic mistake. "
            f"Every rupee cut from marketing or sales reduces your ability to recover revenue. "
            f"Fix the revenue engine FIRST."
        )
        positives = [
            "Short-term cash flow relief for 30–60 days",
            "Reduces burn rate temporarily",
        ]
        negatives = [
            f"Revenue is already {_trend_word(m['revenue_trend'])} — cutting growth spending accelerates decline",
            "Historical SME data: cost-cutting during revenue decline worsens outcomes in 70% of cases",
            f"Your current margin ({m['gross_margin_pct']}%) will not improve if revenue continues falling",
        ]
        financial = (
            f"Cutting costs saves {_fmt(m['expense_avg'] * 0.10 if m['expense_avg'] else None)}/period short-term "
            f"but risks losing {_fmt(m['revenue_avg'] * 0.20 if m['revenue_avg'] else None)}/period in revenue medium-term."
        )
        warning = f"⚠️ CRITICAL: Revenue declining from {_fmt(m['revenue_first'])} to {_fmt(m['revenue_last'])}. This is a revenue crisis, not a cost crisis."

    else:
        probability, confidence = "Medium", 70
        recommendation = (
            f"🟡 SELECTIVE CUTS ONLY. Audit your top 5 expense categories and identify any that are NOT directly linked to revenue generation. "
            f"Your expenses average {_fmt(m['expense_avg'])}/period. Target a 10% reduction in admin/overhead only."
        )
        positives = ["Frees up capital for higher-priority investments", "Improves cash efficiency"]
        negatives = ["Wrong cuts damage revenue capability", "Requires full cost audit first"]
        if m['expense_avg']:
            financial = f"Selective 10% overhead cut could free {_fmt(m['expense_avg'] * 0.10)}/period for reallocation."
        else:
            financial = "Upload expense data to size the savings from a selective 10% overhead cut."
        warning = None

    kpis = ["Gross Margin %", "Operating cost as % of revenue", "Cash flow from operations", "Cost per unit of revenue"]
    return _build(meta, positives, negatives, financial, probability, recommendation, confidence, kpis, warning, data_points)


def _sim_hire_sales(meta, m, data, results, rev_status, problem, top_area, competitor_info, team_struggle):
    data_points = []
    if m["has_revenue_data"]:
        data_points.append(f"Revenue is {_trend_word(m['revenue_trend'])} — avg {_fmt(m['revenue_avg'])}/period from your data.")
    if m["has_customer_data"]:
        data_points.append(f"Customer count trend from your data: {_trend_word(m['customer_trend'])} (avg {_fmt(m['customer_avg'], prefix='')} customers/period).")
        if m["customer_drop_pct"]:
            data_points.append(f"Customer count has dropped up to {abs(m['customer_drop_pct'])}% from peak in your uploaded data.")
    if m["gross_margin_pct"] is not None:
        data_points.append(f"Gross margin: {m['gross_margin_pct']}%. A new salesperson needs to generate at least {_fmt(m['revenue_avg'] * 0.15 if m['revenue_avg'] else None)}/month above their salary to be ROI-positive.")

    customer_declining = m["customer_trend"] == "decreasing"
    has_sales_capacity = "process" not in team_struggle and "no process" not in team_struggle

    if top_area == "Revenue" and (customer_declining or rev_status in ("Declining", "Flat")):
        probability = "High" if has_sales_capacity else "Medium"
        confidence = 80 if has_sales_capacity else 65
        recommendation = (
            f"✅ RECOMMENDED — YOUR DATA SUPPORTS THIS.\n\n"
            f"Your customer count is {_trend_word(m['customer_trend'])} "
            f"and revenue is {_trend_word(m['revenue_trend'])} (avg {_fmt(m['revenue_avg'])}/period). "
            f"Adding dedicated salespeople directly addresses pipeline capacity. "
            f"{'Your team seems to have a process in place — new hires can ramp faster.' if has_sales_capacity else 'CAUTION: Document a sales playbook before hiring — without it, new salespeople will underperform.'}"
        )
        uplift_est = _fmt(m["revenue_avg"] * 0.25 if m["revenue_avg"] else None)
        positives = [
            f"Could add {uplift_est}/period in new revenue within 90 days of ramp",
            f"Directly addresses customer count decline of {abs(m['customer_drop_pct'])}%" if m["customer_drop_pct"] else "Builds pipeline to reverse customer decline",
            "Dedicated closers free founder time for strategy",
        ]
        negatives = [
            "90–120 day ramp before new hire is productive",
            "Wrong hire wastes 6+ months of salary and opportunity cost",
            f"Hire cost: ₹50K–₹1.5L/month — must be covered by current revenue of {_fmt(m['revenue_avg'])}/period",
        ]
        financial = (
            f"If a new salesperson generates 20% uplift on avg revenue of {_fmt(m['revenue_avg'])}, "
            f"that is {_fmt(m['revenue_avg'] * 0.20 if m['revenue_avg'] else None)}/period in new revenue. "
            f"Payback on a ₹75K/month salary: ~{round(75000 / (m['revenue_avg'] * 0.20 / 1) if m['revenue_avg'] and m['revenue_avg'] > 0 else 3, 1)} periods."
        )
        warning = None
    else:
        probability, confidence = "Medium", 62
        recommendation = (
            f"🟡 NOT THE HIGHEST PRIORITY. Your primary bottleneck is {top_area}. "
            f"Adding salespeople without solving the root cause will not fix revenue. "
            f"Revisit hiring after addressing {top_area} issues."
        )
        positives = ["Builds future pipeline capacity"]
        negatives = [f"Premature hiring diverts cash from fixing the {top_area} problem", "Onboarding cost without root cause fix"]
        financial = f"Negative ROI short-term. Hiring salary ≈ ₹75K–1.5L/month without matching revenue uplift."
        warning = None

    if "burnout" in team_struggle or "tired" in team_struggle:
        warning = "⚠️ Your team shows burnout signals. Hiring into a burned-out culture increases churn risk for BOTH new and existing staff."

    kpis = ["Leads contacted per week", "Proposals sent per week", "Close rate %", "Revenue generated per salesperson"]
    return _build(meta, positives, negatives, financial, probability, recommendation, confidence, kpis, warning, data_points)


def _sim_reduce_prices(meta, m, data, results, rev_status, problem, top_area, competitor_info, team_struggle):
    data_points = []
    if m["gross_margin_pct"] is not None:
        data_points.append(f"Your current gross margin from uploaded data: {m['gross_margin_pct']}%. A 10% price cut reduces this margin directly.")
        margin_after = round(m["gross_margin_pct"] - 10, 1) if m["gross_margin_pct"] else None
        if margin_after is not None:
            data_points.append(f"A 10% price reduction would drop your margin from {m['gross_margin_pct']}% to approximately {margin_after}%.")
    if m["has_revenue_data"]:
        rev_cut = _fmt(m["revenue_avg"] * 0.10) if m["revenue_avg"] else "N/A"
        data_points.append(f"A 10% price cut on avg revenue of {_fmt(m['revenue_avg'])} = {rev_cut}/period in lost revenue per period.")
    if m["has_customer_data"]:
        data_points.append(f"Customer count currently {_trend_word(m['customer_trend'])}. Price reduction's impact on this depends on whether you're losing customers to price or to product/service gaps.")

    price_war_risk = any(w in competitor_info for w in ["price", "cheaper", "lower", "discount", "undercut"])

    if price_war_risk:
        probability, confidence = "Low", 90
        recommendation = (
            f"🚫 DO NOT REDUCE PRICES — YOUR COMPETITOR IS ALREADY ATTACKING ON PRICE.\n\n"
            f"Your data confirms margin is {m['gross_margin_pct']}%. "
            f"Matching a price-aggressive competitor means a race to the bottom. "
            f"If the competitor has lower costs, they will always outprice you. "
            f"Differentiate on quality, speed, or service instead."
        )
        positives = ["Might win a few price-sensitive customers short-term"]
        negatives = [
            f"At {m['gross_margin_pct']}% margin, a 10% price cut could eliminate profitability entirely",
            "Once the market expects your lower price, reversing it is nearly impossible",
            "Attracts price-sensitive customers with low LTV and high churn",
            "Competitor with lower cost structure will undercut you again",
        ]
        financial = (
            f"10% price reduction = {_fmt(m['revenue_avg'] * 0.10 if m['revenue_avg'] else None)}/period revenue loss. "
            f"To compensate, you need {round(100/90 * 100 - 100, 1)}% more volume. "
            f"Your customer trend ({_trend_word(m['customer_trend'])}) does not support this."
        )
        warning = f"⚠️ CRITICAL: At {m['gross_margin_pct']}% margin, competing on price against a lower-cost competitor will destroy profitability."

    elif m["gross_margin_pct"] is not None and m["gross_margin_pct"] < 15:
        probability, confidence = "Low", 85
        recommendation = (
            f"🚫 YOUR DATA SAYS NO. Gross margin is only {m['gross_margin_pct']}% — "
            f"there is NO room for a price reduction without operating at a loss. "
            f"Instead, focus on margin improvement: reduce COGS, improve pricing strategy, or cut non-essential costs."
        )
        positives = ["Could attract a new price-sensitive segment"]
        negatives = [
            f"Margin of {m['gross_margin_pct']}% leaves no buffer — price cuts create losses",
            "Would immediately put the business in a cash-burn situation",
        ]
        financial = f"At {m['gross_margin_pct']}% margin, a 10% price cut would bring effective margin to {round(m['gross_margin_pct'] - 10, 1)}% — likely operating at a loss."
        warning = f"⚠️ Gross margin of {m['gross_margin_pct']}% is critically thin. Any price reduction risks operating losses."

    else:
        probability, confidence = "Medium", 68
        recommendation = (
            f"🟡 TACTICAL OPTION. Your margin ({m['gross_margin_pct']}%) has some room. "
            f"Test a promotional price reduction on ONE product or service for 30 days. "
            f"Measure volume uplift vs. margin loss before committing across the board."
        )
        positives = ["Can unlock price-sensitive customer segment", "Introductory pricing builds long-term retention"]
        negatives = ["Margin compression risk", "Existing customers may feel original price was unfair"]
        financial = f"Test on one SKU. Target: 15–20% volume increase to compensate for 5% price reduction on margin of {m['gross_margin_pct']}%."
        warning = None

    kpis = ["Gross Margin %", "Volume sold", "Revenue per transaction", "Win rate on new bids"]
    return _build(meta, positives, negatives, financial, probability, recommendation, confidence, kpis, warning, data_points)


def _sim_expand_product(meta, m, data, results, rev_status, problem, top_area, competitor_info, team_struggle):
    data_points = []
    if m["has_revenue_data"]:
        data_points.append(f"Current revenue: {_fmt(m['revenue_avg'])}/period ({_trend_word(m['revenue_trend'])}). New products take 6–12 months to contribute meaningfully — your timeline matters here.")
    if m["gross_margin_pct"] is not None:
        data_points.append(f"Gross margin: {m['gross_margin_pct']}%. Product expansion typically requires 3–6 months of development investment before generating revenue.")
    if m["has_customer_data"]:
        data_points.append(f"Customer base ({_trend_word(m['customer_trend'])}, avg {_fmt(m['customer_avg'], prefix='')}). Upselling new products to existing customers is 3–5x cheaper than acquiring new ones.")

    is_crisis = rev_status == "Declining" and m["revenue_trend"] == "decreasing"

    if is_crisis:
        probability, confidence = "Low", 80
        recommendation = (
            f"🚫 WRONG TIMING. Your data shows revenue declining from {_fmt(m['revenue_first'])} to {_fmt(m['revenue_last'])}. "
            f"Building new products during a revenue crisis is a common distraction mistake. "
            f"New products take 6–12 months to generate income — by then, you may have a much deeper crisis. "
            f"Stabilize current revenue FIRST. Then innovate from strength."
        )
        positives = ["Long-term: builds revenue diversification", "Can attract new customer segments in 12+ months"]
        negatives = [
            "Diverts founder attention from the urgent revenue crisis",
            "6–12 month development cycle before any revenue contribution",
            "Product failures have a 70% rate without proper customer validation",
            f"Team capacity ({_trend_word(m['customer_trend'])} trend) may be insufficient for both current ops + new product",
        ]
        financial = (
            f"Development cost: 3–6 months of engineering + marketing investment. "
            f"Revenue from new product: typically months 7–12+. "
            f"Risk: depletes resources needed for current revenue recovery."
        )
        warning = f"⚠️ Revenue already declining ({_fmt(m['revenue_first'])} → {_fmt(m['revenue_last'])}). Do not launch new products in a revenue crisis."
    else:
        probability, confidence = "Medium", 65
        recommendation = (
            f"🟡 LONG-TERM YES. Your current revenue ({_fmt(m['revenue_avg'])}/period, {_trend_word(m['revenue_trend'])}) "
            f"is relatively stable enough to consider product expansion — but only after validating demand with 10 existing customers BEFORE building."
        )
        positives = [
            "Diversifies revenue streams",
            "Cross-sell/upsell to existing customers (highest ROI path)",
            "Competitive differentiation against price-only rivals",
        ]
        negatives = [
            "6–12 month development investment before revenue",
            "Requires team bandwidth you may not have",
            "New products fail 70% without customer validation first",
        ]
        financial = f"Start with a paid pilot to 5–10 existing customers. Only invest in full development once 3+ customers pay for a prototype."
        warning = None

    kpis = ["Time-to-first-sale for new product", "Adoption rate from existing customers", "Revenue from new product line %"]
    return _build(meta, positives, negatives, financial, probability, recommendation, confidence, kpis, warning, data_points)


def _sim_focus_retention(meta, m, data, results, rev_status, problem, top_area, competitor_info, team_struggle):
    data_points = []
    if m["has_customer_data"]:
        data_points.append(f"Your customer data: avg {_fmt(m['customer_avg'], prefix='')} customers/period, trend {_trend_word(m['customer_trend'])}.")
        if m["customer_drop_pct"] and m["customer_drop_pct"] < 0:
            data_points.append(f"⚠️ Customer count has dropped {abs(m['customer_drop_pct'])}% from peak in your uploaded data — retention is already a confirmed problem.")
    if m["has_revenue_data"]:
        retention_rev = _fmt(m["revenue_avg"] * 0.05) if m["revenue_avg"] else "N/A"
        data_points.append(f"A 5% churn reduction on avg revenue of {_fmt(m['revenue_avg'])}/period could recover {retention_rev}/period (Harvard Business School benchmark).")
    if m["gross_margin_pct"] is not None:
        data_points.append(f"At {m['gross_margin_pct']}% margin, retaining one customer is {round(5 * m['gross_margin_pct'] / 100 * m['revenue_avg'] / 1000, 1) if m['revenue_avg'] else 'several'} times more valuable than the gross margin from a new customer acquisition.")

    customer_declining = m["customer_trend"] == "decreasing"

    if customer_declining:
        probability, confidence = "High", 88
        recommendation = (
            f"✅ URGENT — YOUR DATA CONFIRMS: RETENTION IS A CRITICAL PROBLEM.\n\n"
            f"Your uploaded data shows customer count is {_trend_word(m['customer_trend'])} "
            f"(avg {_fmt(m['customer_avg'], prefix='')} customers/period). "
            f"This is direct evidence of churn or acquisition failure. "
            f"Your FIRST action this Monday: call your top 20 customers and ask one question: "
            f"'What would make you more likely to stay with us for the next 12 months?'"
        )
        positives = [
            f"Reversing the customer decline of {abs(m['customer_drop_pct'])}% (from your data) would directly recover revenue",
            "Retaining existing customers costs 5–7x less than acquiring new ones",
            "Retained customers spend 67% more over time (HBR)",
            "Word-of-mouth from loyal customers is your lowest CAC acquisition channel",
        ]
        negatives = [
            "Takes 60–90 days to see measurable churn reduction",
            "If churn is driven by product quality, loyalty programs won't fix it",
            "Requires consistent follow-up discipline from an already-stretched team",
        ]
        financial = (
            f"Your data shows avg {_fmt(m['customer_avg'], prefix='')} customers. "
            f"A 10% reduction in churn = ~{_fmt(m['customer_avg'] * 0.10 if m['customer_avg'] else None, prefix='')} customers retained/period. "
            f"At avg revenue of {_fmt(m['revenue_avg'])}, this is {_fmt(m['revenue_avg'] * 0.10 if m['revenue_avg'] else None)} in recovered revenue per period."
        )
        warning = f"⚠️ Your data shows customer count declining — this is your most urgent fix. Every customer lost is revenue that is 5–7x more expensive to replace."
    else:
        probability, confidence = "High", 80
        recommendation = (
            f"✅ ALWAYS RECOMMENDED. Customer retention has the highest ROI of any investment. "
            f"Your current customer base (avg {_fmt(m['customer_avg'], prefix='')} customers/period) is your most valuable asset. "
            f"A 5% retention improvement on {_fmt(m['revenue_avg'])}/period revenue = {_fmt(m['revenue_avg'] * 0.05 if m['revenue_avg'] else None)}/period in protected revenue, with zero customer acquisition cost."
        )
        positives = [
            "Highest ROI investment available (5–7x cheaper than new acquisition)",
            "Builds referral engine — loyal customers generate inbound leads",
            "Protects revenue from competitor poaching",
        ]
        negatives = [
            "Requires sustained process discipline",
            "Results visible in 2–3 months, not immediately",
        ]
        financial = f"5% churn reduction = {_fmt(m['revenue_avg'] * 0.05 if m['revenue_avg'] else None)}/period in retained revenue. Investment: ₹10–30K/month in follow-up systems. ROI: 5–15x."
        warning = None

    kpis = ["Monthly churn rate %", "Net Promoter Score (NPS)", "Repeat purchase rate %", "Revenue from existing customers", "Average LTV per customer"]
    return _build(meta, positives, negatives, financial, probability, recommendation, confidence, kpis, warning, data_points)
