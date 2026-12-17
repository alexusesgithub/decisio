import os
import sys
import unittest
import json
import tempfile

# Add project root to sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app
from database import (
    init_db, create_user, save_company, get_company, get_companies,
    save_diagnosis, get_diagnoses, save_company_data, get_current_company_data,
    save_investigation, get_investigation
)
from engine.knowledge_base import CompanyKnowledgeBase
from engine.scorer import score_business, normalize_diagnosis
from engine.followup import generate_dynamic_followup
from engine.risk_engine import analyze_risks
from engine.decision_engine import generate_decision_recommendation
from engine.simulation_engine import SCENARIOS, simulate_scenario

class ComprehensiveProductTestSuite(unittest.TestCase):
    def setUp(self):
        self.app = app
        self.app.config['TESTING'] = True
        self.app.config['WTF_CSRF_ENABLED'] = False
        self.client = self.app.test_client()

    def test_01_landing_and_demo(self):
        """Test landing page, demo trigger, and initial state."""
        r = self.client.get('/')
        self.assertEqual(r.status_code, 200)

        # Trigger demo
        r_demo = self.client.get('/demo', follow_redirects=True)
        self.assertEqual(r_demo.status_code, 200)
        self.assertIn(b"Verma Auto", r_demo.data)

    def test_02_company_workspace_and_switching(self):
        """Test creating companies and switching active company context."""
        r_ws = self.client.get('/workspace')
        self.assertEqual(r_ws.status_code, 200)

        # Create new company
        r_create = self.client.post('/workspace/save', data={
            'company_name': 'Test SaaS Tech',
            'industry': 'Enterprise Software',
            'revenue_range': '₹10 Cr – ₹25 Cr',
            'team_size': '45',
            'business_type': 'B2B SaaS',
            'business_age': '3–5 years',
            'goals': 'Improve net retention and reduce churn'
        }, follow_redirects=True)
        self.assertEqual(r_create.status_code, 200)

    def test_03_investigation_and_question_answering(self):
        """The founder interview: finished for the demo, restartable, and answers are recorded."""
        self.client.get('/demo')
        r_inv = self.client.get('/investigate')
        self.assertEqual(r_inv.status_code, 200)
        self.assertIn(b"Investigate your business", r_inv.data)

        # The demo interview is already complete, so another answer is rejected.
        done = self.client.post('/api/investigate/answer', json={'answer': 'Churn is concentrated in mid-market'})
        self.assertEqual(done.status_code, 409)

        # Restarting reopens it; the next answer is accepted.
        self.assertEqual(self.client.post('/api/investigate/restart').status_code, 200)
        r_ans = self.client.post('/api/investigate/answer', json={'answer': 'Churn is concentrated in mid-market'})
        self.assertEqual(r_ans.status_code, 200)
        data = json.loads(r_ans.data)
        self.assertEqual(data['answers'], 1)
        self.assertEqual(data['phase'], 'investigation')

    def test_04_diagnosis_and_price_prioritization(self):
        """Test RCTMD diagnosis and PRICE priority ranking calculation."""
        r_diag = self.client.get('/diagnosis')
        self.assertEqual(r_diag.status_code, 200)
        self.assertIn(b"RCTMD Business Diagnosis", r_diag.data)

        r_pri = self.client.get('/priority')
        self.assertEqual(r_pri.status_code, 200)
        self.assertIn(b"PRICE Decision Prioritization", r_pri.data)

    def test_05_risk_engine(self):
        """Test risk engine with severity, likelihood, trajectory and blast radius."""
        r_risk = self.client.get('/risk')
        self.assertEqual(r_risk.status_code, 200)
        self.assertIn(b"Risk Exposure", r_risk.data)

    def test_06_what_if_simulation(self):
        """Test simulation scenarios against business data."""
        r_sim_get = self.client.get('/simulate')
        self.assertEqual(r_sim_get.status_code, 200)

        # Run focus retention scenario
        r_sim_post = self.client.post('/simulate', data={'scenario_key': 'focus_retention'})
        self.assertEqual(r_sim_post.status_code, 200)
        self.assertIn(b"Simulation Outcome", r_sim_post.data)

    def test_07_strategic_decision_recommendation(self):
        """Test dedicated strategic decision recommendation screen."""
        r_dec = self.client.get('/decision')
        self.assertEqual(r_dec.status_code, 200)
        self.assertIn(b"Strategic Decision Recommendation", r_dec.data)
        self.assertIn(b"Why This Decision?", r_dec.data)

    def test_08_action_plan_monday_weekly_quarterly(self):
        """Test Monday / Weekly / Quarterly action plans without legacy terminology."""
        r_act = self.client.get('/monday')
        self.assertEqual(r_act.status_code, 200)
        self.assertIn(b"Monday Action Plan", r_act.data)
        self.assertIn(b"Weekly Milestones", r_act.data)
        self.assertIn(b"Quarterly Strategy", r_act.data)
        self.assertNotIn(b"7-Day Checklist", r_act.data)
        self.assertNotIn(b"30-Day Roadmap", r_act.data)
        self.assertNotIn(b"90-Day Strategy", r_act.data)

    def test_09_executive_report_and_history(self):
        """Test final dossier report and history loading."""
        r_rep = self.client.get('/report')
        self.assertEqual(r_rep.status_code, 200)
        self.assertIn(b"Executive Decision Dossier", r_rep.data)

        r_hist = self.client.get('/history')
        self.assertEqual(r_hist.status_code, 200)
        self.assertIn(b"Decision history", r_hist.data)

        # Test markdown export
        r_md = self.client.get('/export/markdown')
        self.assertEqual(r_md.status_code, 200)
        self.assertEqual(r_md.headers.get('Content-Type'), 'text/markdown; charset=utf-8')

    def test_10_missing_data_resilience(self):
        """Test graceful handling when no file is uploaded."""
        kb = CompanyKnowledgeBase({'company_name': 'Empty Corp'}, {})
        diag = score_business(kb, {})
        norm = normalize_diagnosis(diag)
        self.assertIn('scores', norm)
        self.assertIn('action_plan', norm)
        self.assertIn('monday_plan', norm['action_plan'])

        risk = analyze_risks(kb)
        self.assertIn('risks', risk)

        dec = generate_decision_recommendation(kb, norm, None, risk)
        self.assertIn('title', dec)
        self.assertIn('why', dec)

if __name__ == '__main__':
    unittest.main()
