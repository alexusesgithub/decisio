"""
Decisio — Database Layer (SQLite Persistence)
==============================================
Provides a persistent storage layer using SQLite for multi-company context.
"""

import sqlite3
import json
import uuid
import os
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

DB_PATH = os.environ.get('DECISIO_DB_PATH') or os.path.join(os.path.dirname(__file__), 'decisio.db')

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()
    
    c.executescript('''
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            email TEXT UNIQUE,
            name TEXT,
            password_hash TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        CREATE TABLE IF NOT EXISTS companies (
            id TEXT PRIMARY KEY,
            user_id TEXT,
            company_name TEXT,
            industry TEXT,
            revenue_range TEXT,
            team_size TEXT,
            country TEXT,
            business_type TEXT,
            business_age TEXT,
            goals TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        );
        
        CREATE TABLE IF NOT EXISTS company_data (
            id TEXT PRIMARY KEY,
            company_id TEXT,
            filename TEXT,
            file_path TEXT,
            parsed_json TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            is_current BOOLEAN DEFAULT 1,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );
        
        CREATE TABLE IF NOT EXISTS investigations (
            id TEXT PRIMARY KEY,
            company_id TEXT,
            state_json TEXT,
            status TEXT DEFAULT 'active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );
        
        CREATE TABLE IF NOT EXISTS diagnoses (
            id TEXT PRIMARY KEY,
            company_id TEXT,
            results_json TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );
        
        CREATE TABLE IF NOT EXISTS recommendations (
            id TEXT PRIMARY KEY,
            company_id TEXT,
            results_json TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );
        
        CREATE TABLE IF NOT EXISTS reports (
            id TEXT PRIMARY KEY,
            company_id TEXT,
            report_content TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );
        
        CREATE TABLE IF NOT EXISTS predictions (
            id TEXT PRIMARY KEY,
            company_id TEXT,
            prediction_type TEXT,
            results_json TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );
        
        CREATE TABLE IF NOT EXISTS competitor_analysis (
            id TEXT PRIMARY KEY,
            company_id TEXT,
            comp_name TEXT,
            comp_url TEXT,
            results_json TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );
        
        CREATE TABLE IF NOT EXISTS bi_searches (
            id TEXT PRIMARY KEY,
            company_id TEXT,
            problem TEXT,
            results_json TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );
        
        CREATE TABLE IF NOT EXISTS chat_messages (
            id TEXT PRIMARY KEY,
            company_id TEXT NOT NULL,
            user_id TEXT,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            sources_json TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );

        CREATE TABLE IF NOT EXISTS business_contexts (
            company_id TEXT PRIMARY KEY,
            context_json TEXT,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );
    ''')
    conn.commit()

    # ── Migrations: add intake-wizard columns that were introduced after the
    # initial schema, without touching the columns/data that already exist ──
    c.execute("PRAGMA table_info(companies)")
    existing_columns = {row['name'] for row in c.fetchall()}
    intake_columns = {
        'products_services': 'TEXT',
        'ideal_customer': 'TEXT',
        'revenue_status': 'TEXT',
        'biggest_problem': 'TEXT',
        'available_data': 'TEXT',
        'customer_acquisition': 'TEXT',
        'recent_change': 'TEXT',
        'decision_needed': 'TEXT',
        'success_outcome': 'TEXT',
    }
    for column, col_type in intake_columns.items():
        if column not in existing_columns:
            c.execute(f"ALTER TABLE companies ADD COLUMN {column} {col_type}")
    conn.commit()
    conn.close()

# Initialize DB on load
init_db()

# ─────────────────────────────────────────────
#  USERS
# ─────────────────────────────────────────────

def create_user(email: str, password: str, name: str) -> dict:
    conn = get_db()
    c = conn.cursor()
    try:
        user_id = str(uuid.uuid4())
        hashed = generate_password_hash(password)
        c.execute("INSERT INTO users (id, email, name, password_hash) VALUES (?, ?, ?, ?)",
                  (user_id, email, name, hashed))
        conn.commit()
        return {"success": True, "user_id": user_id, "name": name}
    except sqlite3.IntegrityError:
        return {"success": False, "error": "Email already exists."}
    finally:
        conn.close()

def authenticate_user(email: str, password: str) -> dict:
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT id, name, password_hash FROM users WHERE email = ?", (email,))
    user = c.fetchone()
    conn.close()
    
    if user and check_password_hash(user['password_hash'], password):
        return {"success": True, "user_id": user['id'], "name": user['name']}
    return {"success": False, "error": "Invalid email or password."}

# ─────────────────────────────────────────────
#  COMPANIES
# ─────────────────────────────────────────────

_COMPANY_JSON_LIST_FIELDS = ('available_data', 'customer_acquisition')

def _normalize_company(row: dict) -> dict:
    """Fills NULL text columns with '' and decodes JSON list columns, so
    templates and CompanyKnowledgeBase never have to special-case None."""
    for field in _COMPANY_JSON_LIST_FIELDS:
        raw = row.get(field)
        if raw:
            try:
                row[field] = json.loads(raw)
            except (TypeError, ValueError):
                row[field] = []
        else:
            row[field] = []
    for key, value in row.items():
        if value is None and key not in _COMPANY_JSON_LIST_FIELDS:
            row[key] = ''
    return row

