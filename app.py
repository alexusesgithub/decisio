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

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'engine'))
from excel_parser import parse_uploaded_file
from knowledge_base import CompanyKnowledgeBase
from followup import generate_dynamic_followup
from scorer import score_business
from competitor_engine import generate_competitor_analysis
from bi_engine import search_business_intelligence
from prediction_engine import generate_predictions, PREDICTION_TYPES
from risk_engine import analyze_risks
from demo_data import load_demo_session
from simulation_engine import SCENARIOS, simulate_scenario

from database import (
    create_user, authenticate_user, save_company, get_company,
    update_company_kpis, save_diagnosis, save_prediction,
    save_competitor_analysis, save_bi_search
)


app = Flask(__name__)

# Secret key needed for Flask sessions
app.secret_key = "decisio-2024-hackathon"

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
#  LANDING PAGE
# ─────────────────────────────────────────────

@app.route('/')
def landing():
    return render_template('landing.html')


# ─────────────────────────────────────────────
#  AUTHENTICATION
# ─────────────────────────────────────────────

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name     = request.form.get('name', '').strip()
        email    = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        if not name or not email or not password:
            return render_template('auth.html', mode='register', error='All fields are required.', success=None)
        if len(password) < 6:
            return render_template('auth.html', mode='register', error='Password must be at least 6 characters.', success=None)
        result = create_user(email, password, name)
        if result['success']:
            session['user_id'] = result['user_id']
            session['user_name'] = name
            session['user_email'] = email
            return redirect(url_for('workspace'))
        return render_template('auth.html', mode='register', error=result['error'], success=None)
    return render_template('auth.html', mode='register', error=None, success=None)


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email    = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        result   = authenticate_user(email, password)
        if result['success']:
            session['user_id']   = result['user_id']
            session['user_name'] = result['name']
            session['user_email'] = email
            # Load saved company if any
            co = get_company(result['user_id'])
            if co:
                session['company'] = co
            return redirect(url_for('dashboard'))
        return render_template('auth.html', mode='login', error=result['error'], success=None)
    return render_template('auth.html', mode='login', error=None, success=None)


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('landing'))


# ─────────────────────────────────────────────
#  COMPANY WORKSPACE
# ─────────────────────────────────────────────

@app.route('/workspace', methods=['GET'])
def workspace():
    existing = session.get('company', {})
    return render_template('workspace.html', data=existing)


@app.route('/workspace/save', methods=['POST'])
def workspace_save():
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
    session['company'] = data
    # Save to DB if logged in
    user_id = session.get('user_id')
    if user_id:
        save_company(user_id, data)
    # Pre-populate intake form_data with workspace data
    existing_form = session.get('form_data', {})
    existing_form.update({
        'business_name':  data['company_name'],
        'industry':       data['industry'],
        'revenue_range':  data['revenue_range'],
    })
    session['form_data'] = existing_form
    return redirect(url_for('intake'))


# ─────────────────────────────────────────────
#  DASHBOARD
# ─────────────────────────────────────────────

@app.route('/dashboard')
def dashboard():
    results   = session.get('results', None)
    form_data = session.get('form_data', {})
    # Guard against old int-confidence sessions
    if results and isinstance(results.get('confidence'), int):
        session.pop('results', None)
        results = None
    return render_template('dashboard.html', results=results, form_data=form_data)


# ─────────────────────────────────────────────
#  INTAKE FORM (10 questions + file upload)
# ─────────────────────────────────────────────

@app.route('/intake', methods=['GET'])
def intake():
    form_data = session.get('form_data', {})
    return render_template('intake.html', form_data=form_data)


@app.route('/intake', methods=['POST'])
def intake_submit():
    available_data = request.form.getlist('available_data')
    ca_text = request.form.get('customer_acquisition_text', '').strip()
    
    form_data = {
        "company_name":       request.form.get('business_name', '').strip(),
        "industry":            request.form.get('industry', '').strip(),
        "products_services":   request.form.get('products_services', '').strip(),
        "ideal_customer":      request.form.get('ideal_customer', '').strip(),
        "revenue_range":       request.form.get('revenue_range', '').strip(),
        "revenue_status":      request.form.get('revenue_status', 'Stable'),
        "biggest_problem":     request.form.get('biggest_problem', ''),
        "available_data":      available_data,
        "recent_change":       request.form.get('recent_change', '').strip(),
        "decision_needed":     request.form.get('decision_needed', '').strip(),
        "success_outcome":     request.form.get('success_outcome', '').strip(),
    }

    if 'company_file' in request.files:
        file = request.files['company_file']
        if file and file.filename:
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            session['parsed_file'] = parse_uploaded_file(filepath)

    session['form_data'] = form_data
    session['past_qa'] = []
    
    # Build initial knowledge base
    kpis = session.get('parsed_file', {}).get('summary', {})
    kb = CompanyKnowledgeBase(form_data, kpis)
    session['kb'] = kb.to_dict()
    
    # Save to supabase if logged in
    user_id = session.get('user_id')
    if user_id:
        res = save_company(user_id, form_data)
        if res.get('success'):
            update_company_kpis(res.get('company_id'), kpis)

    return redirect(url_for('followup'))



