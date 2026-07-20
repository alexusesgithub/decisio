"""
Industry Profiles
Defines specific KPIs and risks for various industries.
"""

INDUSTRY_DATA = {
    "Retail": {
        "kpis": ["Inventory Turnover", "Sales per Square Foot", "Gross Margin Return on Investment (GMROI)"],
        "common_risks": ["Dead stock accumulation", "High seasonal variability", "Shrinkage"],
        "interview_template": "In retail, inventory is cash. Let's look closely at your turnover and margins."
    },
    "SaaS": {
        "kpis": ["Monthly Recurring Revenue (MRR)", "Customer Acquisition Cost (CAC)", "Churn Rate", "Lifetime Value (LTV)"],
        "common_risks": ["High churn", "CAC exceeding LTV", "Long sales cycles"],
        "interview_template": "For SaaS, growth is driven by retention. Let's examine your churn and acquisition costs."
    },
    "Manufacturing": {
        "kpis": ["Overall Equipment Effectiveness (OEE)", "Cycle Time", "Yield", "Inventory Turns"],
        "common_risks": ["Supply chain disruption", "Equipment downtime", "Quality control failures"],
        "interview_template": "In manufacturing, efficiency is everything. Let's look at your production bottlenecks."
    },
    "Unknown": {
        "kpis": ["Revenue Growth", "Gross Margin", "Net Profit Margin"],
        "common_risks": ["Cash flow shortages", "Customer concentration", "Margin compression"],
        "interview_template": "Let's diagnose your core business engines: sales, costs, and operations."
    }
}

def get_industry_profile(industry_name: str) -> dict:
    """Returns industry intelligence, defaulting to Unknown if not found."""
    # Simple matching
    industry_lower = industry_name.lower()
    for key, data in INDUSTRY_DATA.items():
        if key.lower() in industry_lower:
            return data
    return INDUSTRY_DATA["Unknown"]
