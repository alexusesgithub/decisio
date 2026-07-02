"""
Monday Clarity AI — Dynamic Follow-Up Question Engine
======================================================
Generates intelligent follow-up questions based on initial intake answers
and uploaded business data. Questions continue until confidence threshold is met.
"""


# ─────────────────────────────────────────────
#  FOLLOW-UP QUESTION RULES
# ─────────────────────────────────────────────

FOLLOWUP_RULES = {
    # Revenue declining triggers
    "revenue_declining": {
        "trigger": lambda d: d.get("revenue_status") == "Declining",
        "questions": [
            {
                "id": "decline_duration",
                "text": "How long has your revenue been declining?",
                "type": "select",
                "options": ["Less than 3 months", "3–6 months", "6–12 months", "Over 1 year"],
                "why": "Duration of decline indicates whether this is a short-term dip or a structural problem."
            },
            {
                "id": "decline_products",
                "text": "Which products or services are most affected by the revenue decline?",
                "type": "textarea",
                "placeholder": "e.g. Our premium tier lost 40% of customers, while basic tier is stable.",
                "why": "Identifying affected products helps isolate the root cause."
            },
            {
                "id": "decline_regions",
                "text": "Is the decline happening across all customer segments or specific regions/groups?",
                "type": "textarea",
                "placeholder": "e.g. North region is down 30%, South region is growing slightly.",
                "why": "Regional or segment-specific decline points to localized problems rather than systemic issues."
            },
            {
                "id": "pricing_changes",
                "text": "Have you changed your pricing in the last 6 months?",
                "type": "select",
                "options": ["No changes", "Increased prices", "Decreased prices", "Changed pricing model"],
                "why": "Pricing changes are a common cause of revenue shifts."
            },
            {
                "id": "competitor_moves",
                "text": "Has any competitor launched a new product, lowered prices, or changed their strategy recently?",
                "type": "textarea",
                "placeholder": "Describe any competitor activity you've noticed.",
                "why": "Competitor activity directly impacts market share and revenue."
            },
            {
                "id": "seasonal_factor",
                "text": "Is this decline seasonal or cyclical for your industry?",
                "type": "select",
                "options": ["Yes, this is normal seasonal dip", "Partially seasonal", "No, this is unusual", "Not sure"],
                "why": "Seasonal patterns require different responses than structural decline."
            },
        ]
    },

    # Revenue flat triggers
    "revenue_flat": {
        "trigger": lambda d: d.get("revenue_status") == "Stable",
        "questions": [
            {
                "id": "flat_duration",
                "text": "How long has revenue been flat/stable?",
                "type": "select",
                "options": ["Less than 3 months", "3–6 months", "6–12 months", "Over 1 year"],
                "why": "Long-term flatness signals a growth ceiling that needs structural change."
            },
            {
                "id": "growth_attempts",
                "text": "What have you tried to grow revenue in the last 6 months?",
                "type": "textarea",
                "placeholder": "e.g. Hired 2 new sales reps, launched Facebook ads, added a new product line.",
                "why": "Understanding failed growth attempts reveals what's NOT working."
            },
            {
                "id": "market_saturation",
                "text": "Do you feel you've reached the limit of your current market?",
                "type": "select",
                "options": ["Yes, we've tapped most of our market", "Partially — some segments remain", "No, there's room to grow", "Not sure"],
                "why": "Market saturation requires expansion into new segments rather than more of the same."
            },
        ]
    },

    # Customer acquisition weak
    "acquisition_weak": {
        "trigger": lambda d: any(w in (d.get("biggest_problem", "") + " " + d.get("customer_acquisition", "")).lower()
                               for w in ["sales", "leads", "acquisition", "marketing", "conversion", "finding customers"]),
        "questions": [
            {
                "id": "conversion_rate",
                "text": "What is your approximate lead-to-customer conversion rate?",
                "type": "select",
                "options": ["Below 5%", "5–10%", "10–20%", "Above 20%", "Don't know"],
                "why": "Conversion rate tells us if the problem is lead quality or sales process."
            },
            {
                "id": "lead_sources",
                "text": "Which lead source generates the most customers for you today?",
                "type": "textarea",
                "placeholder": "e.g. Most of our customers come from referrals. Online ads bring leads but they rarely convert.",
                "why": "Identifying your best channel helps focus investment where it works."
            },
            {
                "id": "cac_awareness",
                "text": "Do you know your Customer Acquisition Cost (CAC)?",
                "type": "select",
                "options": ["Yes, it's tracked regularly", "Rough estimate only", "No, we don't track it", "It's been increasing"],
                "why": "CAC awareness indicates financial discipline in marketing."
            },
            {
                "id": "repeat_customers",
                "text": "What percentage of your revenue comes from repeat customers?",
                "type": "select",
                "options": ["Less than 20%", "20–40%", "40–60%", "Over 60%", "Don't know"],
                "why": "High repeat rate means retention is strong. Low rate means you're on an acquisition treadmill."
            },
            {
                "id": "sales_funnel",
                "text": "Where do most prospects drop off in your sales process?",
                "type": "select",
                "options": ["They never respond to outreach", "They show interest but don't buy", "They get a quote but ghost", "They buy once but don't return", "Not sure"],
                "why": "Funnel leaks point to specific fixable problems."
            },
        ]
    },

    # Cost/expense problems
    "cost_problems": {
        "trigger": lambda d: any(w in (d.get("biggest_problem", "") + " " + d.get("recent_change", "")).lower()
                               for w in ["cost", "expense", "margin", "profit", "overhead", "spending"]),
        "questions": [
            {
                "id": "cost_departments",
                "text": "Which departments or cost categories have increased the most?",
                "type": "textarea",
                "placeholder": "e.g. Raw material costs up 20%, hired 5 new people, rent increased after moving.",
                "why": "Isolating cost drivers prevents across-the-board cuts that harm growth."
            },
            {
                "id": "roi_tracking",
                "text": "Do you track ROI on your major expenses?",
                "type": "select",
                "options": ["Yes, for all major expenses", "For some, not all", "No, we don't track ROI", "We plan to start"],
                "why": "ROI tracking separates productive spending from waste."
            },
            {
                "id": "recent_hiring",
                "text": "Have you recently hired new staff or expanded operations?",
                "type": "select",
                "options": ["Yes, significant hiring", "Some hiring", "No, headcount is stable", "We've reduced staff"],
                "why": "Recent expansion often causes temporary cost spikes that resolve."
            },
            {
                "id": "cost_vs_revenue",
                "text": "Are your costs growing faster than your revenue?",
                "type": "select",
                "options": ["Yes, much faster", "Slightly faster", "About the same rate", "Revenue is growing faster", "Not sure"],
                "why": "Cost-to-revenue ratio indicates if the business model is sustainable."
            },
        ]
    },

    # Operations problems
    "operations_issues": {
        "trigger": lambda d: any(w in (d.get("biggest_problem", "") + " " + d.get("recent_change", "")).lower()
                               for w in ["operations", "process", "efficiency", "delivery", "quality", "bottleneck", "slow"]),
        "questions": [
            {
                "id": "manual_processes",
                "text": "How much of your daily operations relies on manual processes?",
                "type": "select",
                "options": ["Almost everything is manual", "Mix of manual and automated", "Mostly automated", "Fully digitized"],
                "why": "Manual processes are the #1 cause of operational bottlenecks in SMEs."
            },
            {
                "id": "bottleneck_area",
                "text": "Where is the biggest bottleneck in your workflow?",
                "type": "textarea",
                "placeholder": "e.g. Order processing takes 3 days. Quality checks are done by one person. Invoicing is delayed.",
                "why": "Specific bottleneck identification allows targeted fixes."
            },
            {
                "id": "fulfillment_time",
                "text": "How long does it take from order to delivery/completion?",
                "type": "select",
                "options": ["Same day", "1–3 days", "1–2 weeks", "Over 2 weeks", "Varies widely"],
                "why": "Fulfillment time directly impacts customer satisfaction and repeat business."
            },
            {
                "id": "workflow_tools",
                "text": "What tools do you currently use to manage operations?",
                "type": "textarea",
                "placeholder": "e.g. Excel spreadsheets, WhatsApp groups, Tally, ERP system, pen and paper.",
                "why": "Tool maturity indicates operational readiness for scaling."
            },
        ]
    },

    # Team/people problems
    "team_problems": {
        "trigger": lambda d: any(w in (d.get("biggest_problem", "") + " " + d.get("recent_change", "")).lower()
                               for w in ["team", "employee", "staff", "morale", "burnout", "hiring", "attrition", "people"]),
        "questions": [
            {
                "id": "team_kpis",
                "text": "Do your team members have clear, measurable KPIs?",
                "type": "select",
                "options": ["Yes, all teams have KPIs", "Some do, some don't", "No formal KPIs", "KPIs exist but aren't enforced"],
                "why": "Without KPIs, performance issues are invisible until they become critical."
            },
            {
                "id": "turnover_rate",
                "text": "How many people have left your team in the last 6 months?",
                "type": "select",
                "options": ["None", "1–2 people", "3–5 people", "More than 5", "Key people left"],
                "why": "High turnover signals deep organizational or culture issues."
            },
            {
                "id": "team_structure",
                "text": "Does each team member have a clear role and reporting structure?",
                "type": "select",
                "options": ["Yes, well-defined structure", "Mostly, with some overlap", "Roles are unclear", "Everyone does everything"],
                "why": "Role clarity is the foundation of team effectiveness."
            },
            {
                "id": "accountability",
                "text": "How do you currently hold your team accountable for results?",
                "type": "textarea",
                "placeholder": "e.g. Weekly review meetings, daily standups, monthly targets, no formal system.",
                "why": "Accountability systems determine whether plans get executed."
            },
            {
                "id": "skill_gaps",
                "text": "What skills does your team lack that are critical for your business goals?",
                "type": "textarea",
                "placeholder": "e.g. Digital marketing, data analysis, sales negotiation, project management.",
                "why": "Skill gaps that aren't addressed become permanent ceilings on growth."
            },
        ]
    },

    # Competition threats
    "competition_threats": {
        "trigger": lambda d: any(w in (d.get("biggest_problem", "") + " " + d.get("recent_change", "")).lower()
                               for w in ["competition", "competitor", "market share", "losing deals", "undercut"]),
        "questions": [
            {
                "id": "competitor_advantage",
                "text": "What is your competitor doing better than you right now?",
                "type": "textarea",
                "placeholder": "e.g. Better packaging, lower price, stronger online presence, faster delivery.",
                "why": "Understanding the specific advantage reveals what customers actually value."
            },
            {
                "id": "differentiation",
                "text": "What makes your product/service different from competitors?",
                "type": "textarea",
                "placeholder": "e.g. Better quality, personalized service, faster turnaround, deeper expertise.",
                "why": "Weak differentiation makes you vulnerable to price wars."
            },
            {
                "id": "lost_deals_reason",
                "text": "When you lose a deal to a competitor, what reason do customers give?",
                "type": "select",
                "options": ["Price", "Features/quality", "Brand trust", "Better service", "Convenience", "Don't know — we don't ask"],
                "why": "Win/loss reasons are the most actionable competitive intelligence."
            },
        ]
    },

    # Decision confusion
    "decision_confusion": {
        "trigger": lambda d: any(w in (d.get("biggest_problem", "") + " " + d.get("decision_needed", "")).lower()
                               for w in ["confused", "not sure", "don't know", "unclear", "which one", "both", "either",
                                        "paralysis", "stuck", "overwhelmed"]),
        "questions": [
            {
                "id": "decision_options",
                "text": "What are the specific options you're choosing between?",
                "type": "textarea",
                "placeholder": "e.g. Option A: Hire more sales reps. Option B: Invest in digital marketing. Option C: Cut costs and wait.",
                "why": "Defining options explicitly is the first step to breaking decision paralysis."
            },
            {
                "id": "decision_fear",
                "text": "What is the worst thing that could happen if you choose wrong?",
                "type": "textarea",
                "placeholder": "e.g. We could run out of cash in 6 months. We might lose our best team members.",
                "why": "Understanding downside fear reveals the real decision barrier."
            },
            {
                "id": "decision_timeline",
                "text": "What happens if you delay this decision by another month?",
                "type": "select",
                "options": ["Nothing major, we can wait", "Things will get slightly worse", "Significant damage likely", "Critical — we can't afford to wait"],
                "why": "Decision urgency assessment prevents both premature action and harmful delay."
            },
        ]
    },

    # Data availability (always ask if no data uploaded)
    "no_data_uploaded": {
        "trigger": lambda d: not d.get("has_uploaded_file", False),
        "questions": [
            {
                "id": "data_access",
                "text": "Do you have access to your sales data, P&L statement, or customer list in any format?",
                "type": "select",
                "options": ["Yes, in Excel/spreadsheets", "Yes, in accounting software (Tally, QuickBooks, etc.)", "Partially — some data exists", "No, we don't track data formally"],
                "why": "Data availability directly impacts the accuracy of our analysis."
            },
            {
                "id": "data_recency",
                "text": "When was the last time you reviewed your business numbers (revenue, expenses, profit)?",
                "type": "select",
                "options": ["This week", "This month", "Last quarter", "Over 6 months ago", "Can't remember"],
                "why": "Data recency indicates how data-driven your decision-making currently is."
            },
        ]
    },

    # Ideal customer clarity check
    "customer_clarity": {
        "trigger": lambda d: len(d.get("ideal_customer", "").strip()) < 20,
        "questions": [
            {
                "id": "customer_profile",
                "text": "Can you describe your best-paying, most loyal customer in more detail?",
                "type": "textarea",
                "placeholder": "e.g. Small restaurant owners in Tier 2 cities, age 30–45, who order monthly and pay on time.",
                "why": "A clear customer profile drives all marketing, product, and sales decisions."
            },
            {
                "id": "customer_pain",
                "text": "What specific problem does your product/service solve for your customer?",
                "type": "textarea",
                "placeholder": "e.g. We save them 5 hours/week on inventory management. We reduce their material costs by 15%.",
                "why": "Clear problem-solution fit is the foundation of product-market fit."
            },
        ]
    },
}


