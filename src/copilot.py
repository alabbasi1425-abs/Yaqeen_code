"""
YAQEEN Ops Copilot — a real LLM-based assistant for engineers.

Takes one incident's full context (reading, model prediction,
diagnosis, isolation outcome, dispatch decision) and calls the
Anthropic API to generate a short, plain-language summary an engineer
can read in seconds during a live incident — "what happened, why, what
YAQEEN did about it, what to check first."

This is a REAL integration (the Anthropic Messages API, correct
request format), not a mockup — but it requires the user's own API
key (ANTHROPIC_API_KEY in src/local_config.py, same pattern as the
email feature's SMTP credentials) to actually run, and no live call was
made during development. The
request/response handling below follows the documented API format;
the honest thing to say is that it is implemented and structurally
correct, not "tested against a live response."
Gracefully reports "not_configured" if no key is set, exactly like
notify.py does for email — it never crashes the app.
"""
import json
import urllib.request
import urllib.error

try:
    from local_config import ANTHROPIC_API_KEY
except ImportError:
    ANTHROPIC_API_KEY = None

API_URL = "https://api.anthropic.com/v1/messages"
MODEL = "claude-sonnet-5"


def is_configured():
    return bool(ANTHROPIC_API_KEY)


def _build_prompt(incident: dict) -> str:
    reading = incident.get("reading", {})
    prediction = incident.get("prediction", {})
    diagnosis = incident.get("diagnosis", {})
    isolation = incident.get("isolation", {})
    dispatch = incident.get("dispatch", {})

    return (
        "You are a power-grid operations assistant. Summarize this incident for an "
        "engineer in 4-5 short sentences, plain language, no headers or bullet points. "
        "Cover: what the sensor reading showed, what YAQEEN's model branch and score "
        "were, the preliminary fault category, what isolation action was taken and how "
        "many consumers were affected/saved, and the dispatch decision. Be factual and "
        "concise — this is read during a live incident, not after.\n\n"
        f"Region: {incident.get('region')}\n"
        f"Reading: voltage deviation {reading.get('voltage_dev_pct')}%, "
        f"frequency {reading.get('frequency_hz')} Hz, load ratio {reading.get('load_ratio')}, "
        f"temperature {reading.get('temp')}°C, wind {reading.get('wind')}\n"
        f"Model branch: {prediction.get('branch')}, {prediction.get('score_label')}: "
        f"{prediction.get('risk_score')}, tier: {prediction.get('risk_tier')}\n"
        f"Diagnosis: {diagnosis.get('type')} — {diagnosis.get('description')}\n"
        f"Isolation: {isolation.get('isolation_zone_description') if isolation else 'none'}, "
        f"consumers saved: {isolation.get('consumers_saved') if isolation else 'n/a'}\n"
        f"Dispatch: {dispatch.get('type')} — {dispatch.get('reason')}"
    )


def summarize_incident(incident: dict):
    """Calls the real Anthropic API to summarize one incident. Returns
    {"summary": str} on success, or {"available": False, "reason": ...}
    if not configured or the call fails — never raises, matching the
    fallback-safe pattern used throughout this codebase (e.g. weather.py)."""
    if not is_configured():
        return {"available": False, "reason": "not_configured"}

    payload = {
        "model": MODEL,
        "max_tokens": 300,
        "messages": [{"role": "user", "content": _build_prompt(incident)}],
    }
    req = urllib.request.Request(
        API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "x-api-key": ANTHROPIC_API_KEY,
            "anthropic-version": "2023-06-01",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        text = "".join(block.get("text", "") for block in data.get("content", []) if block.get("type") == "text")
        return {"available": True, "summary": text.strip()}
    except urllib.error.URLError as e:
        return {"available": False, "reason": f"network_error: {e}"}
    except Exception as e:
        return {"available": False, "reason": f"error: {e}"}
