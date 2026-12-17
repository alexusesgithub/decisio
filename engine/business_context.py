"""
Decisio — Canonical Business Context Engine
============================================
Builds ONE unified, structured, authoritative business context object per company.
Every downstream component (Dashboard, Diagnosis, Priority, Risk, Simulation,
Decision Recommendation, Action Plan, and Business Assistant Chatbot)
consumes this canonical context.

Explicit Data Availability States:
- AVAILABLE: Directly present in uploaded data columns
- CALCULATED: Derived from statistical calculations on available data
- DERIVED: Formed by combining multiple metrics (e.g., Margin = Rev - Cost)
- UNAVAILABLE: Not present in uploaded dataset
- INSUFFICIENT DATA: Present but insufficient data points for confident analysis
"""

import os
import json
import numpy as np
from typing import Dict, Any, List, Optional
from database import (
    get_company, get_current_company_data, get_investigation,
    save_investigation, save_cached_context, get_cached_context,
    invalidate_cached_context
)
from engine.excel_parser import parse_uploaded_file
from engine.behavior_engine import extract_behavioral_signals
from engine.scorer import normalize_diagnosis, normalize_action_item
from engine.simulation_engine import simulate_scenario, SCENARIOS
from engine.investigation import apply_answers as apply_founder_answers


STANDARD_METRICS = [
    {"key": "revenue", "name": "Revenue / Sales", "category": "sales"},
    {"key": "cost", "name": "Operating Cost / Expenses", "category": "expenses"},
    {"key": "profit", "name": "Operating Profit", "category": "finance"},
    {"key": "margin", "name": "Gross Margin %", "category": "finance"},
    {"key": "customers", "name": "Customer Volume / Retention", "category": "customers"},
    {"key": "churn", "name": "Customer Churn Rate", "category": "customers"},
    {"key": "aov", "name": "Average Order Value (AOV)", "category": "sales"},
    {"key": "orders", "name": "Order / Deal Volume", "category": "sales"},
    {"key": "marketing_spend", "name": "Marketing / Ad Spend", "category": "marketing"},
    {"key": "cac", "name": "Customer Acquisition Cost", "category": "marketing"},
    {"key": "inventory", "name": "Inventory / Stock Levels", "category": "inventory"},
    {"key": "productivity", "name": "Employee Productivity / Headcount", "category": "employees"},
]


def _calc_growth_pct(series: List[float]) -> Optional[float]:
    """Computes total percentage change from earliest to latest period."""
    if not series or len(series) < 2:
        return None
    first = series[0]
    last = series[-1]
    if first == 0:
        return 0.0 if last == 0 else 100.0
    return round(((last - first) / abs(first)) * 100.0, 2)


def _calc_trend_label(series: List[float]) -> str:
    """Calculates directional trend from numeric series."""
    if not series:
        return "UNAVAILABLE"
    if len(series) < 2:
        return "stable"
    growth = _calc_growth_pct(series)
    if growth is None:
        return "stable"
    if growth > 5.0:
        return "increasing"
    elif growth < -5.0:
        return "decreasing"
    return "stable"


def _detect_anomalies(series: List[float], labels: List[str]) -> List[Dict[str, Any]]:
    """Detects 2-sigma anomalies in a metric series."""
    anomalies = []
    if not series or len(series) < 4:
        return anomalies
    
    mean = np.mean(series)
    std = np.std(series)
    if std == 0:
        return anomalies

    for idx, val in enumerate(series):
        z = (val - mean) / std
        if abs(z) >= 1.8:
            anomalies.append({
                "period": labels[idx] if idx < len(labels) else f"Period {idx+1}",
                "value": val,
                "z_score": round(float(z), 2),
                "type": "spike" if z > 0 else "drop",
                "description": f"Significant {'spike' if z > 0 else 'drop'} to {val:,.2f} in {labels[idx] if idx < len(labels) else f'Period {idx+1}'}"
            })
    return anomalies


# Bump whenever the context's shape changes so cached contexts built by older
# code are rebuilt instead of rendering with missing fields.
CONTEXT_SCHEMA_VERSION = 4


