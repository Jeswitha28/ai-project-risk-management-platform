import streamlit as st

from analysis_ui import SEVERITY_ORDER, check_error, dicts, need_report, run_controls, section, sev_kind
from ui_style import finding, page_header

page_header(
    "Project agent",
    "Risk intelligence",
    "Schedule risks, dependency gaps and delivery challenges, ranked by severity, with the evidence behind each.",
)
report = run_controls("risk")
need_report(report)

r = report.get("risk", {})


def rows(items, title_key, kind):
    return "".join(
        finding(x.get(title_key, ""), kind, "", [("Evidence", x.get("evidence")), ("Source", x.get("source_file"))])
        for x in items
    ) or "Nothing found in the documents."


def sev(x):
    return str(x.get("severity", "Not mentioned")).strip().title()


if not check_error(r):
    risks = dicts(r.get("schedule_risks"))
    section("Schedule risks", len(risks))
    if risks:
        present = {sev(x) for x in risks}
        levels = [l for l in SEVERITY_ORDER if l in present] + sorted(present - set(SEVERITY_ORDER))
        chosen = st.multiselect("Show severity", levels, default=levels, key="sev_filter")
        shown = sorted(
            (x for x in risks if sev(x) in chosen),
            key=lambda x: SEVERITY_ORDER.index(sev(x)) if sev(x) in SEVERITY_ORDER else len(SEVERITY_ORDER),
        )
        st.markdown(
            "".join(
                finding(x.get("risk", ""), sev_kind(x.get("severity")), sev(x),
                        [("Why it matters", x.get("why_it_matters")), ("Evidence", x.get("evidence")),
                         ("Source", x.get("source_file"))])
                for x in shown
            ),
            unsafe_allow_html=True,
        )
    else:
        st.caption("Nothing found in the documents.")

    gaps = dicts(r.get("dependency_gaps"))
    section("Dependency gaps", len(gaps))
    st.markdown(rows(gaps, "gap", "warn"), unsafe_allow_html=True)

    ch = dicts(r.get("delivery_challenges"))
    section("Delivery challenges", len(ch))
    st.markdown(rows(ch, "challenge", "warn"), unsafe_allow_html=True)
