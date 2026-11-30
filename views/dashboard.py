import pandas as pd
import streamlit as st

from agents import health
from analysis_ui import forecast_kind, run_controls
from ui_style import banner, page_header

page_header(
    "Insight",
    "Project insights & risk summary",
    "Health score, extracted risks, action items and scope in one view",
)

report = run_controls("dashboard")
st.write("")

if not report:
    st.info("No analysis yet. Upload documents, then select Run analysis.")
    st.stop()


# ---------- helpers ----------
def section(name):
    sec = report.get(name, {})
    return sec if isinstance(sec, dict) and "error" not in sec else {}


def rows(sec, key):
    """List of dicts for report[sec][key]; drops 'Not mentioned' placeholders."""
    out = []
    for x in section(sec).get(key, []) or []:
        if isinstance(x, dict):
            out.append(x)
        elif str(x).strip().lower() != "not mentioned":
            out.append({"text": str(x)})
    return out


def table(data, cols):
    """cols = {column title: key in the json}"""
    return pd.DataFrame(
        [{title: r.get(key, "-") for title, key in cols.items()} for r in data],
        columns=list(cols),
    )


TODAY = pd.Timestamp.today().normalize()


def is_overdue(r):
    due = pd.to_datetime(r.get("due_date"), errors="coerce", dayfirst=True)
    done = str(r.get("status", "")).strip().lower() in ("done", "completed", "complete")
    return bool(pd.notna(due) and due < TODAY and not done)


# ---------- data ----------
hs = health.compute(report)
overall = hs.get("overall")

schedule_risks = rows("risk", "schedule_risks")
gaps = rows("risk", "dependency_gaps")
challenges = rows("risk", "delivery_challenges")
blockers = rows("blockers", "blockers")
decisions = rows("blockers", "pending_decisions")
issues = rows("blockers", "unresolved_issues")
actions = rows("blockers", "action_items")
for a in actions:
    a["overdue"] = "Overdue" if is_overdue(a) else ""

scope = section("scope")
goals = rows("scope", "goals")
deliverables = rows("scope", "deliverables")
milestones = rows("scope", "milestones")
responsibilities = rows("scope", "responsibilities")
overdue_count = sum(1 for a in actions if a["overdue"])

# ---------- 1. forecast banner ----------
fc = section("risk").get("delivery_forecast", {}) or {}
if fc:
    status = fc.get("status", "Not mentioned")
    banner(f"Delivery forecast: {status}", fc.get("reason", ""), forecast_kind(status))

# ---------- 2. top metrics ----------
c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("Health score", "n/a" if overall is None else f"{overall}/100")
c2.metric("Schedule risks", len(schedule_risks))
c3.metric("Blockers", len(blockers))
c4.metric("Action items", len(actions))
c5.metric("Overdue actions", overdue_count)
c6.metric("Deliverables", len(deliverables))
if isinstance(overall, (int, float)):
    st.progress(min(max(int(overall), 0), 100) / 100)

st.write("")

# ---------- 3. charts ----------
left, mid, right = st.columns(3)

with left:
    st.subheader("Health breakdown")
    source = hs.get("dimensions") or hs.get("breakdown") or hs.get("scores") or hs
    dims = {}

    def num(v):
        """Pull a number out of a plain value or a dict like {'score': 80}."""
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            return v
        if isinstance(v, dict):
            for key in ("score", "value", "points"):
                if isinstance(v.get(key), (int, float)):
                    return v[key]
        return None

    if isinstance(source, dict):
        for k, v in source.items():
            if k != "overall" and num(v) is not None:
                dims[str(k).replace("_", " ").title()] = num(v)
    elif isinstance(source, list):
        for item in source:
            if isinstance(item, dict):
                label = (item.get("dimension") or item.get("name")
                         or item.get("label") or item.get("title"))
                val = num(item)
                if label and val is not None:
                    dims[str(label).replace("_", " ").title()] = val

    if dims:
        st.bar_chart(pd.Series(dims, name="score"))
    else:
        st.caption("No dimension scores found. See 'Raw health output' at the bottom.")

