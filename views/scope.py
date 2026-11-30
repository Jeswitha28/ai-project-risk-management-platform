import streamlit as st

from analysis_ui import check_error, dicts, filtered_table, need_report, run_controls, section
from ui_style import chips, finding, page_header

page_header(
    "Project agent",
    "Scope & deliverables",
    "Goals, deliverables, milestones, timeline and who owns what, with evidence from the documents.",
)
report = run_controls("scope")
need_report(report)

s = report.get("scope", {})
if not check_error(s):
    section("Goals")
    for g in s.get("goals", []):
        st.markdown(f"- {g}")

    section("Deliverables")
    st.markdown(chips(s.get("deliverables", [])) or "Nothing found in the documents.", unsafe_allow_html=True)

    section("Timeline")
    t = s.get("timeline", {}) or {}
    c1, c2 = st.columns(2)
    c1.metric("Start", t.get("start", "Not mentioned"))
    c2.metric("End", t.get("end", "Not mentioned"))

    ms = dicts(s.get("milestones"))
    section("Milestones", len(ms))
    if ms:
        st.markdown(
            "".join(
                finding(m.get("name", ""), "info", m.get("date", ""),
                        [("Evidence", m.get("evidence")), ("Source", m.get("source_file"))])
                for m in ms
            ),
            unsafe_allow_html=True,
        )
    else:
        st.caption("Nothing found in the documents.")

    section("Responsibilities")
    filtered_table(s.get("responsibilities"), ["person", "task", "source_file", "evidence"],
                   ["person", "source_file"], "resp")
