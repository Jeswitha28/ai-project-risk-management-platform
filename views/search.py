import html

import streamlit as st

from core import current_project, get_store
from ui_style import page_header, pill

page_header(
    "Knowledge base",
    "Semantic search",
    "Ask a question in plain language. The closest passages from your indexed documents come back with their source.",
)

store = get_store()
project_id = current_project()

question = st.text_input(
    "Question",
    placeholder="For example: What is blocking the notification module?",
    label_visibility="collapsed",
)
with st.expander("Search settings"):
    top_k = st.slider("Number of results", 1, 10, 3)

if not question:
    st.caption("Type a question to search the indexed documents of this project.")
else:
    hits = store.search(question, project_id=project_id, top_k=top_k)
    if not hits:
        st.warning("No documents are indexed for this project. Add files on the Upload documents page first.")
    for i, hit in enumerate(hits, 1):
        best = " hit-best" if i == 1 else ""
        best_pill = pill("Best match", "info") if i == 1 else ""
        st.markdown(
            f'<div class="hit{best}"><div class="hit-top"><span class="hit-file">{html.escape(str(hit["filename"]))}</span>{best_pill}</div>'
            f'<div class="hit-meta"><span>Chunk {html.escape(str(hit["chunk_index"]))}</span>'
            f'<span>Score {html.escape(str(hit["score"]))}</span></div>'
            f'<div class="hit-text">{html.escape(str(hit["text"]))}</div></div>',
            unsafe_allow_html=True,
        )