def get_companies(user_id: str) -> list:
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM companies WHERE user_id = ? ORDER BY created_at DESC", (user_id,))
    rows = c.fetchall()
    conn.close()
    return [_normalize_company(dict(r)) for r in rows]

def get_company(company_id: str) -> dict | None:
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM companies WHERE id = ?", (company_id,))
    row = c.fetchone()
    conn.close()
    if row:
        return _normalize_company(dict(row))
    return None

def save_company(user_id: str, data: dict) -> dict:
    """Creates a new company"""
    conn = get_db()
    c = conn.cursor()
    company_id = str(uuid.uuid4())
    
    c.execute("""
        INSERT INTO companies (id, user_id, company_name, industry, revenue_range, team_size, country, business_type, business_age, goals)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        company_id, user_id,
        data.get('company_name', ''), data.get('industry', ''),
        data.get('revenue_range', ''), data.get('team_size', ''),
        data.get('country', ''), data.get('business_type', ''),
        data.get('business_age', ''), data.get('goals', '')
    ))
    conn.commit()
    conn.close()
    return {"success": True, "company_id": company_id}

def update_company(company_id: str, data: dict) -> dict:
    """Updates existing company details (for intake completion)"""
    conn = get_db()
    c = conn.cursor()
    c.execute("""
        UPDATE companies SET
        company_name = ?, industry = ?, revenue_range = ?, products_services = ?,
        ideal_customer = ?, revenue_status = ?, biggest_problem = ?, available_data = ?,
        customer_acquisition = ?, recent_change = ?, decision_needed = ?, success_outcome = ?,
        updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
    """, (
        data.get('company_name', ''), data.get('industry', ''), data.get('revenue_range', ''),
        data.get('products_services', ''), data.get('ideal_customer', ''), data.get('revenue_status', ''),
        data.get('biggest_problem', ''), json.dumps(data.get('available_data', [])),
        json.dumps(data.get('customer_acquisition', [])), data.get('recent_change', ''),
        data.get('decision_needed', ''), data.get('success_outcome', ''),
        company_id
    ))
    conn.commit()
    conn.close()
    return {"success": True}

def update_company_kpis(company_id: str, kpis: dict) -> dict:
    # Not strongly relevant without a specific KPI schema, but keeping for compatibility
    return {"success": True}

# ─────────────────────────────────────────────
#  COMPANY DATA (EXCEL/CSV)
# ─────────────────────────────────────────────

def save_company_data(company_id: str, filename: str, file_path: str, parsed_json: dict) -> dict:
    conn = get_db()
    c = conn.cursor()
    # Mark old data as not current
    c.execute("UPDATE company_data SET is_current = 0 WHERE company_id = ?", (company_id,))
    
    data_id = str(uuid.uuid4())
    c.execute("""
        INSERT INTO company_data (id, company_id, filename, file_path, parsed_json)
        VALUES (?, ?, ?, ?, ?)
    """, (data_id, company_id, filename, file_path, json.dumps(parsed_json)))
    
    # Update company updated_at
    c.execute("UPDATE companies SET updated_at = CURRENT_TIMESTAMP WHERE id = ?", (company_id,))
    conn.commit()
    conn.close()
    return {"success": True, "data_id": data_id}

def get_current_company_data(company_id: str) -> dict | None:
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT parsed_json FROM company_data WHERE company_id = ? AND is_current = 1", (company_id,))
    row = c.fetchone()
    conn.close()
    if row and row['parsed_json']:
        return json.loads(row['parsed_json'])
    return None

# ─────────────────────────────────────────────
#  INVESTIGATIONS
# ─────────────────────────────────────────────

def get_investigation(company_id: str) -> dict | None:
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT id, state_json FROM investigations WHERE company_id = ? ORDER BY updated_at DESC LIMIT 1", (company_id,))
    row = c.fetchone()
    conn.close()
    if row and row['state_json']:
        inv = json.loads(row['state_json'])
        inv['id'] = row['id']
        return inv
    return None

def save_investigation(company_id: str, state: dict) -> dict:
    conn = get_db()
    c = conn.cursor()
    inv_id = state.get('id')
    
    if inv_id:
        c.execute("UPDATE investigations SET state_json = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", 
                  (json.dumps(state), inv_id))
    else:
        inv_id = str(uuid.uuid4())
        state['id'] = inv_id
        c.execute("INSERT INTO investigations (id, company_id, state_json) VALUES (?, ?, ?)", 
                  (inv_id, company_id, json.dumps(state)))
    
    conn.commit()
    conn.close()
    return {"success": True, "investigation_id": inv_id}

# ─────────────────────────────────────────────
#  OTHER MODULES
# ─────────────────────────────────────────────

def save_diagnosis(company_id: str, results: dict) -> dict:
    conn = get_db()
    c = conn.cursor()
    c.execute("INSERT INTO diagnoses (id, company_id, results_json) VALUES (?, ?, ?)",
              (str(uuid.uuid4()), company_id, json.dumps(results)))
    conn.commit()
    conn.close()
    return {"success": True}

def get_diagnoses(company_id: str) -> list:
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM diagnoses WHERE company_id = ? ORDER BY created_at DESC", (company_id,))
    rows = c.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def save_prediction(company_id: str, prediction_type: str, result: dict) -> dict:
    conn = get_db()
    c = conn.cursor()
    c.execute("INSERT INTO predictions (id, company_id, prediction_type, results_json) VALUES (?, ?, ?, ?)",
              (str(uuid.uuid4()), company_id, prediction_type, json.dumps(result)))
    conn.commit()
    conn.close()
    return {"success": True}

def save_competitor_analysis(company_id: str, comp_name: str, comp_url: str, result: dict) -> dict:
    conn = get_db()
    c = conn.cursor()
    c.execute("INSERT INTO competitor_analysis (id, company_id, comp_name, comp_url, results_json) VALUES (?, ?, ?, ?, ?)",
              (str(uuid.uuid4()), company_id, comp_name, comp_url, json.dumps(result)))
    conn.commit()
    conn.close()
    return {"success": True}

def get_competitor_analysis(company_id: str) -> list:
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM competitor_analysis WHERE company_id = ? ORDER BY created_at DESC", (company_id,))
    rows = c.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def save_bi_search(company_id: str, problem: str, result: dict) -> dict:
    conn = get_db()
    c = conn.cursor()
    c.execute("INSERT INTO bi_searches (id, company_id, problem, results_json) VALUES (?, ?, ?, ?)",
              (str(uuid.uuid4()), company_id, problem, json.dumps(result)))
    conn.commit()
    conn.close()
    return {"success": True}

def get_bi_searches(company_id: str) -> list:
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM bi_searches WHERE company_id = ? ORDER BY created_at DESC", (company_id,))
    rows = c.fetchall()
    conn.close()
    return [dict(r) for r in rows]

# ─────────────────────────────────────────────
#  CHAT PERSISTENCE
# ─────────────────────────────────────────────

def save_chat_message(company_id: str, role: str, content: str, user_id: str = None, sources: list = None) -> dict:
    """Saves a grounded chat interaction scoped to company_id."""
    conn = get_db()
    c = conn.cursor()
    msg_id = str(uuid.uuid4())
    sources_json = json.dumps(sources or [])
    c.execute("""
        INSERT INTO chat_messages (id, company_id, user_id, role, content, sources_json)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (msg_id, company_id, user_id, role, content, sources_json))
    conn.commit()
    conn.close()
    return {"success": True, "id": msg_id}

