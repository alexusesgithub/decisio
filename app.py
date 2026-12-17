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
from datetime import datetime, timezone
from werkzeug.utils import secure_filename
import sys
import os
import json
import re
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

@app.template_filter('nice_date')
def nice_date(value):
    """Format a stored UTC timestamp as local time, e.g. '17 Dec 2026, 13:50'."""
    try:
        dt = datetime.strptime(str(value)[:19], '%Y-%m-%d %H:%M:%S').replace(tzinfo=timezone.utc)
        return dt.astimezone().strftime('%d %b %Y, %H:%M')
    except (ValueError, TypeError):
        return str(value or '')


def _load_snapshots(company_id):
    """
    Saved diagnosis versions, oldest first, each numbered ('v1', 'v2', ...) with
    its normalised results and the score change against the previous version.
    """
    snapshots = []
    for row in reversed(get_diagnoses(company_id)):
        res = row['results_json']
        if isinstance(res, str):
            try:
                res = json.loads(res)
            except ValueError:
                continue
        res = normalize_diagnosis(res)
        top = res.get('top_area', 'Unknown')
        snapshots.append({
            'id': row['id'],
            'number': len(snapshots) + 1,
            'date': row['created_at'],
            'results': res,
            'top_area': top,
            'score': res.get('scores', {}).get(top, {}).get('priority_score', 0),
            'confidence': res.get('confidence', 0) if not isinstance(res.get('confidence'), dict) else res['confidence'].get('score', 0),
        })
    for prev, cur in zip(snapshots, snapshots[1:]):
        cur['prev_id'] = prev['id']
        cur['changed_bottleneck'] = cur['top_area'] != prev['top_area']
    return snapshots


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

    upload = request.files.get('company_file')
    if upload and upload.filename:
        if not allowed_file(upload.filename):
            flash('That file type is not supported. Upload a .csv or .xlsx file.', 'error')
            return redirect(url_for('intake'))
        filename = secure_filename(upload.filename) or 'upload.csv'
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], f"{company['id'][:8]}_{filename}")
        upload.save(filepath)
        parsed = parse_uploaded_file(filepath)
        if not parsed.get('success'):
            flash(f"We couldn't read that file: {parsed.get('error') or 'unknown error'}", 'error')
            return redirect(url_for('intake'))
        if not any(k != 'other' for k in (parsed.get('metrics') or {})):
            flash("The file was read, but no revenue, cost or customer columns were found. "
                  "Check the column headers against the template, or continue with the questionnaire alone.", 'warning')
        save_company_data(company['id'], filename, filepath, parsed)

    # New data or answers make any derived analysis stale: rebuild, then start a fresh interview.
    invalidate_company_context(company['id'])
    context = get_canonical_business_context(company['id'], force_refresh=True)
    save_investigation(company['id'], _new_investigation(context))
    invalidate_company_context(company['id'])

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

def _new_investigation(context):
    return {
        "behavioral_signals": context.get("behavioral_signals", {}),
        "answers": [],
        "phase": "investigation",
        "questions": [],
    }


def _finish_investigation(company_id, investigation, context):
    """Close the interview: freeze the diagnosis (now including the answers) as a history version."""
    results = _canonical_diagnosis(company_id)
    investigation['phase'] = 'root_cause'
    investigation['diagnosis'] = results
    investigation['risk'] = context.get('risk_analysis', {})
    investigation['recommendation'] = context.get('decisions', {})
    latest = get_diagnoses(company_id)[:1]
    if not latest or normalize_diagnosis(json.loads(latest[0]['results_json']) if isinstance(latest[0]['results_json'], str) else latest[0]['results_json']) != results:
        save_diagnosis(company_id, results)


