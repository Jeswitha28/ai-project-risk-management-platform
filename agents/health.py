"""Project Health Scoring Module.

Plain Python, no AI calls: the same findings always give the same score, and every
point lost is explained. Three dimensions, each scored 0-100:
  Scope clarity  (30%)  - are goals, deliverables, dates and owners known?
  Timeline risk  (40%)  - how many schedule risks, gaps and challenges, and how severe?
  Blockers       (30%)  - how many blockers, open issues, pending decisions, blocked tasks?
Overall score = weighted average. 75+ Healthy, 50-74 Needs attention, below 50 At risk.
"""
NOT = "Not mentioned"
WEIGHTS = {"Scope clarity": 0.30, "Timeline risk": 0.40, "Blockers": 0.30}

# points taken off a 100-point start
RISK_PENALTY = {"high": 10, "medium": 5, "low": 2}
RISK_PENALTY_UNRATED = 4
GAP_PENALTY, CHALLENGE_PENALTY = 2, 2
FORECAST_PENALTY = {"at risk": 10, "late": 20, "delayed": 20, "off track": 20}
BLOCKER_PENALTY, ISSUE_PENALTY, DECISION_PENALTY, BLOCKED_TASK_PENALTY = 8, 4, 4, 3

FORMULA = (
    "Scope clarity = goals 15 + deliverables 15 + end date 15 + milestones with dates 20 + tasks with owners 20 + tasks with due dates 15. "
    "Timeline risk = 100 - 10 per High risk, 5 per Medium, 2 per Low, 4 per unrated - 2 per dependency gap - 2 per delivery challenge "
    "- 10 if the forecast is 'At risk' (20 if late or delayed). "
    "Blockers = 100 - 8 per blocker - 4 per unresolved issue - 4 per pending decision - 3 per blocked task. "
    "Overall = 30% scope clarity + 40% timeline risk + 30% blockers."
)


def _dicts(items):
    return [i for i in (items or []) if isinstance(i, dict)]


def _known(value):
    return bool(value) and str(value).strip().lower() != NOT.lower()


def _clamp(x):
    return int(max(0, min(100, round(x))))


def band(score):
    if score is None:
        return "Not available", "planned"
    if score >= 75:
        return "Healthy", "done"
    if score >= 50:
        return "Needs attention", "warn"
    return "At risk", "bad"


def scope_clarity(scope, blockers):
    goals = scope.get("goals") or []
    deliverables = scope.get("deliverables") or []
    end = (scope.get("timeline") or {}).get("end")
    milestones = _dicts(scope.get("milestones"))
    tasks = _dicts(blockers.get("action_items"))

    def share(items, field):
        return sum(_known(i.get(field)) for i in items) / len(items) if items else 0.0

    parts = [
        (15, 1.0 if goals else 0.0, f"{len(goals)} goal(s) found"),
        (15, 1.0 if deliverables else 0.0, f"{len(deliverables)} deliverable(s) found"),
        (15, 1.0 if _known(end) else 0.0, "End date is known" if _known(end) else "End date is missing"),
        (20, share(milestones, "date"), f"{sum(_known(m.get('date')) for m in milestones)} of {len(milestones)} milestones have a date"),
        (20, share(tasks, "owner"), f"{sum(_known(t.get('owner')) for t in tasks)} of {len(tasks)} tasks have an owner"),
        (15, share(tasks, "due_date"), f"{sum(_known(t.get('due_date')) for t in tasks)} of {len(tasks)} tasks have a due date"),
    ]
    score = _clamp(sum(w * f for w, f, _ in parts))
    return score, [f"{text} ({round(w * f)}/{w} points)" for w, f, text in parts]


def timeline_risk(risk):
    details, penalty = [], 0
    risks = _dicts(risk.get("schedule_risks"))
    for level, points in RISK_PENALTY.items():
        n = sum(str(r.get("severity", "")).strip().lower() == level for r in risks)
        if n:
            penalty += n * points
            details.append(f"{n} {level.title()} schedule risk(s): -{n * points}")
    unrated = sum(str(r.get("severity", "")).strip().lower() not in RISK_PENALTY for r in risks)
    if unrated:
        penalty += unrated * RISK_PENALTY_UNRATED
        details.append(f"{unrated} schedule risk(s) with no severity: -{unrated * RISK_PENALTY_UNRATED}")
    gaps, challenges = len(_dicts(risk.get("dependency_gaps"))), len(_dicts(risk.get("delivery_challenges")))
    if gaps:
        penalty += gaps * GAP_PENALTY
        details.append(f"{gaps} dependency gap(s): -{gaps * GAP_PENALTY}")
    if challenges:
        penalty += challenges * CHALLENGE_PENALTY
        details.append(f"{challenges} delivery challenge(s): -{challenges * CHALLENGE_PENALTY}")
    status = str((risk.get("delivery_forecast") or {}).get("status", "")).strip().lower()
    for word, points in FORECAST_PENALTY.items():
        if word in status:
            penalty += points
            details.append(f"Delivery forecast is '{status}': -{points}")
            break
    if not details:
        details.append("No schedule risks, gaps or challenges were found")
    return _clamp(100 - penalty), details


def blocker_score(blockers):
    blk, iss, dec = (len(_dicts(blockers.get(k))) for k in ("blockers", "unresolved_issues", "pending_decisions"))
    blocked = sum("blocked" in str(t.get("status", "")).lower() for t in _dicts(blockers.get("action_items")))
    items = [(blk, BLOCKER_PENALTY, "blocker(s)"), (iss, ISSUE_PENALTY, "unresolved issue(s)"),
             (dec, DECISION_PENALTY, "pending decision(s)"), (blocked, BLOCKED_TASK_PENALTY, "blocked task(s)")]
    details = [f"{n} {label}: -{n * pts}" for n, pts, label in items if n]
    penalty = sum(n * pts for n, pts, _ in items)
    return _clamp(100 - penalty), details or ["No blockers, open issues or pending decisions were found"]


def compute(report):
    """report = the dict saved in outputs/results.json."""
    sections = {k: (report.get(k) or {}) for k in ("scope", "risk", "blockers")}
    bad = {k for k, v in sections.items() if "error" in v}
    needs = {"Scope clarity": {"scope", "blockers"}, "Timeline risk": {"risk"}, "Blockers": {"blockers"}}
    calc = {
        "Scope clarity": lambda: scope_clarity(sections["scope"], sections["blockers"]),
        "Timeline risk": lambda: timeline_risk(sections["risk"]),
        "Blockers": lambda: blocker_score(sections["blockers"]),
    }
    dims = []
    for name, weight in WEIGHTS.items():
        if needs[name] & bad:
            score, details = None, ["An agent returned an error for this part, so it is not scored. Run the analysis again."]
        else:
            score, details = calc[name]()
        label, kind = band(score)
        dims.append({"name": name, "weight": weight, "score": score, "rating": label, "kind": kind, "details": details})
    scored = [d for d in dims if d["score"] is not None]
    overall = round(sum(d["weight"] * d["score"] for d in scored) / sum(d["weight"] for d in scored)) if scored else None
    rating, kind = band(overall)
    return {"overall": overall, "rating": rating, "kind": kind, "dimensions": dims, "formula": FORMULA}
