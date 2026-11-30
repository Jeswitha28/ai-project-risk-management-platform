"""Conversational Project Intelligence Assistant.

Answers questions with RAG: search the vector index, hand the passages to the model, and
require it to answer only from them and cite the file. For status questions it also gets a
short summary of the analysis results (forecast, health score, top risks, blockers).
"""
import json
from pathlib import Path

from agents import health
from agents.llm import ask_llm
from agents.retriever import store

RESULTS_PATH = Path("outputs/results.json")
NOT_FOUND = "I could not find that in the project documents."
STATUS_WORDS = ("track", "status", "health", "score", "forecast", "overall", "risk", "blocker", "blocked",
                "deadline", "delay", "progress", "behind", "summary")

PROMPT = """You are a project intelligence assistant. Answer the question using ONLY the text below.
Rules:
- If the answer is not in the text, reply exactly: "I could not find that in the project documents."
- Do not guess and do not use outside knowledge. Do not invent names, dates or numbers.
- Keep the answer short: one to four sentences, or a short list.
- After each fact, give its source in square brackets with the file name, for example [status_update.docx].
- Passages marked ANALYSIS SUMMARY come from the analysis agents; cite the file names given inside them.

{history}DOCUMENT PASSAGES:
{context}

QUESTION: {question}
ANSWER:"""


def _analysis_summary():
    if not RESULTS_PATH.exists():
        return ""
    try:
        report = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return ""
    lines = ["ANALYSIS SUMMARY"]
    risk, blockers = report.get("risk") or {}, report.get("blockers") or {}
    f = risk.get("delivery_forecast") or {}
    if f:
        lines.append(f"Delivery forecast: {f.get('status', health.NOT)}. {f.get('reason', '')}")
    h = health.compute(report)
    if h["overall"] is not None:
        dims = ", ".join(f"{d['name']} {d['score']}" for d in h["dimensions"] if d["score"] is not None)
        lines.append(f"Project health score: {h['overall']}/100 ({h['rating']}). {dims}.")
    order = {"high": 0, "medium": 1, "low": 2}
    sched = sorted([r for r in risk.get("schedule_risks", []) if isinstance(r, dict)],
                   key=lambda r: order.get(str(r.get("severity", "")).lower(), 3))[:5]
    if sched:
        lines.append("Top risks: " + "; ".join(f"{r.get('risk')} (severity {r.get('severity', health.NOT)}, source {r.get('source_file')})" for r in sched))
    blk = [b for b in blockers.get("blockers", []) if isinstance(b, dict)][:5]
    if blk:
        lines.append("Blockers: " + "; ".join(f"{b.get('blocker')} (source {b.get('source_file')})" for b in blk))
    return "\n".join(lines) if len(lines) > 1 else ""


def _history_text(history):
    turns = [t for t in (history or []) if t.get("role") in ("user", "assistant")][-6:]
    if not turns:
        return ""
    body = "\n".join(f"{'User' if t['role'] == 'user' else 'Assistant'}: {t['content']}" for t in turns)
    return "CONVERSATION SO FAR:\n" + body + "\n\n"


def answer(question, history=None, project_id="default", top_k=4, use_analysis=True):
    """Returns {"answer": str, "sources": [{filename, chunk_index, score, text, cited}], "used_summary": bool}."""
    question = question.strip()
    queries = [question]
    last_user = next((t["content"] for t in reversed(history or []) if t.get("role") == "user"), "")
    if last_user:                       # help follow-up questions such as "and who owns it?"
        queries.append(f"{last_user} {question}")
    wants_status = any(w in question.lower() for w in STATUS_WORDS)
    if wants_status:
        queries.append("project status risks blockers deadline progress")

    seen, hits = set(), []
    for q in queries:
        for hit in store.search(q, project_id=project_id, top_k=top_k):
            key = (hit["filename"], hit["chunk_index"])
            if key not in seen:
                seen.add(key)
                hits.append(hit)
    hits.sort(key=lambda h: h["score"], reverse=True)
    hits = hits[:6]

    summary = _analysis_summary() if (wants_status and use_analysis) else ""
    if not hits and not summary:
        return {"answer": NOT_FOUND + " No documents are indexed yet, or none match the question.", "sources": [], "used_summary": False}

    context = "\n\n".join(f"[From: {h['filename']}, chunk {h['chunk_index']}]\n{h['text']}" for h in hits)
    if summary:
        context = summary + "\n\n" + context
    prompt = (PROMPT.replace("{history}", _history_text(history)).replace("{context}", context)
              .replace("{question}", question))

    text = ""
    for _ in range(2):                  # one retry if the model returns an empty reply
        text = (ask_llm(prompt) or "").strip()
        if text:
            break
    if not text:
        text = "The assistant returned an empty reply. Please ask again."

    sources = [{**h, "cited": h["filename"] in text} for h in hits]
    return {"answer": text, "sources": sources, "used_summary": bool(summary)}