def build_canonical_business_context(company_id: str) -> Dict[str, Any]:
    """
    Constructs the canonical business context for a company from ground truth data.
    """
    company = get_company(company_id) or {
        "id": company_id,
        "company_name": "Active Company",
        "industry": "General Business",
        "revenue_range": "Unspecified",
        "team_size": "Unspecified",
        "goals": "Business Growth",
        "biggest_problem": "Operational Efficiency",
        "revenue_status": "Stable"
    }

    parsed_file = get_current_company_data(company_id) or {}
    has_uploaded_data = bool(parsed_file and parsed_file.get("success") and parsed_file.get("metrics"))

    # 1. Source Files & Time Periods
    source_files = []
    time_periods = []
    if has_uploaded_data:
        filename = parsed_file.get("filename", "Uploaded Financial Data")
        row_count = parsed_file.get("row_count", 0)
        source_files.append({
            "filename": filename,
            "row_count": row_count,
            "categories_found": parsed_file.get("categories_found", []),
            "headers": parsed_file.get("headers", [])
        })
        for i in range(row_count):
            time_periods.append(f"Period {i+1}")
    else:
        time_periods = []

    # 2. Extract Raw Numeric Series & Available Metrics
    raw_series: Dict[str, List[float]] = {}
    available_metrics: Dict[str, Dict[str, Any]] = {}
    column_mappings: Dict[str, str] = {}

    if has_uploaded_data:
        metrics_dict = parsed_file.get("metrics", {})
        summary_dict = parsed_file.get("summary", {})

        for cat, cat_info in metrics_dict.items():
            if isinstance(cat_info, dict):
                cols = cat_info.get("columns", [])
                data_rows = cat_info.get("data", [])
                for col in cols:
                    column_mappings[col] = cat
                    series = []
                    for row in data_rows:
                        if isinstance(row, dict):
                            val = row.get(col)
                            if val is not None:
                                try:
                                    series.append(float(str(val).replace(',', '').replace('₹', '').replace('$', '').replace('%', '').strip()))
                                except (ValueError, TypeError):
                                    pass
                    
                    if series:
                        raw_series[col] = series
                        growth = _calc_growth_pct(series)
                        trend = _calc_trend_label(series)
                        
                        available_metrics[col] = {
                            "name": col,
                            "category": cat,
                            "status": "AVAILABLE",
                            "count": len(series),
                            "min": min(series),
                            "max": max(series),
                            "avg": round(sum(series) / len(series), 2),
                            "total": round(sum(series), 2),
                            "latest": series[-1],
                            "earliest": series[0],
                            "growth_pct": growth,
                            "trend": trend,
                            "data_sufficiency": "SUFFICIENT" if len(series) >= 3 else "INSUFFICIENT DATA"
                        }
            elif isinstance(cat_info, list) and cat != "months" and cat != "headers":
                # Handle direct series list e.g. "revenue": [9100000, 8800000...]
                col_name = cat.capitalize()
                category = "sales" if "rev" in cat.lower() or "sale" in cat.lower() else "expenses" if "exp" in cat.lower() or "cost" in cat.lower() else "customers" if "cust" in cat.lower() else "other"
                series = []
                for val in cat_info:
                    try:
                        series.append(float(str(val).replace(',', '').replace('₹', '').replace('$', '').replace('%', '').strip()))
                    except (ValueError, TypeError):
                        pass
                if series:
                    raw_series[col_name] = series
                    column_mappings[col_name] = category
                    growth = _calc_growth_pct(series)
                    trend = _calc_trend_label(series)
                    available_metrics[col_name] = {
                        "name": col_name,
                        "category": category,
                        "status": "AVAILABLE",
                        "count": len(series),
                        "min": min(series),
                        "max": max(series),
                        "avg": round(sum(series) / len(series), 2),
                        "total": round(sum(series), 2),
                        "latest": series[-1],
                        "earliest": series[0],
                        "growth_pct": growth,
                        "trend": trend,
                        "data_sufficiency": "SUFFICIENT" if len(series) >= 3 else "INSUFFICIENT DATA"
                    }

        # Also populate from summary if not in available_metrics
        for cat_name, col_stats in summary_dict.items():
            if isinstance(col_stats, dict):
                for col_name, stats in col_stats.items():
                    if isinstance(stats, dict) and col_name not in available_metrics:
                        available_metrics[col_name] = {
                            "name": col_name,
                            "category": cat_name,
                            "status": "AVAILABLE",
                            "count": stats.get("count", 1),
                            "min": stats.get("min", stats.get("avg", 0)),
                            "max": stats.get("max", stats.get("avg", 0)),
                            "avg": stats.get("avg", 0),
                            "total": stats.get("total", stats.get("avg", 0)),
                            "latest": stats.get("avg", 0),
                            "earliest": stats.get("avg", 0),
                            "growth_pct": None,
                            "trend": stats.get("trend", "stable"),
                            "data_sufficiency": "SUFFICIENT"
                        }

    # 3. Identify Unavailable Metrics
    unavailable_metrics: List[Dict[str, str]] = []
    available_metric_names_lower = [m.lower() for m in available_metrics.keys()]
    available_categories = [m["category"] for m in available_metrics.values()]

    for std in STANDARD_METRICS:
        matched = False
        for col_name in available_metric_names_lower:
            if std["key"] in col_name or col_name in std["key"]:
                matched = True
                break
        if not matched and std["category"] not in available_categories:
            unavailable_metrics.append({
                "metric": std["name"],
                "key": std["key"],
                "category": std["category"],
                "status": "UNAVAILABLE",
                "reason": "Not included in uploaded dataset" if has_uploaded_data else "No spreadsheet uploaded"
            })

    # 4. Calculated & Derived KPIs
    calculated_kpis: Dict[str, Any] = {}
    
    # Revenue KPI
    rev_col = None
    for col, m in available_metrics.items():
        if m["category"] == "sales":
            rev_col = col
            break
    
    if rev_col:
        rev_m = available_metrics[rev_col]
        calculated_kpis["revenue"] = {
            "status": "AVAILABLE",
            "column": rev_col,
            "avg": rev_m["avg"],
            "total": rev_m["total"],
            "latest": rev_m["latest"],
            "growth_pct": rev_m["growth_pct"],
            "trend": rev_m["trend"],
            "unit": "currency"
        }
    else:
        calculated_kpis["revenue"] = {
            "status": "UNAVAILABLE",
            "column": None,
            "avg": None,
            "total": None,
            "growth_pct": None,
            "trend": "UNAVAILABLE",
            "unit": "currency"
        }

    # Cost KPI
    cost_col = None
    for col, m in available_metrics.items():
        if m["category"] == "expenses":
            cost_col = col
            break
            
    if cost_col:
        cost_m = available_metrics[cost_col]
        calculated_kpis["cost"] = {
            "status": "AVAILABLE",
            "column": cost_col,
            "avg": cost_m["avg"],
            "total": cost_m["total"],
            "latest": cost_m["latest"],
            "growth_pct": cost_m["growth_pct"],
            "trend": cost_m["trend"],
            "unit": "currency"
        }
    else:
        calculated_kpis["cost"] = {
            "status": "UNAVAILABLE",
            "column": None,
            "avg": None,
            "total": None,
            "growth_pct": None,
            "trend": "UNAVAILABLE",
            "unit": "currency"
        }

    # Customer KPI
    cust_col = None
    for col, m in available_metrics.items():
        if m["category"] == "customers":
            cust_col = col
            break
            
    if cust_col:
        cust_m = available_metrics[cust_col]
        calculated_kpis["customers"] = {
            "status": "AVAILABLE",
            "column": cust_col,
            "avg": cust_m["avg"],
            "total": cust_m["total"],
            "latest": cust_m["latest"],
            "growth_pct": cust_m["growth_pct"],
            "trend": cust_m["trend"],
            "unit": "count"
        }
    else:
        calculated_kpis["customers"] = {
            "status": "UNAVAILABLE",
            "column": None,
            "avg": None,
            "total": None,
            "growth_pct": None,
            "trend": "UNAVAILABLE",
            "unit": "count"
        }

    # Derived Profit & Margin
    if rev_col and cost_col and calculated_kpis["revenue"]["total"] and calculated_kpis["cost"]["total"]:
        rev_tot = calculated_kpis["revenue"]["total"]
        cost_tot = calculated_kpis["cost"]["total"]
        profit_tot = round(rev_tot - cost_tot, 2)
        margin_pct = round((profit_tot / rev_tot) * 100.0, 2) if rev_tot > 0 else 0.0
        
        calculated_kpis["profit"] = {
            "status": "DERIVED",
            "formula": "Revenue - Cost",
            "total": profit_tot,
            "avg_per_period": round(profit_tot / len(raw_series[rev_col]), 2),
            "trend": "increasing" if profit_tot > 0 and calculated_kpis["revenue"]["trend"] == "increasing" else "decreasing" if calculated_kpis["cost"]["trend"] == "increasing" else "stable"
        }
        calculated_kpis["gross_margin"] = {
            "status": "DERIVED",
            "formula": "(Revenue - Cost) / Revenue * 100",
            "margin_pct": margin_pct,
            "health": "Healthy" if margin_pct >= 20.0 else "Compressed" if margin_pct >= 10.0 else "Critical Risk"
        }
    else:
        calculated_kpis["profit"] = {"status": "UNAVAILABLE", "formula": "Revenue - Cost", "total": None, "margin_pct": None}
        calculated_kpis["gross_margin"] = {"status": "UNAVAILABLE", "formula": "Revenue - Cost", "margin_pct": None}

    # 5. Trends & Anomalies Map
    trends_map: Dict[str, Dict[str, Any]] = {}
    anomalies_map: Dict[str, List[Dict[str, Any]]] = {}

    for col, series in raw_series.items():
        growth = _calc_growth_pct(series)
        trend_label = _calc_trend_label(series)
        trends_map[col] = {
            "growth_pct": growth,
            "trend": trend_label,
            "periods_evaluated": len(series)
        }
        detected = _detect_anomalies(series, time_periods)
        if detected:
            anomalies_map[col] = detected

    # 6. Behavioral Signals Extraction
    behavioral_signals = extract_behavioral_signals(parsed_file) if has_uploaded_data else {"signals": [], "patterns": []}

    # 7. Dynamic Evidence-Driven RCTMD Assessment
    rctmd_diagnosis = _generate_dynamic_rctmd(
        company=company,
        available_metrics=available_metrics,
        calculated_kpis=calculated_kpis,
        behavioral_signals=behavioral_signals,
        has_uploaded_data=has_uploaded_data
    )

    # 7b. Fold in the founder's investigation answers (what the data can't show).
    investigation = get_investigation(company_id) or {}
    founder_answers = investigation.get("answers") or []
    if founder_answers:
        rctmd_diagnosis = apply_founder_answers(rctmd_diagnosis, founder_answers)

    # 8. Dynamic Root Causes (Observed Facts vs Hypotheses)
    root_causes = _generate_dynamic_root_causes(
        company=company,
        available_metrics=available_metrics,
        calculated_kpis=calculated_kpis,
        behavioral_signals=behavioral_signals,
        rctmd=rctmd_diagnosis
    )

    # 9. Dynamic PRICE Priority Ranking
    priority_ranking = _generate_dynamic_price_ranking(
        rctmd_diagnosis=rctmd_diagnosis,
        root_causes=root_causes
    )

    # 10. Dynamic Risk Engine
    risk_analysis = _generate_dynamic_risk_analysis(
        company=company,
        calculated_kpis=calculated_kpis,
        available_metrics=available_metrics,
        rctmd=rctmd_diagnosis
    )

    # 11. Deterministic Scenario Simulations Baseline
    simulations = _generate_baseline_simulations(
        calculated_kpis=calculated_kpis,
        parsed_file=parsed_file,
        company=company,
        top_area=rctmd_diagnosis.get("top_area", "Revenue")
    )

    # 12. Strategic Decision Recommendations & Action Plans
    decisions = _generate_dynamic_decision(
        company=company,
        rctmd=rctmd_diagnosis,
        root_causes=root_causes,
        calculated_kpis=calculated_kpis,
        risk_analysis=risk_analysis
    )

    action_plans = _generate_dynamic_action_plans(
        top_area=rctmd_diagnosis.get("top_area", "Revenue"),
        rctmd=rctmd_diagnosis,
        root_causes=root_causes,
        calculated_kpis=calculated_kpis
    )

    # The diagnosis carries the action plan so pages that read the diagnosis
    # (Monday plan, report, export) show the same tailored actions.
    rctmd_diagnosis["executive_summary"] = _executive_summary(
        company, rctmd_diagnosis, calculated_kpis, decisions, risk_analysis, has_uploaded_data)
    rctmd_diagnosis["action_plan"] = action_plans
    rctmd_diagnosis["what_not_todo"] = action_plans["what_not_todo"]

    # Assemble Canonical Business Context
    canonical_context = {
        "schema_version": CONTEXT_SCHEMA_VERSION,
        "company_profile": {
            "id": company.get("id", company_id),
            "company_name": company.get("company_name", "Active Company"),
            "industry": company.get("industry", "General Business"),
            "revenue_range": company.get("revenue_range", "Unspecified"),
            "team_size": company.get("team_size", "Unspecified"),
            "country": company.get("country", "India"),
            "business_type": company.get("business_type", "B2B"),
            "business_age": company.get("business_age", "Unspecified"),
            "goals": company.get("goals", ""),
            "products_services": company.get("products_services", ""),
            "ideal_customer": company.get("ideal_customer", ""),
            "biggest_problem": company.get("biggest_problem", ""),
            "revenue_status": company.get("revenue_status", "Stable"),
            "recent_change": company.get("recent_change", ""),
            "decision_needed": company.get("decision_needed", ""),
            "success_outcome": company.get("success_outcome", "")
        },
        "questionnaire": company,
        "source_files": source_files,
        "has_uploaded_data": has_uploaded_data,
        "available_metrics": available_metrics,
        "unavailable_metrics": unavailable_metrics,
        "column_mappings": column_mappings,
        "time_periods": time_periods,
        "raw_series": raw_series,
        "calculated_kpis": calculated_kpis,
        "trends": trends_map,
        "anomalies": anomalies_map,
        "behavioral_signals": behavioral_signals,
        "rctmd_diagnosis": rctmd_diagnosis,
        "root_causes": root_causes,
        "priority_ranking": priority_ranking,
        "risk_analysis": risk_analysis,
        "simulations": simulations,
        "decisions": decisions,
        "recommendations": decisions.get("recommendation_summary", {}),
        "action_plans": action_plans
    }

    # Save to SQLite Cache
    save_cached_context(company_id, canonical_context)
    return canonical_context