def generate_followup_questions(form_data: dict, previous_followups: dict = None) -> list:
    """
    Generate dynamic follow-up questions based on initial intake answers.

    Args:
        form_data: The initial intake form data
        previous_followups: Dict of previously answered follow-up questions

    Returns:
        List of question dicts to ask next, or empty list if sufficient data collected.
    """
    if previous_followups is None:
        previous_followups = {}

    questions = []
    already_asked = set(previous_followups.keys())

    for rule_name, rule in FOLLOWUP_RULES.items():
        if rule["trigger"](form_data):
            for q in rule["questions"]:
                if q["id"] not in already_asked:
                    questions.append(q)

    # Limit to 5–6 questions per round to avoid overwhelming the user
    return questions[:6]


def calculate_confidence(form_data: dict, followup_data: dict, has_file: bool) -> dict:
    """
    Calculate analysis confidence based on data completeness.

    Returns:
        {
            "score": int (0-100),
            "level": "low" | "medium" | "high",
            "ready": bool (True if we have enough to generate report),
            "gaps": [str] (list of data gaps),
            "strengths": [str] (list of data strengths)
        }
    """
    score = 0
    gaps = []
    strengths = []

    # Base form completeness (max 30 points)
    filled_fields = 0
    for field in ["business_name", "industry", "products_services", "ideal_customer",
                  "revenue_status", "biggest_problem", "customer_acquisition",
                  "recent_change", "decision_needed", "success_outcome"]:
        val = form_data.get(field, "")
        if isinstance(val, str) and len(val.strip()) > 5:
            filled_fields += 1
        elif isinstance(val, list) and len(val) > 0:
            filled_fields += 1
    base_score = int((filled_fields / 10) * 30)
    score += base_score

    if filled_fields < 7:
        gaps.append("Some initial questions were answered briefly or left empty.")
    else:
        strengths.append("Initial business profile is well-detailed.")

    # Follow-up answers (max 35 points)
    followup_count = len(followup_data)
    if followup_count == 0:
        gaps.append("No follow-up questions have been answered yet.")
    elif followup_count < 3:
        score += 10
        gaps.append("Only a few follow-up questions answered — more detail would improve analysis.")
    elif followup_count < 6:
        score += 20
        strengths.append("Good amount of follow-up detail provided.")
    else:
        score += 35
        strengths.append("Comprehensive follow-up responses — high analysis accuracy expected.")

    # File upload (max 20 points)
    if has_file:
        score += 20
        strengths.append("Business data file uploaded — data-driven insights enabled.")
    else:
        gaps.append("No business data file uploaded. Analysis relies solely on your responses.")

    # Answer quality bonus (max 15 points)
    quality_score = 0
    for field in ["products_services", "ideal_customer", "recent_change", "decision_needed"]:
        val = form_data.get(field, "")
        if isinstance(val, str) and len(val.strip()) > 50:
            quality_score += 3
        elif isinstance(val, str) and len(val.strip()) > 20:
            quality_score += 1
    # Also check followup answer quality
    for key, val in followup_data.items():
        if isinstance(val, str) and len(val.strip()) > 30:
            quality_score += 2
    score += min(quality_score, 15)

    # Determine level and readiness
    level = "high" if score >= 65 else "medium" if score >= 40 else "low"
    ready = score >= 40  # Minimum threshold to generate report

    return {
        "score": min(score, 100),
        "level": level,
        "ready": ready,
        "gaps": gaps,
        "strengths": strengths,
    }
