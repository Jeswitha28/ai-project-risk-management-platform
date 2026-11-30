import streamlit as st

from ui_style import apply_theme

st.set_page_config(page_title="Project Intelligence", layout="wide")
apply_theme()

overview = st.Page("views/overview.py", title="Overview", icon=":material/dashboard:", default=True)
upload = st.Page("views/upload.py", title="Upload documents", icon=":material/upload:")
search = st.Page("views/search.py", title="Semantic search", icon=":material/search:")
scope = st.Page("views/scope.py", title="Scope & deliverables", icon=":material/target:")
risk = st.Page("views/risk.py", title="Risk intelligence", icon=":material/shield:")
blockers = st.Page("views/blockers.py", title="Blockers & actions", icon=":material/checklist:")
docs = st.Page("views/docs.py", title="Documentation", icon=":material/description:")
health = st.Page("views/health.py", title="Project health", icon=":material/monitor_heart:")
dashboard = st.Page("views/dashboard.py", title="Insights dashboard", icon=":material/insights:")
assistant = st.Page("views/assistant.py", title="Project assistant", icon=":material/chat:")

page = st.navigation(
    [overview, upload, search, scope, risk, blockers, docs, dashboard, health, assistant],
    position="hidden",
)
with st.sidebar:
    st.markdown(
        '<div class="brand"><div class="logo">PI</div><div>'
        '<div class="t1">Project Intelligence</div><div class="t2">AI PROJECT WORKSPACE</div>'
        "</div></div>",
        unsafe_allow_html=True,
    )
    st.markdown('<div class="navlabel">WORKSPACE</div>', unsafe_allow_html=True)
    for p in (overview, upload, search):
        st.page_link(p)
    st.markdown('<div class="navlabel">PROJECT AGENTS</div>', unsafe_allow_html=True)
    for p in (scope, risk, blockers, docs):
        st.page_link(p)
    st.markdown('<div class="navlabel">INSIGHT</div>', unsafe_allow_html=True)
    for p in (dashboard, health, assistant):
        st. page_link(p)
    st.markdown('<div class="navlabel">PROJECT</div>', unsafe_allow_html=True)
    st.text_input("Active project", value="default", key="project_name")
    st.markdown('<div class="sidefoot">Local-first project workspace</div>', unsafe_allow_html=True)

page.run()
