"""
Decisio — Flask Application
=======================================
Routes:
  GET  /              → Dashboard
  GET  /intake        → Intake form (10 questions + file upload)
  POST /intake        → Process form → store in session → redirect to followup
  GET  /followup      → Dynamic follow-up questions
  POST /followup      → Process follow-ups → check confidence → redirect
  GET  /diagnosis     → Show behavioral analysis + RCTMD scores
  GET  /monday        → Monday action plan
  GET  /report        → Full downloadable report
  GET  /demo          → Load demo case
  GET  /reset         → Clear session
"""

from flask import Flask, render_template, request, session, redirect, url_for, flash
from flask_session import Session
from datetime import datetime
from werkzeug.utils import secure_filename
import sys
import os
import json
import secrets

from dotenv import load_dotenv

load_dotenv()

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'engine'))
from excel_parser import parse_uploaded_file
from knowledge_base import CompanyKnowledgeBase
from followup import generate_dynamic_followup
from scorer import normalize_diagnosis
from competitor_engine import generate_competitor_analysis
from bi_engine import search_business_intelligence
from prediction_engine import generate_predictions, PREDICTION_TYPES
from demo_data import load_demo_session
from simulation_engine import SCENARIOS, simulate_scenario
from behavior_engine import extract_behavioral_signals
from risk_engine import analyze_risks
from decision_engine import generate_decision_recommendation
from business_context import get_canonical_business_context, invalidate_company_context
from chat_engine import ask_business_assistant

from database import (
    create_user, authenticate_user, save_company, get_company, get_companies, update_company,
    update_company_kpis, save_diagnosis, get_diagnoses, save_prediction,
    save_competitor_analysis, get_competitor_analysis, save_bi_search, get_bi_searches,
    save_company_data, get_current_company_data, get_investigation, save_investigation,
    save_chat_message, get_chat_messages, clear_chat_messages
)


app = Flask(__name__)

# Secret key signs session cookies. Set DECISIO_SECRET_KEY in production; a random
# per-process key is used otherwise (sessions then reset when the server restarts).
app.secret_key = os.environ.get("DECISIO_SECRET_KEY") or secrets.token_hex(32)

# ── Server-side filesystem sessions (bypasses 4KB cookie limit) ──────────────
SESSION_FOLDER = os.path.join(os.path.dirname(__file__), 'flask_sessions')
os.makedirs(SESSION_FOLDER, exist_ok=True)
app.config['SESSION_TYPE'] = 'filesystem'
app.config['SESSION_FILE_DIR'] = SESSION_FOLDER
app.config['SESSION_PERMANENT'] = False
app.config['SESSION_USE_SIGNER'] = True
app.config['SESSION_FILE_THRESHOLD'] = 500
Session(app)

