"""Helpers shared by the Overview and the three agent pages."""
import json
from difflib import SequenceMatcher
from pathlib import Path

import pandas as pd
import streamlit as st

from core import current_project, get_store

RESULTS_PATH = Path("outputs/results.json")
SEVERITY_ORDER = ["High", "Medium", "Low"]

# (label, report part, list key, field holding the item text)
TRACKED = [
    ("Schedule risks", "risk", "schedule_risks", "risk"),
    ("Dependency gaps", "risk", "dependency_gaps", "gap"),
    ("Blockers", "blockers", "blockers", "blocker"),
    ("Pending decisions", "blockers", "pending_decisions", "decision"),
    ("Action items", "blockers", "action_items", "task"),
]


def sev_kind(severity):
    s = str(severity).strip().lower()
    return {"high": "bad", "medium": "warn", "low": "done"}.get(s, "planned")


def forecast_kind(status):
    s = str(status).strip().lower()
    if any(w in s for w in ("risk", "late", "delay", "off")):
        return "bad"
    if any(w in s for w in ("watch", "caution")):
        return "warn"
    if any(w in s for w in ("track", "good", "healthy")):
        return "done"
    return "planned"


def check_error(section_data):
    """Show an error box if an agent returned an error. Returns True when it did."""
    if isinstance(section_data, dict) and "error" in section_data:
        st.error(f"{section_data['error']}. Run the analysis again. The raw reply is below.")
        st.code(section_data.get("raw", "") or "(empty reply)")
        return True
    return False


def section(title, count=None):
    suffix = f"  ({count})" if count is not None else ""
    st.markdown(f"#### {title}{suffix}")


def count(report, part, key):
    data = report.get(part, {})
    value = data.get(key, []) if isinstance(data, dict) else []
    return len(value) if isinstance(value, list) else 0


def dicts(items):
    return [i for i in (items or []) if isinstance(i, dict)]


def filtered_table(items, columns, filter_cols, key):
    """Table with a multiselect filter above it for each column in filter_cols."""
    items = dicts(items)
    if not items:
        st.caption("Nothing found in the documents.")
        return
    df = pd.DataFrame(items)
    df = df[[c for c in columns if c in df.columns] + [c for c in df.columns if c not in columns]]
    usable = [c for c in filter_cols if c in df.columns]
    if usable:
        for widget, col in zip(st.columns(len(usable)), usable):
            options = sorted(df[col].astype(str).unique())
            chosen = widget.multiselect(col.replace("_", " ").capitalize(), options, key=f"{key}_{col}")
            if chosen:
                df = df[df[col].astype(str).isin(chosen)]
    st.dataframe(df, hide_index=True)


def index_signature():
    """What is currently indexed for the project: (file, chunk count) pairs. Empty when nothing is indexed."""
    docs = get_store().list_documents(current_project())
    return tuple(sorted((d["File"], d["Chunks"]) for d in docs))


def current_report():
    """The analysis report, but only while it still matches the indexed documents."""
    report = st.session_state.get("report")
    sig = index_signature()
    if not report or not sig or st.session_state.get("report_sig") != sig:
        return None
    return report


# ---------- running the analysis ----------
def run_analysis():
    """Run the three agents on the indexed documents, store and save the report, and return it."""
    from agents import scope_agent, risk_agent, blocker_agent

    sig = index_signature()
    if not sig:
        raise RuntimeError("No documents are indexed yet")

    with st.spinner("Agent 1 of 3: scope and deliverables..."):
        scope = scope_agent.run()
    with st.spinner("Agent 2 of 3: risks and delivery forecast..."):
        risk = risk_agent.run()
    with st.spinner("Agent 3 of 3: blockers and action items..."):
        blockers = blocker_agent.run()

    report = {"scope": scope, "risk": risk, "blockers": blockers}
    st.session_state["report"] = report
    st.session_state["report_sig"] = sig
    try:
        RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
        RESULTS_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    except OSError:
        st.warning("The analysis finished, but results.json could not be saved.")
    return report


def previous_report():
    """The latest analysis available before a re-run: the one in this session, else the saved file."""
    rep = st.session_state.get("report")
    if rep:
        return rep
    if RESULTS_PATH.exists():
        try:
            return json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None
    return None


# ---------- before / after comparison ----------
def health_score(report):
    try:
        from agents import health

        return health.compute(report).get("overall")
    except Exception:
        return None


def _norm(text):
    return " ".join(str(text).lower().split())


def _items(report, part, key, field):
    data = (report or {}).get(part, {})
    lst = data.get(key, []) if isinstance(data, dict) else []
    return [str(i.get(field)) for i in lst if isinstance(i, dict) and i.get(field)]


def _is_same(text, others):
    """Treat reworded items as the same: the agents do not word things identically on every run."""
    n = _norm(text)
    return any(n == _norm(o) or SequenceMatcher(None, n, _norm(o)).ratio() >= 0.7 for o in others)


def compare(before, after):
    """Compare two reports. 'before' may be None (first analysis)."""
    out = {
        "first": before is None,
        "health_before": health_score(before) if before else None,
        "health_after": health_score(after),
        "rows": [],
        "new_items": {},
        "gone_items": {},
    }
    for label, part, key, field in TRACKED:
        new_list = _items(after, part, key, field)
        old_list = _items(before, part, key, field) if before else []
        out["rows"].append(
            {"label": label, "before": len(old_list) if before else None, "after": len(new_list)}
        )
        if before:
            out["new_items"][label] = [t for t in new_list if not _is_same(t, old_list)]
            out["gone_items"][label] = [t for t in old_list if not _is_same(t, new_list)]
    return out


def run_controls(key):
    """Run / load buttons. Stores the result in st.session_state['report']."""
    run_col, load_col, _ = st.columns([1, 1.6, 3])
    sig = index_signature()
    run = run_col.button("Run analysis", type="primary", key=f"run_{key}")
    load = load_col.button("Load last saved results", disabled=not RESULTS_PATH.exists() or not sig, key=f"load_{key}")

    if run and not sig:
        st.error("No documents are indexed yet. Open Upload documents, add your files and click Index documents first.")
        run = False

    if run:
        try:
            run_analysis()
        except Exception as e:
            st.error(f"The analysis stopped: {e}")

    if load:
        try:
            st.session_state["report"] = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
            st.session_state["report_sig"] = sig
        except (OSError, json.JSONDecodeError) as e:
            st.error(f"Could not read {RESULTS_PATH}: {e}")

    return current_report()


def need_report(report):
    """Stop the page with a clear message unless there is a report that matches the indexed documents."""
    if report:
        return
    if not index_signature():
        st.info("No documents are indexed yet. Open Upload documents, add your files and click Index documents. Then run the analysis.")
    elif st.session_state.get("report"):
        st.info("The indexed documents have changed since the last analysis. Click Run analysis to update the results.")
    else:
        st.info("No analysis yet. Click Run analysis (or Load last saved results) to see this page.")
    st.stop()