"""
Decisio — CSV/Excel Data Parser
=============================================
Parses uploaded business data files (.xlsx, .csv) and maps columns
to standard business metric categories for analysis.

Categories: sales, expenses, customers, marketing, inventory, employees, finance, operations
"""

import os
import csv
import io

# Column name → category mapping (lowercase patterns)
COLUMN_CATEGORY_MAP = {
    # Sales & Revenue
    "revenue": "sales", "sales": "sales", "income": "sales", "turnover": "sales",
    "order": "sales", "orders": "sales", "deal": "sales", "deals": "sales",
    "invoice": "sales", "invoices": "sales", "gmv": "sales", "arpu": "sales",
    "mrr": "sales", "arr": "sales", "aov": "sales", "units_sold": "sales",
    "quantity_sold": "sales", "booking": "sales", "bookings": "sales",
    "subscription": "sales", "subscriptions": "sales",

    # Expenses & Costs
    "expense": "expenses", "expenses": "expenses", "cost": "expenses",
    "costs": "expenses", "spending": "expenses", "spend": "expenses",
    "cogs": "expenses", "opex": "expenses", "capex": "expenses",
    "rent": "expenses", "salary": "expenses", "salaries": "expenses",
    "payroll": "expenses", "utility": "expenses", "utilities": "expenses",
    "overhead": "expenses", "overheads": "expenses", "depreciation": "expenses",
    "tax": "expenses", "taxes": "expenses", "insurance": "expenses",

    # Customers
    "customer": "customers", "customers": "customers", "client": "customers",
    "clients": "customers", "user": "customers", "users": "customers",
    "subscriber": "customers", "subscribers": "customers",
    "new_customer": "customers", "lost_customer": "customers",
    "churn": "customers", "retention": "customers", "nps": "customers",
    "csat": "customers", "repeat": "customers", "ltv": "customers",
    "lifetime_value": "customers", "clv": "customers",

    # Marketing
    "lead": "marketing", "leads": "marketing", "conversion": "marketing",
    "cac": "marketing", "cpl": "marketing", "cpa": "marketing",
    "impression": "marketing", "impressions": "marketing",
    "click": "marketing", "clicks": "marketing", "ctr": "marketing",
    "campaign": "marketing", "campaigns": "marketing",
    "traffic": "marketing", "visitor": "marketing", "visitors": "marketing",
    "bounce": "marketing", "engagement": "marketing",
    "ad_spend": "marketing", "marketing_spend": "marketing",
    "roi": "marketing", "roas": "marketing",

    # Inventory
    "inventory": "inventory", "stock": "inventory", "sku": "inventory",
    "warehouse": "inventory", "fulfillment": "inventory",
    "supply": "inventory", "procurement": "inventory",

    # Employees / HR
    "employee": "employees", "employees": "employees", "staff": "employees",
    "headcount": "employees", "attrition": "employees", "hiring": "employees",
    "turnover_rate": "employees", "attendance": "employees",
    "performance": "employees", "productivity": "employees",

    # Finance
    "profit": "finance", "margin": "finance", "ebitda": "finance",
    "cash_flow": "finance", "cash": "finance", "debt": "finance",
    "loan": "finance", "loans": "finance", "interest": "finance",
    "balance": "finance", "equity": "finance", "asset": "finance",
    "assets": "finance", "liability": "finance", "liabilities": "finance",
    "net_income": "finance", "gross_margin": "finance",

    # Operations
    "delivery": "operations", "shipping": "operations",
    "turnaround": "operations", "cycle_time": "operations",
    "defect": "operations", "defects": "operations",
    "downtime": "operations", "efficiency": "operations",
    "throughput": "operations", "utilization": "operations",
}

# Date-like column names to skip
DATE_PATTERNS = {"date", "month", "year", "quarter", "period", "week", "day", "timestamp", "time"}


def parse_uploaded_file(filepath: str) -> dict:
    """
    Parse an uploaded Excel or CSV file and return structured business data.

    Returns:
        {
            "success": bool,
            "error": str or None,
            "filename": str,
            "row_count": int,
            "columns": [{"name": str, "category": str, "sample_values": list}],
            "categories_found": ["sales", "expenses", ...],
            "metrics": {
                "sales": {"columns": [...], "data": [...]},
                "expenses": {"columns": [...], "data": [...]},
                ...
            },
            "summary": {
                "category_name": {
                    "column_name": {"min": x, "max": x, "avg": x, "total": x, "trend": "up/down/flat"}
                }
            },
            "raw_preview": [[row1], [row2], ...]  # first 5 rows
        }
    """
    ext = os.path.splitext(filepath)[1].lower()

    try:
        if ext in ('.xlsx', '.xls'):
            return _parse_excel(filepath)
        elif ext == '.csv':
            return _parse_csv(filepath)
        else:
            return {"success": False, "error": f"Unsupported file type: {ext}. Please upload .xlsx or .csv files."}
    except Exception as e:
        return {"success": False, "error": f"Failed to parse file: {str(e)}"}


