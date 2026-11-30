import streamlit as st

from agents import assistant
from analysis_ui import current_report
from core import current_project
from ui_style import page_header

page_header(
    "Project insight",
    "Project assistant",
    "Ask about scope, risks, blockers or status. Answers come only from your documents, with the source file named.",
)

EXAMPLES = ["Are we on track for the deadline?", "What are the biggest risks?",
            "What is blocking testing?", "Who owns the login module?"]

chat = st.session_state.setdefault("chat", [])

top_left, top_right = st.columns([6, 1.4])
if chat and top_right.button("Clear chat"):
    st.session_state["chat"] = []
    st.rerun()

if not chat:
    st.caption("Try one of these:")
    cols = st.columns(len(EXAMPLES))
    for col, q in zip(cols, EXAMPLES):
        if col.button(q, key=f"ex_{q}"):
            st.session_state["pending"] = q
            st.rerun()


def show_sources(sources, used_summary):
    cited = [s for s in sources if s.get("cited")]
    shown = cited or sources
    if not shown and not used_summary:
        return
    with st.expander(f"Sources ({len(shown)} passage{'s' if len(shown) != 1 else ''})"):
        if used_summary:
            st.caption("Also used: the analysis summary (forecast, health score, top risks and blockers).")
        for s in shown:
            st.markdown(f"**{s['filename']}**  \nchunk {s['chunk_index']}, match score {s['score']}")
            st.text(s["text"][:500])


for m in chat:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])
        if m["role"] == "assistant":
            show_sources(m.get("sources", []), m.get("used_summary", False))

typed = st.chat_input("Ask a question about your project")
question = typed or st.session_state.pop("pending", None)

if question:
    with st.chat_message("user"):
        st.markdown(question)
    history = [{"role": m["role"], "content": m["content"]} for m in chat]
    with st.chat_message("assistant"):
        try:
            with st.spinner("Searching the documents..."):
                result = assistant.answer(question, history=history, project_id=current_project(),
                                          use_analysis=bool(current_report()))
        except Exception as e:
            result = {"answer": f"Something went wrong: {e}", "sources": [], "used_summary": False}
        st.markdown(result["answer"])
        show_sources(result["sources"], result["used_summary"])
    chat.append({"role": "user", "content": question})
    chat.append({"role": "assistant", "content": result["answer"],
                 "sources": result["sources"], "used_summary": result["used_summary"]})
