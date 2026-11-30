import html

import streamlit as st

from agents import health
from analysis_ui import current_report, need_report
from ui_style import page_header, pill

page_header(
    "Project insight",
    "Project health",
    "One score for the whole project, with a breakdown that shows exactly where points were lost.",
)

report = current_report()
need_report(report)

h = health.compute(report)
overall = "–" if h["overall"] is None else h["overall"]
st.markdown(
    f'<div class="score"><div class="num k-{h["kind"]}">{overall}<small> / 100</small></div>'
    f'<div><div class="score-title">Overall project health</div>{pill(h["rating"], h["kind"])}'
    f'<div class="note" style="margin-top:.5rem">Weighted from the three areas below. 75 and above is healthy, 50 to 74 needs attention, below 50 is at risk.</div></div></div>',
    unsafe_allow_html=True,
)

for d in h["dimensions"]:
    score = "–" if d["score"] is None else d["score"]
    width = 0 if d["score"] is None else d["score"]
    items = "".join(f"<li>{html.escape(x)}</li>" for x in d["details"])
    st.markdown(
        f'<div class="dim"><div class="dim-top"><span class="dim-name">{html.escape(d["name"])}'
        f' <span class="note">weight {int(d["weight"] * 100)}%</span></span>'
        f'<span><b>{score}</b> / 100 &nbsp;{pill(d["rating"], d["kind"])}</span></div>'
        f'<div class="bar k-{d["kind"]}"><span style="width:{width}%"></span></div>'
        f'<ul class="dim-list">{items}</ul></div>',
        unsafe_allow_html=True,
    )

with st.expander("How the score is calculated"):
    st.write(h["formula"])
    st.caption("The score uses only the analysis findings. No AI is involved, so the same findings always give the same score.")
