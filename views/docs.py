import json

import pandas as pd
import streamlit as st

from agents import doc_agent
from analysis_ui import current_report, filtered_table, index_signature, need_report, section
from ui_style import finding, page_header

page_header(
    "Project agent",
    "Documentation generation",
    "User stories, a risk register and a clean action item list, generated from the findings of the three analysis agents.",
)


report = current_report()
need_report(report)

gen_col, load_col, _ = st.columns([1.2, 1.6, 3])
generate = gen_col.button("Generate documents", type="primary")
load = load_col.button("Load last generated", disabled=not doc_agent.DOCS_PATH.exists())

if generate:
    try:
        with st.spinner("Writing user stories and risk mitigations..."):
            st.session_state["docs"] = doc_agent.run(report)
            st.session_state["docs_sig"] = index_signature()
    except Exception as e:
        st.error(f"Document generation stopped: {e}")
if load:
    try:
        st.session_state["docs"] = json.loads(doc_agent.DOCS_PATH.read_text(encoding="utf-8"))
        st.session_state["docs_sig"] = index_signature()
    except (OSError, json.JSONDecodeError) as e:
        st.error(f"Could not read {doc_agent.DOCS_PATH}: {e}")

docs = st.session_state.get("docs") if st.session_state.get("docs_sig") == index_signature() else None
if not docs:
    st.info("Select Generate documents to create the three documents.")
    st.stop()

for w in docs.get("warnings", []):
    st.warning(w)

m1, m2, m3 = st.columns(3)
m1.metric("User stories", len(docs.get("user_stories", [])))
m2.metric("Risks in register", len(docs.get("risk_register", [])))
m3.metric("Action items", len(docs.get("action_items", [])))
st.caption("Acceptance criteria and mitigations are suggestions written by the AI. Everything else comes from your documents.")

tab_s, tab_r, tab_a = st.tabs(["User stories", "Risk register", "Action items"])

with tab_s:
    stories = docs.get("user_stories", [])
    if stories:
        st.markdown(
            "".join(
                finding(
                    f"{s['id']}  {s['story']}", "info", "Story",
                    [("Acceptance criteria (suggested)", "  ".join(f"{i}. {c}" for i, c in enumerate(s.get("acceptance_criteria", []), 1))),
                     ("Based on", s.get("based_on")), ("Source", s.get("source_file"))],
                )
                for s in stories
            ),
            unsafe_allow_html=True,
        )
        df = pd.DataFrame(stories)
        df["acceptance_criteria"] = df["acceptance_criteria"].apply(lambda c: " | ".join(c))
        st.download_button("Download user stories (CSV)", df.to_csv(index=False), "user_stories.csv", "text/csv")
    else:
        st.caption("No user stories were generated.")

with tab_r:
    register = docs.get("risk_register", [])
    filtered_table(register, ["id", "risk", "category", "severity", "owner", "status", "suggested_mitigation", "source_file", "evidence"],
                   ["category", "severity"], "reg")
    if register:
        st.download_button("Download risk register (CSV)", pd.DataFrame(register).to_csv(index=False), "risk_register.csv", "text/csv")

with tab_a:
    actions = docs.get("action_items", [])
    filtered_table(actions, ["id", "task", "owner", "due_date", "status", "note", "source_file", "evidence"],
                   ["owner", "status"], "docact")
    if actions:
        st.download_button("Download action items (CSV)", pd.DataFrame(actions).to_csv(index=False), "action_items.csv", "text/csv")

st.write("")
st.download_button("Download all three as one document (Markdown)", doc_agent.to_markdown(docs), "project_documentation.md", "text/markdown")
