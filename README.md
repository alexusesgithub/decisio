# Decisio

**Decision intelligence for SME founders: from a spreadsheet of numbers to a ranked diagnosis and a concrete Monday-morning action plan.**

![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![Flask](https://img.shields.io/badge/flask-3.0-lightgrey)

![Company overview dashboard](docs/screenshots/dashboard.png)

Founders of small businesses usually know *something* is wrong (revenue is sliding, margins feel thin, customers are leaving) but not which problem to fix first. Decisio takes a company's historical numbers, works out where the real bottleneck is, ranks every problem by how much it is worth fixing, and turns the result into a plan someone can start on Monday.

Every number on screen comes from the uploaded data, and every recommendation shows the evidence behind it. The analysis is deterministic and runs fully offline. An LLM is optional and only adds narrative on top.

## What it does

| Step | What happens |
| --- | --- |
| **1. Upload** | Drop in a CSV or Excel export. Columns are auto-classified (revenue, costs, customers, …) and summarised per period. |
| **2. Investigate** | Trends, anomalies and behavioural signals are extracted. When the data leaves gaps, Decisio runs a short founder interview (three questions chosen from the weakest areas of your data), and the answers adjust the diagnosis scores and confidence. Every re-run is saved as a numbered version you can compare. |
| **3. Diagnose (RCTMD)** | Five dimensions (**R**evenue, **C**ost, **T**eam, **M**arket, **D**ecision) are each scored with the evidence behind them. |
| **4. Prioritise (PRICE)** | Each dimension is ranked by `Profit + Risk + Immediacy + Confidence − Effort` (max 20), so the highest-leverage fix comes first. |
| **5. Stress-test** | A risk model ranks threats by severity × likelihood, and six what-if scenarios (cut costs, hire sales, reduce prices, …) are simulated against the company's real baselines. |
| **6. Decide & act** | One recommended decision with its evidence, expected impact and main risk, plus an action plan for Monday, the next two weeks and the quarter. |
| **7. Report** | A printable executive dossier and a Markdown export. A built-in assistant answers questions grounded in the company's own context. |

<table>
  <tr>
    <td><img src="docs/screenshots/investigate.png" alt="Investigation and RCTMD scores"></td>
    <td><img src="docs/screenshots/priority.png" alt="PRICE prioritisation"></td>
  </tr>
  <tr>
    <td><img src="docs/screenshots/decision.png" alt="Recommended decision"></td>
    <td><img src="docs/screenshots/action-plan.png" alt="Monday action plan"></td>
  </tr>
</table>

## Quick start

```bash
git clone https://github.com/alexusesgithub/decisio.git
cd decisio
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open <http://127.0.0.1:5000> and click **Try Demo**. It loads *Verma Auto Parts*, a fictional ₹8 Cr manufacturer whose revenue has fallen 54% over twelve months, and runs the full pipeline. To try your own data, open the workspace and upload one of the files in [`sample_datasets/`](sample_datasets/README.md). There are six contrasting scenarios: revenue decline, cost surge, healthy growth, churn, e-commerce and manufacturing.

No API keys are needed. To enable LLM-written narrative, copy `.env.example` to `.env` and either run a local [Ollama](https://ollama.com) model or set `GROQ_API_KEY`.

## How it works

```
 CSV / XLSX ──► excel_parser ──► business_context  (canonical, cached per company)
                                   │
                                   ├─ KPIs, trends, anomalies      ─┐
                                   ├─ behavioural signals           │  deterministic
                                   ├─ RCTMD diagnosis ─► PRICE rank │  & reproducible
                                   ├─ risk model, simulations       │
                                   └─ decision + action plans      ─┘
                                                 │
                     Flask views & reports ◄─────┴─────► grounded chat assistant
                                                          (Ollama ▸ Groq ▸ rule-based)
```

- **One source of truth.** `engine/business_context.py` builds a single canonical context per company, and every page, export and chat answer reads from it, so the same company never shows two different diagnoses. The context is cached in SQLite and versioned, so it rebuilds when new data arrives or its schema changes.
- **Evidence over assertion.** Scores carry the observed facts that produced them, and actions carry their own reason and expected outcome.
- **Graceful degradation.** LLM backends are tried in order (local Ollama, then Groq) and fall back to rule-based output, so the app never blocks on a network call.

### Project layout

```
app.py                  Flask routes
database.py             SQLite persistence (companies, data, diagnoses, chat, context cache)
engine/
  business_context.py   Canonical context: KPIs, RCTMD, PRICE, risk, decisions, action plans
  excel_parser.py       CSV/XLSX ingestion and column classification
  simulation_engine.py  What-if scenarios against real baselines
  behavior_engine.py    Behavioural signal and pattern extraction
  chat_engine.py        Grounded business assistant
  scorer.py             Diagnosis normalisation shared by all views
  …                     Follow-up questions, risk, prediction, competitor and BI engines
services/gemini_service.py   LLM adapter (Ollama ▸ Groq ▸ fallback)
templates/, static/     Server-rendered UI with a small token-based design system
tests/                  End-to-end and pipeline tests
sample_datasets/        Six contrasting business scenarios
```

## Configuration

All settings are optional environment variables (see [`.env.example`](.env.example)):

| Variable | Purpose | Default |
| --- | --- | --- |
| `DECISIO_SECRET_KEY` | Signs session cookies. Set this for any shared deployment. | random per process |
| `GROQ_API_KEY` / `DECISIO_GROQ_MODEL` | Groq LLM backend | unset / `llama-3.3-70b-versatile` |
| `DECISIO_OLLAMA_URL` / `DECISIO_OLLAMA_MODEL` | Local Ollama backend | `http://localhost:11434` / `qwen2.5:3b` |
| `DECISIO_DB_PATH` | SQLite database file | `./decisio.db` |
| `DECISIO_HOST` / `DECISIO_PORT` / `DECISIO_DEBUG` | Dev server | `127.0.0.1` / `5000` / `false` |

## Testing

```bash
pip install -r requirements-dev.txt
pytest
```

The suite runs against a throwaway database with LLM calls disabled, so it is fast and deterministic. It renders every page for a fresh workspace, the demo and each sample dataset, checks that no placeholder text leaks into the UI, checks that scores agree across screens, and runs every simulation scenario.

## Status and limitations

Decisio started as a CodeZap hackathon project and is being developed into a full product. It currently runs as a **single-user workspace**: sign-in is bypassed, so it isn't ready for multi-tenant hosting yet. Multi-user sign-in is on the roadmap.