# ─────────────────────────────────────────────
#  DYNAMIC FOLLOW-UP QUESTIONS
# ─────────────────────────────────────────────

@app.route('/followup', methods=['GET', 'POST'])
def followup():
    kb_dict = session.get('kb', None)
    if not kb_dict:
        return redirect(url_for('intake'))
        
    kb = CompanyKnowledgeBase(kb_dict['business_profile'], kb_dict['financial_and_operational_kpis'])
    past_qa = session.get('past_qa', [])
    
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'generate_report':
            return _run_analysis()
            
        q = request.form.get('question')
        a = request.form.get('answer_text')
        if q and a:
            past_qa.append({"q": q, "a": a})
            session['past_qa'] = past_qa
            
    # Generate next question via Gemini
    followup_data = generate_dynamic_followup(kb, past_qa)
    
    if followup_data.get('confidence_score', 0) >= 90 or not followup_data.get('next_question'):
        return _run_analysis()
        
    # Build dashboard_data expected by the template
    nq = followup_data.get('next_question', {})
    next_question = {
        'id': 'q' + str(len(past_qa) + 1),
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
        'evidence_count': len(past_qa) * 2 + 3, # arbitrary estimation
        'questions_asked': len(past_qa),
        'investigation_focus': 'Analyzing primary bottlenecks',
        'investigation_reason': 'Tracing anomalies in KPIs',
        'next_question': next_question,
        'industry': kb_dict.get('business_profile', {}).get('industry', ''),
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
        
    return render_template('followup.html', dashboard_data=dashboard_data, results=session.get('results'))

def _run_analysis():
    kb_dict = session.get('kb', {})
    kb = CompanyKnowledgeBase(kb_dict['business_profile'], kb_dict['financial_and_operational_kpis'])
    past_qa = session.get('past_qa', [])
    
    followup_dict = {f"q{i}": {"question": qa["q"], "answer": qa["a"]} for i, qa in enumerate(past_qa)}
    
    results = score_business(kb, followup_dict)
    session['results'] = results
    
    comp_id = session.get('company_id')
    if not comp_id and session.get('user_id'):
        comp_info = get_company(session.get('user_id'))
        comp_id = comp_info.get('id')
    
    if comp_id:
        save_diagnosis(comp_id, results)
        
    # Append to session history for UI
    if 'diagnoses' not in session:
        session['diagnoses'] = []
    
    new_diagnosis = {
        'id': f"V{len(session['diagnoses']) + 1}",
        'date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'results': results,
        'form_data': session.get('form_data', {})
    }
    session['diagnoses'].append(new_diagnosis)
    
    return redirect(url_for('diagnosis'))



@app.route('/diagnosis/load/<version_id>')
def load_version(version_id):
    """Load a specific version into the active session."""
    diagnoses = session.get('diagnoses', [])
    for d in diagnoses:
        if d['id'] == version_id:
            session['results'] = d['results']
            session['form_data'] = d['form_data']
            session['current_version_id'] = d['id']
            break
    return redirect(url_for('diagnosis'))

@app.route('/compare')
def compare_diagnoses():
    """Route to view side-by-side comparisons."""
    diagnoses = session.get('diagnoses', [])
    if len(diagnoses) < 2:
        flash("You need at least two diagnoses to compare.", "warning")
        return redirect(url_for('history'))
        
    # By default compare the last two
    v2 = diagnoses[-1]
    v1 = diagnoses[-2]
    
    # You could also take v1_id and v2_id from request.args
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
    results = session.get('results', None)
    form_data = session.get('form_data', None)

    # Handle legacy sessions where confidence was an int
    if results and isinstance(results.get('confidence'), int):
        session.clear()
        return redirect(url_for('intake'))

    if not results:
        return redirect(url_for('intake'))

    return render_template('diagnosis.html', results=results, form_data=form_data)


# ─────────────────────────────────────────────
#  PRIORITY SCORING TABLE
# ─────────────────────────────────────────────

@app.route('/priority')
def priority():
    results = session.get('results', None)
    form_data = session.get('form_data', None)
    
    if results and isinstance(results.get('confidence'), int):
        session.clear()
        return redirect(url_for('intake'))
        
    if not results:
        return redirect(url_for('intake'))
    return render_template('priority.html', results=results, form_data=form_data)


# ─────────────────────────────────────────────
#  MONDAY ACTION PLAN
# ─────────────────────────────────────────────

@app.route('/monday')
def monday():
    results = session.get('results', None)
    form_data = session.get('form_data', None)
    
    if results and isinstance(results.get('confidence'), int):
        session.clear()
        return redirect(url_for('intake'))
        
    if not results:
        return redirect(url_for('intake'))
    return render_template('monday.html', results=results, form_data=form_data)


# ─────────────────────────────────────────────
#  FULL REPORT
# ─────────────────────────────────────────────

@app.route('/report')
def report():
    results = session.get('results', None)
    form_data = session.get('form_data', None)
    
    if results and isinstance(results.get('confidence'), int):
        session.clear()
        return redirect(url_for('intake'))
        
    if not results:
        return redirect(url_for('intake'))
    
    # Retrieve all sub-module results if available
    comp_result = session.get('comp_result', None)
    bi_result = session.get('bi_result', None)
        
    now = datetime.now().strftime("%d %B %Y, %I:%M %p")
    return render_template('report.html', 
        results=results, 
        form_data=form_data, 
        comp_result=comp_result,
        bi_result=bi_result,
        now=now
    )

# ─────────────────────────────────────────────
#  SETTINGS
# ─────────────────────────────────────────────

@app.route('/settings', methods=['GET', 'POST'])
def settings():
    if request.method == 'POST':
        flash('Settings updated successfully.', 'success')
        return redirect(url_for('settings'))
    
    company = session.get('company', {})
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
    kb_dict = session.get('kb', None)
    if not kb_dict: return redirect(url_for('intake'))
    kb = CompanyKnowledgeBase(kb_dict['business_profile'], kb_dict['financial_and_operational_kpis'])
    
    prediction_type = request.form.get('prediction_type') if request.method == 'POST' else None
    pred = None
    
    if prediction_type and prediction_type in PREDICTION_TYPES:
        pred = generate_predictions(prediction_type, kb)
        
        comp_id = session.get('company_id')
        if comp_id:
            save_prediction(comp_id, prediction_type, pred)

    return render_template('predict.html', pred=pred, prediction_types=PREDICTION_TYPES, selected_type=prediction_type)




# ─────────────────────────────────────────────
#  COMPETITOR INTELLIGENCE
# ─────────────────────────────────────────────

@app.route('/competitor', methods=['GET', 'POST'])
def competitor():
    kb_dict = session.get('kb', None)
    if not kb_dict: return redirect(url_for('intake'))
    kb = CompanyKnowledgeBase(kb_dict['business_profile'], kb_dict['financial_and_operational_kpis'])
    
    comp_result = session.get('comp_result', None)
    
    if request.method == 'POST':
        comp_name = request.form.get('competitor_name', '').strip()
        comp_url = request.form.get('competitor_website', '').strip()
        
        result = generate_competitor_analysis(comp_name, comp_url, kb)
        if result.get('success'):
            session['comp_result'] = result
            comp_result = result
            
            comp_id = session.get('company_id')
            if comp_id:
                save_competitor_analysis(comp_id, comp_name, comp_url, result)
                
    return render_template('competitor.html', comp_result=comp_result)




# ─────────────────────────────────────────────
#  BUSINESS INTELLIGENCE
# ─────────────────────────────────────────────

@app.route('/bi', methods=['GET', 'POST'])
def bi():
    kb_dict = session.get('kb', None)
    if not kb_dict: return redirect(url_for('intake'))
    kb = CompanyKnowledgeBase(kb_dict['business_profile'], kb_dict['financial_and_operational_kpis'])
    
    bi_result = session.get('bi_result', None)
    
    if request.method == 'POST':
        problem = request.form.get('business_problem', '').strip()
        industry = request.form.get('industry', '').strip()
        size = request.form.get('company_size', '').strip()
        
        result = search_business_intelligence(problem, industry, size, kb)
        if result.get('success'):
            session['bi_result'] = result
            bi_result = result
            
            comp_id = session.get('company_id')
            if comp_id:
                save_bi_search(comp_id, problem, result)
                
    return render_template('bi.html', bi_result=bi_result, form_data=kb_dict['business_profile'])




# ────────────────────────────────
#  DECISION SIMULATION
# ────────────────────────────────

@app.route('/simulate', methods=['GET'])
def simulate():
    results = session.get('results', None)
    form_data = session.get('form_data', None)

    if results and isinstance(results.get('confidence'), int):
        session.clear()
        return redirect(url_for('intake'))

    if not form_data:
        return redirect(url_for('intake'))

    return render_template(
        'simulate.html',
        scenarios=SCENARIOS,
        results=results,
        form_data=form_data,
        sim_result=None,
        selected_scenario=None,
    )


@app.route('/simulate', methods=['POST'])
def simulate_run():
    results  = session.get('results', None)
    form_data = session.get('form_data', {})
    parsed_file = session.get('parsed_file', None)

    if not form_data:
        return redirect(url_for('intake'))

    scenario_key = request.form.get('scenario_key', '')
    sim_result = None
    if scenario_key and scenario_key in SCENARIOS:
        sim_result = simulate_scenario(scenario_key, form_data, results, parsed_file)

    return render_template(
        'simulate.html',
        scenarios=SCENARIOS,
        results=results,
        form_data=form_data,
        sim_result=sim_result,
        selected_scenario=scenario_key,
    )


# ─────────────────────────────────────────────
#  DEMO WORKSPACE
#  All demo data lives in engine/demo_data.py
#  No other route may load hardcoded business data.
# ─────────────────────────────────────────────

@app.route('/risk', methods=['GET'])
def risk():
    kb_dict = session.get('kb', None)
    if not kb_dict: return redirect(url_for('intake'))
    kb = CompanyKnowledgeBase(kb_dict['business_profile'], kb_dict['financial_and_operational_kpis'])
    
    risk_result = session.get('risk_result', None)
    if not risk_result:
        risk_result = analyze_risks(kb)
        session['risk_result'] = risk_result
        
    return render_template('risk.html', risk_result=risk_result)

@app.route('/demo')

def demo():
    """
    Load the demo workspace (Verma Auto Parts).
    All demo data is isolated in engine/demo_data.py.
    """
    # Clear previous session data first
    for key in ['results', 'form_data', 'followup_data', 'parsed_file', 'company', 'is_demo']:
        session.pop(key, None)

    # Load demo data from isolated module
    load_demo_session(session)

    # Run analysis on the demo data
    try:
        form_data     = session['form_data']
        followup_data = session['followup_data']
        parsed_file   = session['parsed_file']
        
        # Build mock KB
        kb = CompanyKnowledgeBase(form_data, parsed_file.get('summary', {}))

        results = score_business(kb, followup_data)

        # Add missing fields if not present
        if 'monday_plan' not in results:
            results['monday_plan']    = []
            results['day7_checklist'] = []
            results['day30_roadmap']  = []
            results['what_not_todo']  = []
        session['results'] = results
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
    diagnoses = session.get('diagnoses', [])
    company   = session.get('company', {})
    
    # Reverse so newest is first
    history_list = []
    for d in reversed(diagnoses):
        res = d['results']
        history_list.append({
            'id': d['id'],
            'date': d['date'],
            'company': d['form_data'].get('business_name', company.get('company_name', 'Unknown')),
            'top_area': res.get('top_area', 'Unknown'),
            'confidence': res.get('confidence', {}).get('score', 0) if isinstance(res.get('confidence'), dict) else res.get('confidence', 0),
            'score': res.get('scores', {}).get(res.get('top_area', ''), {}).get('priority_score', 0),
            'is_current': d['id'] == session.get('current_version_id'),
        })

    return render_template('history.html', history=history_list, company=company)


# ─────────────────────────────────────────────
#  MARKDOWN EXPORT
# ─────────────────────────────────────────────

@app.route('/export/markdown')
def export_markdown():
    """Generate and download a Markdown report."""
    from flask import Response

    results   = session.get('results', None)
    form_data = session.get('form_data', {})
    parsed_file = session.get('parsed_file', None)

    if not results:
        return redirect(url_for('intake'))

    now = datetime.now().strftime('%d %B %Y %H:%M')
    company = form_data.get('business_name', 'Unknown Company')
    top     = results.get('top_area', 'Unknown')
    conf    = results.get('confidence', {}).get('score', 0)

    lines = [
        f'# Business Diagnosis Report — {company}',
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

    filename = f"decisio_{company.lower().replace(' ', '_')}.md"
    return Response(
        md_content,
        mimetype='text/markdown',
        headers={'Content-Disposition': f'attachment; filename="{filename}"'}
    )


# ─────────────────────────────────────────────
#  RUN
# ─────────────────────────────────────────────

if __name__ == '__main__':
    app.run(debug=True)
