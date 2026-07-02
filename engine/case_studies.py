"""
Monday Clarity AI — Similar Business Case Study Database
=========================================================
Industry-matched case studies for major business challenges.
Each case study is evidence-based and anonymized.
"""


CASE_STUDIES = {
    # ─── Revenue Decline Cases ─────────────────────────────────────────
    "Revenue_Declining_Manufacturing": {
        "title": "Mid-Size Auto Parts Manufacturer Facing Revenue Decline",
        "profile": "Manufacturing company, ₹8–15 Cr annual revenue, 50+ employees, B2B model",
        "challenge": "Revenue declined 25% over 8 months after a key OEM customer shifted to a cheaper supplier. The founder's response was to cut costs — including marketing and R&D — which accelerated the decline.",
        "solution": "Instead of cost-cutting, they invested in 3 specific actions: (1) Diversified their customer base by targeting 5 new OEMs within 60 days, (2) Added a quality certification that the cheaper supplier couldn't match, (3) Re-negotiated payment terms to offer better credit to new customers.",
        "outcome": "Within 6 months, revenue recovered to 90% of peak. Within 12 months, they exceeded previous peak by 15% with a more diversified customer base. The key learning: cost-cutting during a revenue decline often accelerates the decline.",
        "lessons": [
            "Never cut marketing or sales during a revenue decline — it accelerates the problem.",
            "Customer concentration above 30% is a structural risk.",
            "Quality differentiation beats price competition for B2B manufacturers."
        ]
    },

    "Revenue_Declining_Services": {
        "title": "IT Services Firm Losing Clients to Offshore Competition",
        "profile": "IT services company, ₹3–8 Cr annual revenue, 30–50 employees, B2B services model",
        "challenge": "Lost 3 major clients in 6 months to lower-cost offshore competitors. Team morale dropped, and the founder was paralyzed between cutting prices and investing in differentiation.",
        "solution": "Repositioned from generic IT services to a specialized vertical (healthcare IT compliance). Created industry-specific case studies, obtained relevant certifications, and increased prices by 20% while offering deeper expertise.",
        "outcome": "Within 9 months, acquired 7 new healthcare-focused clients. Revenue recovered and margins improved by 15% due to specialization premium. Staff retention improved as the team had a clearer mission.",
        "lessons": [
            "Competing on price against lower-cost competitors is a losing strategy.",
            "Vertical specialization creates defensible positioning.",
            "Higher prices with deeper expertise often attract better clients."
        ]
    },

    "Revenue_Declining_Retail": {
        "title": "Regional Retail Chain Facing Online Competition",
        "profile": "Multi-location retail business, ₹5–12 Cr annual revenue, 40+ employees",
        "challenge": "Footfall declined 35% over 12 months as customers shifted to e-commerce. The founder considered closing stores and moving online, but lacked digital capabilities.",
        "solution": "Adopted a hybrid model: (1) Converted 2 stores into experience centers, (2) Launched WhatsApp-based ordering for existing customers, (3) Partnered with a local delivery service instead of building their own logistics.",
        "outcome": "Online orders reached 30% of revenue within 6 months. Store footfall stabilized as the experience centers attracted customers who then ordered online. Total revenue grew 10% with lower overall costs.",
        "lessons": [
            "Going fully online isn't always the answer — hybrid models often work better for established retailers.",
            "Use existing customer relationships as the foundation for digital transition.",
            "Partnership is faster and cheaper than building digital capabilities from scratch."
        ]
    },

    # ─── Customer Acquisition Cases ────────────────────────────────────
    "Acquisition_Weak_Services": {
        "title": "Consulting Firm Struggling to Generate Leads",
        "profile": "Business consulting firm, ₹1–5 Cr revenue, 10–20 employees",
        "challenge": "Relied entirely on founder's personal network for clients. When the network was exhausted, lead generation dropped to zero. Tried Google Ads and LinkedIn but results were poor.",
        "solution": "Shifted strategy: (1) Created a free weekly business insights newsletter, (2) Hosted monthly webinars on industry-specific topics, (3) Built referral incentives for existing clients, (4) Created a 'free diagnostic' landing page that converted 12% of visitors.",
        "outcome": "Lead pipeline grew from 2–3/month to 15–20/month within 4 months. 40% of new clients came through the newsletter funnel. CAC dropped by 60% compared to paid ads.",
        "lessons": [
            "Content-based lead generation has higher quality and lower cost than paid ads for services businesses.",
            "Referral systems are the most cost-effective growth channel for professional services.",
            "Free value upfront builds trust faster than direct sales outreach."
        ]
    },

    "Acquisition_Weak_Product": {
        "title": "D2C Brand with High Traffic but Low Conversion",
        "profile": "Direct-to-consumer product brand, ₹2–8 Cr revenue, 15–30 employees",
        "challenge": "Spent ₹15 lakh/month on digital ads driving 50,000 monthly website visitors, but conversion rate was only 0.8%. CAC was unsustainable at ₹2,400 per customer.",
        "solution": "(1) Added customer reviews and video testimonials prominently on product pages, (2) Introduced a 'try before you buy' sample kit at ₹99, (3) Implemented an abandoned cart WhatsApp follow-up sequence, (4) Reduced ad spend by 30% and redirected to retargeting only.",
        "outcome": "Conversion rate improved to 2.8% within 3 months. CAC dropped to ₹800. Total revenue increased 40% despite spending less on ads.",
        "lessons": [
            "Traffic without conversion is wasted money. Fix conversion before increasing traffic.",
            "Social proof (reviews, testimonials) is the most powerful conversion lever.",
            "Lower-commitment entry offers (samples, trials) dramatically improve conversion."
        ]
    },

    # ─── Cost/Expense Cases ────────────────────────────────────────────
    "Cost_High_Manufacturing": {
        "title": "Manufacturer with Rising Material Costs Squeezing Margins",
        "profile": "Manufacturing company, ₹10–25 Cr revenue, 100+ employees",
        "challenge": "Raw material costs increased 30% in 12 months. Margins dropped from 18% to 6%. The founder resisted price increases fearing customer loss.",
        "solution": "(1) Implemented value engineering to reduce material waste by 15%, (2) Renegotiated supplier contracts with volume commitments, (3) Increased prices by 12% with transparent cost-sharing communication to customers, (4) Introduced a premium tier with better materials at 25% higher price.",
        "outcome": "Margins recovered to 14% within 6 months. Only 2 of 40 customers left due to price increase. Premium tier generated 20% of revenue with 35% margins.",
        "lessons": [
            "Customers are more accepting of price increases when you communicate transparently about cost pressures.",
            "Value engineering often reveals 10–15% waste that nobody was tracking.",
            "Premium tiers capture customers who are willing to pay more — they subsidize price-sensitive customers."
        ]
    },

    "Cost_High_Services": {
        "title": "Services Company Bloated After Rapid Hiring",
        "profile": "Technology services company, ₹5–15 Cr revenue, 50–80 employees",
        "challenge": "Hired 25 people in 6 months to win a large contract. Contract was delayed by 4 months. Burn rate exceeded revenue by ₹20 lakh/month. Cash runway was 3 months.",
        "solution": "(1) Renegotiated the contract start date with partial advance, (2) Deployed idle staff on internal automation projects that later became products, (3) Offered voluntary 10% salary reduction with equity compensation for 6 months, (4) Secured a short-term bridge loan.",
        "outcome": "Survived the cash crunch. The internal automation projects became a SaaS product line generating ₹50 lakh/year in recurring revenue. Team felt invested due to equity participation.",
        "lessons": [
            "Never hire at full capacity before a contract is signed and payment terms are secured.",
            "Idle team time can be converted into product development instead of layoffs.",
            "Transparent communication during crisis builds loyalty, while hiding problems causes panic."
        ]
    },

    # ─── Team/People Cases ─────────────────────────────────────────────
    "Team_Burnout_Startup": {
        "title": "Fast-Growing Startup with Severe Team Burnout",
        "profile": "Technology startup, ₹2–8 Cr revenue, 20–40 employees, high growth phase",
        "challenge": "Grew 3x in 12 months but team was exhausted. 6 key people resigned in 2 months. Remaining team was working 14-hour days. Quality dropped. Customer complaints doubled.",
        "solution": "(1) Immediately hired 3 contractors for urgent workload, (2) Reduced scope — killed 2 low-priority projects, (3) Introduced mandatory 'no work after 7 PM' policy, (4) Gave every team member 2 extra paid days off in the first month, (5) Started weekly 1-on-1s with the founder.",
        "outcome": "Attrition stopped within 6 weeks. Customer complaints dropped 50% in 2 months. Revenue growth slowed slightly (2.5x instead of 3x) but was sustainable. Team eNPS went from -15 to +35.",
        "lessons": [
            "Growth that burns out your team is not real growth — it's a crisis in disguise.",
            "Sometimes you must say no to revenue opportunities to protect your team.",
            "1-on-1 check-ins are the single most effective retention tool for founders."
        ]
    },

    "Team_Accountability_SME": {
        "title": "Family Business with Unclear Roles and No Accountability",
        "profile": "Family-run SME, ₹5–15 Cr revenue, 30–60 employees, second-generation management",
        "challenge": "Everyone reported to the founder. No clear job descriptions. Family members held key positions but underperformed. Non-family employees were frustrated and leaving.",
        "solution": "(1) Created an organization chart with clear reporting lines, (2) Wrote job descriptions for all key roles, (3) Hired a professional operations manager (non-family), (4) Implemented monthly performance reviews with documented KPIs, (5) Moved one underperforming family member to an advisory role.",
        "outcome": "Employee retention improved by 40% in 6 months. Operational efficiency increased 25%. The professional manager brought systems and processes that the founder couldn't implement alone.",
        "lessons": [
            "Professional management and family loyalty can coexist with clear boundaries.",
            "Documented KPIs remove subjectivity from performance discussions.",
            "One professional hire in a key operational role can transform an entire organization."
        ]
    },

    # ─── Competition Cases ─────────────────────────────────────────────
    "Competition_Price_War": {
        "title": "Distribution Business Caught in a Price War",
        "profile": "Distribution/wholesale business, ₹10–30 Cr revenue, 40+ employees",
        "challenge": "Two competitors started undercutting prices by 15–20%. The founder matched their prices, which destroyed margins. Revenue was maintained but profit dropped 60%.",
        "solution": "(1) Stopped matching competitor prices, (2) Added value-added services: faster delivery, credit terms, inventory management for customers, (3) Created customer loyalty tiers with volume discounts, (4) Focused on relationship-based selling rather than price-based.",
        "outcome": "Lost 15% of price-sensitive customers but improved margins from 4% to 14%. Remaining customers were higher-quality and more loyal. Competitors eventually raised prices back as their low-price strategy was also unsustainable.",
        "lessons": [
            "Price wars destroy margins for everyone — the winner is whoever stops first.",
            "Value-added services create switching costs that price alone cannot.",
            "Losing price-sensitive customers often improves overall business quality."
        ]
    },

    "Competition_Digital_Disruption": {
        "title": "Traditional Business Disrupted by Digital Competitor",
        "profile": "Education/training company, ₹3–10 Cr revenue, 20–40 employees",
        "challenge": "An online platform entered the market offering similar training at 1/3 the price. Enrollment dropped 40% in 6 months. The founder debated going fully online.",
        "solution": "(1) Kept in-person training but redesigned it as 'premium immersive experience', (2) Added online modules for theory/basics, (3) Created a certification that required in-person assessment, (4) Partnered with the online platform rather than competing — offered advanced modules.",
        "outcome": "Enrollment recovered to 85% of original in 6 months. Average revenue per student increased 30% due to premium positioning. Online partnership brought 200+ new leads per quarter.",
        "lessons": [
            "Don't compete with digital on price — compete on experience and outcomes.",
            "Hybrid models (online + offline) often outperform pure-play models.",
            "Partnerships with disruptors can be more profitable than fighting them."
        ]
    },

    # ─── Decision Confusion Cases ──────────────────────────────────────
    "Decision_Paralysis_Growth": {
        "title": "Founder Paralyzed Between Growth and Survival Mode",
        "profile": "Multi-product SME, ₹5–15 Cr revenue, 30+ employees",
        "challenge": "Revenue was flat, costs were rising, and the founder couldn't decide between investing in growth (new products, marketing) or cutting costs to survive. Delayed the decision for 6 months while both problems worsened.",
        "solution": "(1) Used a decision framework: identified the ONE metric that mattered most (cash runway), (2) Calculated that they had 8 months of runway, (3) Allocated 70% of effort to protecting existing revenue, 30% to one new growth bet, (4) Set a 90-day checkpoint to evaluate.",
        "outcome": "The focused approach worked. Core revenue stabilized within 60 days. The single growth bet (a new service tier) generated ₹30 lakh in new revenue within 90 days. Decision clarity improved team morale dramatically.",
        "lessons": [
            "Decision paralysis is more expensive than making a wrong decision.",
            "When uncertain, focus most energy on protecting what works while running ONE small experiment.",
            "Setting time-bound checkpoints makes every decision reversible and less scary."
        ]
    },

    # ─── Operations Efficiency Cases ───────────────────────────────────
    "Operations_Inefficiency_Manufacturing": {
        "title": "Manufacturer Losing Money Due to Process Inefficiency",
        "profile": "Food processing company, ₹8–20 Cr revenue, 80+ employees",
        "challenge": "Production waste was 18% (industry average: 8%). Delivery delays were frequent. The founder blamed the team, but the real issue was outdated processes and no standard operating procedures.",
        "solution": "(1) Hired a process consultant for 3 months, (2) Documented SOPs for every production step, (3) Implemented daily production tracking on a simple whiteboard system, (4) Introduced quality checkpoints at 3 stages instead of only at the end, (5) Incentivized waste reduction with team bonuses.",
        "outcome": "Waste reduced from 18% to 9% in 4 months. Delivery on-time rate improved from 60% to 88%. Annual savings: ₹45 lakh. Team morale improved because they finally had clarity on expectations.",
        "lessons": [
            "Most operational inefficiency is a process problem, not a people problem.",
            "Simple tracking systems (even whiteboards) dramatically improve accountability.",
            "Quality checks at multiple stages catch problems early when they're cheap to fix."
        ]
    },
}