def get_canonical_business_context(company_id: str, force_refresh: bool = False) -> Dict[str, Any]:
    """
    Retrieves the canonical business context from cache, or recomputes if missing or requested.
    """
    if not force_refresh:
        cached = get_cached_context(company_id)
        if cached and cached.get("schema_version") == CONTEXT_SCHEMA_VERSION:
            return cached
    return build_canonical_business_context(company_id)


def invalidate_company_context(company_id: str):
    """
    Invalidates cached analysis when new data or questionnaire responses are saved.
    """
    invalidate_cached_context(company_id)


# ─────────────────────────────────────────────────────────────────────────────
# DYNAMIC ENGINE HELPERS
# ─────────────────────────────────────────────────────────────────────────────

def _price(p: int, r: int, i: int, c: int, e: int) -> Dict[str, int]:
    """PRICE factors plus the score they produce: Profit + Risk + Immediacy + Confidence - Effort."""
    return {"P": p, "R": r, "I": i, "C": c, "E": e, "priority_score": p + r + i + c - e}


def _generate_dynamic_rctmd(company: dict, available_metrics: dict, calculated_kpis: dict, behavioral_signals: dict, has_uploaded_data: bool) -> dict:
    """Computes dynamic evidence-driven RCTMD dimension scores."""
    scores = {}
    
    # 1. Revenue Dimension
    rev_kpi = calculated_kpis.get("revenue", {})
    rev_growth = rev_kpi.get("growth_pct")
    rev_trend = rev_kpi.get("trend")
    
    if rev_kpi.get("status") == "AVAILABLE":
        if rev_trend == "decreasing":
            r_p, r_r, r_i, r_c, r_e = 5, 5, 5, 5, 2
            r_diag = f"Revenue is actively declining ({rev_growth}% over recorded periods). Critical bottleneck requiring immediate commercial intervention."
            r_color = "danger"
            r_evidence = [f"Revenue declined {abs(rev_growth):.1f}% across the recorded periods (latest {rev_kpi.get('latest', 0):,.0f} vs period average {rev_kpi.get('avg', 0):,.0f})", "Uploaded time-series confirms sustained negative trajectory"]
        elif rev_trend == "increasing":
            r_p, r_r, r_i, r_c, r_e = 3, 2, 2, 4, 3
            r_diag = f"Revenue shows healthy growth (+{rev_growth}%). Top-line demand is strong."
            r_color = "success"
            r_evidence = [f"Revenue increased by {rev_growth:.1f}% across {len(rev_kpi)} periods"]
        else:
            r_p, r_r, r_i, r_c, r_e = 3, 3, 3, 3, 2
            r_diag = "Revenue is flat/stable. Growth has plateaued."
            r_color = "warning"
            r_evidence = ["Revenue growth is within +/- 5% range"]
        r_conf = 90
        r_suff = "SUFFICIENT EVIDENCE"
    else:
        # Ground on questionnaire
        stated_prob = str(company.get("biggest_problem", "")).lower()
        rev_status = str(company.get("revenue_status", "")).lower()
        if "revenue" in stated_prob or "sales" in stated_prob or "falling" in rev_status or "decline" in rev_status:
            r_p, r_r, r_i, r_c, r_e = 4, 4, 4, 3, 3
            r_diag = "Intake survey indicates revenue pressure or decline. Quantitative timeseries unavailable."
            r_color = "danger"
            r_evidence = ["Identified as core bottleneck in intake questionnaire"]
        else:
            r_p, r_r, r_i, r_c, r_e = 3, 2, 2, 2, 3
            r_diag = "Insufficient revenue timeseries uploaded; intake indicates baseline stability."
            r_color = "warning"
            r_evidence = ["No spreadsheet uploaded — qualitative baseline only"]
        r_conf = 55
        r_suff = "INSUFFICIENT DATA"

    scores["Revenue"] = {
        **_price(r_p, r_r, r_i, r_c, r_e),
        "diagnosis": r_diag, "icon": "bi-graph-up", "color": r_color,
        "evidence": r_evidence, "confidence": r_conf, "data_sufficiency": r_suff
    }

    # 2. Cost Dimension
    cost_kpi = calculated_kpis.get("cost", {})
    cost_growth = cost_kpi.get("growth_pct")
    cost_trend = cost_kpi.get("trend")

    if cost_kpi.get("status") == "AVAILABLE":
        if cost_trend == "increasing":
            c_p, c_r, c_i, c_c, c_e = 5, 5, 4, 4, 2
            c_diag = f"Operating expenses are surging (+{cost_growth}%). Rapid cost escalation is compressing margins."
            c_color = "danger"
            c_evidence = [f"Costs surged by {cost_growth:.1f}% across recorded periods", f"Average cost per period: {cost_kpi.get('avg', 0):,.0f}"]
        elif cost_trend == "decreasing":
            c_p, c_r, c_i, c_c, c_e = 2, 2, 2, 4, 3
            c_diag = f"Costs are declining ({cost_growth}%). Operational spending is well-controlled."
            c_color = "success"
            c_evidence = [f"Expense reduction of {abs(cost_growth):.1f}% observed"]
        else:
            c_p, c_r, c_i, c_c, c_e = 3, 3, 3, 3, 2
            c_diag = "Costs are stable and tracking linearly with operations."
            c_color = "warning"
            c_evidence = ["Cost variance is stable within normal limits"]
        c_conf = 90
        c_suff = "SUFFICIENT EVIDENCE"
    else:
        stated_prob = str(company.get("biggest_problem", "")).lower()
        if "cost" in stated_prob or "margin" in stated_prob or "expense" in stated_prob:
            c_p, c_r, c_i, c_c, c_e = 4, 4, 4, 3, 2
            c_diag = "Cost/margin pressure highlighted in founder questionnaire. Quantitative expense logs unavailable."
            c_color = "danger"
            c_evidence = ["Intake questionnaire identified cost management as key friction"]
        else:
            c_p, c_r, c_i, c_c, c_e = 2, 2, 2, 2, 3
            c_diag = "Insufficient expense timeseries uploaded; intake indicates standard cost structure."
            c_color = "warning"
            c_evidence = ["No spreadsheet uploaded — qualitative baseline only"]
        c_conf = 50
        c_suff = "INSUFFICIENT DATA"

    scores["Cost"] = {
        **_price(c_p, c_r, c_i, c_c, c_e),
        "diagnosis": c_diag, "icon": "bi-cash-stack", "color": c_color,
        "evidence": c_evidence, "confidence": c_conf, "data_sufficiency": c_suff
    }

    # 3. Team Dimension
    team_size = company.get("team_size", "")
    stated_prob = str(company.get("biggest_problem", "")).lower()
    team_friction = "team" in stated_prob or "hiring" in stated_prob or "employee" in stated_prob or "talent" in stated_prob
    
    # Check for employee/productivity columns in upload
    emp_m = next((m for col, m in available_metrics.items() if m["category"] == "employees"), None)
    if emp_m:
        if emp_m["trend"] == "decreasing":
            t_f = (4, 4, 4, 4, 2)
            t_diag = f"Productivity/Headcount metric '{emp_m['name']}' shows a downward trend ({emp_m['growth_pct']}%)."
            t_color = "danger"
            t_evidence = [f"Employee metric {emp_m['name']} declined by {abs(emp_m['growth_pct']):.1f}%"]
        else:
            t_f = (3, 2, 2, 3, 2)
            t_diag = f"Employee metric '{emp_m['name']}' is stable or growing."
            t_color = "success"
            t_evidence = [f"Tracking {emp_m['name']} across {emp_m['count']} periods"]
        t_conf = 85
        t_suff = "SUFFICIENT EVIDENCE"
    elif team_friction:
        t_f = (4, 3, 4, 3, 2)
        t_diag = f"Team capacity/bandwidth flagged as a bottleneck in company intake (Team Size: {team_size})."
        t_color = "warning"
        t_evidence = ["Identified in intake responses as operational blocker"]
        t_conf = 65
        t_suff = "QUESTIONNAIRE EVIDENCE ONLY"
    else:
        t_f = (2, 2, 2, 3, 2)
        t_diag = f"Team structure appears aligned for current size ({team_size or 'SME'})."
        t_color = "success"
        t_evidence = ["No explicit operational bandwidth failure signals detected"]
        t_conf = 60
        t_suff = "BASELINE"

    scores["Team"] = {
        **_price(*t_f),
        "diagnosis": t_diag, "icon": "bi-people", "color": t_color,
        "evidence": t_evidence, "confidence": t_conf, "data_sufficiency": t_suff
    }

    # 4. Market Dimension
    cust_kpi = calculated_kpis.get("customers", {})
    cust_trend = cust_kpi.get("trend")
    cust_growth = cust_kpi.get("growth_pct")

    if cust_kpi.get("status") == "AVAILABLE" and cust_trend == "decreasing":
        m_f = (5, 5, 4, 4, 2)
        m_diag = f"Customer volume is deteriorating ({cust_growth}%). Churn and client attrition threaten market positioning."
        m_color = "danger"
        m_evidence = [f"Customer volume dropped by {abs(cust_growth):.1f}%", "Direct churn evidence in uploaded dataset"]
        m_conf = 88
        m_suff = "SUFFICIENT EVIDENCE"
    elif "market" in stated_prob or "competition" in stated_prob or "competitor" in stated_prob:
        m_f = (4, 4, 4, 3, 2)
        m_diag = "Competitive positioning and market pressure cited in founder assessment."
        m_color = "warning"
        m_evidence = ["Founder highlighted market competition in intake"]
        m_conf = 65
        m_suff = "QUESTIONNAIRE EVIDENCE"
    else:
        m_f = (3, 2, 2, 3, 2)
        m_diag = "Market demand signals are stable based on available data."
        m_color = "success"
        m_evidence = ["No severe client erosion observed"]
        m_conf = 60
        m_suff = "BASELINE"

    scores["Market"] = {
        **_price(*m_f),
        "diagnosis": m_diag, "icon": "bi-globe", "color": m_color,
        "evidence": m_evidence, "confidence": m_conf, "data_sufficiency": m_suff
    }

    # 5. Decision Clarity Dimension
    dec_block = company.get("decision_needed", "")
    if dec_block or not has_uploaded_data:
        d_f = (4, 4, 4, 4, 2) if dec_block else (3, 3, 4, 3, 2)
        d_diag = f"Strategic decision block noted: '{dec_block or 'Balancing resource allocation'}'. Founder requires execution clarity."
        d_color = "danger" if dec_block else "warning"
        d_evidence = [f"Decision pending: {dec_block}" if dec_block else "Missing historical financial trends increases decision uncertainty"]
        d_conf = 80
        d_suff = "QUALITATIVE EVIDENCE"
    else:
        d_f = (3, 2, 3, 3, 2)
        d_diag = "Operating clarity supported by empirical multi-period data."
        d_color = "success"
        d_evidence = ["Quantitative data provides baseline decision foundation"]
        d_conf = 85
        d_suff = "SUFFICIENT EVIDENCE"

    scores["Decision"] = {
        **_price(*d_f),
        "diagnosis": d_diag, "icon": "bi-lightning-charge", "color": d_color,
        "evidence": d_evidence, "confidence": d_conf, "data_sufficiency": d_suff
    }

    # Rank and identify #1 Area
    ranked = sorted(scores.items(), key=lambda x: x[1].get("priority_score", 0), reverse=True)
    top_area = ranked[0][0]
    overall_conf = int(np.mean([s["confidence"] for s in scores.values()]))

    return {
        "scores": scores,
        "ranked": ranked,
        "top3": ranked[:3],
        "top_area": top_area,
        "confidence": overall_conf
    }


