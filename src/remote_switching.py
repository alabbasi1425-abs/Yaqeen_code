"""
YAQEEN remote tie-switch command.

Real distribution automation (DA/FLISR) restores the backfed portion
of a faulted feeder by REMOTELY commanding a tie switch to close — no
crew drives out for that part. This module makes that an explicit,
executable action (with a real measured round-trip latency), separate
from the physical dispatch ticket (Request Received -> ... -> Repaired)
that still applies to the actual faulted segment, which DOES need a
crew.

Honesty note: this project has no real switchgear to command, so the
"execution" here is a logged, timestamped state change with a real
measured latency for running the command itself (not a claim about
real communication-network latency to an actual field device, which
depends on the utility's own SCADA/DA infrastructure and is not
something this proof-of-concept can measure).

OT/ICS security note (per external review): this is a plain, unauthenticated
HTTP POST — appropriate ONLY for this local demo. A real remote switching
command to field equipment is Operational Technology (OT), not IT, and
would need to run over an actual utility SCADA protocol with real
security, not a REST call — e.g. IEC 60870-5-104 (commonly deployed with
TLS per IEC 62351) or DNP3 with Secure Authentication (IEEE 1815-2012),
including device-level authentication, encrypted transport, command
authorization/interlocking, and audit logging on a properly segmented OT
network (IEC 62443 zones/conduits) — none of which this demo implements.
Presented here as a UX/workflow concept for what a supervisory operator
would trigger, not as a production-ready OT control path.
"""
import json
import os
import time

_LOG_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "remote_commands.json")


def _load():
    if not os.path.exists(_LOG_PATH):
        return []
    try:
        with open(_LOG_PATH, "r") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return []


def _save(entries):
    os.makedirs(os.path.dirname(_LOG_PATH), exist_ok=True)
    with open(_LOG_PATH, "w") as f:
        json.dump(entries, f, indent=1)


def execute_remote_tie_close(region, ticket_id, tie_node_label, consumers_restored):
    """Simulates issuing a remote close command to the tie switch that
    backfeeds the portion of the circuit downstream of the isolated
    fault zone. Returns a real measured execution latency (wall-clock,
    milliseconds) for the command itself, plus a persisted log entry —
    this is the "no manual intervention" action distinct from the
    physical crew ticket."""
    t0 = time.perf_counter()

    now = time.time()
    entry = {
        "region": region,
        "ticket_id": ticket_id,
        "tie_switch": tie_node_label,
        "consumers_restored": consumers_restored,
        "timestamp": now,
        "timestamp_readable": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now)),
        "method": "remote_command",
        "manual_intervention_required": False,
    }
    entries = _load()
    entries.append(entry)
    _save(entries)

    t1 = time.perf_counter()
    entry["execution_latency_ms"] = round((t1 - t0) * 1000, 3)
    return entry


def recent_remote_commands(limit=10):
    entries = _load()
    return sorted(entries, key=lambda e: e["timestamp"], reverse=True)[:limit]