@app.route('/investigate', methods=['GET'])
def investigate():
    company = get_current_company()
    if not company:
        return redirect(url_for('workspace'))

    parsed_file = get_current_company_data(company['id']) or {}
    context = get_canonical_business_context(company['id'])
    investigation = get_investigation(company['id']) or _new_investigation(context)

    if investigation.get('phase') == 'investigation' and not investigation.get('questions'):
        step = generate_dynamic_followup(past_qa=investigation.get('answers', []), context=context)
        if step.get('next_question'):
            investigation['questions'] = [step]
        else:
            _finish_investigation(company['id'], investigation, context)
        save_investigation(company['id'], investigation)

    # Always show the live diagnosis so this page matches every other page.
    investigation['diagnosis'] = _canonical_diagnosis(company['id'])

    return render_template('investigate.html', investigation=investigation, parsed_file=parsed_file,
                           context=context, current_stage='investigate')


@app.route('/api/investigate/answer', methods=['POST'])
def api_investigate_answer():
    data = request.get_json(silent=True) or {}
    answer_text = str(data.get('answer', '')).strip()[:1000]
    if not answer_text:
        return {"error": "An answer is required."}, 400

    company = get_current_company()
    if not company:
        return {"error": "Company context missing"}, 400

    context = get_canonical_business_context(company['id'])
    investigation = get_investigation(company['id']) or _new_investigation(context)
    if investigation.get('phase') != 'investigation':
        return {"error": "This investigation is already complete.", "phase": investigation.get('phase')}, 409

    pending = (investigation.get('questions') or [{}])[-1].get('next_question') or {}
    investigation.setdefault('answers', []).append({
        "q": pending.get('question', 'Founder input'),
        "a": answer_text,
        "qid": pending.get('qid'),
        "dimension": pending.get('dimension'),
    })
    save_investigation(company['id'], investigation)

    # The answer changes the diagnosis, so rebuild the context before choosing what to ask next.
    invalidate_company_context(company['id'])
    context = get_canonical_business_context(company['id'], force_refresh=True)

    step = generate_dynamic_followup(past_qa=investigation['answers'], context=context)
    if step.get('next_question'):
        investigation.setdefault('questions', []).append(step)
    else:
        _finish_investigation(company['id'], investigation, context)
    save_investigation(company['id'], investigation)

    return {
        "success": True,
        "phase": investigation['phase'],
        "answers": len(investigation['answers']),
        "next_question": step.get('next_question'),
        "top_area": context.get('rctmd_diagnosis', {}).get('top_area'),
    }


@app.route('/api/investigate/restart', methods=['POST'])
def api_investigate_restart():
    """Start the founder interview again (answers are discarded; history versions are kept)."""
    company = get_current_company()
    if not company:
        return {"error": "Company context missing"}, 400
    context = get_canonical_business_context(company['id'])
    save_investigation(company['id'], _new_investigation(context))
    invalidate_company_context(company['id'])
    return {"success": True}


@app.route('/api/investigate/simulate', methods=['POST'])
def api_investigate_simulate():
    data = request.get_json(silent=True) or {}
    scenario_id = data.get('scenario')
    if scenario_id not in SCENARIOS:
        return {"error": f"Unknown scenario: {scenario_id}"}, 400

    company = get_current_company()
    if not company:
        return {"error": "Company context missing"}, 400

    parsed_file = get_current_company_data(company['id']) or {}
    return simulate_scenario(scenario_id, business_data=company,
                             results=_canonical_diagnosis(company['id']), parsed_file=parsed_file)


@app.route('/followup', methods=['GET', 'POST'])
def followup():
    """Legacy URL: the founder interview now lives on the investigation page."""
    return redirect(url_for('investigate'))


@app.route('/diagnosis/load/<version_id>')
def load_version(version_id):
    """Old links: versions are read-only snapshots, so send people to the comparison view."""
    return redirect(url_for('compare_diagnoses', v2=version_id))