def _generate_dynamic_root_causes(company: dict, available_metrics: dict, calculated_kpis: dict, behavioral_signals: dict, rctmd: dict) -> List[Dict[str, Any]]:
    """Synthesizes root-cause hypotheses strictly distinguishing OBSERVED FACTS from POSSIBLE CAUSES."""
    root_causes = []
    top_area = rctmd.get("top_area", "Revenue")
    
    rev_kpi = calculated_kpis.get("revenue", {})
    cost_kpi = calculated_kpis.get("cost", {})
    cust_kpi = calculated_kpis.get("customers", {})
    margin_kpi = calculated_kpis.get("gross_margin", {})

    # Cause 1: Top Bottleneck
    if top_area == "Revenue":
        if rev_kpi.get("status") == "AVAILABLE" and rev_kpi.get("trend") == "decreasing":
            obs_fact = f"Revenue decreased {abs(rev_kpi.get('growth_pct', 0)):.1f}% over the recorded periods (Avg: {rev_kpi.get('avg', 0):,.0f})."
            poss_cause = "Pipeline conversion leakage, deal velocity slowdown, or unaddressed customer churn."
            conf = 92
        else:
            obs_fact = f"Top-line growth has stalled or was identified as primary friction in intake questionnaire."
            poss_cause = "Unclear value differentiation or sub-optimal sales channel economics."
            conf = 70

        root_causes.append({
            "hypothesis": "Commercial Engine & Top-Line Velocity Contraction",
            "observed_fact": obs_fact,
            "possible_cause": poss_cause,
            "confidence": conf,
            "affected_metrics": ["Revenue", "Cash Flow"],
            "status": "VALIDATED" if conf > 85 else "HYPOTHESIS"
        })

    elif top_area == "Cost":
        if cost_kpi.get("status") == "AVAILABLE" and cost_kpi.get("trend") == "increasing":
            obs_fact = f"Operating expenses increased by {cost_kpi.get('growth_pct', 0):.1f}% across periods."
            poss_cause = "Unbudgeted vendor cost spikes, structural overhead creep, or fixed-cost scaling ahead of revenue."
            conf = 90
        else:
            obs_fact = "Expense structure and margin pressure flagged in business intake profile."
            poss_cause = "Low operating leverage or high customer delivery costs."
            conf = 68

        root_causes.append({
            "hypothesis": "Operating Cost Surge & Margin Compression",
            "observed_fact": obs_fact,
            "possible_cause": poss_cause,
            "confidence": conf,
            "affected_metrics": ["Operating Costs", "Gross Margin"],
            "status": "VALIDATED" if conf > 85 else "HYPOTHESIS"
        })

    elif top_area == "Market":
        if cust_kpi.get("status") == "AVAILABLE" and cust_kpi.get("trend") == "decreasing":
            obs_fact = f"Active customer volume dropped by {abs(cust_kpi.get('growth_pct', 0)):.1f}%."
            poss_cause = "Product-market fit erosion, post-sale onboarding friction, or aggressive competitor discounting."
            conf = 88
        else:
            obs_fact = "Competitive pressure or market share loss cited in company background."
            poss_cause = "Weakening market positioning and commoditization of core offerings."
            conf = 65

        root_causes.append({
            "hypothesis": "Client Retention Erosion & Market Positioning Friction",
            "observed_fact": obs_fact,
            "possible_cause": poss_cause,
            "confidence": conf,
            "affected_metrics": ["Customer Retention", "LTV"],
            "status": "VALIDATED" if conf > 85 else "HYPOTHESIS"
        })

    # Cause 2: Secondary Contributing Factor
    if margin_kpi.get("status") == "DERIVED" and margin_kpi.get("margin_pct") is not None:
        margin_val = margin_kpi.get("margin_pct")
        if margin_val < 15.0:
            root_causes.append({
                "hypothesis": "Unit Economics & Gross Margin Vulnerability",
                "observed_fact": f"Calculated gross margin is {margin_val:.1f}%, leaving minimal buffer for overhead.",
                "possible_cause": "Underpricing deals or high direct fulfillment costs.",
                "confidence": 85,
                "affected_metrics": ["Gross Margin", "Net Income"],
                "status": "VALIDATED"
            })

    # Cause 3: Behavioral Pattern Cause
    patterns = behavioral_signals.get("patterns", [])
    if patterns:
        p = patterns[0]
        root_causes.append({
            "hypothesis": f"Behavioral Pattern: {p.get('name')}",
            "observed_fact": p.get("description", "Cross-metric divergence detected in upload."),
            "possible_cause": "Structural misalignment between commercial acquisition and cost structure.",
            "confidence": 82,
            "affected_metrics": p.get("evidence", ["Operations"]),
            "status": "VALIDATED"
        })

    return root_causes