def find_matching_case(top_area: str, industry: str, revenue_status: str, biggest_problem: str) -> dict:
    """
    Find the most relevant case study based on business situation.

    Args:
        top_area: Top priority area from diagnosis (Revenue, Cost, Team, Market, Decision)
        industry: User's industry
        revenue_status: Growing/Stable/Declining
        biggest_problem: Main problem area

    Returns:
        Matching case study dict, or a "no match" response.
    """
    # Map top_area to case study key patterns
    area_map = {
        "Revenue": "Revenue",
        "Cost": "Cost",
        "Team": "Team",
        "Market": "Competition",
        "Decision": "Decision",
        "Operations": "Operations",
    }

    search_prefix = area_map.get(top_area, top_area)

    # Try to find industry-specific match first
    industry_lower = industry.lower() if industry else ""
    industry_keywords = {
        "manufacturing": "Manufacturing",
        "retail": "Retail",
        "services": "Services",
        "technology": "Startup",
        "tech": "Startup",
        "it": "Services",
        "consulting": "Services",
        "food": "Manufacturing",
        "education": "Digital_Disruption",
        "distribution": "Price_War",
    }

    industry_suffix = None
    for keyword, suffix in industry_keywords.items():
        if keyword in industry_lower:
            industry_suffix = suffix
            break

    # Build search keys in priority order
    search_keys = []

    # 1. Try exact area + industry match
    if revenue_status == "Declining":
        search_keys.append(f"{search_prefix}_Declining_{industry_suffix}")
    search_keys.append(f"{search_prefix}_{industry_suffix}" if industry_suffix else None)

    # 2. Try area + revenue status
    if revenue_status:
        search_keys.append(f"{search_prefix}_{revenue_status}_{industry_suffix}")

    # 3. Broader search
    for key in CASE_STUDIES:
        if search_prefix.lower() in key.lower():
            search_keys.append(key)

    # Find first matching case
    for key in search_keys:
        if key and key in CASE_STUDIES:
            return {"found": True, **CASE_STUDIES[key]}

    # Fallback: find any case with matching area
    for key, case in CASE_STUDIES.items():
        if search_prefix.lower() in key.lower():
            return {"found": True, **case}

    # No match at all
    return {
        "found": False,
        "title": "No Directly Comparable Case Available",
        "profile": "N/A",
        "challenge": f"Our case study database does not contain a sufficiently similar case for a {industry} business facing {top_area.lower()} challenges.",
        "solution": "We recommend consulting with an industry-specific advisor for comparable case references.",
        "outcome": "N/A",
        "lessons": [
            "Your situation may be unique — which means standard playbooks might not fully apply.",
            "Consider talking to 2–3 other founders in your industry for peer learning.",
            "Document your own journey — your case may help others in the future."
        ]
    }