def _parse_excel(filepath: str) -> dict:
    """Parse Excel file using openpyxl."""
    try:
        from openpyxl import load_workbook
    except ImportError:
        return {"success": False, "error": "openpyxl is not installed. Run: pip install openpyxl"}

    wb = load_workbook(filepath, read_only=True, data_only=True)
    ws = wb.active

    rows = list(ws.iter_rows(values_only=True))
    wb.close()

    if len(rows) < 2:
        return {"success": False, "error": "File has no data rows. Please ensure the first row contains headers."}

    headers = [str(h).strip() if h else f"Column_{i}" for i, h in enumerate(rows[0])]
    data_rows = []
    for row in rows[1:]:
        data_rows.append([cell for cell in row])

    return _process_parsed_data(filepath, headers, data_rows)


def _parse_csv(filepath: str) -> dict:
    """Parse CSV file."""
    with open(filepath, 'r', encoding='utf-8-sig') as f:
        reader = csv.reader(f)
        rows = list(reader)

    if len(rows) < 2:
        return {"success": False, "error": "File has no data rows. Please ensure the first row contains headers."}

    headers = [h.strip() if h else f"Column_{i}" for i, h in enumerate(rows[0])]
    data_rows = []
    for row in rows[1:]:
        parsed_row = []
        for cell in row:
            try:
                parsed_row.append(float(cell.replace(',', '')))
            except (ValueError, AttributeError):
                parsed_row.append(cell)
        data_rows.append(parsed_row)

    return _process_parsed_data(filepath, headers, data_rows)


def _process_parsed_data(filepath: str, headers: list, data_rows: list) -> dict:
    """Process parsed headers and rows into structured business metrics."""
    filename = os.path.basename(filepath)
    columns_info = []
    metrics = {}
    summary = {}

    for i, header in enumerate(headers):
        category = _categorize_column(header)
        col_values = [row[i] for row in data_rows if i < len(row)]

        # Get sample values (first 5 non-None)
        sample_values = [v for v in col_values if v is not None][:5]

        columns_info.append({
            "name": header,
            "category": category,
            "sample_values": [str(v) for v in sample_values],
            "index": i,
        })

        if category and category != "date":
            if category not in metrics:
                metrics[category] = {"columns": [], "data": []}
            metrics[category]["columns"].append(header)

            # Calculate numeric summary
            numeric_values = _extract_numeric(col_values)
            if numeric_values:
                col_summary = _calculate_summary(numeric_values)
                if category not in summary:
                    summary[category] = {}
                summary[category][header] = col_summary

    # Build metrics data
    for category, info in metrics.items():
        col_indices = [c["index"] for c in columns_info if c["category"] == category]
        for row in data_rows:
            row_data = {}
            for idx in col_indices:
                if idx < len(row):
                    col_name = headers[idx]
                    row_data[col_name] = row[idx]
            info["data"].append(row_data)

    categories_found = list(metrics.keys())

    # Raw preview (first 5 rows)
    raw_preview = []
    for row in data_rows[:5]:
        raw_preview.append([str(v) if v is not None else "" for v in row])

    return {
        "success": True,
        "error": None,
        "filename": filename,
        "row_count": len(data_rows),
        "columns": columns_info,
        "categories_found": categories_found,
        "metrics": metrics,
        "summary": summary,
        "raw_preview": raw_preview,
        "headers": headers,
    }


def _categorize_column(header: str) -> str:
    """Map a column header to a business category."""
    clean = header.lower().strip().replace(" ", "_").replace("-", "_")

    # Check date patterns first
    for pattern in DATE_PATTERNS:
        if pattern in clean:
            return "date"

    # Check exact match
    if clean in COLUMN_CATEGORY_MAP:
        return COLUMN_CATEGORY_MAP[clean]

    # Check partial match
    for pattern, category in COLUMN_CATEGORY_MAP.items():
        # Short headers like "a" or "id" are substrings of many keywords; don't let them match.
        if (len(pattern) >= 3 and pattern in clean) or (len(clean) >= 4 and clean in pattern):
            return category

    return "other"