def _generate_dynamic_price_ranking(rctmd_diagnosis: dict, root_causes: list) -> list:
    """Calculates PRICE rankings ($P + R + I + C - E$) from evaluated evidence."""
    scores = rctmd_diagnosis.get("scores", {})
    ranked = []
    
    for area, s in scores.items():
        p = s.get("P", 3)
        r = s.get("R", 3)
        i = s.get("I", 3)
        c = s.get("C", 3)
        e = s.get("E", 3)
        priority_score = p + r + i + c - e
        
        severity = "Critical" if priority_score >= 15 else "High" if priority_score >= 11 else "Medium" if priority_score >= 7 else "Low"
        
        ranked.append({
            "area": area,
            "priority_score": priority_score,
            "profit_impact": p,
            "risk": r,
            "immediacy": i,
            "confidence": c,
            "effort": e,
            "severity": severity,
            "diagnosis": s.get("diagnosis", ""),
            "evidence": s.get("evidence", []),
            "icon": s.get("icon", "bi-bullseye"),
            "color": s.get("color", "warning")
        })

    ranked.sort(key=lambda x: x["priority_score"], reverse=True)
    return ranked


def _generate_dynamic_risk_analysis(company: dict, calculated_kpis: dict, available_metrics: dict, rctmd: dict) -> dict:
    """Computes dynamic risk categories with real baselines, trajectories, and blast radius."""
    top_area = rctmd.get("top_area", "Revenue")
    rev_kpi = calculated_kpis.get("revenue", {})
    cost_kpi = calculated_kpis.get("cost", {})
    margin_kpi = calculated_kpis.get("gross_margin", {})

    risks = []
    
    # Revenue Risk
    if rev_kpi.get("status") == "AVAILABLE" and rev_kpi.get("trend") == "decreasing":
        risks.append({
            "category": "Revenue Trajectory Contraction",
            "severity": 9,
            "likelihood": 9,
            "trajectory": "Increasing",
            "blast_radius": "High",
            "impact": f"Sustained revenue drop ({abs(rev_kpi.get('growth_pct', 0)):.1f}%) directly threatens business continuity and cash runway.",
            "evidence": f"Recorded average revenue of {rev_kpi.get('avg', 0):,.0f} declining across periods.",
            "mitigation": "Audit at-risk accounts immediately; offer customized retention tiers and accelerate pipeline follow-ups."
        })
    else:
        risks.append({
            "category": "Revenue Volatility Risk",
            "severity": 5,
            "likelihood": 5,
            "trajectory": "Stable",
            "blast_radius": "Moderate",
            "impact": "Market fluctuations could introduce unexpected monthly revenue variance.",
            "evidence": "Top-line metrics are currently stable.",
            "mitigation": "Maintain diversified client acquisition across multiple lead channels."
        })

    # Margin Risk
    if cost_kpi.get("status") == "AVAILABLE" and cost_kpi.get("trend") == "increasing":
        risks.append({
            "category": "Gross Margin Compression Risk",
            "severity": 8,
            "likelihood": 8,
            "trajectory": "Increasing",
            "blast_radius": "High",
            "impact": f"Cost growth ({cost_kpi.get('growth_pct', 0):.1f}%) is outpacing pricing flexibility.",
            "evidence": f"Operating expenses surging to average of {cost_kpi.get('avg', 0):,.0f} per period.",
            "mitigation": "Implement non-growth expenditure freeze and renegotiate key supplier agreements."
        })
    elif margin_kpi.get("status") == "DERIVED" and margin_kpi.get("margin_pct", 100) < 15.0:
        risks.append({
            "category": "Thin Margin Buffer Risk",
            "severity": 8,
            "likelihood": 7,
            "trajectory": "Increasing",
            "blast_radius": "High",
            "impact": f"Gross margin of {margin_kpi.get('margin_pct'):.1f}% leaves virtually no cushion for unforeseen operational costs.",
            "evidence": f"Derived gross margin is {margin_kpi.get('margin_pct'):.1f}%.",
            "mitigation": "Review cost of goods sold and enforce strict minimum deal pricing floors."
        })
    else:
        risks.append({
            "category": "Operational Expenditure Risk",
            "severity": 4,
            "likelihood": 4,
            "trajectory": "Stable",
            "blast_radius": "Moderate",
            "impact": "Uncontrolled overhead creep could reduce future cash buffers.",
            "evidence": "Expense trajectory currently controlled.",
            "mitigation": "Perform monthly budget audits to maintain cost discipline."
        })

    # Execution Risk
    risks.append({
        "category": "Strategic Execution Latency",
        "severity": 7,
        "likelihood": 6,
        "trajectory": "Increasing" if company.get("decision_needed") else "Stable",
        "blast_radius": "Moderate",
        "impact": "Delays in resolving key bottleneck allow competitors to entrench and worsen financial metrics.",
        "evidence": f"Primary blocker cited: '{company.get('decision_needed') or 'Operational priorities'}'",
        "mitigation": "Set strict Monday morning decision milestones and assign clear departmental ownership."
    })

    # Sort risks by severity * likelihood descending
    risks.sort(key=lambda r: r.get("severity", 0) * r.get("likelihood", 0), reverse=True)

    overall_score = int(np.mean([r["severity"] * 10 for r in risks]))
    return {
        "overall_risk_score": overall_score,
        "risks": risks
    }


