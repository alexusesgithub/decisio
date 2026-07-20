"""
Evidence Engine
===============
Extracts structured evidence from natural language answers and from intake form fields.

Every answer the founder gives becomes one or more Evidence objects.
Evidence is the atomic unit of the investigation — hypotheses are built on it.

Categories: Revenue, Finance, Marketing, Operations, Team, Customers, Inventory, Strategy
"""
import re
from typing import List
from conversation_memory import Evidence

# ─────────────────────────────────────────────────────────────────────────────
# EXTRACTION RULES
# Pattern: (regex, category, metric, confidence_if_specific, value_if_no_group)
# ─────────────────────────────────────────────────────────────────────────────
EXTRACTION_RULES = [
    # ── Revenue ──────────────────────────────────────────────────────────────
    (r"revenue\s*(is\s*)?(declin|falling|drop|down|shrink)",     "Revenue",    "Revenue Trend",        0.85, "Declining"),
    (r"revenue\s*(is\s*)?(growing|increas|up|rising)",           "Revenue",    "Revenue Trend",        0.85, "Growing"),
    (r"revenue\s*(is\s*)?(stable|flat|same|unchanged)",          "Revenue",    "Revenue Trend",        0.85, "Stable"),
    (r"sales\s*(are\s*)?(declin|down|drop|falling)",             "Revenue",    "Sales Trend",          0.80, "Declining"),
    (r"sales\s*(are\s*)?(growing|up|increas)",                   "Revenue",    "Sales Trend",          0.80, "Growing"),
    (r"lost\s+(\w+)\s+percent.*revenue",                         "Revenue",    "Revenue Drop",         0.90, "Significant"),
    (r"revenue.*(?:down|declin).*(\d+)\s*%",                     "Revenue",    "Revenue Drop %",       0.95, None),
    (r"revenue.*(?:up|increas|grow).*(\d+)\s*%",                 "Revenue",    "Revenue Growth %",     0.95, None),
    (r"top.?line.*declin",                                       "Revenue",    "Revenue Trend",        0.80, "Declining"),
    (r"no new orders",                                           "Revenue",    "Order Flow",           0.85, "Stagnant"),
    (r"order.*(?:declin|drop|slow)",                             "Revenue",    "Order Trend",          0.75, "Declining"),
    (r"order.*(?:increas|growing|more)",                         "Revenue",    "Order Trend",          0.75, "Growing"),

    # ── Finance / Costs ───────────────────────────────────────────────────────
    (r"supplier\s+cost.*increas.*(\d+)\s*%",                     "Finance",    "Supplier Cost %",      0.95, None),
    (r"supplier\s+cost.*(increas|up|high|rising)",               "Finance",    "Supplier Cost",        0.85, "Rising"),
    (r"material\s+cost.*(up|increas|high)",                      "Finance",    "Material Cost",        0.85, "Rising"),
    (r"raw material.*expens",                                    "Finance",    "Raw Material Cost",    0.80, "High"),
    (r"margin.*(shrink|compress|thin|declin|down)",              "Finance",    "Margin Compression",   0.90, "Yes"),
    (r"margin.*(improv|increas|better|up)",                      "Finance",    "Margin Compression",   0.90, "Improving"),
    (r"profit.*(declin|drop|down|shrink|low)",                   "Finance",    "Profit Trend",         0.85, "Declining"),
    (r"profit.*(grow|increas|up|improv)",                        "Finance",    "Profit Trend",         0.85, "Growing"),
    (r"cash\s+flow.*(tight|problem|issue|concern|negative)",     "Finance",    "Cash Flow",            0.90, "Stressed"),
    (r"running out of cash",                                     "Finance",    "Cash Flow",            0.95, "Critical"),
    (r"cash\s+flow.*(positive|healthy|good|fine)",               "Finance",    "Cash Flow",            0.85, "Healthy"),
    (r"debt.*(high|increas|problem)",                            "Finance",    "Debt Level",           0.85, "High"),
    (r"(?:increas|raise|hike).*price.*(\d+)\s*%",               "Finance",    "Price Increase %",     0.90, None),
    (r"(?:cut|decreas|lower).*price",                            "Finance",    "Pricing Action",       0.80, "Price Cut"),
    (r"overhead.*(high|rising|increas)",                         "Finance",    "Overhead",             0.80, "Rising"),
    (r"payroll.*(high|increasing|expensive)",                    "Finance",    "Payroll Cost",         0.80, "High"),
    (r"(?:gross\s+)?margin.*(\d+)\s*%",                          "Finance",    "Gross Margin %",       0.90, None),

    # ── Marketing ────────────────────────────────────────────────────────────
    (r"(?:cac|customer acquisition cost).*(high|increas|rising)",  "Marketing","CAC",                  0.90, "High/Rising"),
    (r"(?:cac|customer acquisition cost).*(low|stable|decreas)",   "Marketing","CAC",                  0.90, "Low/Stable"),
    (r"not enough leads",                                        "Marketing",  "Lead Volume",          0.90, "Insufficient"),
    (r"lead.*(declin|drop|down|low|slow)",                       "Marketing",  "Lead Volume",          0.85, "Declining"),
    (r"lead.*(grow|increas|up|more)",                            "Marketing",  "Lead Volume",          0.85, "Growing"),
    (r"conversion rate.*(low|drop|declin)",                      "Marketing",  "Conversion Rate",      0.85, "Low"),
    (r"conversion rate.*(good|high|improv)",                     "Marketing",  "Conversion Rate",      0.85, "Good"),
    (r"(?:stopped|cut|reduced).*(?:ads|marketing|advertising)",  "Marketing",  "Marketing Spend",      0.90, "Reduced"),
    (r"(?:increas|more).*(ads|marketing|advertising)",           "Marketing",  "Marketing Spend",      0.85, "Increased"),
    (r"website traffic.*(declin|down|drop)",                     "Marketing",  "Traffic",              0.85, "Declining"),
    (r"website traffic.*(increas|growing|up)",                   "Marketing",  "Traffic",              0.85, "Growing"),
    (r"social media.*(not working|ineffective|weak|stopped)",    "Marketing",  "Social Media",         0.75, "Ineffective"),
    (r"no.*(?:marketing|advertising|ads)",                       "Marketing",  "Marketing Activity",   0.85, "None"),
    (r"word of mouth",                                           "Marketing",  "Acquisition Channel",  0.70, "Referrals"),
    (r"roas.*(low|declin|poor)",                                 "Marketing",  "ROAS",                 0.85, "Low"),

    # ── Customers ────────────────────────────────────────────────────────────
    (r"customer.*(leav|churn|lost|leaving|cancell)",             "Customers",  "Churn",                0.90, "High"),
    (r"churn.*(high|increas|bad|rising)",                        "Customers",  "Churn",                0.90, "High"),
    (r"retention.*(good|high|strong)",                           "Customers",  "Retention",            0.85, "High"),
    (r"retention.*(low|poor|weak|issue)",                        "Customers",  "Retention",            0.85, "Low"),
    (r"repeat.*(?:customer|order|purchas).*(declin|less|low|drop)", "Customers","Repeat Purchase",     0.85, "Declining"),
    (r"repeat.*(?:customer|order|purchas).*(good|high|strong)",  "Customers",  "Repeat Purchase",      0.85, "Strong"),
    (r"customer.*complain.*(?:about|regarding)",                 "Customers",  "Customer Complaints",  0.80, "Present"),
    (r"customer.*(?:satisf|happy|delight)",                      "Customers",  "Customer Satisfaction",0.75, "High"),
    (r"new customer.*(declin|drop|hard|difficult|slow)",         "Customers",  "New Customers",        0.85, "Slowing"),
    (r"new customer.*(growing|increas|good)",                    "Customers",  "New Customers",        0.85, "Growing"),
    (r"losing.*(?:customer|client)",                             "Customers",  "Customer Loss",        0.90, "Detected"),
    (r"ltv.*(low|declin|poor)",                                  "Customers",  "LTV",                  0.85, "Low"),
    (r"nps.*(low|negative|poor|declin)",                         "Customers",  "NPS",                  0.85, "Low"),

    # ── Operations ───────────────────────────────────────────────────────────
    (r"delivery.*(late|slow|delay|problem|issue)",               "Operations", "Delivery Quality",     0.85, "Poor"),
    (r"fulfillment.*(slow|late|issue|problem)",                  "Operations", "Fulfillment Time",     0.85, "Poor"),
    (r"bottleneck",                                              "Operations", "Bottleneck",           0.80, "Detected"),
    (r"process.*(inefficien|slow|broken|manual)",                "Operations", "Process Quality",      0.75, "Poor"),
    (r"quality.*(issue|problem|complaint|defect)",               "Operations", "Quality",              0.85, "Issue"),
    (r"capacity.*(limit|full|constrain|bottleneck)",             "Operations", "Capacity",             0.80, "Constrained"),
    (r"automation.*(none|manual|no|missing)",                    "Operations", "Automation",           0.75, "Low"),

    # ── Team / HR ────────────────────────────────────────────────────────────
    (r"team.*(tired|burnout|exhausted|demorali|overwork)",       "Team",       "Team Health",          0.85, "At Risk"),
    (r"burnout",                                                 "Team",       "Burnout",              0.90, "Detected"),
    (r"(?:high|increasing).*(?:attrition|turnover)",             "Team",       "Attrition",            0.90, "High"),
    (r"(?:people|staff|employee|member).*(?:left|quit|resign|leave)", "Team",  "Turnover",             0.90, "High"),
    (r"key person.*(left|quit|resign|gone)",                     "Team",       "Key Person Risk",      0.95, "Realized"),
    (r"team.*(small|thin|lack|shortage)",                        "Team",       "Team Size",            0.75, "Insufficient"),
    (r"hire.*(difficult|hard|expensive|unable|cant)",            "Team",       "Hiring Difficulty",    0.80, "High"),
    (r"performance.*(low|poor|issue|problem|bad)",               "Team",       "Performance",          0.80, "Low"),

    # ── Inventory ────────────────────────────────────────────────────────────
    (r"dead stock|unsold inventory|slow.?moving",                "Inventory",  "Dead Stock",           0.90, "Detected"),
    (r"excess.*inventory|overstock",                             "Inventory",  "Inventory Level",      0.85, "Excess"),
    (r"stockout|out of stock|inventory.*short",                  "Inventory",  "Stockout",             0.90, "Detected"),
    (r"inventory.*(too high|building|accumulated)",              "Inventory",  "Inventory Buildup",    0.80, "High"),
    (r"inventory.*(?:right|optimal|good|managed)",               "Inventory",  "Inventory Level",      0.75, "Optimal"),

    # ── Strategy / Competition ────────────────────────────────────────────────
    (r"competitor.*(lower|cut|decreas).*price",                  "Strategy",   "Competitive Pricing",  0.85, "Price War"),
    (r"competitor.*(new|launch|product|feature|offer)",          "Strategy",   "Competitive Threat",   0.85, "New Offering"),
    (r"competitor.*(win|taking|steal).*(our|customer|deal)",     "Strategy",   "Market Share Loss",    0.90, "Detected"),
    (r"market.*(shrink|declin|slow|contract)",                   "Strategy",   "Market Conditions",    0.80, "Declining"),
    (r"market.*(grow|expand|boom|opportunit)",                   "Strategy",   "Market Conditions",    0.80, "Growing"),
    (r"pricing.*(?:too low|underpricing|cheap)",                 "Strategy",   "Pricing Position",     0.85, "Underpriced"),
    (r"no.*(?:differenti|unique|special|advantage)",             "Strategy",   "Differentiation",      0.80, "Weak"),

    # ── Generic Fallbacks (If specific rules above miss) ───────────────
    (r"(declin|drop|down|loss|less|few|bad|worst|struggle)",     "General",    "Negative Signal",      0.60, "Detected"),
    (r"(grow|increas|up|more|better|best|improv|strong)",        "General",    "Positive Signal",      0.60, "Detected"),
    (r"lead.*(drop|down|declin|loss|less|few)",                  "Marketing",  "Lead Volume",          0.70, "Declining"),
    (r"(drop|down|declin).*(lead|prospect)",                     "Marketing",  "Lead Volume",          0.70, "Declining"),
    (r"(grow|up|increas).*(lead|prospect)",                      "Marketing",  "Lead Volume",          0.70, "Growing"),
    (r"cost.*(up|high|increas|ris)",                             "Finance",    "Costs",                0.70, "Rising"),
    (r"(margin|profit).*(drop|down|declin|shrink|thin)",         "Finance",    "Margin",               0.70, "Compressing"),
]


