import openpyxl
from openpyxl.utils import get_column_letter
import os

# Create workbook
wb = openpyxl.Workbook()
ws = wb.active
ws.title = "Company Data"

# Headers
headers = ["Month", "Revenue", "Marketing Spend", "Operational Cost", "New Customers", "Repeat Customers", "Support Tickets"]
for col_num, header in enumerate(headers, 1):
    col_letter = get_column_letter(col_num)
    ws[f"{col_letter}1"] = header
    
# Sample Data - showing a slight revenue decline despite higher marketing spend
data = [
    ["Jan", 1200000, 150000, 600000, 45, 120, 30],
    ["Feb", 1150000, 150000, 610000, 42, 118, 35],
    ["Mar", 1180000, 160000, 600000, 48, 115, 32],
    ["Apr", 1050000, 180000, 620000, 38, 105, 45],
    ["May", 980000,  200000, 630000, 35, 95,  55],
    ["Jun", 950000,  200000, 640000, 30, 90,  62]
]

for row_idx, row_data in enumerate(data, 2):
    for col_idx, value in enumerate(row_data, 1):
        ws.cell(row=row_idx, column=col_idx, value=value)

# Save
output_path = os.path.join(os.path.dirname(__file__), "static", "files", "company_data_template.xlsx")
wb.save(output_path)
print(f"Template saved to {output_path}")