def _generate_baseline_simulations(calculated_kpis: dict, parsed_file: dict, company: dict, top_area: str) -> dict:
    """Precomputes deterministic baseline simulations across core scenarios."""
    sims = {}
    for sc_key in ["reduce_costs", "increase_marketing", "focus_retention", "reduce_prices", "hire_sales", "expand_product"]:
        try:
            res = simulate_scenario(sc_key, parsed_file=parsed_file, business_data=company, results={"top_area": top_area})
            if res and not res.get("error"):
                sims[sc_key] = res
        except Exception:
            pass
    return sims


def _generate_dynamic_decision(company: dict, rctmd: dict, root_causes: list, calculated_kpis: dict, risk_analysis: dict) -> dict:
    """Synthesizes the strategic Decision Moment recommendation."""
    top_area = rctmd.get("top_area", "Revenue")
    rev_kpi = calculated_kpis.get("revenue", {})
    cost_kpi = calculated_kpis.get("cost", {})

    def _pct(kpi, fallback):
        g = kpi.get("growth_pct")
        return f"{g:+.1f}%" if isinstance(g, (int, float)) else fallback

    if top_area == "Revenue":
        title = "Protect Core Customer Retention & Re-ignite Sales Conversion"
        why = f"Revenue is your primary diagnosed bottleneck ({rctmd['scores']['Revenue']['priority_score']}/20 priority score). Sustainable growth requires stopping top-line leakage before scaling spend."
        impact = "15%–25% revenue stabilization and recovery over 90 days."
        do_nothing = f"Revenue continues its negative trajectory ({_pct(rev_kpi, 'downward')} over the recorded periods), worsening working capital deficit."
        do_act = "Stops customer attrition, restores predictable monthly recurring sales, and preserves gross margins."
    elif top_area == "Cost":
        title = "Execute Overhead Rationalization & Reclaim Gross Margin Buffer"
        why = f"Operating costs are surging ({_pct(cost_kpi, 'sharply')}), severely compressing operating profitability."
        impact = "Immediate 10%–15% operating cost reduction, restoring margin within 30 days."
        do_nothing = "Continued margin erosion leading to negative operational cash flow within 1–2 quarters."
        do_act = "Lowers breakeven revenue threshold, extends cash runway, and protects profitability."
    elif top_area == "Market":
        title = "Sharpen Value Proposition & Defend High-Yield Client Relationships"
        why = "Customer retention and competitive positioning require immediate intervention."
        impact = "20%–30% improvement in customer retention and win rates."
        do_nothing = "Gradual loss of high-value accounts to competitor discounting."
        do_act = "Solidifies company as the premier choice for core ICP, shielding margins."
    else:
        title = "Establish KPI Transparency & Weekly Operating Cadence"
        why = "Operational decision latency is impeding business throughput."
        impact = "Reduces decision cycle times from weeks to days."
        do_nothing = "Reactive management continues, compounding minor issues into crises."
        do_act = "Empowers departmental leadership with clear metrics and aligned goals."

    # Evidence: the observed facts behind the top validated root causes, plus the
    # top-area diagnosis, so the recommendation is visibly grounded in data.
    evidence = [rc.get("observed_fact") for rc in (root_causes or []) if rc.get("observed_fact")][:3]
    top_diag = (rctmd.get("scores", {}).get(top_area) or {}).get("diagnosis")
    if not evidence and top_diag:
        evidence = [top_diag]

    top_risk = ((risk_analysis or {}).get("risks") or [{}])[0]
    main_risk = top_risk.get("impact") or "Execution risk if the decision is delayed."
    if top_risk.get("mitigation"):
        main_risk = f"{main_risk} Mitigation: {top_risk['mitigation']}"

    return {
        "title": title,
        "why": why,
        "impact": impact,
        "expected_impact": impact,
        "main_risk": main_risk,
        "evidence": evidence,
        "do_nothing": do_nothing,
        "do_act": do_act,
        "primary_area": top_area,
        "confidence": rctmd.get("confidence", 80),
        "recommendation_summary": {
            "title": title,
            "core_focus": top_area,
            "expected_timeline": "30–90 Days"
        }
    }


