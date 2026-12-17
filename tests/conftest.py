"""
Test isolation: every test session gets its own throwaway SQLite database and
no LLM backend, so tests never touch decisio.db and never make network calls.

These variables must be set before `app` / `database` are first imported.
load_dotenv() never overrides variables that are already set, so the blank
values below also win over anything in a developer's .env file.
"""
import os
import sys
import tempfile

_tmp = tempfile.mkdtemp(prefix="decisio-tests-")
os.environ["DECISIO_DB_PATH"] = os.path.join(_tmp, "test.db")
for key in ("GROQ_API_KEY", "GROK_API_KEY", "GEMINI_API_KEY"):
    os.environ[key] = ""
os.environ["DECISIO_OLLAMA_URL"] = "http://127.0.0.1:9"  # nothing listens here

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "engine"))
