"""
Decisio — Strategic Decision Recommendation Engine
====================================================
Generates explainable, grounded decision recommendations based on:
- RCTMD Diagnosis & PRICE Priority Scores
- Parsed Financial/Operational Metrics
- Risk Exposure Profiles
- Simulation Trade-offs
"""

import json
from services.gemini_service import get_gemini_model
from engine.knowledge_base import CompanyKnowledgeBase

def generate_decision_recommendation(kb: CompanyKnowledgeBase, diagnosis: dict, behavioral_signals: dict = None, risk_result: dict = None) -> dict:
    """
    Synthesizes the core Decision Moment recommendation.
    Combines deterministic score grounding with explainable AI reasoning.
    """
    top_area = diagnosis.get('top_area', 'Revenue')
    scores = diagnosis.get('scores', {})
    top_score = scores.get(top_area, {})
    top_ps = top_score.get('priority_score', 15)
    
    # Grounded evidence extraction
    evidence_list = []
    if top_score.get('evidence'):
        evidence_list.extend(top_score.get('evidence'))
    if behavioral_signals and behavioral_signals.get('signals'):
        for s in behavioral_signals['signals'][:2]:
            evidence_list.append(f"{s.get('metric')}: {s.get('value')} ({s.get('trend')})")
            
    if not evidence_list:
        evidence_list = [
            f"Diagnosed {top_area} as primary operational bottleneck with PRICE Priority {top_ps}/20",
            "Derived from company questionnaire profile and behavioral health indicators"
        ]

    # Deterministic base templates based on top area
    defaults = {
        "Revenue": {
            "title": "Protect Core Retention & Eliminate Sales Pipeline Leakage",
            "why": f"Revenue is currently your #1 bottleneck (PRICE Priority {top_ps}/20). Your business cannot scale acquisition while existing customers are churning or converting at low rates.",
            "impact": "15%–25% revenue stabilization and recovery over the next 90 days with lower CAC.",
            "main_risk": "Moving too slowly to engage at-risk accounts allows competitors to entrench.",
            "do_nothing": "Revenue decline trajectory continues, compounding cash-flow pressure and forcing reactive discounting.",
            "do_act": "Reclaims key accounts, establishes predictable recurring demand, and protects operating margin.",
            "alternatives": [
                {"title": "Aggressive Outbound Marketing", "tradeoff": "Higher short-term lead volume but risks high CAC on a leaky funnel."},
                {"title": "Across-the-board Price Discounting", "tradeoff": "Immediate volume bump at the expense of permanent margin destruction."}
            ]
        },
        "Cost": {
            "title": "Execute Targeted Non-Growth Overhead Rationalization",
            "why": f"Operating expenses are outpacing revenue growth, compressing gross margins (PRICE Priority {top_ps}/20).",
            "impact": "Immediate 10%–15% operating cost reduction, restoring margin buffer within 30 days.",
            "main_risk": "Cutting indiscriminately into revenue-generating capabilities (sales/marketing).",
            "do_nothing": "Continued margin compression into negative operating cash territory within 2–3 quarters.",
            "do_act": "Preserves working capital, resets breakeven threshold lower, and extends cash runway.",
            "alternatives": [
                {"title": "Freeze All New Hires Only", "tradeoff": "Slow margin improvement without fixing structural vendor over-spend."},
                {"title": "Renegotiate Vendor Terms Aggressively", "tradeoff": "Lower immediate impact if supplier contracts have multi-month locks."}
            ]
        },
        "Team": {
            "title": "Standardize Execution Playbooks & Address Key Workflow Bottlenecks",
            "why": f"Team bandwidth and execution friction are stalling business throughput (PRICE Priority {top_ps}/20).",
            "impact": "30%+ improvement in weekly delivery speed and reduced operational founder dependency.",
            "main_risk": "Lack of process discipline leading to incomplete adoption of new standards.",
            "do_nothing": "Team burnout increases, key talent churn rises, and customer fulfillment quality drops.",
            "do_act": "Establishes clear ownership, accelerates decision cycles, and unblocks scalable delivery.",
            "alternatives": [
                {"title": "Immediate External Senior Hire", "tradeoff": "High salary commitment before internal workflows are standardized."},
                {"title": "Outsource Non-Core Tasks", "tradeoff": "Quick relief but requires vendor management overhead."}
            ]
        },
        "Market": {
            "title": "Sharpen Value Proposition & Target High-Yield Customer Sub-Segments",
            "why": f"Market positioning and competitor differentiation need immediate focus (PRICE Priority {top_ps}/20).",
            "impact": "Defends pricing power and lifts proposal win rate by 20–30%.",
            "main_risk": "Failing to validate new messaging directly with active decision-makers.",
            "do_nothing": "Gradual loss of market share to cheaper or more specialized competitors.",
            "do_act": "Positions company as high-value specialist, shielding gross margins from price wars.",
            "alternatives": [
                {"title": "Enter New Geographic Territory", "tradeoff": "Expands addressable market but dilutes focus before home base is secured."},
                {"title": "Match Competitor Discounts", "tradeoff": "High risk of margin collapse."}
            ]
        },
        "Decision": {
            "title": "Establish Real-Time KPI Dashboards & Weekly Operating Cadence",
            "why": f"Decision latency and data opacity are causing missed opportunities (PRICE Priority {top_ps}/20).",
            "impact": "Cuts decision turnaround from weeks to days, enabling proactive course correction.",
            "main_risk": "Creating overly complex dashboards that team members do not actively consult.",
            "do_nothing": "Reactive management remains the default, letting minor issues compound into crises.",
            "do_act": "Gives founder total visibility and equips team leads to make fast, aligned choices.",
            "alternatives": [
                {"title": "Monthly Strategic Reviews Only", "tradeoff": "Too slow for dynamic operational issues."},
                {"title": "Ad-Hoc Founder Check-ins", "tradeoff": "Keeps founder bottlenecked."}
            ]
        }
    }

    base = defaults.get(top_area, defaults["Revenue"])
    
    # Check if LLM can provide bespoke refinement
    try:
        model = get_gemini_model()
        kb_context = kb.to_llm_context()
        prompt = f"""
You are the Chief Strategy Officer AI in Decision Clarity AI.
Synthesize the definitive strategic decision recommendation for this business.

Context:
{kb_context}

Diagnosis:
Top Bottleneck: {top_area} (Score: {top_ps}/20)
Evidence: {json.dumps(evidence_list)}

Return a strict JSON object:
{{
  "title": "Strategic Decision Headline (e.g. Focus on Customer Retention & Pricing Power Defense)",
  "why": "2-3 concise sentences explaining why this specific decision is recommended based on evidence",
  "evidence": ["evidence 1", "evidence 2", "evidence 3"],
  "expected_impact": "Specific, measurable expected outcome (e.g. +15-20% margin stabilization in 90 days)",
  "main_risk": "Primary downside risk to monitor",
  "do_nothing": "Specific consequence of inaction",
  "do_act": "Specific outcome of executing this decision",
  "confidence": int (0-100),
  "alternatives": [
    {{"title": "Alternative option name", "tradeoff": "Why it's secondary"}}
  ]
}}
"""
        resp = model.generate_content(prompt, generation_config={"response_mime_type": "application/json"})
        parsed = json.loads(resp.text)
        if parsed.get('title') and parsed.get('why'):
            return parsed
    except Exception as e:
        print("Decision recommendation fallback used:", e)

    return {
        "title": base["title"],
        "why": base["why"],
        "evidence": evidence_list[:4],
        "expected_impact": base["impact"],
        "main_risk": base["main_risk"],
        "do_nothing": base["do_nothing"],
        "do_act": base["do_act"],
        "confidence": 82,
        "alternatives": base["alternatives"]
    }
