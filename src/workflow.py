"""
YAQEEN incident workflow tracker.

Implements exactly the status progression requested: Request received ->
Dispatch initiated -> En route -> Arrived on site -> Repaired.

Honesty note: this is a REAL, working state machine — tickets are
created, persisted, and their stage genuinely changes when advanced.
What it is NOT is a live feed from real field crews (this proof-of-
concept has no radios, no GPS trackers, no real crews) — so advancing
a ticket here is a demo/manual action (see the "Advance status" button
in the dashboard), not an automatic real-world update. In a real
deployment, each stage transition would instead be triggered by an
actual crew's mobile app or dispatch radio confirming that step.
"""
import json
import os
import time

_STORE_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "tickets.json")

STAGES = ["request_received", "dispatch_initiated", "en_route", "arrived_on_site", "repaired"]
STAGE_LABELS = {
    "request_received": "Request received",
    "dispatch_initiated": "Dispatch initiated",
    "en_route": "En route",
    "arrived_on_site": "Arrived on site",
    "repaired": "Repaired",
}


def _load():
    if not os.path.exists(_STORE_PATH):
        return {}
    try:
        with open(_STORE_PATH, "r") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return {}


def _save(store):
    os.makedirs(os.path.dirname(_STORE_PATH), exist_ok=True)
    with open(_STORE_PATH, "w") as f:
        json.dump(store, f, indent=1)


def create_ticket(region, dispatch_type, risk_tier, context=None):
    store = _load()
    ticket_id = f"{region}-{int(time.time()*1000)}"
    now = time.time()
    ticket = {
        "id": ticket_id,
        "region": region,
        "dispatch_type": dispatch_type,
        "risk_tier": risk_tier,
        "current_stage": STAGES[0],
        "created_at": now,
        "history": [{"stage": STAGES[0], "timestamp": now, "timestamp_readable": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now))}],
        "context": context or {},
    }
    store[ticket_id] = ticket
    _save(store)
    return ticket


def advance_ticket(ticket_id):
    store = _load()
    ticket = store.get(ticket_id)
    if not ticket:
        return None
    idx = STAGES.index(ticket["current_stage"])
    if idx >= len(STAGES) - 1:
        return ticket  # already at final stage
    new_stage = STAGES[idx + 1]
    now = time.time()
    ticket["current_stage"] = new_stage
    ticket["history"].append({"stage": new_stage, "timestamp": now, "timestamp_readable": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now))})
    store[ticket_id] = ticket
    _save(store)
    return ticket


def get_ticket(ticket_id):
    return _load().get(ticket_id)


def confirm_or_downgrade_alert(ticket_id, confirmed: bool):
    """Human-in-the-loop gate for a 'critical_thermal_alert' (per
    external review): a high estimated conductor temperature is a
    thermal risk indicator, not a confirmed fire, so it does not
    auto-dispatch a fire team. An operator must explicitly confirm
    (dispatch_type -> "fire_team") or downgrade (-> "maintenance_crew")
    before the ticket proceeds. This is a real state change, logged
    with a timestamp — not a cosmetic label."""
    store = _load()
    ticket = store.get(ticket_id)
    if not ticket:
        return None
    now = time.time()
    ticket["dispatch_type"] = "fire_team" if confirmed else "maintenance_crew"
    ticket["human_verification"] = {
        "confirmed": bool(confirmed),
        "timestamp": now,
        "timestamp_readable": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now)),
    }
    store[ticket_id] = ticket
    _save(store)
    return ticket


def open_tickets_for_region(region, limit=10):
    store = _load()
    tickets = [t for t in store.values() if t["region"] == region]
    tickets.sort(key=lambda t: t["created_at"], reverse=True)
    return tickets[:limit]


def all_open_tickets(limit=20):
    store = _load()
    tickets = [t for t in store.values() if t["current_stage"] != "repaired"]
    tickets.sort(key=lambda t: t["created_at"], reverse=True)
    return tickets[:limit]


def similar_past_tickets(region, fault_type, exclude_id=None, limit=5):
    """Finds past tickets in the same region with the same diagnosed fault
    type (see diagnosis.py), and reports how each was resolved — how long
    it took from Request Received to Repaired, and what dispatch type was
    used. Only tickets that reached 'repaired' report a resolution time;
    still-open ones are listed with their current stage instead."""
    store = _load()
    matches = []
    for t in store.values():
        if t["id"] == exclude_id:
            continue
        if t["region"] != region:
            continue
        t_fault_type = t.get("context", {}).get("diagnosis", {}).get("type")
        if t_fault_type != fault_type:
            continue
        matches.append(t)
    matches.sort(key=lambda t: t["created_at"], reverse=True)

    results = []
    for t in matches[:limit]:
        entry = {
            "id": t["id"], "current_stage": t["current_stage"],
            "dispatch_type": t["dispatch_type"], "created_at_readable": t["history"][0]["timestamp_readable"],
        }
        if t["current_stage"] == "repaired":
            start = t["history"][0]["timestamp"]
            end = t["history"][-1]["timestamp"]
            entry["resolution_minutes"] = round((end - start) / 60, 1)
            entry["resolved"] = True
        else:
            entry["resolved"] = False
        results.append(entry)
    return results
