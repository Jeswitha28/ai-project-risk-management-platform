import html

import pandas as pd
import streamlit as st

from analysis_ui import compare, previous_report, run_analysis
from core import (
    SUPPORTED_TYPES,
    current_project,
    get_store,
    index_file,
    load_manifest,
)
from ui_style import formats, page_header, pill

page_header(
    "Document ingestion",
    "Upload documents",
    "Add a mixed-format batch. Each file is processed independently and indexed for semantic search.",
)

store = get_store()
project_id = current_project()

# changing this number empties the uploader box after indexing
if "uploader_key" not in st.session_state:
    st.session_state.uploader_key = 0


def file_row(name, detail, label="Indexed", kind="done"):
    st.markdown(
        f'<div class="row row-{kind}"><div><div class="name">{html.escape(name)}</div>'
        f'<div class="detail">{html.escape(detail)}</div></div>{pill(label, kind)}</div>',
        unsafe_allow_html=True,
    )


def show_comparison(c):
    st.write("")
    st.subheader("What changed after the new documents")
    if c.get("error"):
        st.error(f"The analysis could not be re-run: {c['error']}")
        return
    if c["first"]:
        st.caption("This is the first analysis, so there is nothing earlier to compare with.")

    h0, h1 = c["health_before"], c["health_after"]
    cols = st.columns(len(c["rows"]) + 1)
    h_delta = None if (h0 is None or h1 is None) else round(h1 - h0, 1)
    cols[0].metric("Health score", "n/a" if h1 is None else f"{h1}/100", h_delta)
    for col, r in zip(cols[1:], c["rows"]):
        d = None if r["before"] is None else r["after"] - r["before"]
        # more risks / blockers is worse, so an increase is shown in red
        col.metric(r["label"], r["after"], d, delta_color="inverse")

    for label, items in c.get("new_items", {}).items():
        if items:
            with st.expander(f"New {label.lower()} found ({len(items)})", expanded=True):
                for t in items:
                    st.markdown(f"- {t}")
    for label, items in c.get("gone_items", {}).items():
        if items:
            with st.expander(f"No longer mentioned: {label.lower()} ({len(items)})"):
                for t in items:
                    st.markdown(f"- {t}")
    st.caption("Items are matched by meaning of the wording, so a reworded item may show up as new or removed.")


with st.container(border=True):
    files = st.file_uploader(
        "Choose files",
        type=SUPPORTED_TYPES,
        accept_multiple_files=True,
        label_visibility="collapsed",
        key=f"uploader_{st.session_state.uploader_key}",
    )
    st.markdown('<div class="subhead">Supported formats</div>', unsafe_allow_html=True)
    st.markdown(formats([t.upper() for t in SUPPORTED_TYPES]), unsafe_allow_html=True)
    st.markdown(
        f'<div class="note">Indexing into project <b>{html.escape(project_id)}</b>. '
        "Files already indexed are skipped automatically.</div>",
        unsafe_allow_html=True,
    )

with st.expander("Chunk settings"):
    chunk_size = st.slider("Chunk size (characters)", 200, 1000, 600, 50)
    overlap = st.slider("Overlap (characters)", 0, 200, 100, 10)
    st.caption("Smaller chunks give more precise answers. Larger chunks keep more context.")

auto_rerun = st.checkbox(
    "Re-run the analysis automatically when new documents are indexed",
    value=True,
    key="auto_rerun",
)

# ---------- index button ----------
if st.button("Index documents", type="primary", disabled=not files):
    rows = []
    counts = {"new": 0, "updated": 0, "skipped": 0, "failed": 0}
    progress = st.progress(0)
    for i, f in enumerate(files, 1):
        try:
            with st.spinner(f"Indexing {f.name}..."):
                doc, n_chunks, status = index_file(f, project_id, store, chunk_size, overlap)
            if status == "skipped":
                rows.append((f.name, "Already indexed, nothing added", "Skipped", "warn"))
            else:
                tag = "Updated" if status == "updated" else "Indexed"
                rows.append((doc.filename, f"{len(doc.text):,} characters, {n_chunks} chunks", tag, "done"))
            counts[status] += 1
        except Exception as e:
            rows.append((f.name, str(e), "Failed", "bad"))
            counts["failed"] += 1
        progress.progress(i / len(files))

    indexed_n = counts["new"] + counts["updated"]

    # re-run the analysis only when something really changed
    comparison = None
    if auto_rerun and indexed_n > 0:
        before = previous_report()
        try:
            after = run_analysis()
            comparison = compare(before, after)
        except Exception as e:
            comparison = {"error": str(e)}

    st.session_state.last_results = {
        "rows": rows,
        "summary": f"{indexed_n} indexed, {counts['skipped']} skipped, {counts['failed']} failed.",
        "has_failed": counts["failed"] > 0,
        "comparison": comparison,
        "stale": (not auto_rerun) and indexed_n > 0,
    }
    st.session_state.uploader_key += 1  # clears the uploader box
    st.rerun()

# ---------- result of the last indexing run ----------
last = st.session_state.get("last_results")
if last:
    for row in last["rows"]:
        file_row(*row)
    if last["has_failed"]:
        st.warning(last["summary"])
    else:
        st.success(last["summary"])
    if last.get("stale"):
        st.info("New documents were indexed. Open Overview and click Run analysis to update the results.")
    if last.get("comparison"):
        show_comparison(last["comparison"])

# ---------- Documents already in the knowledge base ----------
st.write("")
st.subheader("Indexed documents")
indexed = load_manifest(project_id)["files"]
if indexed:
    st.dataframe(
        pd.DataFrame(
            [
                {"File": n, "Chunks": v.get("chunks", "-"), "Indexed at": v.get("indexed_at", "-")}
                for n, v in indexed.items()
            ]
        ),
        hide_index=True,
    )
else:
    st.caption("No documents indexed yet.")

# ---------- Upload log ----------
st.write("")
st.subheader("Upload log")
log = [x for x in load_manifest(project_id).get("log", []) if x.get("status") != "skipped"]
if log:
    df = pd.DataFrame(log[::-1]).rename(
        columns={"time": "Time", "file": "File", "status": "Status", "chunks": "Chunks added"}
    )
    st.dataframe(df, hide_index=True)
else:
    st.caption("No uploads yet for this project.")