@app.route('/compare')
def compare_diagnoses():
    """Side-by-side comparison of two saved diagnosis versions (defaults to the latest two)."""
    company = get_current_company()
    if not company:
        return redirect(url_for('workspace'))

    snapshots = _load_snapshots(company['id'])
    if len(snapshots) < 2:
        flash('Run at least two investigations to compare versions.', 'warning')
        return redirect(url_for('history'))

    by_id = {sn['id']: sn for sn in snapshots}
    v2 = by_id.get(request.args.get('v2')) or snapshots[-1]
    v1 = by_id.get(request.args.get('v1'))
    if v1 is None or v1['id'] == v2['id']:
        earlier = [sn for sn in snapshots if sn['number'] < v2['number']]
        v1 = earlier[-1] if earlier else next(sn for sn in snapshots if sn['id'] != v2['id'])
    # Always show the older version on the left.
    if v1['number'] > v2['number']:
        v1, v2 = v2, v1

    return render_template('compare.html', v1=v1, v2=v2, snapshots=snapshots, current_stage='history')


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
            sim_result = simulate_scenario(scenario_key, business_data=company, results=results, parsed_file=parsed_file)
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
        
        # Intake answers the scoring reads (same fields the intake form saves).
        update_company(company_id, {
            "products_services": "Precision auto components (CNC machined parts) for Tier-1 OEMs",
            "ideal_customer": "Tier-1 automotive OEMs and assemblers",
            "revenue_status": form_data.get('revenue_status', 'Declining'),
            "biggest_problem": form_data.get('biggest_challenge', ''),
            "recent_change": form_data.get('market_change', ''),
            "decision_needed": form_data.get('decision_block', ''),
            "success_outcome": "Stabilise revenue and restore margin above 18%",
        })

        # The three founder answers that complete the demo interview.
        demo_answers = [
            ("Are existing customers ordering less frequently or cancelling?", "customer_concentration", "q_churn_rate", "Market"),
            ("Is your business generating positive cash flow right now?", "cash_position", "q_cashflow", "Cost"),
            ("What is the one decision you have been avoiding making?", "founder_decision", "q_decision_paralysis", "Decision"),
        ]
        answers = [{"q": q, "a": followup_data[key], "qid": qid, "dimension": dim}
                   for q, key, qid, dim in demo_answers if key in followup_data]

        try:
            signals = extract_behavioral_signals(parsed_file)
            investigation = {
                "behavioral_signals": signals,
                "answers": answers,
                "phase": "investigation",
                "questions": [],
            }
            save_investigation(company_id, investigation)
            invalidate_company_context(company_id)
            context = get_canonical_business_context(company_id, force_refresh=True)
            _finish_investigation(company_id, investigation, context)
            save_investigation(company_id, investigation)
            session['results'] = investigation['diagnosis']
            flash('Demo workspace loaded: Verma Auto Parts Pvt. Ltd. (₹8 Cr manufacturer)', 'info')
        except Exception as e:
            app.logger.exception("Demo analysis failed")
            flash(f'Demo analysis error: {e}', 'error')

    return redirect(url_for('dashboard'))


# ─────────────────────────────────────────────
#  DIAGNOSIS HISTORY
# ─────────────────────────────────────────────

@app.route('/history')
def history():
    """Every saved diagnosis version for the company, newest first."""
    company = get_current_company()
    if not company:
        return redirect(url_for('workspace'))
    snapshots = list(reversed(_load_snapshots(company['id'])))
    return render_template('history.html', history=snapshots, company=company, current_stage='history')


# ─────────────────────────────────────────────
#  MARKDOWN EXPORT
# ─────────────────────────────────────────────

