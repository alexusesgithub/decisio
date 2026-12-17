"""
Decisio — Behavioral Data Analysis Engine
=============================================
Analyzes the parsed uploaded file (from excel_parser.py) deterministically to find trends.
Does not use LLMs to guess data. Relies purely on numerical trends.
"""

def extract_behavioral_signals(parsed_file: dict) -> list:
    """
    Returns a list of behavioral signals based strictly on the parsed metrics.
    """
    signals = []
    
    if not parsed_file or not parsed_file.get('success'):
        return signals

    summary = parsed_file.get('summary', {})
    
    sales = summary.get('sales', {})
    expenses = summary.get('expenses', {})
    customers = summary.get('customers', {})
    employees = summary.get('employees', {})
    
    # 1. Compare Revenue vs Cost Trends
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
        if revenue_trend in ["down", "flat"] and cost_trend == "up":
            signals.append({
                "metric": "Operating Margin vs Revenue",
                "observation": f"Costs ({cost_col}) increased while revenue ({revenue_col}) declined or flattened.",
                "value": f"Revenue: {revenue_trend.upper()} | Costs: {cost_trend.upper()}",
                "trend": "negative",
                "severity": "high",
                "evidence_source": "uploaded_data"
            })
        elif revenue_trend == "up" and cost_trend == "up":
            # Determine which is growing faster based on percentages if we had them. Since we only have "up", we flag it as an observation.
            signals.append({
                "metric": "Growth & Cost Efficiency",
                "observation": f"Both revenue ({revenue_col}) and costs ({cost_col}) are growing. Scale efficiency needs verification.",
                "value": "Both increasing",
                "trend": "neutral",
                "severity": "medium",
                "evidence_source": "uploaded_data"
            })
            
    # 2. Customer trend vs Revenue
    if customers and revenue_trend:
        cust_col = list(customers.keys())[0]
        cust_trend = customers[cust_col].get('trend')
        if cust_trend == "down" and revenue_trend == "up":
            signals.append({
                "metric": "Customer Concentration / ARPU",
                "observation": f"Revenue is growing despite a decline in total customers ({cust_col}).",
                "value": f"Customers: {cust_trend.upper()} | Revenue: {revenue_trend.upper()}",
                "trend": "positive",
                "severity": "low",
                "evidence_source": "uploaded_data"
            })
        elif cust_trend == "up" and revenue_trend in ["down", "flat"]:
             signals.append({
                "metric": "Monetization Failure",
                "observation": f"Customer base ({cust_col}) is growing, but revenue ({revenue_col}) is not following.",
                "value": f"Customers: {cust_trend.upper()} | Revenue: {revenue_trend.upper()}",
                "trend": "negative",
                "severity": "high",
                "evidence_source": "uploaded_data"
            })
            
    # 3. Employee Productivity
    if employees and revenue_trend:
        emp_col = list(employees.keys())[0]
        emp_trend = employees[emp_col].get('trend')
        if emp_trend == "up" and revenue_trend in ["down", "flat"]:
             signals.append({
                "metric": "Employee Productivity Decline",
                "observation": f"Headcount ({emp_col}) increased, but revenue did not scale proportionally.",
                "value": f"Headcount: {emp_trend.upper()} | Revenue: {revenue_trend.upper()}",
                "trend": "negative",
                "severity": "medium",
                "evidence_source": "uploaded_data"
            })
            
    # Fallback if no deep interactions are found but we have single trends
    if not signals:
        if revenue_trend:
            signals.append({
                "metric": "Revenue Trend",
                "observation": f"Revenue ({revenue_col}) has been trending {revenue_trend}.",
                "value": revenue_trend.upper(),
                "trend": "positive" if revenue_trend == "up" else "negative",
                "severity": "high" if revenue_trend == "down" else "low",
                "evidence_source": "uploaded_data"
            })
        if cost_trend:
             signals.append({
                "metric": "Cost Trend",
                "observation": f"Costs ({cost_col}) have been trending {cost_trend}.",
                "value": cost_trend.upper(),
                "trend": "negative" if cost_trend == "up" else "positive",
                "severity": "medium",
                "evidence_source": "uploaded_data"
            })

    return signals