with mid:
    st.subheader("Risks by severity")
    if schedule_risks:
        sev = (
            pd.Series([str(r.get("severity", "Unspecified")).title() for r in schedule_risks])
            .value_counts()
            .reindex(["High", "Medium", "Low"], fill_value=0)
        )
        st.bar_chart(sev)
    else:
        st.caption("No risks extracted.")

with right:
    st.subheader("Action items by status")
    if actions:
        st.bar_chart(pd.Series([str(a.get("status", "Unknown")) for a in actions]).value_counts())
    else:
        st.caption("No action items.")

st.write("")

# ---------- 4. tabs ----------
tab_scope, tab_risk, tab_dep, tab_action, tab_block = st.tabs(
    ["Scope summary", "Risk register", "Dependencies & challenges", "Action items", "Blockers & decisions"]
)

with tab_scope:
    tl = scope.get("timeline", {}) or {}
    if tl:
        st.markdown(f"**Timeline:** {tl.get('start', 'Not mentioned')}  to  {tl.get('end', 'Not mentioned')}")
    g1, g2 = st.columns(2)
    with g1:
        st.markdown("**Goals**")
        if goals:
            for g in goals:
                st.markdown(f"- {g.get('text', g)}")
        else:
            st.caption("Not found in the uploaded documents. Upload the proposal or SRS to fill this in.")
    with g2:
        st.markdown("**Deliverables**")
        if deliverables:
            for d in deliverables:
                st.markdown(f"- {d.get('text', d)}")
        else:
            st.caption("Not found in the uploaded documents. Upload the proposal or SRS to fill this in.")
    st.markdown("**Milestones**")
    st.dataframe(
        table(milestones, {"Milestone": "name", "Date": "date", "Source": "source_file"}),
        hide_index=True,
    )
    st.markdown("**Responsibilities**")
    st.dataframe(
        table(responsibilities, {"Person": "person", "Task": "task", "Source": "source_file"}),
        hide_index=True,
    )

with tab_risk:
    options = sorted({str(r.get("severity", "Unspecified")).title() for r in schedule_risks})
    chosen = st.multiselect("Filter by severity", options)
    df = table(
        schedule_risks,
        {
            "Risk": "risk",
            "Severity": "severity",
            "Why it matters": "why_it_matters",
            "Evidence": "evidence",
            "Source": "source_file",
        },
    )
    if chosen and not df.empty:
        df = df[df["Severity"].astype(str).str.title().isin(chosen)]
    st.dataframe(df, hide_index=True)
    st.download_button(
        "Download risk register (CSV)", df.to_csv(index=False).encode("utf-8-sig"),
        "risk_register.csv", "text/csv",
    )

with tab_dep:
    st.markdown("**Dependency gaps**")
    st.dataframe(
        table(gaps, {"Gap": "gap", "Evidence": "evidence", "Source": "source_file"}),
        hide_index=True,
    )
    st.markdown("**Delivery challenges**")
    st.dataframe(
        table(challenges, {"Challenge": "challenge", "Evidence": "evidence", "Source": "source_file"}),
        hide_index=True,
    )

with tab_action:
    df = table(
        actions,
        {
            "Task": "task",
            "Owner": "owner",
            "Due": "due_date",
            "Status": "status",
            "Flag": "overdue",
            "Source": "source_file",
        },
    )
    st.dataframe(df, hide_index=True)
    st.download_button(
        "Download action items (CSV)", df.to_csv(index=False).encode("utf-8-sig"),
        "action_items.csv", "text/csv",
    )

with tab_block:
    st.markdown("**Blockers**")
    st.dataframe(
        table(blockers, {"Blocker": "blocker", "Blocking": "blocking_what",
                         "Evidence": "evidence", "Source": "source_file"}),
        hide_index=True,
    )
    st.markdown("**Pending decisions**")
    st.dataframe(
        table(decisions, {"Decision": "decision", "Evidence": "evidence", "Source": "source_file"}),
        hide_index=True,
    )
    st.markdown("**Unresolved issues**")
    st.dataframe(
        table(issues, {"Issue": "issue", "Evidence": "evidence", "Source": "source_file"}),
        hide_index=True,
    )