@app.route('/export/markdown')
def export_markdown():
    """Download the full decision report as Markdown."""
    from flask import Response

    company = get_current_company()
    if not company:
        return redirect(url_for('workspace'))

    context = get_canonical_business_context(company['id'])
    results = _canonical_diagnosis(company['id'])
    if not results or not results.get('scores'):
        flash('Run a diagnosis before exporting a report.', 'warning')
        return redirect(url_for('dashboard'))

    name = company.get('company_name') or 'Company'
    conf = results.get('confidence', 0)
    conf = conf.get('score', 0) if isinstance(conf, dict) else conf
    decision = context.get('decisions') or {}
    plan = results.get('action_plan') or {}
    risks = (context.get('risk_analysis') or {}).get('risks') or []

    L = [
        f'# Decision report: {name}', '',
        f"*Generated {datetime.now().strftime('%d %B %Y, %H:%M')} by Decisio*", '',
        f"**Primary bottleneck:** {results.get('top_area')}  ",
        f'**Confidence:** {conf}%', '',
        '## Executive summary', '', results.get('executive_summary') or '', '',
        '## RCTMD diagnosis', '',
        '| Area | PRICE score | Finding |', '|---|---|---|',
    ]
    for area, sc in (results.get('ranked') or []):
        L.append(f"| {area} | {sc.get('priority_score', 0)}/20 | {str(sc.get('diagnosis', '')).replace('|', '/')} |")
    L += ['', '### Evidence', '']
    for area, sc in (results.get('ranked') or [])[:3]:
        L.append(f'**{area}**')
        L += [f'- {e}' for e in sc.get('evidence', [])]
        L.append('')

    if risks:
        L += ['## Risks', '']
        for r in risks:
            L.append(f"- **{r.get('category')}** (severity {r.get('severity')}/10): {r.get('impact')} *Mitigation:* {r.get('mitigation')}")
        L.append('')

    if decision.get('title'):
        L += ['## Recommended decision', '', f"**{decision['title']}**", '', decision.get('why', ''), '',
              f"- **Expected impact:** {decision.get('expected_impact', '')}",
              f"- **Main risk:** {decision.get('main_risk', '')}",
              f"- **If you do nothing:** {decision.get('do_nothing', '')}",
              f"- **If you act:** {decision.get('do_act', '')}", '']

    def section(title, items, when_key):
        if not items:
            return
        L.extend([f'### {title}', ''])
        for n, it in enumerate(items, 1):
            when = it.get(when_key) or ''
            L.append(f"{n}. **{it.get('action')}**" + (f' ({when})' if when else ''))
            if it.get('reason'):
                L.append(f"   - Why: {it['reason']}")
            if it.get('expected_outcome'):
                L.append(f"   - Outcome: {it['expected_outcome']}")
        L.append('')

    L += ['## Action plan', '']
    section('Monday', plan.get('monday_plan'), 'time')
    section('Next two weeks', plan.get('weekly_plan'), 'week')
    section('This quarter', plan.get('quarterly_plan'), 'quarter')
    if results.get('what_not_todo'):
        L += ['### What not to do', ''] + [f'- {w}' for w in results['what_not_todo']] + ['']

    slug = re.sub(r'[^a-z0-9]+', '_', name.lower()).strip('_') or 'company'
    return Response('\n'.join(L), mimetype='text/markdown',
                    headers={'Content-Disposition': f'attachment; filename="decisio_{slug}.md"'})


# ─────────────────────────────────────────────
#  ERROR PAGES
# ─────────────────────────────────────────────

def _wants_json():
    return request.path.startswith('/api/')


@app.errorhandler(404)
def not_found(_):
    if _wants_json():
        return {"error": "Not found"}, 404
    return render_template('error.html', code=404, title="Page not found",
                           message="That page doesn't exist. It may have moved, or the link is wrong."), 404


@app.errorhandler(413)
def too_large(_):
    limit_mb = app.config['MAX_CONTENT_LENGTH'] // (1024 * 1024)
    if _wants_json():
        return {"error": f"File too large (limit {limit_mb} MB)"}, 413
    flash(f'That file is too large. The limit is {limit_mb} MB.', 'error')
    return redirect(url_for('intake'))


@app.errorhandler(500)
def server_error(_):
    if _wants_json():
        return {"error": "Something went wrong on our side."}, 500
    return render_template('error.html', code=500, title="Something went wrong",
                           message="We hit an unexpected problem. Your data is safe. Try again, or go back to the dashboard."), 500


# ─────────────────────────────────────────────
#  RUN
# ─────────────────────────────────────────────

if __name__ == '__main__':
    app.run(
        host=os.environ.get('DECISIO_HOST', '127.0.0.1'),
        port=int(os.environ.get('DECISIO_PORT', '5000')),
        debug=os.environ.get('DECISIO_DEBUG', '').lower() in ('1', 'true', 'yes'),
    )
