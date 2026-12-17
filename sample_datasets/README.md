# Sample Datasets for Decisio Testing & Demonstration

These sample datasets provide distinct, contrasting real-world business scenarios to test the data-driven pipeline, RCTMD diagnosis, PRICE scoring, risk modeling, and the Business Assistant Chatbot.

---

## Overview of Datasets

| File | Scenario | Key Metrics Included | Expected Diagnosis | Suggested Assistant Questions |
| :--- | :--- | :--- | :--- | :--- |
| **`dataset_1_revenue_decline.csv`** | **Revenue Falling, Costs Flat** | `Month`, `Sales_Revenue`, `Operating_Expenses`, `Orders`, `Active_Customers` | **Revenue Bottleneck (#1)**<br>PRICE Score: ~18/20 | *"What was my revenue growth?"*<br>*"What is my biggest problem?"*<br>*"What should I do on Monday?"* |
| **`dataset_2_cost_surge.csv`** | **Cost Surge & Margin Compression** | `Month`, `Revenue`, `Operating_Costs`, `Payroll_Expenses`, `Marketing_Spend` | **Cost & Margin Compression (#1)**<br>PRICE Score: ~16/20 | *"What happened to operating costs?"*<br>*"What is my gross margin?"*<br>*"What is my biggest risk?"* |
| **`dataset_3_healthy_growth.csv`** | **Healthy Fast Growth** | `Quarter`, `Gross_Sales`, `Total_Expenses`, `Net_Profit`, `Customer_Count` | **High Operating Leverage / Healthy Margins** | *"What was our quarterly sales growth?"*<br>*"Is our gross margin healthy?"*<br>*"What happens if revenue increases 10%?"* |
| **`dataset_4_customer_churn.csv`** | **Customer Churn Crisis** | `Month`, `Revenue`, `Active_Subscribers`, `Churned_Users`, `Support_Tickets` | **Market & Retention Bottleneck (#1)** | *"Why did subscriber count fall?"*<br>*"What is the customer churn rate?"*<br>*"What is our primary risk?"* |
| **`dataset_5_ecommerce_multi_metric.csv`** | **E-Commerce Multi-Metric Analysis** | `Sales_Revenue`, `COGS`, `Orders`, `AOV`, `Website_Visitors`, `Conversion_Rate`, `Returns_Cost`, `Inventory_Units`, `Employee_Productivity` | **Conversion Leakage & Inventory Accumulation** | *"Which month had the highest return costs?"*<br>*"How did conversion rate change?"*<br>*"What is our average order value?"* |
| **`dataset_6_manufacturing_financials.xlsx`** | **Manufacturing Operations (.xlsx)** | `Production_Revenue`, `Material_Cost`, `Labor_Cost`, `Utility_Cost`, `Units_Produced`, `Defect_Count` | **Production Yield & Material Cost Creep** | *"What was total production revenue?"*<br>*"Which period had highest material cost?"*<br>*"What should we do to protect margins?"* |

---

## How to Test in the Application

1. Open **Decisio** in your browser.
2. Go to **Intake** (`/intake`) or **Company Overview** (`/dashboard`).
3. Upload any of the CSV/Excel files from `sample_datasets/`.
4. Observe the automatic updates:
   - **Dashboard**: Live multi-period charts rendered strictly from the uploaded series.
   - **Diagnosis** (`/diagnosis`): RCTMD dimensions update according to the specific bottleneck.
   - **PRICE Priority** (`/priority`): Dynamically ranked $P + R + I + C - E$ scores.
   - **Risk Analysis** (`/risk`): Risk exposure and trajectory computed from the uploaded metrics.
   - **Simulation** (`/simulate`): Projections calculated deterministically against real baselines.
   - **Business Assistant**: Click the floating **"Ask about this analysis"** button to query any numbers or recommendations.
