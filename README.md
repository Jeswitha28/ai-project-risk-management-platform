# Development of AI-Driven Enterprise Project Intelligence & Risk Management Platform

An AI platform that ingests project documents, analyses them with a multi-agent system, scores project health, generates project documentation, and answers questions through a conversational assistant.

## Overview

| Milestone | Focus |
|---|---|
| 1 | Document ingestion, RAG pipeline and upload interface |
| 2 | Multi-agent analysis (scope, risks, blockers) |
| 3 | Documentation generation, health scoring, conversational assistant |
| 4 | Insights dashboard, incremental upload, end-to-end testing |

## Setup

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file (see `.env.example`):

```
LLM_PROVIDER=groq
LLM_MODEL=openai/gpt-oss-120b
GROQ_API_KEY=your_key_here
```

## Run

```
streamlit run app.py
```

---

## Milestone 1: Document Ingestion & RAG Pipeline

### What is built
- Upload PDF, DOCX, CSV and TXT files (several at once)
- Split the text into chunks, convert them into embeddings, store them in ChromaDB
- Ask questions and see the best matching chunks with source and score

---

## Milestone 2: Multi-Agent Analysis

Three agents analyse the uploaded project documents. Each agent retrieves
relevant chunks from ChromaDB, asks an LLM to answer in JSON, and attaches
an evidence sentence and source file to every finding.

| Agent | File | What it finds |
|---|---|---|
| Scope & Deliverable Extraction | agents/scope_agent.py | Goals, deliverables, milestones, timeline, responsibilities |
| Risk Detection & Delivery Forecasting | agents/risk_agent.py | Schedule risks, dependency gaps, delivery challenges, forecast |
| Blocker & Action Item Identification | agents/blocker_agent.py | Pending decisions, unresolved issues, blockers, action items |

### How to run
1. Put documents (PDF, DOCX, TXT, CSV) in `data/` and run `python build_index.py`
2. Create a `.env` file with `LLM_PROVIDER`, `LLM_MODEL` and the matching API key (`GROQ_API_KEY` or `GEMINI_API_KEY`)
3. Run `python run_agents.py`. Results are saved to `outputs/results.json`

### Design choices
- Agents answer only from the documents, and write "Not mentioned" when a detail is missing
- Every finding includes an evidence sentence and its source file
- `llm.py` retries automatically when the AI server is busy
- The LLM provider can be switched (Gemini, Claude, Groq) through `.env`

### Validation
Tested on documents in PDF, DOCX, TXT and CSV formats. See the validation table.

### Known limitations
- Overdue tasks are not flagged automatically
- Conflicting numbers in different documents are not reconciled

---

## Milestone 3: Documentation, Health Scoring & Conversational Assistant

| Component | File | What it does |
|---|---|---|
| Documentation Generation Agent | agents/doc_agent.py | Generates user stories, a risk register and action item lists from the analysed documents |
| Project Health Scoring Module | agents/health.py | Computes an overall health score from scope clarity, timeline risk and blocker count |
| Conversational Project Intelligence Assistant | agents/assistant.py | RAG-based Q&A over the indexed documents, with answers grounded in source files |

### Validation
The assistant was validated against uploaded documents using `validate_assistant.py`, with further checks in `test_docs.py` and `test_health.py`.

---

## Milestone 4: Insights Dashboard, Incremental Upload & Final Testing

- **Project Insights & Risk Summary Dashboard** (`views/dashboard.py`): a consolidated view of health score, risks, blockers and scope
- **Incremental document upload** (`views/upload.py`, `manage_index.py`): files that are already indexed are skipped using a content hash, with an indexed documents table and an upload log
- **Auto re-run with before/after comparison**: analysis re-runs automatically after new uploads and shows what changed
- **End-to-end testing**: the full flow was tested from upload to analysis, documentation, health score and assistant
- **Documentation**: technical documentation, project report and final demo (see links below)

---

## Project Structure

```
risk_advisor/
├── app.py                # Streamlit entry point
├── core.py               # Shared logic
├── agents/               # Scope, risk, blocker, doc, health, assistant agents + llm.py
├── views/                # Streamlit pages (dashboard, upload, assistant, etc.)
├── data/                 # Input project documents
├── outputs/              # results.json, documents.json
└── .streamlit/           # UI theme config
```

