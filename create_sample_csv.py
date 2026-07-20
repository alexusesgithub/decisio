import csv
import os

def create_sample_csv():
    # Filepath for the sample CSV
    filepath = os.path.join(os.path.dirname(__file__), 'sample_business_data.csv')
    
    headers = ["Month", "Revenue", "Expenses", "Customers", "Marketing Spend", "Inventory Stock"]
    rows = [
        ["January", 120000, 80000, 400, 10000, 5000],
        ["February", 125000, 85000, 410, 10500, 4800],
        ["March", 110000, 90000, 390, 10500, 5200],
        ["April", 100000, 95000, 350, 11000, 6000],
        ["May", 95000, 100000, 320, 11000, 6500],
        ["June", 90000, 105000, 300, 12000, 7000]
    ]
    
    with open(filepath, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)
        
    print(f"Successfully created {filepath}")

if __name__ == "__main__":
    create_sample_csv()