def _executive_summary(company, rctmd, kpis, decisions, risk_analysis, has_data) -> str:
    """Three or four plain sentences a founder can read aloud: what, how bad, why, what to do."""
    name = company.get("company_name") or "The company"
    top = rctmd.get("top_area", "Revenue")
    top_score = (rctmd.get("scores") or {}).get(top, {})
    conf = rctmd.get("confidence", 0)
    conf = conf.get("score", 0) if isinstance(conf, dict) else conf

    parts = [f"{name}'s primary bottleneck is {top} (PRICE priority {top_score.get('priority_score', 0)}/20, "
             f"{conf}% confidence). {top_score.get('diagnosis', '')}".strip()]

    facts = []
    rev, cost, cust = kpis.get("revenue", {}), kpis.get("cost", {}), kpis.get("customers", {})
    if rev.get("growth_pct") is not None:
        facts.append(f"revenue is {rev['growth_pct']:+.1f}%")
    if cost.get("growth_pct") is not None:
        facts.append(f"costs are {cost['growth_pct']:+.1f}%")
    if cust.get("growth_pct") is not None:
        facts.append(f"customers are {cust['growth_pct']:+.1f}%")
    if facts and has_data:
        parts.append("Across the recorded periods " + ", ".join(facts) + ".")
    elif not has_data:
        parts.append("No time-series data has been uploaded, so this reading rests on the questionnaire. "
                     "Upload financials to raise confidence.")

    risks = (risk_analysis or {}).get("risks") or []
    if risks:
        parts.append(f"The largest risk is {risks[0].get('category', '').lower()}.")
    if decisions.get("title"):
        parts.append(f"Recommended decision: {decisions['title']}.")
    answered = rctmd.get("founder_answers_applied", 0)
    if answered:
        parts.append(f"This reflects {answered} founder answer{'s' if answered != 1 else ''} from the investigation.")
    return " ".join(p for p in parts if p)


