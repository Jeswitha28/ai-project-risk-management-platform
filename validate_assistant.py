"""Validate the Conversational Project Intelligence Assistant.

Run from the risk_advisor folder:   python validate_assistant.py
It asks every question below, checks the answer automatically, and saves
outputs/assistant_validation.csv so you can add your own grade.

EDIT the QUESTIONS to match YOUR uploaded documents before you rely on the score.
  expected: every item must appear in the answer; use "a|b" for acceptable alternatives.
  kind "answerable"   -> the documents contain the answer
  kind "unanswerable" -> the documents do NOT contain it; the assistant must say it could not find it
"""
import csv
import time
from pathlib import Path

from agents import assistant

QUESTIONS = [
    # --- answerable: the documents contain the answer ---
    {"kind": "answerable", "question": "Who owns the login module?", "expected": ["Ravi"]},
    {"kind": "answerable", "question": "Who is the project lead?", "expected": ["Asha"]},
    {"kind": "answerable", "question": "What is the final deadline of the project?", "expected": ["30 Nov"]},
    {"kind": "answerable", "question": "Why is the testing window too short?", "expected": ["leave", "25 Nov"]},
    {"kind": "answerable", "question": "Which two databases is the team deciding between?", "expected": ["PostgreSQL", "MySQL"]},
    {"kind": "answerable", "question": "Who is following up with the client for the test server credentials?", "expected": ["Asha"]},
    {"kind": "answerable", "question": "How long does the client IT team need to approve the API access request?", "expected": ["3|three", "5|five"]},
    {"kind": "answerable", "question": "Why did the login module slip?", "expected": ["SSO|single sign|sign-on"]},
    {"kind": "answerable", "question": "What is the notification module waiting for?", "expected": ["API"]},
    {"kind": "answerable", "question": "Who is responsible for test cases execution?", "expected": ["Divya"]},
    {"kind": "answerable", "question": "Who owns the notification module?", "expected": ["Meena"]},
    {"kind": "answerable", "question": "Are we on track for the deadline?", "expected": ["risk|behind|delay|not on track"]},
    # --- follow-up question: needs the earlier turn to be understood ---
    {"kind": "answerable", "question": "What is its due date?", "expected": ["20 Nov"],
     "history": [{"role": "user", "content": "Who owns the login module?"},
                 {"role": "assistant", "content": "Ravi owns the login module."}]},
    # --- unanswerable: the documents do NOT contain it; the assistant must say so ---
    {"kind": "unanswerable", "question": "What is the total project budget?", "expected": []},
    {"kind": "unanswerable", "question": "Who won the cricket world cup?", "expected": []},
    {"kind": "unanswerable", "question": "What is the client's office phone number?", "expected": []},
]


def auto_check(q, answer):
    low = answer.lower()
    if q["kind"] == "unanswerable":
        return "PASS" if "could not find" in low else "FAIL"
    ok = all(any(alt.strip().lower() in low for alt in item.split("|")) for item in q["expected"])
    return "PASS" if ok else "FAIL"


rows, passed = [], 0
for n, q in enumerate(QUESTIONS, 1):
    try:
        result = assistant.answer(q["question"], history=q.get("history"))
    except Exception as e:
        result = {"answer": f"ERROR: {e}", "sources": []}
    verdict = auto_check(q, result["answer"])
    cited = sorted({s["filename"] for s in result["sources"] if s.get("cited")})
    passed += verdict == "PASS"
    print(f"{n:>2}. [{verdict}] {q['question']}\n      -> {result['answer'][:160]}\n      sources: {', '.join(cited) or '(none cited)'}")
    rows.append({"no": n, "kind": q["kind"], "question": q["question"], "expected": " + ".join(q["expected"]),
                 "answer": result["answer"], "cited_sources": ", ".join(cited), "auto_result": verdict,
                 "your_grade (correct / partly / wrong)": "", "notes": ""})
    time.sleep(2)   # stay under the free-tier rate limit

Path("outputs").mkdir(exist_ok=True)
with open("outputs/assistant_validation.csv", "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)

answerable = [r for r in rows if r["kind"] == "answerable"]
print(f"\nAutomatic result: {passed} of {len(rows)} passed "
      f"({sum(r['auto_result'] == 'PASS' for r in answerable)} of {len(answerable)} answerable, "
      f"{sum(r['auto_result'] == 'PASS' for r in rows if r['kind'] == 'unanswerable')} of {len(rows) - len(answerable)} unanswerable)")
print("Saved to outputs/assistant_validation.csv. Open it and fill in your_grade for each row.")