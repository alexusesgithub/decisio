"""
Decisio — Behavioral Analysis Engine
=============================================
Analyzes parsed company data deterministicly to identify trends, signals, and patterns.
Returns structured evidence.
"""

def extract_behavioral_signals(parsed_file: dict) -> dict:
    """
    Returns structured signals and patterns based strictly on the parsed metrics.
    
    Example structure:
    {
        "signals": [
            {
                "metric": "revenue",
                "trend": "declining",
                "change_percent": -12.4,
                "period": "6 months",
                "severity": "high",
                "source": "uploaded_data"
            }
        ],
        "patterns": [
            {
                "name": "Margin pressure",
                "description": "Revenue declined while operating costs increased.",
                "severity": "high",
                "evidence": ["revenue", "operating_cost"]
            }
        ]
    }
    """
    result = {
        "signals": [],
        "patterns": []
    }
    
    if not parsed_file or not parsed_file.get('success'):
        return result

    summary = parsed_file.get('summary', {})
    
    sales = summary.get('sales', {})
    expenses = summary.get('expenses', {})
    customers = summary.get('customers', {})
    employees = summary.get('employees', {})
    
    # 1. Process basic signals for all categories
    def _create_signal(metric_name, stats, category):
        trend = stats.get('trend', 'flat')
        severity = "low"
        if category in ["sales", "customers"]:
            severity = "high" if trend == "decreasing" else "low"
        elif category in ["expenses"]:
            severity = "high" if trend == "increasing" else "low"
            
        return {
            "metric": metric_name,
            "trend": trend,
            "change_percent": 0.0, # Excel parser doesn't return exact percent change globally yet, but we have trends
            "value": f"Avg: {stats.get('avg', 0):,.0f}",
            "period": f"{stats.get('count', 0)} periods",
            "severity": severity,
            "source": "uploaded_data"
        }

    for cat_name, cat_data in [("sales", sales), ("expenses", expenses), ("customers", customers), ("employees", employees)]:
        for metric, stats in cat_data.items():
            result["signals"].append(_create_signal(metric, stats, cat_name))

    # 2. Extract Patterns
    revenue_trend = None
    cost_trend = None
    revenue_col = None
    cost_col = None
    
    if sales:
        revenue_col = list(sales.keys())[0]
        revenue_trend = sales[revenue_col].get('trend')
        
    if expenses:
        cost_col = list(expenses.keys())[0]
        cost_trend = expenses[cost_col].get('trend')
        
    if revenue_trend and cost_trend:
        if revenue_trend in ["decreasing", "stable"] and cost_trend == "increasing":
            result["patterns"].append({
                "name": "Margin pressure",
                "description": f"Costs ({cost_col}) increased while revenue ({revenue_col}) {revenue_trend}.",
                "severity": "high",
                "evidence": [revenue_col, cost_col]
            })
        elif revenue_trend == "increasing" and cost_trend == "increasing":
            result["patterns"].append({
                "name": "Growth & Cost Efficiency",
                "description": f"Both revenue ({revenue_col}) and costs ({cost_col}) are growing.",
                "severity": "medium",
                "evidence": [revenue_col, cost_col]
            })
            
    if customers and revenue_trend:
        cust_col = list(customers.keys())[0]
        cust_trend = customers[cust_col].get('trend')
        if cust_trend == "decreasing" and revenue_trend == "increasing":
            result["patterns"].append({
                "name": "Customer Concentration / ARPU",
                "description": f"Revenue is growing despite a decline in total customers ({cust_col}).",
                "severity": "medium",
                "evidence": [revenue_col, cust_col]
            })
        elif cust_trend == "increasing" and revenue_trend in ["decreasing", "stable"]:
             result["patterns"].append({
                "name": "Monetization Failure",
                "description": f"Customer base ({cust_col}) is growing, but revenue ({revenue_col}) is not following.",
                "severity": "high",
                "evidence": [revenue_col, cust_col]
            })
            
    if employees and revenue_trend:
        emp_col = list(employees.keys())[0]
        emp_trend = employees[emp_col].get('trend')
        if emp_trend == "increasing" and revenue_trend in ["decreasing", "stable"]:
             result["patterns"].append({
                "name": "Employee Productivity Decline",
                "description": f"Headcount ({emp_col}) increased, but revenue did not scale proportionally.",
                "severity": "high",
                "evidence": [revenue_col, emp_col]
            })

    return result