# ─────────────────────────────────────────────────────────────────────────────
# INTAKE SEEDING RULES
# Map intake form fields directly to Evidence objects
# ─────────────────────────────────────────────────────────────────────────────
def seed_evidence_from_intake(form_data: dict) -> List[Evidence]:
    """
    Creates initial evidence from intake form fields.
    This ensures the dashboard is NEVER empty on first load.
    """
    evidence_list: List[Evidence] = []

    def add(cat, metric, value, conf, source="intake"):
        evidence_list.append(Evidence(cat, metric, str(value), conf, source))

    # Revenue Status
    revenue_status = form_data.get("revenue_status", "")
    if revenue_status == "Declining":
        add("Revenue", "Revenue Trend", "Declining", 0.90)
        add("Revenue", "Status Signal", "Revenue problem confirmed by founder", 0.90)
    elif revenue_status == "Growing":
        add("Revenue", "Revenue Trend", "Growing", 0.90)
    elif revenue_status == "Stable":
        add("Revenue", "Revenue Trend", "Stable", 0.80)

    # Revenue Range
    revenue_range = form_data.get("revenue_range", "")
    if revenue_range:
        add("Revenue", "Revenue Range", revenue_range, 0.95)

    # Biggest Problem
    problem = form_data.get("biggest_problem", "")
    problem_map = {
        "Sales / Revenue": [("Revenue", "Problem Area", "Sales/Revenue Issue", 0.85)],
        "Costs / Margins": [("Finance", "Problem Area", "Cost/Margin Issue", 0.85), ("Finance", "Margin Compression", "Suspected", 0.70)],
        "Team / Execution": [("Team", "Problem Area", "Team/Execution Issue", 0.85)],
        "Competition": [("Strategy", "Problem Area", "Competitive Pressure", 0.85), ("Strategy", "Competitive Threat", "Active", 0.70)],
        "Operations / Process": [("Operations", "Problem Area", "Operations Issue", 0.85)],
        "Decision Confusion": [("Strategy", "Problem Area", "Decision Clarity Needed", 0.80)],
    }
    for ev_args in problem_map.get(problem, []):
        add(*ev_args)

    # Industry
    industry = form_data.get("industry", "")
    if industry:
        add("Strategy", "Industry", industry, 0.99)

    # Customer Acquisition
    ca = form_data.get("customer_acquisition", "")
    if ca:
        if "Referral" in ca:
            add("Marketing", "Acquisition Channel", "Referrals (Word of Mouth)", 0.90)
        if "Paid Ads" in ca:
            add("Marketing", "Acquisition Channel", "Paid Advertising", 0.90)
        if "SEO" in ca:
            add("Marketing", "Acquisition Channel", "SEO / Content", 0.90)
        if "Trade Show" in ca:
            add("Marketing", "Acquisition Channel", "Trade Shows/Events", 0.85)

    # Recent Change
    recent_change = form_data.get("recent_change", "")
    if recent_change:
        change_evidence = extract_evidence_from_text(recent_change, source="intake_change")
        evidence_list.extend(change_evidence)

    # Available Data
    available_data = form_data.get("available_data", [])
    if available_data:
        add("Strategy", "Data Availability", ", ".join(available_data) if isinstance(available_data, list) else available_data, 0.95)

    return evidence_list


