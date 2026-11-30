"""Documentation Generation Agent.

Turns the findings already saved by the three analysis agents (outputs/results.json)
into three project documents:
  1. user stories        (the AI writes the wording; every story names the item it is based on)
  2. risk register       (built from the risk findings; the AI only adds a suggested mitigation)
  3. action item list    (built in plain Python: duplicates merged, conflicting entries noted)
"""
import json
import re
from pathlib import Path

from agents.llm import ask_llm_json

RESULTS_PATH = Path("outputs/results.json")
DOCS_PATH = Path("outputs/documents.json")
NOT = "Not mentioned"
STOP = {"the", "a", "an", "to", "for", "of", "and", "with", "by"}

STORY_PROMPT = """You are a business analyst. Write user stories for the project below.
Use ONLY the goals, deliverables, milestones and tasks given. Do not invent features.
Write at most 8 stories, one or two per deliverable.
Use roles that appear in the goals or tasks (for example student or admin). If no role is clear, use "user".
"based_on" must be copied exactly from a deliverable, milestone name or task name given below.
Each story needs two or three short acceptance criteria that describe how the team can check the story is done.
Return ONLY valid JSON in exactly this shape:
{"user_stories": [{"role": "...", "want": "...", "benefit": "...", "acceptance_criteria": ["...", "..."], "based_on": "..."}]}

PROJECT:
{context}
"""

MITIGATION_PROMPT = """You are a project risk adviser. For each risk below, write one short, practical mitigation (one sentence).
Use only the risk and the evidence given. Do not invent names, dates or numbers.
Return ONLY valid JSON in exactly this shape:
{"mitigations": [{"id": "R-01", "suggested_mitigation": "..."}]}

RISKS:
{context}
"""


# ---------- small helpers ----------
def _dicts(items):
    return [i for i in (items or []) if isinstance(i, dict)]


def _key(text):
    """Lower-case words without punctuation, brackets or filler words, so near-identical text matches."""
    t = re.sub(r"\(.*?\)", " ", str(text).lower())
    return " ".join(w for w in re.findall(r"[a-z0-9]+", t) if w not in STOP)


def _known(value):
    return bool(value) and str(value).strip().lower() != NOT.lower()


def _same(a, b):
    return str(a).strip().lower() == str(b).strip().lower()


def load_saved_results():
    if RESULTS_PATH.exists():
        return json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
    return None


# ---------- 1. action items (no AI) ----------
def build_action_items(blockers):
    groups = {}
    for a in _dicts(blockers.get("action_items")):
        k = _key(a.get("task", ""))
        if k:
            groups.setdefault(k, []).append(a)

    items = []
    for group in groups.values():
        # keep the entry with the most known fields and the longest evidence
        group.sort(
            key=lambda a: (sum(_known(a.get(f)) for f in ("owner", "due_date", "status")), len(str(a.get("evidence", "")))),
            reverse=True,
        )
        main, notes = group[0], []
        for other in group[1:]:
            diffs = []
            for field, label in (("owner", "owner"), ("due_date", "due"), ("status", "status")):
                if _known(other.get(field)) and _known(main.get(field)) and not _same(other[field], main[field]):
                    diffs.append(f"{label} {other[field]}")
            if diffs:
                notes.append(f"{other.get('source_file', 'another file')} lists {', '.join(diffs)}")
        items.append({
            "task": main.get("task", ""),
            "owner": main.get("owner", NOT),
            "due_date": main.get("due_date", NOT),
            "status": main.get("status", NOT),
            "source_file": main.get("source_file", NOT),
            "evidence": main.get("evidence", ""),
            "note": "; ".join(notes),
        })
    for n, item in enumerate(items, 1):
        item["id"] = f"A-{n:02d}"
    return [{"id": i["id"], **{k: v for k, v in i.items() if k != "id"}} for i in items]


# ---------- 2. risk register ----------
def build_risk_rows(risk):
    sources = [("schedule_risks", "risk", "Schedule"), ("dependency_gaps", "gap", "Dependency"),
               ("delivery_challenges", "challenge", "Delivery")]
    seen, rows = set(), []
    for section, field, category in sources:
        for x in _dicts(risk.get(section)):
            evidence = x.get("evidence", "")
            k = _key(evidence) or _key(x.get(field, ""))
            if k in seen:
                continue
            seen.add(k)
            severity = str(x.get("severity", NOT)).strip().title() if _known(x.get("severity")) else NOT
            rows.append({
                "risk": x.get(field, ""), "category": category, "severity": severity, "owner": NOT,
                "status": "Open", "evidence": evidence, "source_file": x.get("source_file", NOT),
            })
    rank = {"High": 0, "Medium": 1, "Low": 2}
    rows.sort(key=lambda r: rank.get(r["severity"], 3))
    for n, r in enumerate(rows, 1):
        r["id"] = f"R-{n:02d}"
    return [{"id": r["id"], **{k: v for k, v in r.items() if k != "id"}} for r in rows]


