"""
Decisio — Dynamic Data-Driven Pipeline & Business Assistant Test Suite
======================================================================
Tests 5 Contrasting Datasets + Company Isolation + Chatbot Grounding + Deterministic Calculations.

Acceptance Criteria:
CHANGE THE DATA
  ↓
THE ANALYSIS CHANGES
  ↓
THE UI / RESULTS CHANGE
  ↓
THE CHATBOT ANSWERS CHANGE
"""

import os
import sys
import json
import unittest
import tempfile
import csv

# Add workspace to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import app
from database import (
    create_user, save_company, get_company, save_company_data,
    get_chat_messages, clear_chat_messages
)
from engine.excel_parser import parse_uploaded_file
from engine.business_context import get_canonical_business_context, invalidate_company_context
from engine.chat_engine import ask_business_assistant, classify_question_intent


class TestDynamicDataDrivenPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app.config['TESTING'] = True
        cls.client = app.test_client()
        
        u_res = create_user("test_evaluator@decisio.ai", "testpass123", "Lead Evaluator")
        cls.user_id = u_res.get('user_id', 'test_user_id')

    def _create_temp_csv(self, headers, rows):
        """Creates a temporary CSV file with given headers and rows."""
        fd, path = tempfile.mkstemp(suffix=".csv")
        with os.fdopen(fd, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            for row in rows:
                writer.writerow(row)
        return path

    # ─────────────────────────────────────────────────────────────────────────
    # 1. DATASET A: REVENUE DECLINING, COSTS STABLE
    # ─────────────────────────────────────────────────────────────────────────
    def test_dataset_a_revenue_decline(self):
        """Dataset A: Sales drop from 100k to 60k over 5 months while costs remain ~50k."""
        csv_path = self._create_temp_csv(
            ["Month", "Sales_Revenue", "Operating_Expenses"],
            [
                ["Month 1", 100000, 50000],
                ["Month 2", 90000, 51000],
                ["Month 3", 80000, 49000],
                ["Month 4", 70000, 50500],
                ["Month 5", 60000, 50000],
            ]
        )
        parsed = parse_uploaded_file(csv_path)
        self.assertTrue(parsed['success'])

        c_res = save_company(self.user_id, {
            "company_name": "Company A — Declining Sales",
            "industry": "Retail & Distribution",
            "biggest_problem": "Falling sales volume",
            "revenue_status": "Declining"
        })
        company_id = c_res['company_id']
        save_company_data(company_id, "dataset_a.csv", csv_path, parsed)
        invalidate_company_context(company_id)

        context = get_canonical_business_context(company_id)

        # Assertions on dynamic context
        self.assertEqual(context['rctmd_diagnosis']['top_area'], "Revenue")
        self.assertEqual(context['calculated_kpis']['revenue']['trend'], "decreasing")
        self.assertAlmostEqual(context['calculated_kpis']['revenue']['growth_pct'], -40.0, delta=0.5)
        self.assertEqual(context['calculated_kpis']['cost']['trend'], "stable")

        # Chatbot Q&A Verification
        chat_growth = ask_business_assistant(company_id, "What was my revenue growth?")
        self.assertIn("-40", chat_growth['answer'])
        self.assertIn("Revenue", chat_growth['answer'])

        chat_prob = ask_business_assistant(company_id, "What is my biggest problem?")
        self.assertIn("Revenue", chat_prob['answer'])

    # ─────────────────────────────────────────────────────────────────────────
    # 2. DATASET B: REVENUE GROWING, COSTS INCREASING SHARPLY
    # ─────────────────────────────────────────────────────────────────────────
    def test_dataset_b_cost_surge(self):
        """Dataset B: Sales grow slightly (100k to 110k), but costs surge from 60k to 120k."""
        csv_path = self._create_temp_csv(
            ["Period", "Total_Revenue", "Operating_Costs"],
            [
                ["Jan", 100000, 60000],
                ["Feb", 102000, 75000],
                ["Mar", 105000, 90000],
                ["Apr", 108000, 105000],
                ["May", 110000, 120000],
            ]
        )
        parsed = parse_uploaded_file(csv_path)
        self.assertTrue(parsed['success'])

        c_res = save_company(self.user_id, {
            "company_name": "Company B — Margin Compression",
            "industry": "Manufacturing",
            "biggest_problem": "Skyrocketing operational overhead",
            "revenue_status": "Growing"
        })
        company_id = c_res['company_id']
        save_company_data(company_id, "dataset_b.csv", csv_path, parsed)
        invalidate_company_context(company_id)

        context = get_canonical_business_context(company_id)

        # Assertions on dynamic context
        self.assertEqual(context['rctmd_diagnosis']['top_area'], "Cost")
        self.assertEqual(context['calculated_kpis']['cost']['trend'], "increasing")
        self.assertAlmostEqual(context['calculated_kpis']['cost']['growth_pct'], 100.0, delta=0.5)
        self.assertEqual(context['calculated_kpis']['revenue']['trend'], "increasing")

        # Chatbot Q&A Verification
        chat_cost = ask_business_assistant(company_id, "What is my biggest business risk?")
        self.assertIn("Cost", chat_cost['answer'] + str(chat_cost['sources']))

    # ─────────────────────────────────────────────────────────────────────────
    # 3. DATASET C: HEALTHY GROWTH (REVENUE GROWING, COSTS STABLE)
    # ─────────────────────────────────────────────────────────────────────────
    def test_dataset_c_healthy_growth(self):
        """Dataset C: Sales grow from 100k to 200k, costs remain steady at 40k."""
        csv_path = self._create_temp_csv(
            ["Quarter", "Gross_Sales", "Total_Expenses"],
            [
                ["Q1", 100000, 40000],
                ["Q2", 130000, 41000],
                ["Q3", 165000, 42000],
                ["Q4", 200000, 40500],
            ]
        )
        parsed = parse_uploaded_file(csv_path)
        self.assertTrue(parsed['success'])

        c_res = save_company(self.user_id, {
            "company_name": "Company C — Hyper Growth",
            "industry": "B2B SaaS",
            "biggest_problem": "Scaling team capacity",
            "revenue_status": "Fast Growing"
        })
        company_id = c_res['company_id']
        save_company_data(company_id, "dataset_c.csv", csv_path, parsed)
        invalidate_company_context(company_id)

        context = get_canonical_business_context(company_id)

        # High margin & healthy growth check
        self.assertEqual(context['calculated_kpis']['revenue']['trend'], "increasing")
        self.assertEqual(context['calculated_kpis']['gross_margin']['health'], "Healthy")
        self.assertGreater(context['calculated_kpis']['gross_margin']['margin_pct'], 60.0)

    # ─────────────────────────────────────────────────────────────────────────
    # 4. DATASET D: CUSTOMER CHURN INCREASING
    # ─────────────────────────────────────────────────────────────────────────
    def test_dataset_d_customer_churn(self):
        """Dataset D: Active customers drops from 500 to 250 while revenue is flat."""
        csv_path = self._create_temp_csv(
            ["Month", "Revenue", "Active_Customers", "Operating_Cost"],
            [
                ["M1", 80000, 500, 40000],
                ["M2", 80000, 430, 40000],
                ["M3", 78000, 370, 41000],
                ["M4", 77000, 310, 39000],
                ["M5", 75000, 250, 40000],
            ]
        )
        parsed = parse_uploaded_file(csv_path)
        self.assertTrue(parsed['success'])

        c_res = save_company(self.user_id, {
            "company_name": "Company D — Churn Crisis",
            "industry": "Subscription App",
            "biggest_problem": "High customer cancellation",
            "revenue_status": "Flat"
        })
        company_id = c_res['company_id']
        save_company_data(company_id, "dataset_d.csv", csv_path, parsed)
        invalidate_company_context(company_id)

        context = get_canonical_business_context(company_id)

        # Customer dimension check
        self.assertEqual(context['calculated_kpis']['customers']['trend'], "decreasing")
        self.assertAlmostEqual(context['calculated_kpis']['customers']['growth_pct'], -50.0, delta=0.5)

    # ─────────────────────────────────────────────────────────────────────────
    # 5. DATASET E: QUESTIONNAIRE ONLY (NO UPLOAD)
    # ─────────────────────────────────────────────────────────────────────────
    def test_dataset_e_questionnaire_only(self):
        """Dataset E: Questionnaire filled with stated hiring bottleneck, no CSV uploaded."""
        c_res = save_company(self.user_id, {
            "company_name": "Company E — Questionnaire Only",
            "industry": "Consulting Services",
            "team_size": "15 employees",
            "biggest_problem": "Hiring and team bandwidth constraints",
            "revenue_status": "Stable"
        })
        company_id = c_res['company_id']
        invalidate_company_context(company_id)

        context = get_canonical_business_context(company_id)

        # Data availability must be explicitly UNAVAILABLE, not fabricated
        self.assertFalse(context['has_uploaded_data'])
        self.assertEqual(context['calculated_kpis']['revenue']['status'], "UNAVAILABLE")
        self.assertIsNone(context['calculated_kpis']['revenue']['avg'])
        self.assertEqual(context['calculated_kpis']['cost']['status'], "UNAVAILABLE")

        # Chatbot must explicitly refuse to manufacture missing revenue
        chat_missing = ask_business_assistant(company_id, "What was my exact revenue last month?")
        self.assertEqual(chat_missing.get('data_status'), 'UNAVAILABLE')
        self.assertIn("Unavailable", chat_missing['answer'])

    # ─────────────────────────────────────────────────────────────────────────
    # 6. COMPANY ISOLATION / ZERO LEAKAGE TEST
    # ─────────────────────────────────────────────────────────────────────────
    def test_company_isolation_zero_leakage(self):
        """Verify Company A and Company B data never cross-contaminate."""
        # Create Company 1 (Auto Parts with ₹500k sales)
        csv1 = self._create_temp_csv(["Period", "Sales"], [["P1", 500000], ["P2", 500000]])
        c1_res = save_company(self.user_id, {"company_name": "Auto Parts Co"})
        c1_id = c1_res['company_id']
        save_company_data(c1_id, "c1.csv", csv1, parse_uploaded_file(csv1))
        invalidate_company_context(c1_id)

        # Create Company 2 (Bakery with ₹25k sales)
        csv2 = self._create_temp_csv(["Period", "Sales"], [["P1", 25000], ["P2", 25000]])
        c2_res = save_company(self.user_id, {"company_name": "Artisan Bakery"})
        c2_id = c2_res['company_id']
        save_company_data(c2_id, "c2.csv", csv2, parse_uploaded_file(csv2))
        invalidate_company_context(c2_id)

        # Ask Company 1
        ans1 = ask_business_assistant(c1_id, "What is my average sales?")
        self.assertIn("500,000", ans1['answer'])
        self.assertNotIn("25,000", ans1['answer'])

        # Ask Company 2
        ans2 = ask_business_assistant(c2_id, "What is my average sales?")
        self.assertIn("25,000", ans2['answer'])
        self.assertNotIn("500,000", ans2['answer'])

        # Messages table isolation check
        msgs1 = get_chat_messages(c1_id)
        msgs2 = get_chat_messages(c2_id)
        for m in msgs1:
            self.assertEqual(m['company_id'], c1_id)
        for m in msgs2:
            self.assertEqual(m['company_id'], c2_id)


if __name__ == '__main__':
    unittest.main()