# File upload configuration
UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'uploads')
ALLOWED_EXTENSIONS = {'xlsx', 'xls', 'csv'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16 MB max

# Create uploads directory if it doesn't exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Make enumerate() and zip() available in all Jinja2 templates
app.jinja_env.globals.update(enumerate=enumerate, zip=zip)


def allowed_file(filename):
    """Check if file extension is allowed."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


# ─────────────────────────────────────────────
#  COMPANY & SESSION CONTEXT HELPERS
# ─────────────────────────────────────────────

DEFAULT_USER_ID = "default_founder_id"

def get_or_create_default_user():
    """Auto-initializes user session so no login is required."""
    user_id = session.get('user_id')
    if not user_id:
        user_id = DEFAULT_USER_ID
        session['user_id'] = user_id
        session['user_name'] = "Founder"
        session['user_email'] = "founder@decisio.ai"
        # Ensure user exists in SQLite
        u_res = create_user("founder@decisio.ai", "default123456", "Founder")
        if u_res.get('success'):
            session['user_id'] = u_res['user_id']
            user_id = u_res['user_id']
        else:
            auth_res = authenticate_user("founder@decisio.ai", "default123456")
            if auth_res.get('success'):
                session['user_id'] = auth_res['user_id']
                user_id = auth_res['user_id']
    return user_id


def get_current_company():
    """Returns the active company context without requiring manual login."""
    user_id = get_or_create_default_user()
    company_id = session.get('current_company_id')
    
    if company_id:
        company = get_company(company_id)
        if company:
            return company
            
    # Auto-load latest company
    companies = get_companies(user_id)
    if companies:
        session['current_company_id'] = companies[0]['id']
        return companies[0]
        
    # Auto-create active workspace profile if none exists
    default_data = {
        'company_name': 'My Company',
        'industry': 'SaaS & Services',
        'revenue_range': '₹5 Cr – ₹10 Cr',
        'team_size': '10-25',
        'country': 'India',
        'business_type': 'B2B',
        'business_age': '3–5 years',
        'goals': 'Growth and margin optimization'
    }
    res = save_company(user_id, default_data)
    if res.get('success'):
        session['current_company_id'] = res['company_id']
        return get_company(res['company_id'])
        
    return None

def get_current_company_kb(company=None, parsed_data=None):
    """
    Constructs and returns the CompanyKnowledgeBase for the active company.
    Works seamlessly whether a spreadsheet was uploaded or only questionnaire input exists.
    """
    if not company:
        company = get_current_company() or {}
    summary = {}
    if parsed_data and isinstance(parsed_data, dict):
        summary = parsed_data.get('summary', {})
    kb = CompanyKnowledgeBase(company, summary)
    return kb


def _canonical_diagnosis(company_id, force_refresh=False):
    """
    The single source of truth for RCTMD scores.

    Every page (diagnosis, priority, decision, report, ...) reads the canonical
    business context, so the investigation flow, history snapshots and exports
    must use the same numbers or the product contradicts itself across screens.
    """
    context = get_canonical_business_context(company_id, force_refresh=force_refresh)
    return normalize_diagnosis(context.get('rctmd_diagnosis', {}))

@app.context_processor
def inject_company():
    company = get_current_company()
    company_data = None
    if company:
        try:
            company_data = get_current_company_data(company['id'])
        except Exception:
            company_data = None
    return dict(current_company=company, current_company_data=company_data or {})


# ─────────────────────────────────────────────
#  LANDING PAGE
# ─────────────────────────────────────────────

@app.route('/')
def landing():
    return render_template('landing.html')


# ─────────────────────────────────────────────
#  AUTHENTICATION (BYPASSED / REDIRECTED)
# ─────────────────────────────────────────────

@app.route('/register', methods=['GET', 'POST'])
def register():
    get_or_create_default_user()
    return redirect(url_for('workspace'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    get_or_create_default_user()
    return redirect(url_for('workspace'))


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('landing'))


# ─────────────────────────────────────────────
#  COMPANY WORKSPACE
# ─────────────────────────────────────────────

@app.route('/workspace', methods=['GET'])
def workspace():
    user_id = get_or_create_default_user()
    companies = get_companies(user_id)
    current_company_id = session.get('current_company_id')
    return render_template('workspace.html', companies=companies, current_company_id=current_company_id)

@app.route('/workspace/switch/<company_id>', methods=['GET'])
def workspace_switch(company_id):
    user_id = get_or_create_default_user()
    company = get_company(company_id)
    if company:
        session['current_company_id'] = company_id
    return redirect(url_for('investigate'))

@app.route('/workspace/save', methods=['POST'])
def workspace_save():
    user_id = get_or_create_default_user()
        
    data = {
        'company_name':  request.form.get('company_name', '').strip(),
        'industry':      request.form.get('industry', '').strip(),
        'revenue_range': request.form.get('revenue_range', '').strip(),
        'team_size':     request.form.get('team_size', '').strip(),
        'country':       request.form.get('country', 'India').strip(),
        'business_type': request.form.get('business_type', '').strip(),
        'business_age':  request.form.get('business_age', '').strip(),
        'goals':         request.form.get('goals', '').strip(),
    }
    
    res = save_company(user_id, data)
    if res.get('success'):
        session['current_company_id'] = res['company_id']
        
    return redirect(url_for('intake'))


# ─────────────────────────────────────────────
#  DASHBOARD
# ─────────────────────────────────────────────

@app.route('/dashboard')
def dashboard():
    company = get_current_company()
    if not company:
        return redirect(url_for('workspace'))
        
    parsed_file = get_current_company_data(company['id']) or {}
    investigation = get_investigation(company['id']) or {}
    context = get_canonical_business_context(company['id'])
    
    return render_template('dashboard.html', investigation=investigation, parsed_file=parsed_file, context=context, current_stage='dashboard')


# ─────────────────────────────────────────────
#  INTAKE FORM (10 questions + file upload)
# ─────────────────────────────────────────────

@app.route('/intake', methods=['GET'])
def intake():
    company = get_current_company()
    if not company:
        return redirect(url_for('workspace'))
    return render_template('intake.html', form_data=company)


@app.route('/intake', methods=['POST'])
def intake_submit():
    company = get_current_company()
    if not company:
        return redirect(url_for('workspace'))
        
    available_data = request.form.getlist('available_data')
    customer_acquisition = request.form.getlist('customer_acquisition')
    customer_acquisition_text = request.form.get('customer_acquisition_text', '').strip()
    if customer_acquisition_text:
        customer_acquisition.append(customer_acquisition_text)

    form_data = {
        "company_name":       request.form.get('business_name', company.get('company_name', '')).strip(),
        "industry":            request.form.get('industry', company.get('industry', '')).strip(),
        "products_services":   request.form.get('products_services', '').strip(),
        "ideal_customer":      request.form.get('ideal_customer', '').strip(),
        "revenue_range":       request.form.get('revenue_range', company.get('revenue_range', '')).strip(),
        "revenue_status":      request.form.get('revenue_status', 'Stable'),
        "biggest_problem":     request.form.get('biggest_problem', ''),
        "available_data":      available_data,
        "customer_acquisition": customer_acquisition,
        "recent_change":       request.form.get('recent_change', '').strip(),
        "decision_needed":     request.form.get('decision_needed', '').strip(),
        "success_outcome":     request.form.get('success_outcome', '').strip(),
    }
    
    update_company(company['id'], form_data)

    if 'company_file' in request.files:
        file = request.files['company_file']
        if file and file.filename:
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            parsed_json = parse_uploaded_file(filepath)
            save_company_data(company['id'], filename, filepath, parsed_json)

    # Invalidate stale derived analysis immediately on new upload / intake
    invalidate_company_context(company['id'])
    
    # Re-initialize fresh investigation state
    context = get_canonical_business_context(company['id'], force_refresh=True)
    inv = {
        "behavioral_signals": context.get("behavioral_signals", {}),
        "answers": [],
        "hypotheses": context.get("root_causes", []),
        "diagnosis": context.get("rctmd_diagnosis", {}),
        "risk": context.get("risk_analysis", {}),
        "recommendation": context.get("decisions", {}),
        "phase": "investigation",
        "questions": []
    }
    save_investigation(company['id'], inv)

    return redirect(url_for('investigate'))


# ─────────────────────────────────────────────
#  BUSINESS ASSISTANT CHAT API
# ─────────────────────────────────────────────

@app.route('/api/chat', methods=['POST'])
def api_chat():
    """Grounded Chatbot API endpoint strictly scoped to current authorized company."""
    company = get_current_company()
    if not company:
        return {"error": "Company authorization missing"}, 401
        
    data = request.get_json(silent=True) or {}
    question = data.get('question', '').strip()
    if not question:
        return {"error": "Question is required"}, 400
        
    user_id = session.get('user_id')
    response = ask_business_assistant(company['id'], question, user_id=user_id)
    return {
        "success": True,
        "answer": response.get("answer"),
        "sources": response.get("sources", []),
        "intent": response.get("intent"),
        "data_status": response.get("data_status")
    }

@app.route('/api/chat/history', methods=['GET'])
def api_chat_history():
    """Retrieves conversation history scoped strictly to the current active company."""
    company = get_current_company()
    if not company:
        return {"error": "Company authorization missing"}, 401
        
    messages = get_chat_messages(company['id'], limit=50)
    return {"success": True, "messages": messages}

@app.route('/api/chat/clear', methods=['POST'])
def api_chat_clear():
    """Clears conversation history for the current active company."""
    company = get_current_company()
    if not company:
        return {"error": "Company authorization missing"}, 401
        
    clear_chat_messages(company['id'])
    return {"success": True}

@app.route('/api/business_context', methods=['GET'])
def api_business_context():
    """Returns canonical business context JSON for current company."""
    company = get_current_company()
    if not company:
        return {"error": "Company authorization missing"}, 401
        
    context = get_canonical_business_context(company['id'])
    return {"success": True, "context": context}


# ─────────────────────────────────────────────
#  AI INVESTIGATION WORKSPACE
# ─────────────────────────────────────────────

@app.route('/investigate', methods=['GET'])
def investigate():
    company = get_current_company()
    if not company:
        return redirect(url_for('workspace'))
        
    parsed_file = get_current_company_data(company['id']) or {}
    context = get_canonical_business_context(company['id'])
    
    # Initialize investigation state if missing
    investigation = get_investigation(company['id'])
    if not investigation:
        investigation = {
            "behavioral_signals": context.get("behavioral_signals", {}),
            "answers": [],
            "hypotheses": context.get("root_causes", []),
            "diagnosis": context.get("rctmd_diagnosis", {}),
            "risk": context.get("risk_analysis", {}),
            "recommendation": context.get("decisions", {}),
            "phase": "investigation",
            "questions": []
        }
    
    # Generate initial question if none exists and we are in investigation phase
    if not investigation.get('questions') and investigation.get('phase') == 'investigation':
        kb = get_current_company_kb(company, parsed_file)
        followup_data = generate_dynamic_followup(kb, [], investigation.get('behavioral_signals'))
        
        if followup_data.get('confidence_score', 0) >= 90 or not followup_data.get('next_question'):
            investigation['phase'] = 'root_cause'
            results = _canonical_diagnosis(company['id'])
            investigation['diagnosis'] = results
            save_diagnosis(company['id'], results)
            investigation['risk'] = context.get("risk_analysis") or analyze_risks(kb, investigation.get('behavioral_signals'))
        else:
            investigation['questions'] = [followup_data]
            
        save_investigation(company['id'], investigation)

    # Keep the investigation view in step with the rest of the product
    # (also repairs records saved before scoring was unified).
    if investigation.get('phase') == 'root_cause':
        investigation['diagnosis'] = _canonical_diagnosis(company['id'])

    return render_template('investigate.html', investigation=investigation, parsed_file=parsed_file, kb_dict={'business_profile': company}, current_stage='investigate')

@app.route('/api/investigate/answer', methods=['POST'])
def api_investigate_answer():
    answer_text = request.json.get('answer')
    
    company = get_current_company()
    if not company:
        return {"error": "Company context missing"}, 400
        
    parsed_file = get_current_company_data(company['id'])
    kb = get_current_company_kb(company, parsed_file)
    investigation = get_investigation(company['id'])
    
    if not kb or not investigation:
        return {"error": "Investigation missing"}, 400
    
    # Record answer
    last_q = "Founder Input"
    if investigation.get('questions') and len(investigation['questions']) > 0:
        last_q = investigation['questions'][-1].get('next_question', {}).get('question', 'Founder Input')
    investigation.setdefault('answers', []).append({"q": last_q, "a": answer_text})
    
    # Evaluate next step
    followup_data = generate_dynamic_followup(kb, investigation['answers'], investigation.get('behavioral_signals'))
    
    if followup_data.get('confidence_score', 0) >= 90 or not followup_data.get('next_question'):
        investigation['phase'] = 'root_cause'
        
        results = _canonical_diagnosis(company['id'])
        investigation['diagnosis'] = results
        save_diagnosis(company['id'], results)
        
        investigation['risk'] = analyze_risks(kb, investigation.get('behavioral_signals'))
    else:
        investigation['questions'].append(followup_data)
        
    save_investigation(company['id'], investigation)
    
    return investigation

@app.route('/api/investigate/simulate', methods=['POST'])
def api_investigate_simulate():
    scenario_id = request.json.get('scenario')
    value_pct = request.json.get('value', 10)
    
    company = get_current_company()
    if not company:
        return {"error": "Company context missing"}, 400
        
    parsed_file = get_current_company_data(company['id']) or {}
    investigation = get_investigation(company['id']) or {}
    
    results = investigation.get('diagnosis', {})
    
    sim_result = simulate_scenario(scenario_id, parsed_file, results, company)
    return sim_result

# ─────────────────────────────────────────────
#  DYNAMIC FOLLOW-UP QUESTIONS
# ─────────────────────────────────────────────

@app.route('/followup', methods=['GET', 'POST'])
def followup():
    company = get_current_company()
    if not company: return redirect(url_for('workspace'))
    parsed_file = get_current_company_data(company['id'])
    kb = get_current_company_kb(company, parsed_file)
    
    inv = get_investigation(company['id'])
    if not inv: inv = {"answers": []}
    
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'generate_report':
            return _run_analysis()
            
        q = request.form.get('question')
        a = request.form.get('answer_text')
        if q and a:
            inv.setdefault('answers', []).append({"q": q, "a": a})
            save_investigation(company['id'], inv)
            
    # Generate next question via Gemini
    followup_data = generate_dynamic_followup(kb, inv.get('answers', []))
    
    if followup_data.get('confidence_score', 0) >= 90 or not followup_data.get('next_question'):
        return _run_analysis()
        
    # Build dashboard_data expected by the template
    nq = followup_data.get('next_question', {})
    next_question = {
        'id': 'q' + str(len(inv.get('answers', [])) + 1),
        'text': nq.get('question', ''),
        'why': nq.get('why', ''),
        'type': 'select' if nq.get('options') else 'text',
        'options': nq.get('options', []),
        'target_category': 'Investigation',
        'target_metric': 'Root Cause Analysis',
        'expected_confidence_gain': '+15%'
    } if nq else None

    dashboard_data = {
        'decision_confidence': followup_data.get('confidence_score', 0),
        'evidence_count': len(inv.get('answers', [])) * 2 + 3,
        'questions_asked': len(inv.get('answers', [])),
        'investigation_focus': 'Analyzing primary bottlenecks',
        'investigation_reason': 'Tracing anomalies in KPIs',
        'next_question': next_question,
        'industry': company.get('industry', ''),
        'domain_status': {},
        'active_hypotheses': [],
        'root_cause_chain': [],
        'opportunities': [],
        'evidence_items': [],
        'contradictions': [],
        'behavioral_insights': [],
        'feed': [],
        'hypothesis_count': 0
    }
        
    return render_template('followup.html', dashboard_data=dashboard_data, results=inv.get('diagnosis'))

def _run_analysis():
    company = get_current_company()
    if not company: return redirect(url_for('workspace'))
    parsed_file = get_current_company_data(company['id'])
    kb = get_current_company_kb(company, parsed_file)
    
    inv = get_investigation(company['id'])

    results = _canonical_diagnosis(company['id'])
    save_diagnosis(company['id'], results)
    
    if inv:
        inv['diagnosis'] = results
        inv['phase'] = 'root_cause'
        if not inv.get('risk'):
            inv['risk'] = analyze_risks(kb, inv.get('behavioral_signals'))
        save_investigation(company['id'], inv)
    
    return redirect(url_for('diagnosis'))



@app.route('/diagnosis/load/<version_id>')
def load_version(version_id):
    """Load a specific diagnosis version from SQLite into active investigation."""
    company = get_current_company()
    if not company:
        return redirect(url_for('workspace'))
        
    diagnoses = get_diagnoses(company['id'])
    for d in diagnoses:
        if str(d['id']) == str(version_id):
            res = d['results_json']
            if isinstance(res, str):
                try: res = json.loads(res)
                except Exception: pass
            norm_res = normalize_diagnosis(res)
            
            inv = get_investigation(company['id']) or {}
            inv['diagnosis'] = norm_res
            save_investigation(company['id'], inv)
            flash(f"Loaded diagnosis version {version_id}", "info")
            break
            
    return redirect(url_for('diagnosis'))


@app.route('/compare')
def compare_diagnoses():
    """Route to view side-by-side comparisons."""
    company = get_current_company()
    if not company:
        return redirect(url_for('workspace'))
        
    diagnoses = get_diagnoses(company['id'])
    if len(diagnoses) < 2:
        flash("You need at least two diagnoses to compare.", "warning")
        return redirect(url_for('history'))
        
    # By default compare the last two
    v2 = diagnoses[0]
    v1 = diagnoses[1]
    
    v1_id = request.args.get('v1')
    v2_id = request.args.get('v2')
    
    if v1_id and v2_id:
        v1 = next((d for d in diagnoses if d['id'] == v1_id), v1)
        v2 = next((d for d in diagnoses if d['id'] == v2_id), v2)
        
    return render_template('compare.html', v1=v1, v2=v2, all_diagnoses=diagnoses)




# ─────────────────────────────────────────────
#  DIAGNOSIS
# ─────────────────────────────────────────────

@app.route('/diagnosis')
def diagnosis():
    company = get_current_company()
    if not company:
        return redirect(url_for('workspace'))
        
    context = get_canonical_business_context(company['id'])
    results = normalize_diagnosis(context.get('rctmd_diagnosis', {}))
    
    return render_template('diagnosis.html', results=results, form_data=company, context=context, current_stage='investigate')


# ─────────────────────────────────────────────
#  PRIORITY SCORING TABLE
# ─────────────────────────────────────────────

@app.route('/priority')
def priority():
    company = get_current_company()
    if not company:
        return redirect(url_for('workspace'))
        
    context = get_canonical_business_context(company['id'])
    results = normalize_diagnosis(context.get('rctmd_diagnosis', {}))
    
    return render_template('priority.html', results=results, form_data=company, context=context, current_stage='priority')


# ─────────────────────────────────────────────
#  MONDAY ACTION PLAN
# ─────────────────────────────────────────────

@app.route('/monday')
def monday():
    company = get_current_company()
    if not company:
        return redirect(url_for('workspace'))
        
    context = get_canonical_business_context(company['id'])
    results = normalize_diagnosis(context.get('rctmd_diagnosis', {}))
    parsed_file = get_current_company_data(company['id'])
    
    return render_template('monday.html', results=results, form_data=company, parsed_file=parsed_file, context=context, current_stage='monday')


# ─────────────────────────────────────────────
#  FULL REPORT
# ─────────────────────────────────────────────

@app.route('/report')
def report():
    company = get_current_company()
    if not company:
        return redirect(url_for('workspace'))
        
    context = get_canonical_business_context(company['id'])
    results = normalize_diagnosis(context.get('rctmd_diagnosis', {}))
    inv = get_investigation(company['id']) or {}
    
    comp_results = get_competitor_analysis(company['id'])
    comp_result = comp_results[0]['results_json'] if comp_results else None
    if comp_result and isinstance(comp_result, str):
        try: comp_result = json.loads(comp_result)
        except Exception: pass
        
    bi_searches = get_bi_searches(company['id'])
    bi_result = bi_searches[0]['results_json'] if bi_searches else None
    if bi_result and isinstance(bi_result, str):
        try: bi_result = json.loads(bi_result)
        except Exception: pass
        
    now = datetime.now().strftime("%d %B %Y, %I:%M %p")
    parsed_file = get_current_company_data(company['id'])
    return render_template('report.html', 
        results=results, 
        form_data=company, 
        bi_result=bi_result,
        comp_result=comp_result,
        now=now,
        parsed_file=parsed_file,
        current_stage='report',
        investigation=inv,
        context=context
    )

# ─────────────────────────────────────────────
#  SETTINGS
# ─────────────────────────────────────────────

@app.route('/settings', methods=['GET', 'POST'])
def settings():
    if request.method == 'POST':
        flash('Settings updated successfully.', 'success')
        return redirect(url_for('settings'))
    
    company = get_current_company()
    return render_template('settings.html', company=company)


# ─────────────────────────────────────────────
#  RESET
# ─────────────────────────────────────────────

@app.route('/reset')
def reset():
    session.clear()
    return redirect(url_for('landing'))


# ─────────────────────────────────────────────
#  PREDICTION ENGINE
# ─────────────────────────────────────────────

@app.route('/predict', methods=['GET', 'POST'])
def predict():
    company = get_current_company()
    if not company: return redirect(url_for('workspace'))
    parsed_file = get_current_company_data(company['id'])
    kb = get_current_company_kb(company, parsed_file)
    
    prediction_type = request.form.get('prediction_type') if request.method == 'POST' else None
    pred = None
    
    if prediction_type and prediction_type in PREDICTION_TYPES:
        pred = generate_predictions(prediction_type, kb)
        save_prediction(company['id'], prediction_type, pred)

    return render_template('predict.html', pred=pred, prediction_types=PREDICTION_TYPES, selected_type=prediction_type)




# ─────────────────────────────────────────────
#  COMPETITOR INTELLIGENCE
# ─────────────────────────────────────────────

@app.route('/competitor', methods=['GET', 'POST'])
def competitor():
    company = get_current_company()
    if not company: return redirect(url_for('workspace'))
    parsed_file = get_current_company_data(company['id'])
    kb = get_current_company_kb(company, parsed_file)
    
    comp_results = get_competitor_analysis(company['id'])
    comp_result = comp_results[0]['results_json'] if comp_results else None
    if comp_result and isinstance(comp_result, str): comp_result = json.loads(comp_result)
    
    if request.method == 'POST':
        comp_name = request.form.get('competitor_name', '').strip()
        comp_url = request.form.get('competitor_website', '').strip()
        
        result = generate_competitor_analysis(comp_name, comp_url, kb)
        if result.get('success'):
            comp_result = result
            save_competitor_analysis(company['id'], comp_name, comp_url, result)
                
    return render_template('competitor.html', comp_result=comp_result)




# ─────────────────────────────────────────────
#  BUSINESS INTELLIGENCE
# ─────────────────────────────────────────────

@app.route('/bi', methods=['GET', 'POST'])
def bi():
    company = get_current_company()
    if not company: return redirect(url_for('workspace'))
    parsed_file = get_current_company_data(company['id'])
    kb = get_current_company_kb(company, parsed_file)
    
    bi_searches = get_bi_searches(company['id'])
    bi_result = bi_searches[0]['results_json'] if bi_searches else None
    if bi_result and isinstance(bi_result, str): bi_result = json.loads(bi_result)
    
    if request.method == 'POST':
        problem = request.form.get('business_problem', '').strip()
        industry = request.form.get('industry', '').strip()
        size = request.form.get('company_size', '').strip()
        
        result = search_business_intelligence(problem, industry, size, kb)
        if result.get('success'):
            bi_result = result
            save_bi_search(company['id'], problem, result)
                
    return render_template('bi.html', bi_result=bi_result, form_data=company)




# ────────────────────────────────
#  DECISION SIMULATION
# ────────────────────────────────

@app.route('/simulate', methods=['GET', 'POST'])
def simulate():
    company = get_current_company()
    if not company: return redirect(url_for('workspace'))
    parsed_file = get_current_company_data(company['id'])
    context = get_canonical_business_context(company['id'])
    results = normalize_diagnosis(context.get('rctmd_diagnosis', {}))

    sim_result = None
    scenario_key = None
    if request.method == 'POST':
        scenario_key = request.form.get('scenario_key', '')
        if scenario_key and scenario_key in SCENARIOS:
            sim_result = simulate_scenario(scenario_key, parsed_file, results, company)
    elif context.get('simulations'):
        # Pre-select first simulation as baseline
        scenario_key = list(context['simulations'].keys())[0] if context['simulations'] else None
        if scenario_key:
            sim_result = context['simulations'][scenario_key]

    return render_template(
        'simulate.html',
        scenarios=SCENARIOS,
        results=results,
        sim_result=sim_result,
        selected_scenario=scenario_key,
        parsed_file=parsed_file,
        context=context,
        current_stage='simulate'
    )


# ─────────────────────────────────────────────
#  DECISION RECOMMENDATION MOMENT
# ─────────────────────────────────────────────

@app.route('/decision', methods=['GET'])
def decision():
    company = get_current_company()
    if not company:
        return redirect(url_for('workspace'))
        
    parsed_file = get_current_company_data(company['id']) or {}
    context = get_canonical_business_context(company['id'])
    results = normalize_diagnosis(context.get('rctmd_diagnosis', {}))
    risk_result = context.get('risk_analysis', {})
    decision_rec = context.get('decisions', {})
        
    return render_template(
        'decision.html',
        decision_rec=decision_rec,
        results=results,
        risk_result=risk_result,
        parsed_file=parsed_file,
        context=context,
        current_stage='decision'
    )


# ─────────────────────────────────────────────
#  RISK ANALYSIS
# ─────────────────────────────────────────────

@app.route('/risk', methods=['GET'])
def risk():
    company = get_current_company()
    if not company: return redirect(url_for('workspace'))
    
    context = get_canonical_business_context(company['id'])
    risk_result = context.get('risk_analysis', {})
    parsed_file = get_current_company_data(company['id'])
    
    return render_template('risk.html', risk_result=risk_result, parsed_file=parsed_file, context=context, current_stage='risk')

@app.route('/demo')
def demo():
    """
    Load the demo workspace (Verma Auto Parts).
    All demo data is isolated in engine/demo_data.py.
    """
    # Clear previous session data first
    for key in ['results', 'form_data', 'followup_data', 'parsed_file', 'company', 'is_demo', 'current_company_id']:
        session.pop(key, None)

    # Load demo data from isolated module
    load_demo_session(session)

    # Ensure demo user exists in database
    user_id = session.get('user_id')
    if not user_id:
        u_res = create_user("demo@decisio.ai", "demo123456", "Demo Founder")
        if u_res.get('success'):
            user_id = u_res['user_id']
        else:
            auth_res = authenticate_user("demo@decisio.ai", "demo123456")
            if auth_res.get('success'):
                user_id = auth_res['user_id']
            else:
                user_id = "demo-user-id"
        session['user_id'] = user_id
        session['user_name'] = "Demo Founder"
        session['user_email'] = "demo@decisio.ai"

    # Ensure demo company exists in database
    form_data = session.get('form_data', {})
    parsed_file = session.get('parsed_file', {})
    followup_data = session.get('followup_data', {})

    demo_company_data = {
        'company_name': form_data.get('business_name', 'Verma Auto Parts Pvt. Ltd.'),
        'industry': form_data.get('industry', 'Manufacturing (Auto Components)'),
        'revenue_range': form_data.get('revenue_range', '₹5 Cr – ₹10 Cr'),
        'team_size': form_data.get('team_size', '38 employees'),
        'country': 'India',
        'business_type': 'B2B',
        'business_age': '6–10 years',
        'goals': 'Improve profitability & pricing power'
    }

    c_res = save_company(user_id, demo_company_data)
    company_id = c_res.get('company_id') if c_res.get('success') else None
    if company_id:
        session['current_company_id'] = company_id
        # Save demo parsed file
        save_company_data(company_id, parsed_file.get('filename', 'verma_auto_financials_2024.xlsx'), '', parsed_file)
        
        # Run analysis on the demo data
        try:
            kb = CompanyKnowledgeBase(form_data, parsed_file.get('summary', {}))
            signals = extract_behavioral_signals(parsed_file)
            
            invalidate_company_context(company_id)
            results = _canonical_diagnosis(company_id, force_refresh=True)
            session['results'] = results
            
            risk_result = analyze_risks(kb, signals)
            
            investigation = {
                "behavioral_signals": signals,
                "answers": [{"q": k.replace('_', ' ').capitalize(), "a": v} for k, v in followup_data.items()],
                "hypotheses": [],
                "diagnosis": results,
                "risk": risk_result,
                "recommendation": {},
                "phase": "root_cause",
                "questions": []
            }
            save_investigation(company_id, investigation)
            save_diagnosis(company_id, results)
            
            flash('Demo workspace loaded — Verma Auto Parts Pvt. Ltd. (₹8 Cr Manufacturing)', 'info')
        except Exception as e:
            flash(f'Demo analysis error: {e}', 'error')

    return redirect(url_for('dashboard'))


# ─────────────────────────────────────────────
#  DIAGNOSIS HISTORY
# ─────────────────────────────────────────────

@app.route('/history')
def history():
    """
    Show diagnosis history supporting unlimited versions.
    """
    company = get_current_company()
    if not company: return redirect(url_for('workspace'))
    
    diagnoses = get_diagnoses(company['id'])
    
    history_list = []
    for d in diagnoses:
        res = d['results_json']
        if isinstance(res, str): res = json.loads(res)
        
        history_list.append({
            'id': d['id'],
            'date': d['created_at'],
            'company': company.get('company_name', 'Unknown'),
            'top_area': res.get('top_area', 'Unknown'),
            'confidence': res.get('confidence', {}).get('score', 0) if isinstance(res.get('confidence'), dict) else res.get('confidence', 0),
            'score': res.get('scores', {}).get(res.get('top_area', ''), {}).get('priority_score', 0),
            'is_current': False,
        })

    return render_template('history.html', history=history_list, company=company)


# ─────────────────────────────────────────────
#  MARKDOWN EXPORT
# ─────────────────────────────────────────────

@app.route('/export/markdown')
def export_markdown():
    """Generate and download a Markdown report."""
    from flask import Response

    company = get_current_company()
    if not company: return redirect(url_for('workspace'))
    
    results = _canonical_diagnosis(company['id'])
    if not results or not results.get('scores'):
        flash('Run a diagnosis before exporting a report.', 'warning')
        return redirect(url_for('dashboard'))

    now = datetime.now().strftime('%d %B %Y %H:%M')
    company_name = company.get('company_name', 'Unknown Company')
    top = results.get('top_area', 'Unknown')
    conf_raw = results.get('confidence', 0)
    conf = conf_raw.get('score', 0) if isinstance(conf_raw, dict) else (conf_raw or 0)

    lines = [
        f'# Business Diagnosis Report — {company_name}',
        f'',
        f'**Generated:** {now}',
        f'**Platform:** Decisio',
        f'**Confidence Score:** {conf}/100',
        f'**Primary Bottleneck:** {top}',
        f'',
        f'---',
        f'',
        f'## Executive Summary',
        f'',
        str(results.get('executive_summary', 'No summary available.')),
        f'',
        f'---',
        f'',
        f'## RCTMD Diagnosis',
        f'',
    ]

    for area, score in (results.get('scores') or {}).items():
        ps = score.get('priority_score', 0)
        diag = score.get('diagnosis', 'No diagnosis available.')
        lines += [
            f'### {area} (Score: {ps}/20)',
            f'',
            f'{diag}',
            f'',
        ]

    lines += [
        f'---',
        f'',
        f'## PRICE Priority Ranking',
        f'',
        f'| Rank | Area | Score | Severity |',
        f'|------|------|-------|----------|',
    ]

    for i, (area, score) in enumerate((results.get('ranked') or []), 1):
        ps  = score.get('priority_score', 0)
        sev = 'Critical' if ps >= 16 else 'High' if ps >= 12 else 'Medium' if ps >= 8 else 'Low'
        lines.append(f'| #{i} | {area} | {ps}/20 | {sev} |')

    lines += [
        f'',
        f'---',
        f'',
        f'## Monday Action Plan',
        f'',
    ]

    for i, action in enumerate((results.get('monday_plan') or []), 1):
        task  = action.get('task', '')
        time  = action.get('time', '')
        owner = action.get('owner', '')
        lines.append(f'{i}. **{task}** — {time} ({owner})')

    md_content = '\n'.join(lines)

    filename = f"decisio_{company_name.lower().replace(' ', '_')}.md"
    return Response(
        md_content,
        mimetype='text/markdown',
        headers={'Content-Disposition': f'attachment; filename="{filename}"'}
    )


# ─────────────────────────────────────────────
#  RUN
# ─────────────────────────────────────────────

if __name__ == '__main__':
    app.run(
        host=os.environ.get('DECISIO_HOST', '127.0.0.1'),
        port=int(os.environ.get('DECISIO_PORT', '5000')),
        debug=os.environ.get('DECISIO_DEBUG', '').lower() in ('1', 'true', 'yes'),
    )
