"""
YAQEEN operator feedback loop.

Implements the "human-in-the-loop" mechanism the proposal's Validation
Methodology (Section 6) commits to but does not, on its own, make
concrete: an operator can mark a specific alert as a false alarm,
and that judgment is persisted and aggregated into a real, computed
false-alarm rate — not a claimed one.

This does NOT retrain the model automatically (that's future work, as
the proposal states); it logs the ground truth an operator asserts, so
that a real retraining pipeline would have real labels to use.
"""
import json
import os
import time

_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "feedback.json")


def _load():
    if not os.path.exists(_PATH):
        return []
    try:
        with open(_PATH, "r") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return []


def _save(entries):
    os.makedirs(os.path.dirname(_PATH), exist_ok=True)
    with open(_PATH, "w") as f:
        json.dump(entries, f, indent=1)


def log_feedback(ticket_id, region, branch, is_false_alarm):
    entries = _load()
    entry = {
        "ticket_id": ticket_id, "region": region, "branch": branch,
        "is_false_alarm": bool(is_false_alarm),
        "timestamp": time.time(),
        "timestamp_readable": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()),
    }
    entries.append(entry)
    _save(entries)
    return entry


def feedback_summary():
    entries = _load()
    if not entries:
        return {"total_labeled": 0, "false_alarms": 0, "false_alarm_rate": None, "by_branch": {}}

    false_count = sum(1 for e in entries if e["is_false_alarm"])
    by_branch = {}
    for e in entries:
        b = e["branch"]
        by_branch.setdefault(b, {"total": 0, "false_alarms": 0})
        by_branch[b]["total"] += 1
        if e["is_false_alarm"]:
            by_branch[b]["false_alarms"] += 1

    return {
        "total_labeled": len(entries),
        "false_alarms": false_count,
        "false_alarm_rate": round(false_count / len(entries), 3),
        "by_branch": by_branch,
    }
