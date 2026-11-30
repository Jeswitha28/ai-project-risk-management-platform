"""Shared helpers used by several pages."""
import hashlib
import json
import re
from datetime import datetime
from pathlib import Path

import streamlit as st

from ingestion.loader import load_document
from rag.chunker import chunk_document
from rag.vector_store import VectorStore

UPLOAD_DIR = Path("data/uploads")
SUPPORTED_TYPES = ["pdf", "docx", "csv", "txt"]


@st.cache_resource
def get_store():
    return VectorStore()


def clean_project_id(name):
    cleaned = re.sub(r"[^a-z0-9_-]+", "-", name.strip().lower()).strip("-")
    return cleaned or "default"


def current_project():
    return clean_project_id(st.session_state.get("project_name", "default"))


# ---------- manifest: remembers which files are indexed ----------
def _manifest_path(project_id):
    return UPLOAD_DIR / project_id / "manifest.json"


def save_manifest(project_id, manifest):
    p = _manifest_path(project_id)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def load_manifest(project_id):
    manifest = {"files": {}, "log": []}
    p = _manifest_path(project_id)
    if p.exists():
        try:
            manifest = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            pass

    # Register files indexed before the manifest existed
    folder = UPLOAD_DIR / project_id
    changed = False
    if folder.exists():
        for f in folder.iterdir():
            if (
                f.is_file()
                and f.suffix.lower().lstrip(".") in SUPPORTED_TYPES
                and f.name not in manifest["files"]
            ):
                manifest["files"][f.name] = {
                    "hash": hashlib.sha256(f.read_bytes()).hexdigest(),
                    "chunks": "-",
                    "indexed_at": "earlier upload",
                }
                changed = True
    if changed:
        save_manifest(project_id, manifest)
    return manifest


def _hash(uploaded_file):
    return hashlib.sha256(bytes(uploaded_file.getbuffer())).hexdigest()


def is_already_indexed(project_id, uploaded_file):
    """True if a file with exactly this content is already indexed (any file name)."""
    h = _hash(uploaded_file)
    return any(v["hash"] == h for v in load_manifest(project_id)["files"].values())


def _delete_old_chunks(store, filename):
    """Best effort: remove existing chunks of this file from Chroma. Returns number removed."""
    col = None
    for attr in ("collection", "_collection", "col"):
        col = getattr(store, attr, None)
        if col is not None:
            break
    if col is None:
        return 0
    before = col.count()
    for key in ("filename", "source_file", "source", "file_name"):
        try:
            col.delete(where={key: filename})
        except Exception:
            pass
    return before - col.count()


def index_file(uploaded_file, project_id, store, chunk_size, overlap):
    """Returns (doc, n_chunks, status) where status is 'new', 'updated' or 'skipped'."""
    name = Path(uploaded_file.name).name
    data = bytes(uploaded_file.getbuffer())
    file_hash = hashlib.sha256(data).hexdigest()

    manifest = load_manifest(project_id)
    now = datetime.now().strftime("%d %b %Y %H:%M")

    # Same content already indexed (under any name): skip
    if any(v["hash"] == file_hash for v in manifest["files"].values()):
        return None, 0, "skipped"

    # Same name, changed content: remove old chunks first
    status = "new"
    if name in manifest["files"]:
        status = "updated"
        

    folder = UPLOAD_DIR / project_id
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / name
    path.write_bytes(data)

    doc = load_document(path)
    doc.project_id = project_id
    chunks = chunk_document(doc, chunk_size, overlap)
    store.add_chunks(chunks)

    manifest["files"][name] = {"hash": file_hash, "chunks": len(chunks), "indexed_at": now}
    manifest["log"].append(
        {"time": now, "file": name, "status": status, "chunks": len(chunks)}
    )
    save_manifest(project_id, manifest)
    return doc, len(chunks), status