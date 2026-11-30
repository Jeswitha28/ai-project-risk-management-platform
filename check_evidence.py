"""Check that the evidence quoted in the results really appears in the uploaded files.

Run from the risk_advisor folder:
    python check_evidence.py            (uses data/uploads/default)
    python check_evidence.py myproject  (uses data/uploads/myproject)
"""
import difflib
import json
import re
import sys
from pathlib import Path

from ingestion.loader import load_document

project = sys.argv[1] if len(sys.argv) > 1 else "default"
folder = Path("data/uploads") / project


def norm(text):
    """Lower-case letters and digits only, so dashes, quotes and spacing do not matter."""
    return " " + " ".join(re.findall(r"[a-z0-9]+", str(text).lower())) + " "


raw, texts = {}, {}
for path in sorted(folder.glob("*")):
    if path.is_file():
        try:
            raw[path.name] = load_document(path).text
            texts[path.name] = norm(raw[path.name])
        except Exception as e:
            print(f"Could not read {path.name}: {e}")
if not texts:
    sys.exit(f"No files found in {folder}")
print(f"Files in {folder}: {', '.join(texts)}\n")

findings = {}  # (source_file, evidence) -> {"title": ..., "where": [...]}


def collect(label, items):
    for x in items or []:
        if isinstance(x, dict) and x.get("evidence"):
            title = x.get("name") or x.get("task") or x.get("risk") or x.get("gap") or x.get("challenge") \
                or x.get("decision") or x.get("issue") or x.get("blocker") or ""
            entry = findings.setdefault((x.get("source_file", ""), x["evidence"]), {"title": title, "where": []})
            entry["where"].append(label)


results = json.loads(Path("outputs/results.json").read_text(encoding="utf-8"))
for sec, keys in {"scope": ["milestones", "responsibilities"],
                  "risk": ["schedule_risks", "dependency_gaps", "delivery_challenges"],
                  "blockers": ["pending_decisions", "unresolved_issues", "blockers", "action_items"]}.items():
    for k in keys:
        collect(f"{sec}.{k}", (results.get(sec) or {}).get(k))

docs_path = Path("outputs/documents.json")
if docs_path.exists():
    docs = json.loads(docs_path.read_text(encoding="utf-8"))
    collect("docs.risk_register", docs.get("risk_register"))
    collect("docs.action_items", docs.get("action_items"))

ok = 0
no_file = {}   # source name -> list of titles
differs = []   # (source, title, evidence, closest line)
elsewhere = []
for (source, evidence), info in findings.items():
    parts = [p for p in re.split(r"\.\.\.|…", evidence) if len(norm(p).split()) >= 3]
    found_in = [n for n, t in texts.items() if parts and all(norm(p) in t for p in parts)]
    if source in found_in:
        ok += 1
    elif found_in:
        elsewhere.append((source, info["title"], found_in[0]))
    elif source not in texts:
        no_file.setdefault(source or "(none)", []).append(info["title"])
    else:
        lines = [l.strip() for l in raw[source].splitlines() if l.strip()]
        close = difflib.get_close_matches(evidence, lines, n=1, cutoff=0.3)
        differs.append((source, info["title"], evidence, close[0] if close else "(no similar line found)"))

total = len(findings)
print(f"Checked {total} different evidence quotes (repeats in the documents are counted once)")
print(f"  Found in the named source file:                 {ok}")
print(f"  Named source file is not in the uploads folder: {sum(len(v) for v in no_file.values())}")
print(f"  Quote differs from the file's text:             {len(differs)}")
print(f"  Quote is in a different file than named:        {len(elsewhere)}")

if no_file:
    print("\n--- Source file not in the uploads folder ---")
    print("These files were used by the agents, but they are not in this folder now.")
    print("They are probably still in the vector index from an earlier upload.")
    for source, titles in no_file.items():
        print(f"  {source}: {len(titles)} findings, for example '{titles[0]}'")
if differs:
    print("\n--- Quote differs from the file's text (check these by hand) ---")
    for source, title, evidence, close in differs:
        print(f"\n[{source}] {title}\n  AI quote : {evidence}\n  File line: {close}")
if elsewhere:
    print("\n--- Quote is in a different file than named ---")
    for source, title, real in elsewhere:
        print(f"  '{title}' says {source}, but the text is in {real}")
