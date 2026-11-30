import json

import streamlit as st

from agents import health
from analysis_ui import RESULTS_PATH, count, forecast_kind, run_controls
from ui_style import banner, page_header, pill, progress_bar

import html

MODULES = [
    ("Document Ingestion (PDF, DOCX, CSV, TXT)", "done", "Milestone 1"),
    ("RAG Pipeline (chunking, embedding, vector index)", "done", "Milestone 1"),
    ("Scope and Deliverable Extraction Agent", "done", "Milestone 2"),
    ("Risk Detection and Delivery Forecasting Agent", "done", "Milestone 2"),
    ("Blocker and Action Item Identification Agent", "done", "Milestone 2"),
    ("Documentation Generation Agent", "done", "Milestone 3"),
    ("Project Health Scoring Module", "done", "Milestone 3"),
    ("Conversational Project Intelligence Assistant", "done", "Milestone 3"),
    ("Project Insights and Risk Summary Dashboard", "done", "Milestone 4"),
]

page_header(
    "Workspace",
    "Overview",
    "Development of AI-Driven Enterprise Project Intelligence & Risk Management Platform",
)

report = run_controls("overview")
st.write("")

if report:
    r = report.get("risk", {})
    if isinstance(r, dict) and "error" not in r:
        f = r.get("delivery_forecast", {}) or {}
        status = f.get("status", "Not mentioned")
        banner(f"Delivery forecast: {status}", f.get("reason", ""), forecast_kind(status))
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Deliverables", count(report, "scope", "deliverables"))
    c2.metric("Schedule risks", count(report, "risk", "schedule_risks"))
    c3.metric("Blockers", count(report, "blockers", "blockers"))
    c4.metric("Action items", count(report, "blockers", "action_items"))
    score = health.compute(report)["overall"]
    c5.metric("Health score", "n/a" if score is None else f"{score}/100")
else:
    st.info("No analysis yet. Upload documents, then select Run analysis. Or load the last saved results.")

