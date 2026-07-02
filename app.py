"""
Monday Clarity AI — Flask Application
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
from datetime import datetime
from werkzeug.utils import secure_filename
import sys
import os

# Add engine directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'engine'))
from analyzer import analyze_business, DEMO_DATA
from followup import generate_followup_questions, calculate_confidence
from excel_parser import parse_uploaded_file

app = Flask(__name__)

# Secret key needed for Flask sessions
app.secret_key = "monday-clarity-2024-hackathon"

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
#  DASHBOARD
# ─────────────────────────────────────────────

@app.route('/')
def dashboard():
    results = session.get('results', None)
    form_data = session.get('form_data', None)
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
    """Process intake form → store in session → redirect to follow-up questions."""
    # Collect multiselect (checkboxes)
    available_data = request.form.getlist('available_data')
    customer_acquisition = request.form.getlist('customer_acquisition')
    ca_text = request.form.get('customer_acquisition_text', '').strip()
    
    ca_list = customer_acquisition[:]
    if ca_text:
        ca_list.append(ca_text)

    form_data = {
        "business_name":       request.form.get('business_name', '').strip(),
        "industry":            request.form.get('industry', '').strip(),
        "products_services":   request.form.get('products_services', '').strip(),
        "ideal_customer":      request.form.get('ideal_customer', '').strip(),
        "revenue_range":       request.form.get('revenue_range', '').strip(),
        "revenue_status":      request.form.get('revenue_status', 'Stable'),
        "biggest_problem":     request.form.get('biggest_problem', ''),
        "customer_acquisition": ", ".join(ca_list),
        "customer_acquisition_text": ca_text,
        "available_data":      available_data,
        "recent_change":       request.form.get('recent_change', '').strip(),
        "decision_needed":     request.form.get('decision_needed', '').strip(),
        "success_outcome":     request.form.get('success_outcome', '').strip(),
    }

    # Handle file upload
    parsed_file_data = None
    if 'company_file' in request.files:
        file = request.files['company_file']
        if file and file.filename and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            parsed_file_data = parse_uploaded_file(filepath)
            form_data['has_uploaded_file'] = True
            form_data['uploaded_filename'] = filename
        else:
            form_data['has_uploaded_file'] = False

    # Store in session
    session['form_data'] = form_data
    session['parsed_file'] = parsed_file_data
    session['followup_data'] = {}  # Reset follow-ups for new intake

    # Redirect to follow-up questions
    return redirect(url_for('followup'))


# ─────────────────────────────────────────────
#  DYNAMIC FOLLOW-UP QUESTIONS
# ─────────────────────────────────────────────

@app.route('/followup', methods=['GET'])
def followup():
    form_data = session.get('form_data', None)
    if not form_data:
        return redirect(url_for('intake'))

    followup_data = session.get('followup_data', {})
    parsed_file = session.get('parsed_file', None)
    has_file = parsed_file and parsed_file.get('success', False)

    # Calculate confidence
    confidence = calculate_confidence(form_data, followup_data, has_file)

    # Generate next batch of follow-up questions
    questions = generate_followup_questions(form_data, followup_data)

    # If no more questions or confidence is high enough, allow generating report
    can_generate = confidence['ready'] or len(questions) == 0

    return render_template('followup.html',
                           form_data=form_data,
                           questions=questions,
                           followup_data=followup_data,
                           confidence=confidence,
                           can_generate=can_generate,
                           parsed_file=parsed_file)


@app.route('/followup', methods=['POST'])
def followup_submit():
    """Process follow-up answers → check confidence → more questions or redirect."""
    form_data = session.get('form_data', {})
    followup_data = session.get('followup_data', {})

    # Collect new follow-up answers
    for key, value in request.form.items():
        if key != 'action' and value.strip():
            followup_data[key] = value.strip()
            # Also add to form_data for analysis
            form_data[key] = value.strip()

    session['followup_data'] = followup_data
    session['form_data'] = form_data

    # Check which button was pressed
    action = request.form.get('action', 'continue')

    if action == 'generate_report':
        # Run the full analysis
        return _run_analysis()
    else:
        # Show more follow-up questions
        return redirect(url_for('followup'))


def _run_analysis():
    """Run the full behavioral analysis and generate report."""
    form_data = session.get('form_data', {})
    followup_data = session.get('followup_data', {})
    parsed_file = session.get('parsed_file', None)
    has_file = parsed_file and parsed_file.get('success', False)

    # Calculate final confidence
    confidence = calculate_confidence(form_data, followup_data, has_file)

    # Run the full analysis engine
    results = analyze_business(form_data, followup_data, parsed_file, confidence)

    # Store results in session
    session['results'] = results

    return redirect(url_for('diagnosis'))


# ─────────────────────────────────────────────
#  DEMO — pre-load the demo case
# ─────────────────────────────────────────────

@app.route('/demo')
def demo():
    """One-click load of the demo manufacturing case."""
    session['form_data'] = DEMO_DATA
    session['followup_data'] = {}
    session['parsed_file'] = None

    confidence = calculate_confidence(DEMO_DATA, {}, False)
    results = analyze_business(DEMO_DATA, {}, None, confidence)

    session['results'] = results
    return redirect(url_for('diagnosis'))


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
    now = datetime.now().strftime("%d %B %Y, %I:%M %p")
    return render_template('report.html', results=results, form_data=form_data, now=now)


# ─────────────────────────────────────────────
#  RESET
# ─────────────────────────────────────────────

@app.route('/reset')
def reset():
    session.clear()
    return redirect(url_for('intake'))


# ─────────────────────────────────────────────
#  RUN
# ─────────────────────────────────────────────

if __name__ == '__main__':
    app.run(debug=True)
