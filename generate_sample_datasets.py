"""
Generate Sample Datasets for Decisio Testing
============================================
Creates 5 contrasting real-world CSV datasets + 1 Excel dataset to test:
1. Revenue Decline Bottleneck
2. Operating Cost Surge & Margin Compression
3. Healthy High-Margin Growth
4. Customer Churn & Retention Crisis
5. Comprehensive Multi-Metric E-Commerce Dataset (Orders, AOV, Conversion, Inventory, Returns)
6. Manufacturing Financials (.xlsx)
"""

import os
import csv

SAMPLE_DIR = os.path.join(os.path.dirname(__file__), 'sample_datasets')
os.makedirs(SAMPLE_DIR, exist_ok=True)

# ── 1. Dataset 1: Revenue Decline ───────────────────────────────────────────
data_1 = [
    ["Month", "Sales_Revenue", "Operating_Expenses", "Orders", "Active_Customers"],
    ["Jan 2024", 5200000, 3200000, 480, 210],
    ["Feb 2024", 4900000, 3180000, 450, 198],
    ["Mar 2024", 4600000, 3250000, 410, 182],
    ["Apr 2024", 4300000, 3200000, 375, 168],
    ["May 2024", 4000000, 3220000, 340, 150],
    ["Jun 2024", 3650000, 3190000, 305, 135],
]

with open(os.path.join(SAMPLE_DIR, "dataset_1_revenue_decline.csv"), 'w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    writer.writerows(data_1)


# ── 2. Dataset 2: Cost Surge & Margin Compression ───────────────────────────
data_2 = [
    ["Month", "Revenue", "Operating_Costs", "Payroll_Expenses", "Marketing_Spend"],
    ["Jan 2024", 6000000, 3600000, 2000000, 400000],
    ["Feb 2024", 6200000, 4100000, 2200000, 550000],
    ["Mar 2024", 6350000, 4700000, 2400000, 700000],
    ["Apr 2024", 6500000, 5300000, 2600000, 850000],
    ["May 2024", 6600000, 6000000, 2900000, 1000000],
    ["Jun 2024", 6700000, 6800000, 3200000, 1200000],
]

with open(os.path.join(SAMPLE_DIR, "dataset_2_cost_surge.csv"), 'w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    writer.writerows(data_2)


# ── 3. Dataset 3: Healthy High-Margin Growth ────────────────────────────────
data_3 = [
    ["Quarter", "Gross_Sales", "Total_Expenses", "Net_Profit", "Customer_Count"],
    ["Q1 2023", 2500000, 850000, 1650000, 120],
    ["Q2 2023", 3200000, 920000, 2280000, 165],
    ["Q3 2023", 4100000, 1050000, 3050000, 220],
    ["Q4 2023", 5300000, 1180000, 4120000, 290],
    ["Q1 2024", 6800000, 1300000, 5500000, 380],
    ["Q2 2024", 8500000, 1450000, 7050000, 490],
]

with open(os.path.join(SAMPLE_DIR, "dataset_3_healthy_growth.csv"), 'w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    writer.writerows(data_3)


# ── 4. Dataset 4: Customer Churn Crisis ─────────────────────────────────────
data_4 = [
    ["Month", "Revenue", "Active_Subscribers", "Churned_Users", "Support_Tickets"],
    ["Jan 2024", 1200000, 1450, 25, 60],
    ["Feb 2024", 1180000, 1380, 45, 95],
    ["Mar 2024", 1150000, 1260, 80, 140],
    ["Apr 2024", 1100000, 1100, 120, 185],
    ["May 2024", 1020000, 920, 155, 230],
    ["Jun 2024", 940000, 750, 190, 290],
]

with open(os.path.join(SAMPLE_DIR, "dataset_4_customer_churn.csv"), 'w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    writer.writerows(data_4)


# ── 5. Dataset 5: Comprehensive Multi-Metric E-Commerce ─────────────────────
data_5 = [
    ["Month", "Sales_Revenue", "COGS", "Orders", "AOV", "Website_Visitors", "Conversion_Rate", "Returns_Cost", "Inventory_Units", "Employee_Productivity"],
    ["Jan 2024", 4500000, 2200000, 3000, 1500, 120000, 2.5, 90000, 15000, 88.5],
    ["Feb 2024", 4350000, 2180000, 2900, 1500, 115000, 2.52, 95000, 15400, 87.0],
    ["Mar 2024", 4100000, 2150000, 2600, 1576, 110000, 2.36, 110000, 16200, 84.0],
    ["Apr 2024", 3800000, 2100000, 2350, 1617, 102000, 2.30, 130000, 17500, 81.2],
    ["May 2024", 3450000, 2050000, 2100, 1642, 95000, 2.21, 155000, 19000, 77.8],
    ["Jun 2024", 3100000, 2000000, 1850, 1675, 88000, 2.10, 180000, 21000, 73.5],
]

with open(os.path.join(SAMPLE_DIR, "dataset_5_ecommerce_multi_metric.csv"), 'w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    writer.writerows(data_5)


# ── 6. Dataset 6: Manufacturing Excel File (.xlsx) ──────────────────────────
try:
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "Monthly Financials"

    excel_rows = [
        ["Period", "Production_Revenue", "Material_Cost", "Labor_Cost", "Utility_Cost", "Units_Produced", "Defect_Count"],
        ["Jan 2024", 8200000, 3600000, 1800000, 420000, 12000, 140],
        ["Feb 2024", 8050000, 3650000, 1820000, 430000, 11800, 155],
        ["Mar 2024", 7700000, 3700000, 1850000, 445000, 11200, 190],
        ["Apr 2024", 7300000, 3780000, 1880000, 460000, 10500, 230],
        ["May 2024", 6900000, 3850000, 1900000, 480000, 9800, 275],
        ["Jun 2024", 6400000, 3950000, 1930000, 500000, 9000, 330],
    ]

    for r in excel_rows:
        ws.append(r)

    wb.save(os.path.join(SAMPLE_DIR, "dataset_6_manufacturing_financials.xlsx"))
    print("[Success] Generated dataset_6_manufacturing_financials.xlsx")
except ImportError:
    print("[Warning] openpyxl not installed for .xlsx export; CSV files generated.")

print(f"[Done] All sample datasets generated in: {SAMPLE_DIR}")
