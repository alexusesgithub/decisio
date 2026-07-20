"""
Decisio — Demo Workspace
====================================
ALL hardcoded business data lives ONLY here.
No other module may contain example, sample, or template business data.

This module provides:
  - DEMO_COMPANY: A realistic ₹8 Cr manufacturing company profile
  - DEMO_FORM_DATA: Intake questionnaire answers
  - DEMO_FOLLOWUP: Follow-up question answers  
  - DEMO_PARSED_FILE: Simulated parsed CSV/Excel data
  - load_demo_session(): Loads all demo data into Flask session

The demo is clearly labeled throughout the UI.
"""

# ── Demo Company Profile ────────────────────────────────────────────────────────
DEMO_COMPANY = {
    "company_name":  "Verma Auto Parts Pvt. Ltd.",
    "industry":      "Manufacturing",
    "business_type": "B2B",
    "country":       "India",
    "revenue_range": "₹5 Cr – ₹10 Cr",
    "team_size":     "21–50 people",
    "business_age":  "6–10 years",
    "goals":         "Improve profitability",
    "is_demo":       True,
}

# ── Demo Intake Form ────────────────────────────────────────────────────────────
DEMO_FORM_DATA = {
    "business_name":       "Verma Auto Parts Pvt. Ltd.",
    "industry":            "Manufacturing (Auto Components)",
    "revenue_range":       "₹5 Cr – ₹10 Cr",
    "revenue_status":      "Declining",
    "team_size":           "38 employees",
    "biggest_challenge":   "Revenue is declining despite stable production. Our top customer reduced orders by 40% after switching part of their supply chain to a Chinese supplier. We are struggling to find replacement customers.",
    "competitor_info":     "Cheaper Chinese imports are undercutting us on price. Local competitors like Sharma Components have started offering faster delivery at lower margins.",
    "recent_decisions":    "Reduced marketing spend 6 months ago to cut costs. Delayed hiring 3 additional sales engineers. Postponed upgrading the CNC machine.",
    "profit_concern":      "Margins have dropped from 18% to 11% in 8 months. Fixed costs remain constant while revenue falls.",
    "team_struggle":       "Sales team is demoralized. Two senior engineers resigned in the last quarter.",
    "market_change":       "Automotive OEM companies are diversifying their supply chains and reducing dependency on single-source Indian suppliers.",
    "decision_block":      "Unsure whether to reduce prices to compete with Chinese suppliers, or invest in quality differentiation and target premium OEM clients.",
    "is_demo":             True,
}

# ── Demo Follow-up Answers ──────────────────────────────────────────────────────
DEMO_FOLLOWUP_DATA = {
    "customer_concentration": "Our top 3 clients account for 78% of revenue. One of them (Mehta Motors) alone was 41% of our revenue.",
    "price_comparison":       "Chinese competitors are 22–28% cheaper on standard parts. We are 8–12% more expensive than local competitors for the same spec.",
    "retention_actions":      "We offered Mehta Motors a 15% discount last quarter. They took it but still reduced volume. Price alone is not the issue for them.",
    "hiring_plan":            "We have budgeted for 2 more sales engineers but are waiting for revenue to stabilize before hiring.",
    "marketing_spend":        "Current marketing spend is ₹0. We stopped all marketing 6 months ago as a cost-cutting measure.",
    "quality_certifications": "We hold IATF 16949 certification. This is a differentiator that Chinese suppliers currently cannot match for Tier-1 OEM clients.",
    "cash_position":          "We have approximately 45 days of operational cash. Collections have slowed — 60-day payment terms from customers vs 30-day terms from our suppliers.",
    "founder_decision":       "I have been waiting 3 months to make the pricing decision. Every week I find a new reason to delay.",
}

# ── Demo Simulated File Data ────────────────────────────────────────────────────
DEMO_PARSED_FILE = {
    "success": True,
    "filename": "verma_auto_financials_2024.xlsx",
    "sheet_count": 1,
    "summary": {
        "sales": {
            "Revenue (₹)": {
                "avg":   6_850_000,
                "total": 82_200_000,
                "min":   4_200_000,
                "max":   9_100_000,
                "trend": "decreasing",
                "count": 12,
            }
        },
        "expenses": {
            "Total Expenses (₹)": {
                "avg":   6_100_000,
                "total": 73_200_000,
                "min":   5_600_000,
                "max":   7_100_000,
                "trend": "stable",
                "count": 12,
            }
        },
        "customers": {
            "Active Customer Count": {
                "avg":   14,
                "trend": "decreasing",
                "min":   11,
                "max":   18,
                "count": 12,
            }
        },
    },
    "metrics": {
        "months": ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                   "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        "revenue": [9_100_000, 8_800_000, 8_600_000, 8_200_000,
                    7_800_000, 7_200_000, 6_600_000, 6_100_000,
                    5_900_000, 5_200_000, 4_700_000, 4_200_000],
        "expenses":[6_200_000, 6_100_000, 6_300_000, 6_200_000,
                    6_100_000, 6_000_000, 5_900_000, 5_800_000,
                    5_900_000, 5_700_000, 5_600_000, 5_800_000],
        "customers":[18, 17, 17, 16, 16, 15, 15, 14, 13, 13, 12, 11],
    },
    "anomalies": [
        {
            "type": "revenue_decline",
            "description": "Revenue has declined 54% from Jan (₹91L) to Dec (₹42L) — a 12-month sustained decline.",
            "severity": "critical",
        },
        {
            "type": "margin_compression",
            "description": "Gross margin compressed from ~32% to ~-2.4% in Dec — approaching cash-flow-negative territory.",
            "severity": "critical",
        },
        {
            "type": "customer_attrition",
            "description": "Active customer count fell from 18 to 11 over 12 months — 39% customer loss.",
            "severity": "high",
        },
        {
            "type": "fixed_cost_rigidity",
            "description": "Expenses remained near constant (~₹60L/month) while revenue fell, indicating high fixed-cost structure.",
            "severity": "high",
        },
    ],
}


def load_demo_session(session: dict) -> None:
    """
    Populate a Flask session dict with demo data.
    Called by the /demo route.

    Args:
        session: Flask session object (mutable)
    """
    session["company"]       = DEMO_COMPANY
    session["form_data"]     = DEMO_FORM_DATA
    session["followup_data"] = DEMO_FOLLOWUP_DATA
    session["parsed_file"]   = DEMO_PARSED_FILE
    session["is_demo"]       = True
    # results are generated live by the analysis engines, not hardcoded here


def is_demo_session(session: dict) -> bool:
    """Check if current session is the demo workspace."""
    return bool(session.get("is_demo", False))
