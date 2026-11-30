import streamlit as st

from analysis_ui import check_error, dicts, filtered_table, need_report, run_controls, section
from ui_style import finding, page_header, pill

page_header(
    "Project agent",
    "Blockers & actions",
    "Pending decisions, unresolved issues, blockers and the action items that follow from them.",
)
report = run_controls("blockers")
need_report(report)

b = report.get("blockers", {})


def rows(items, title_key, kind, tag=""):
    return "".join(
        finding(x.get(title_key, ""), kind, tag, [("Evidence", x.get("evidence")), ("Source", x.get("source_file"))])
        for x in items
    ) or "Nothing found in the documents."


if not check_error(b):
    dec = dicts(b.get("pending_decisions"))
    section("Pending decisions", len(dec))
    st.markdown(rows(dec, "decision", "info"), unsafe_allow_html=True)

    iss = dicts(b.get("unresolved_issues"))
    section("Unresolved issues", len(iss))
    st.markdown(rows(iss, "issue", "warn"), unsafe_allow_html=True)

    blk = dicts(b.get("blockers"))
    section("Blockers", len(blk))
    st.markdown(
        "".join(
            finding(x.get("blocker", ""), "bad", "Blocker",
                    [("Blocking", x.get("blocking_what")), ("Evidence", x.get("evidence")),
                     ("Source", x.get("source_file"))])
            for x in blk
        ) or "Nothing found in the documents.",
        unsafe_allow_html=True,
    )

    acts = dicts(b.get("action_items"))
    section("Action items", len(acts))
    if acts:
        tally = {}
        for a in acts:
            k = str(a.get("status", "Not mentioned"))
            tally[k] = tally.get(k, 0) + 1
        kinds = {"done": "done", "blocked": "bad", "in progress": "warn"}
        st.markdown(" ".join(pill(f"{k}: {v}", kinds.get(k.strip().lower(), "planned")) for k, v in tally.items()),
                    unsafe_allow_html=True)
    filtered_table(acts, ["task", "owner", "due_date", "status", "source_file", "evidence"],
                   ["owner", "status", "source_file"], "act")