def get_chat_messages(company_id: str, limit: int = 50) -> list:
    """Retrieves chat messages strictly isolated to the specified company_id."""
    conn = get_db()
    c = conn.cursor()
    c.execute("""
        SELECT id, company_id, user_id, role, content, sources_json, created_at
        FROM chat_messages
        WHERE company_id = ?
        ORDER BY created_at ASC
        LIMIT ?
    """, (company_id, limit))
    rows = c.fetchall()
    conn.close()
    
    messages = []
    for r in rows:
        d = dict(r)
        if d.get('sources_json'):
            try:
                d['sources'] = json.loads(d['sources_json'])
            except Exception:
                d['sources'] = []
        else:
            d['sources'] = []
        messages.append(d)
    return messages

def clear_chat_messages(company_id: str) -> dict:
    """Clears conversation history for a specific company."""
    conn = get_db()
    c = conn.cursor()
    c.execute("DELETE FROM chat_messages WHERE company_id = ?", (company_id,))
    conn.commit()
    conn.close()
    return {"success": True}

# ─────────────────────────────────────────────
#  CANONICAL BUSINESS CONTEXT CACHE
# ─────────────────────────────────────────────

def save_cached_context(company_id: str, context_dict: dict) -> dict:
    """Saves or updates the canonical business context cache."""
    conn = get_db()
    c = conn.cursor()
    c.execute("""
        INSERT INTO business_contexts (company_id, context_json, updated_at)
        VALUES (?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(company_id) DO UPDATE SET
            context_json = excluded.context_json,
            updated_at = CURRENT_TIMESTAMP
    """, (company_id, json.dumps(context_dict)))
    conn.commit()
    conn.close()
    return {"success": True}

def get_cached_context(company_id: str) -> dict | None:
    """Fetches cached business context if available."""
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT context_json FROM business_contexts WHERE company_id = ?", (company_id,))
    row = c.fetchone()
    conn.close()
    if row and row['context_json']:
        try:
            return json.loads(row['context_json'])
        except Exception:
            return None
    return None

def invalidate_cached_context(company_id: str) -> dict:
    """Invalidates the cached business context for a company."""
    conn = get_db()
    c = conn.cursor()
    c.execute("DELETE FROM business_contexts WHERE company_id = ?", (company_id,))
    conn.commit()
    conn.close()
    return {"success": True}