def _extract_numeric(values: list) -> list:
    """Extract numeric values from a list, converting strings where possible."""
    numeric = []
    for v in values:
        if v is None:
            continue
        if isinstance(v, (int, float)):
            numeric.append(float(v))
        elif isinstance(v, str):
            try:
                cleaned = v.replace(',', '').replace('₹', '').replace('$', '').replace('%', '').strip()
                if cleaned:
                    numeric.append(float(cleaned))
            except ValueError:
                continue
    return numeric


def _calculate_summary(values: list) -> dict:
    """Calculate statistical summary for a list of numeric values."""
    if not values:
        return {}

    total = sum(values)
    avg = total / len(values)
    min_val = min(values)
    max_val = max(values)

    # Trend detection (compare first half avg to second half avg)
    trend = "flat"
    if len(values) >= 4:
        mid = len(values) // 2
        first_half_avg = sum(values[:mid]) / mid
        second_half_avg = sum(values[mid:]) / (len(values) - mid)
        if first_half_avg > 0:
            change_pct = ((second_half_avg - first_half_avg) / first_half_avg) * 100
            if change_pct > 5:
                trend = "increasing"
            elif change_pct < -5:
                trend = "decreasing"
            else:
                trend = "stable"

    return {
        "min": round(min_val, 2),
        "max": round(max_val, 2),
        "avg": round(avg, 2),
        "total": round(total, 2),
        "count": len(values),
        "trend": trend,
    }


def generate_data_insights(parsed_data: dict) -> list:
    """Generate plain-English insights from parsed data."""
    insights = []
    if not parsed_data or not parsed_data.get("success"):
        return insights

    summary = parsed_data.get("summary", {})

    # Sales insights
    if "sales" in summary:
        for col, stats in summary["sales"].items():
            if stats.get("trend") == "decreasing":
                insights.append({
                    "type": "warning",
                    "area": "Revenue",
                    "text": f"'{col}' shows a declining trend. Average: {stats['avg']:,.0f}, trending downward from earlier periods.",
                    "evidence": f"Data column '{col}' — first-half vs second-half comparison shows decline."
                })
            elif stats.get("trend") == "increasing":
                insights.append({
                    "type": "positive",
                    "area": "Revenue",
                    "text": f"'{col}' shows healthy growth. Average: {stats['avg']:,.0f}, trending upward.",
                    "evidence": f"Data column '{col}' — upward trend confirmed across {stats['count']} data points."
                })

    # Expense insights
    if "expenses" in summary:
        for col, stats in summary["expenses"].items():
            if stats.get("trend") == "increasing":
                insights.append({
                    "type": "warning",
                    "area": "Costs",
                    "text": f"'{col}' is rising. Average: {stats['avg']:,.0f}. Costs are trending upward — check if ROI justifies the increase.",
                    "evidence": f"Data column '{col}' — costs increasing across {stats['count']} periods."
                })

    # Customer insights
    if "customers" in summary:
        for col, stats in summary["customers"].items():
            if stats.get("trend") == "decreasing":
                insights.append({
                    "type": "critical",
                    "area": "Customers",
                    "text": f"'{col}' is declining. This may indicate churn or acquisition slowdown. Average: {stats['avg']:,.0f}.",
                    "evidence": f"Data column '{col}' — downward trend across {stats['count']} periods."
                })

    # Marketing insights
    if "marketing" in summary:
        for col, stats in summary["marketing"].items():
            if stats.get("trend") == "decreasing":
                insights.append({
                    "type": "warning",
                    "area": "Marketing",
                    "text": f"'{col}' is declining. Lead generation or marketing effectiveness may be weakening.",
                    "evidence": f"Data column '{col}' — declining trend."
                })

    # Cross-category: margin analysis
    if "sales" in summary and "expenses" in summary:
        total_sales = sum(s.get("total", 0) for s in summary["sales"].values())
        total_expenses = sum(s.get("total", 0) for s in summary["expenses"].values())
        if total_sales > 0:
            margin = ((total_sales - total_expenses) / total_sales) * 100
            if margin < 10:
                insights.append({
                    "type": "critical",
                    "area": "Finance",
                    "text": f"Estimated margin is only {margin:.1f}%. The business may be operating at dangerously thin margins.",
                    "evidence": f"Calculated from total sales ({total_sales:,.0f}) vs total expenses ({total_expenses:,.0f})."
                })
            elif margin < 25:
                insights.append({
                    "type": "warning",
                    "area": "Finance",
                    "text": f"Estimated margin is {margin:.1f}%. There is room for improvement through cost optimization or pricing adjustments.",
                    "evidence": f"Calculated from total sales ({total_sales:,.0f}) vs total expenses ({total_expenses:,.0f})."
                })

    return insights
