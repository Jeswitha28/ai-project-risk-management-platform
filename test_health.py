"""Check that the health score behaves sensibly. Run: python test_health.py"""
import json
from pathlib import Path

from agents import health

healthy = {
    "scope": {"goals": ["Build the app"], "deliverables": ["login", "dashboard"], "timeline": {"end": "30 Nov 2026"},
              "milestones": [{"name": "Login", "date": "10 Nov"}, {"name": "Dashboard", "date": "20 Nov"}]},
    "risk": {"schedule_risks": [{"risk": "Minor slip", "severity": "Low"}], "dependency_gaps": [], "delivery_challenges": [],
             "delivery_forecast": {"status": "On track", "reason": "Everything is on schedule."}},
    "blockers": {"pending_decisions": [], "unresolved_issues": [], "blockers": [],
                 "action_items": [{"task": "Login", "owner": "Ravi", "due_date": "10 Nov", "status": "In progress"}]},
}
risky = {
    "scope": {"goals": [], "deliverables": ["login"], "timeline": {"end": "Not mentioned"},
              "milestones": [{"name": "Login", "date": "Not mentioned"}]},
    "risk": {"schedule_risks": [{"risk": "a", "severity": "High"}, {"risk": "b", "severity": "High"}, {"risk": "c", "severity": "Medium"}],
             "dependency_gaps": [{"gap": "x"}, {"gap": "y"}], "delivery_challenges": [{"challenge": "z"}],
             "delivery_forecast": {"status": "At risk", "reason": "Many problems."}},
    "blockers": {"pending_decisions": [{"decision": "d"}], "unresolved_issues": [{"issue": "i"}],
                 "blockers": [{"blocker": "b1"}, {"blocker": "b2"}],
                 "action_items": [{"task": "t", "owner": "Not mentioned", "due_date": "Not mentioned", "status": "Blocked"}]},
}

def show(name, report):
    h = health.compute(report)
    print(f"{name}: overall {h['overall']} ({h['rating']})  " + ", ".join(f"{d['name']} {d['score']}" for d in h["dimensions"]))
    return h

a, b = show("Healthy project", healthy), show("Risky project", risky)
print("Healthy scores higher than risky:", "PASS" if a["overall"] > b["overall"] else "FAIL")
print("Scores stay between 0 and 100:", "PASS" if all(0 <= x["overall"] <= 100 for x in (a, b)) else "FAIL")
print("Same input gives same score:", "PASS" if health.compute(healthy)["overall"] == a["overall"] else "FAIL")

saved = Path("outputs/results.json")
if saved.exists():
    show("Your saved results", json.loads(saved.read_text(encoding="utf-8")))