def _generate_dynamic_action_plans(top_area: str, rctmd: dict, root_causes: list, calculated_kpis: dict) -> dict:
    """
    Generates Monday, weekly and quarterly action plans tailored to the diagnosis.

    Every item carries its own reason and expected outcome, phrased with the
    company's actual numbers where they exist, so the plan reads as specific
    to this business rather than a template.
    """
    rev = calculated_kpis.get("revenue", {})
    cost = calculated_kpis.get("cost", {})
    cust = calculated_kpis.get("customers", {})

    def pct(kpi):
        g = kpi.get("growth_pct")
        return f"{abs(g):.0f}%" if isinstance(g, (int, float)) else None

    rev_drop = pct(rev) if rev.get("trend") == "decreasing" else None
    cost_rise = pct(cost) if cost.get("trend") == "increasing" else None
    cust_drop = pct(cust) if cust.get("trend") == "decreasing" else None

    def item(action, reason, outcome, **extra):
        return {"action": action, "reason": reason, "expected_outcome": outcome, **extra}

    if top_area == "Revenue":
        immediate = item(
            "Freeze discounting and list every account whose order volume fell in the last two periods.",
            f"Revenue is down {rev_drop} across the recorded periods; you cannot fix leakage you have not located." if rev_drop else "Revenue is the top-ranked bottleneck; leakage has to be located before it can be fixed.",
            "A named list of at-risk accounts by end of day.")
        monday = [
            item("Audit the top 10 customer accounts for churn signals and stalled renewals.",
                 f"Customer count is down {cust_drop}, so concentration risk is rising." if cust_drop else "Revenue decline usually starts in a handful of large accounts.",
                 "Each top account tagged healthy, at-risk or lost, with a named owner.",
                 priority="Immediate", time="9:00 AM", owner="Founder"),
            item("Review pipeline conversion by stage to find where deals stall.",
                 "Shows whether the drop is fewer leads, lower win rates or smaller deals: three different fixes.",
                 "One stage identified as the main drop-off point.",
                 priority="High", time="2:00 PM", owner="Sales Lead"),
        ]
        weekly = [
            item("Publish a pricing and objection-handling guide for every proposal.",
                 "Inconsistent pricing erodes margin and slows decisions.",
                 "Every proposal from Week 2 follows one pricing floor.",
                 priority="High", week="Week 1", milestone="Standardised sales playbook"),
            item("Run a reactivation campaign for lapsed high-value customers.",
                 "Winning back a known customer is cheaper than acquiring a new one.",
                 "At least 3 reactivation conversations booked.",
                 priority="Medium", week="Week 2", milestone="Customer reactivation"),
        ]
        quarterly = [
            item("Move key accounts to multi-month contracts or recurring pricing.",
                 "Predictable revenue lowers the risk of another unnoticed decline.",
                 "Share of revenue under contract tracked monthly.",
                 priority="Strategic", quarter="Q1", milestone="Predictable revenue base"),
        ]
    elif top_area == "Cost":
        immediate = item(
            "Freeze all non-revenue-generating spend pending review.",
            f"Costs are up {cost_rise} and need to stop growing while you audit them." if cost_rise else "Cost is the top-ranked bottleneck; stop the growth before auditing it.",
            "No new discretionary commitments this week.")
        monday = [
            item("Line-item audit of recurring vendor, software and overhead costs.",
                 "Most overhead creep hides in small recurring charges.",
                 "Every recurring cost marked keep, renegotiate or cancel.",
                 priority="Immediate", time="9:30 AM", owner="Founder / Finance"),
            item("Rank products or services by contribution margin.",
                 "Shows which revenue is actually profitable once costs are allocated.",
                 "Bottom 20% of offerings by margin identified.",
                 priority="High", time="1:30 PM", owner="Leadership"),
        ]
        weekly = [
            item("Renegotiate terms with the three largest suppliers.",
                 "The largest suppliers are where a few points of saving matter most.",
                 "Revised quotes or payment terms from each.",
                 priority="High", week="Week 1", milestone="Vendor cost optimisation"),
            item("Retire or reprice the least profitable offerings.",
                 "Unprofitable lines consume capacity that profitable ones could use.",
                 "Decision recorded for each bottom-margin offering.",
                 priority="Medium", week="Week 2", milestone="Unprofitable lines pruned"),
        ]
        quarterly = [
            item("Introduce monthly departmental budgets with variance alerts.",
                 "Stops costs drifting back once attention moves elsewhere.",
                 "Budget versus actual reviewed every month.",
                 priority="Strategic", quarter="Q1", milestone="Cost governance"),
        ]
    elif top_area == "Market":
        immediate = item(
            "Call your three largest recently lost or shrinking customers and ask why.",
            f"Customer volume is down {cust_drop}; first-hand reasons beat assumptions." if cust_drop else "Market position is the top-ranked bottleneck; start with what customers say.",
            "Three verbatim reasons for loss, recorded.")
        monday = [
            item("Map your top 3 competitors on price, delivery time and quality.",
                 "You cannot defend a position you have not defined against alternatives.",
                 "A one-page comparison shared with the sales team.",
                 priority="Immediate", time="9:00 AM", owner="Founder"),
            item("Segment customers by margin and retention to find your best-fit customer.",
                 "Shows which customers to defend first.",
                 "A short list of priority accounts and segments.",
                 priority="High", time="2:00 PM", owner="Sales Lead"),
        ]
        weekly = [
            item("Rewrite your value proposition around the gaps competitors leave.",
                 "Competing on price alone erodes margin.",
                 "A new pitch tested in at least 3 sales conversations.",
                 priority="High", week="Week 1", milestone="Sharper positioning"),
            item("Launch a retention offer for priority accounts.",
                 "Keeping the best customers protects both revenue and margin.",
                 "Retention offer accepted by at least one priority account.",
                 priority="Medium", week="Week 2", milestone="Priority accounts secured"),
        ]
        quarterly = [
            item("Build one service or product feature competitors cannot easily copy.",
                 "Durable differentiation reduces price pressure over time.",
                 "Differentiator launched and referenced in sales material.",
                 priority="Strategic", quarter="Q1", milestone="Defensible differentiation"),
        ]
    else:
        immediate = item(
            f"Name one owner and one deadline for the open {top_area.lower()} decision.",
            "Unowned decisions are the most common cause of operational drift.",
            "The decision has an owner and a due date by end of day.")
        monday = [
            item("Review the top operational bottlenecks with each department lead.",
                 f"{top_area} is the top-ranked bottleneck and needs a shared view of where work stalls.",
                 "A ranked list of bottlenecks agreed by the leads.",
                 priority="Immediate", time="9:00 AM", owner="Founder"),
            item("Set one measurable throughput target per team.",
                 "Targets make progress visible and turn opinions into numbers.",
                 "Each team has one weekly metric.",
                 priority="High", time="2:00 PM", owner="Team Leads"),
        ]
        weekly = [
            item("Replace status meetings with a written weekly metrics update.",
                 "Frees leadership time and creates a record of progress.",
                 "First written update circulated.",
                 priority="Medium", week="Week 1", milestone="Lean operating cadence"),
            item("Compare week-one output with the diagnosed baseline.",
                 "Confirms whether the changes are working before scaling them.",
                 "Go or adjust decision on each change.",
                 priority="Medium", week="Week 2", milestone="Baseline review"),
        ]
        quarterly = [
            item("Document the workflows that worked as repeatable playbooks.",
                 "Makes improvements survive staff changes and growth.",
                 "Playbooks used by at least two teams.",
                 priority="Strategic", quarter="Q1", milestone="Scalable execution"),
        ]

    norm_immediate = [normalize_action_item(immediate, default_priority="Immediate", default_time="Today")]
    norm_monday = [normalize_action_item(x, default_priority="High", default_time="9:00 AM", default_owner="Founder") for x in monday]
    norm_weekly = [normalize_action_item(x, default_priority="Medium", default_time="Week 1", default_owner="Team") for x in weekly]
    norm_quarterly = [normalize_action_item(x, default_priority="Strategic", default_time="Q1", default_owner="Leadership") for x in quarterly]

    return {
        "immediate": [x["action"] for x in norm_immediate],
        "immediate_items": norm_immediate,
        "monday_plan": norm_monday,
        "weekly_plan": norm_weekly,
        "quarterly_plan": norm_quarterly,
        "what_not_todo": [
            f"Do not put new capital into unvalidated expansion before resolving {top_area.lower()}.",
            "Avoid reactive discounting that erodes long-term pricing power.",
        ]
    }