def extract_evidence_from_text(text: str, source: str = "interview") -> List[Evidence]:
    """
    Scans text for business signals using regex patterns.
    Returns deduplicated list of Evidence objects.
    
    Every answer becomes structured evidence — never discarded.
    """
    evidence_list: List[Evidence] = []
    text_lower = text.lower()
    seen_keys = set()

    for pattern, category, metric, base_confidence, default_value in EXTRACTION_RULES:
        match = re.search(pattern, text_lower)
        if match:
            # Extract numeric group if available
            groups = match.groups()
            # Find first non-None, non-whitespace group with content
            value = None
            for g in groups:
                if g and g.strip() and re.search(r'\d', g):
                    value = g.strip()
                    break
            if value is None:
                value = default_value or "Detected"

            # Higher confidence for numeric specifics
            confidence = 0.95 if (value != "Detected" and re.search(r'\d', str(value))) else base_confidence

            dedup_key = (category, metric, value)
            if dedup_key not in seen_keys:
                seen_keys.add(dedup_key)
                evidence_list.append(Evidence(
                    category=category,
                    metric=metric,
                    value=str(value),
                    confidence=confidence,
                    source=source
                ))

    # Generic fallback: if answer is long but nothing matched, record it as a general signal
    if not evidence_list and len(text.strip()) > 30:
        evidence_list.append(Evidence(
            category="Strategy",
            metric="Founder Signal",
            value=text.strip()[:120],
            confidence=0.50,
            source=source
        ))

    return evidence_list