def add_mitigations(rows, warnings):
    if not rows:
        return rows
    context = json.dumps([{"id": r["id"], "risk": r["risk"], "evidence": r["evidence"]} for r in rows], ensure_ascii=False)
    reply = ask_llm_json(MITIGATION_PROMPT.replace("{context}", context))
    if "error" in reply:
        warnings.append(f"Mitigations could not be generated: {reply['error']}")
        reply = {}
    by_id = {m.get("id"): m.get("suggested_mitigation", "") for m in _dicts(reply.get("mitigations"))}
    for r in rows:
        r["suggested_mitigation"] = by_id.get(r["id"]) or "No suggestion generated"
    return rows


# ---------- 3. user stories ----------
def _source_for(based_on, scope, action_items):
    k = _key(based_on)
    pool = ([(m.get("name", ""), m.get("source_file")) for m in _dicts(scope.get("milestones"))]
            + [(a["task"], a["source_file"]) for a in action_items]
            + [(r.get("task", ""), r.get("source_file")) for r in _dicts(scope.get("responsibilities"))])
    for name, source in pool:
        nk = _key(name)
        if k and nk and (k in nk or nk in k):
            return source or NOT
    return "Scope agent summary"


def build_user_stories(scope, action_items, warnings):
    context = json.dumps({
        "goals": scope.get("goals", []),
        "deliverables": scope.get("deliverables", []),
        "milestones": [m.get("name", "") for m in _dicts(scope.get("milestones"))],
        "tasks": [{"task": a["task"], "owner": a["owner"]} for a in action_items],
    }, ensure_ascii=False)
    reply = ask_llm_json(STORY_PROMPT.replace("{context}", context))
    if "error" in reply:
        warnings.append(f"User stories could not be generated: {reply['error']}")
        return []
    stories = []
    for n, s in enumerate(_dicts(reply.get("user_stories")), 1):
        role, want, benefit = (str(s.get(k, "")).strip().rstrip(".") for k in ("role", "want", "benefit"))
        if not (role and want):
            continue
        article = "an" if role[0].lower() in "aeiou" else "a"
        text = f"As {article} {role}, I want {want}" + (f", so that {benefit}." if benefit else ".")
        based_on = s.get("based_on", NOT)
        stories.append({
            "id": f"STORY-{n:02d}", "story": text,
            "acceptance_criteria": [str(c) for c in (s.get("acceptance_criteria") or [])],
            "based_on": based_on, "source_file": _source_for(based_on, scope, action_items),
        })
    return stories


# ---------- main entry ----------
def run(report=None):
    report = report or load_saved_results()
    if not report:
        raise ValueError("No analysis results found. Run the analysis first.")
    warnings = []
    parts = {}
    for name in ("scope", "risk", "blockers"):
        section = report.get(name) or {}
        if "error" in section:
            warnings.append(f"The {name} section has an error, so it was left out. Run the analysis again.")
            section = {}
        parts[name] = section

    action_items = build_action_items(parts["blockers"])
    docs = {
        "user_stories": build_user_stories(parts["scope"], action_items, warnings),
        "risk_register": add_mitigations(build_risk_rows(parts["risk"]), warnings),
        "action_items": action_items,
        "warnings": warnings,
    }
    DOCS_PATH.parent.mkdir(parents=True, exist_ok=True)
    DOCS_PATH.write_text(json.dumps(docs, indent=2, ensure_ascii=False), encoding="utf-8")
    return docs


def to_markdown(docs):
    """One readable document with all three parts."""
    out = ["# Project documentation", "",
           "Generated from the uploaded project documents. Acceptance criteria and mitigations are AI suggestions; "
           "everything else comes from the documents.", "", "## User stories", ""]
    for s in docs.get("user_stories", []):
        out.append(f"**{s['id']}** {s['story']}")
        out += [f"- {c}" for c in s.get("acceptance_criteria", [])]
        out += [f"- Based on: {s['based_on']} ({s['source_file']})", ""]
    out += ["## Risk register", "", "| ID | Risk | Category | Severity | Suggested mitigation | Source |", "|---|---|---|---|---|---|"]
    for r in docs.get("risk_register", []):
        cells = [r["id"], r["risk"], r["category"], r["severity"], r.get("suggested_mitigation", ""), r["source_file"]]
        out.append("| " + " | ".join(str(c).replace("|", "/") for c in cells) + " |")
    out += ["", "## Action items", "", "| ID | Task | Owner | Due | Status | Source | Note |", "|---|---|---|---|---|---|---|"]
    for a in docs.get("action_items", []):
        cells = [a["id"], a["task"], a["owner"], a["due_date"], a["status"], a["source_file"], a.get("note", "")]
        out.append("| " + " | ".join(str(c).replace("|", "/") for c in cells) + " |")
    return "\n".join(out) + "\n"
