"""
YAQEEN — live demo server.

Run with:  python app.py
Then open: http://127.0.0.1:5000

Trains the model once at startup (takes a few seconds), then serves a
dashboard where clicking "Simulate live reading" for a region actually
runs a fresh random reading through the real trained model and, if the
model flags it, actually runs the isolation algorithm on a real feeder
graph. Nothing on this page is hardcoded — refresh/click again and
you'll get different (but always model-computed) results.

Security: rate limiting, security headers, and an optional access-code
gate are applied via src/security.py. See that module's docstring for
what is and isn't covered — this is demo-appropriate security, not
production security.
"""
import random
import sys
import os
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))
from model import YaqeenModel, random_reading, extreme_reading, reading_with_weather, REGION_SAIDI  # noqa: E402
from feeder import build_feeder, find_isolation  # noqa: E402
from dispatch import assess_dispatch, response_time_summary  # noqa: E402
from timeline import simulate_fault_timeline  # noqa: E402
from weather import fetch_live_weather  # noqa: E402
from security import rate_limited, apply_security_headers, access_control, get_json_body, get_security_status  # noqa: E402
from incidents import log_incident, region_report, national_report  # noqa: E402
from explain import explain_reading  # noqa: E402
from org_chart import get_org_structure  # noqa: E402
from workflow import create_ticket, advance_ticket, get_ticket, open_tickets_for_region, all_open_tickets, similar_past_tickets, confirm_or_downgrade_alert  # noqa: E402
from notify import notify_new_incident, notify_resolved_with_report  # noqa: E402
from report import build_incident_report  # noqa: E402
from diagnosis import classify_fault_type  # noqa: E402
from geography import REGION_POSITIONS  # noqa: E402
from history import get_history  # noqa: E402
from feedback import log_feedback, feedback_summary  # noqa: E402
from temporal_model import TemporalPredictiveModel  # noqa: E402
from remote_switching import execute_remote_tie_close, recent_remote_commands  # noqa: E402
from copilot import summarize_incident, is_configured as copilot_configured  # noqa: E402
from restoration_engine import assess_restoration_safety  # noqa: E402

from flask import Flask, jsonify, render_template, send_file

app = Flask(__name__)
app.after_request(apply_security_headers)

print("Training YAQEEN model branches (Isolation Forest + Gradient Boosting)...")
MODEL = YaqeenModel()
print("Done. Metrics:", MODEL.metrics)

print("Training temporal predictive model (genuine time-series forecasting, ~10s)...")
TEMPORAL_MODEL = TemporalPredictiveModel()
print(f"Done. Holdout AUC: {TEMPORAL_MODEL.auc}")

FEEDERS = {
    region: build_feeder(MODEL.is_low_automation(region), seed=hash(region) % (2**31))
    for region in REGION_SAIDI
}


@app.errorhandler(400)
def bad_request(e):
    return jsonify({"error": "bad_request", "message": str(e.description)}), 400


@app.errorhandler(401)
def unauthorized(e):
    return jsonify({"error": "unauthorized", "message": "Missing or incorrect access code."}), 401


@app.route("/")
@access_control
def index():
    regions = sorted(REGION_SAIDI.items(), key=lambda kv: kv[1])
    return render_template(
        "index.html",
        regions=regions,
        low_automation={r for r in REGION_SAIDI if MODEL.is_low_automation(r)},
        metrics=MODEL.metrics,
        temporal_auc=TEMPORAL_MODEL.auc,
    )


@app.route("/api/simulate", methods=["POST"])
@access_control
@rate_limited
def simulate():
    body = get_json_body()
    region = body.get("region")
    mode = body.get("mode", "random")
    if region not in REGION_SAIDI:
        return jsonify({"error": "invalid_region", "message": "Unknown region."}), 400
    if mode not in ("random", "extreme", "live"):
        return jsonify({"error": "invalid_mode", "message": "mode must be random, extreme, or live."}), 400

    t0 = time.perf_counter()

    weather_source = None
    if mode == "extreme":
        reading = extreme_reading()
    elif mode == "live":
        w = fetch_live_weather(region)
        weather_source = w["source"]
        reading = reading_with_weather(w["temp"], w["wind"])
    else:
        reading = random_reading()

    # Topology-aware integration: pick the feeder segment THIS reading
    # represents up front, and derive its REAL distance-from-substation
    # and downstream-consumer-count from the actual feeder structure
    # (feeder.py), overriding whatever generic value the reading
    # generator used. If an alert fires below, this same segment is
    # reused as the fault location — the risk assessment and the
    # isolation plan now refer to the same physical point in the
    # network, rather than two independently-random positions.
    feeder = FEEDERS[region]
    if mode == "extreme":
        # matches extreme_reading()'s own worst-case framing: far from
        # the substation, where real voltage drop is worst
        reading_segment = random.randint(max(0, feeder["n_nodes"] - 4), feeder["n_nodes"] - 2)
    else:
        reading_segment = random.randint(0, feeder["n_nodes"] - 2)
    reading["distance_from_substation"] = round(reading_segment / (feeder["n_nodes"] - 2), 3)
    reading["downstream_consumers"] = float(sum(feeder["consumers_per_segment"][reading_segment:]))

    prediction = MODEL.predict(region, reading)
    dispatch = assess_dispatch(reading, prediction, region)

    result = {"region": region, "mode": mode, "weather_source": weather_source,
              "reading": reading, "prediction": prediction,
              "dispatch": dispatch, "isolation": None, "ticket": None,
              "diagnosis": None, "similar_past_incidents": []}

    if prediction["alert"]:
        fault_segment = reading_segment
        plan = find_isolation(feeder, fault_segment)
        result["isolation"] = {**plan, "switch_nodes": feeder["switch_nodes"], "n_nodes": feeder["n_nodes"],
                                "consumers_per_segment": feeder["consumers_per_segment"]}
        result["restoration"] = assess_restoration_safety(region, result["isolation"], reading)
        log_incident(region, mode, prediction, dispatch, result["isolation"])
        result["diagnosis"] = classify_fault_type(reading, region)
        result["similar_past_incidents"] = similar_past_tickets(region, result["diagnosis"]["type"])

    if prediction["branch"] == "gradient_boosting":
        result["explanation"] = explain_reading(MODEL, reading)
    else:
        result["explanation"] = None  # explainability implemented for the GB branch only — see explain.py

    if dispatch["type"] != "none":
        ticket_context = {
            "reading": reading, "prediction": prediction, "dispatch": dispatch,
            "isolation": result["isolation"], "explanation": result.get("explanation"),
            "diagnosis": result.get("diagnosis"),
        }
        ticket = create_ticket(region, dispatch["type"], prediction["risk_tier"], context=ticket_context)
        notify_result = notify_new_incident(region, dispatch["type"], prediction["risk_score"], reading, ticket["id"], result["isolation"])
        result["ticket"] = ticket
        result["notification"] = notify_result

    t1 = time.perf_counter()
    result["response_time"] = response_time_summary((t1 - t0) * 1000)

    return jsonify(result)


@app.route("/api/lead_time", methods=["POST"])
@access_control
@rate_limited
def lead_time():
    body = get_json_body()
    region = body.get("region")
    if region not in REGION_SAIDI:
        return jsonify({"error": "invalid_region", "message": "Unknown region."}), 400
    result = simulate_fault_timeline(MODEL, region)
    return jsonify(result)


@app.route("/api/temporal_forecast", methods=["POST"])
@access_control
@rate_limited
def temporal_forecast():
    """Genuine time-series prediction, distinct from the instantaneous
    classifier above: uses TEMPORAL_MODEL, trained on lagged (t-1,t-2,t-3)
    history, to forecast fault probability within the next 30 minutes —
    not just classify a single current reading. Demo mode generates a
    realistic ramping history at a random point before a simulated
    failure, so the dashboard can show the forecast against the real
    countdown and let you judge the calibration yourself."""
    import numpy as np
    rng = np.random.default_rng()
    history, minutes_to_failure = TEMPORAL_MODEL.simulate_ramping_history(rng)
    prediction = TEMPORAL_MODEL.predict_from_history(history)
    return jsonify({
        "history": history,
        "minutes_to_simulated_failure": minutes_to_failure,
        "prediction": prediction,
        "caveat": "Synthetic demo history, not a live sensor sequence — see src/temporal_model.py for the honest validation this model was built and tuned against.",
    })


@app.route("/api/incident_report", methods=["POST"])
@access_control
@rate_limited
def incident_report():
    body = get_json_body()
    region = body.get("region")
    if region not in REGION_SAIDI:
        return jsonify({"error": "invalid_region", "message": "Unknown region."}), 400
    return jsonify(region_report(region))


@app.route("/api/incident_report/national", methods=["GET"])
@access_control
@rate_limited
def incident_report_national():
    return jsonify(national_report())


@app.route("/api/security_status", methods=["GET"])
@access_control
def security_status():
    return jsonify(get_security_status())


@app.route("/api/ticket/verify_thermal_alert", methods=["POST"])
@access_control
@rate_limited
def ticket_verify_thermal_alert():
    """Human-in-the-loop gate (per external review): a critical thermal
    alert requires explicit operator confirmation before it becomes an
    actual fire-team dispatch, or downgrade to routine maintenance."""
    body = get_json_body()
    ticket_id = body.get("ticket_id")
    confirmed = bool(body.get("confirmed"))
    ticket = confirm_or_downgrade_alert(ticket_id, confirmed)
    if not ticket:
        return jsonify({"error": "not_found", "message": "Unknown ticket_id."}), 404
    return jsonify(ticket)


@app.route("/api/remote_tie_close", methods=["POST"])
@access_control
@rate_limited
def remote_tie_close():
    """Executes a REMOTE tie-switch close command — no manual/physical
    intervention — to restore the backfed portion of a faulted circuit.
    Distinct from the physical dispatch ticket, which still applies to
    the actual faulted segment and does need a crew."""
    body = get_json_body()
    region = body.get("region")
    ticket_id = body.get("ticket_id")
    tie_switch = body.get("tie_switch", "ADJACENT FEEDER")
    consumers_restored = body.get("consumers_restored", 0)
    if region not in REGION_SAIDI:
        return jsonify({"error": "invalid_region", "message": "Unknown region."}), 400
    result = execute_remote_tie_close(region, ticket_id, tie_switch, consumers_restored)
    return jsonify(result)


@app.route("/api/remote_tie_close/recent", methods=["GET"])
@access_control
@rate_limited
def remote_tie_close_recent():
    return jsonify({"commands": recent_remote_commands()})


@app.route("/api/copilot_summary", methods=["POST"])
@access_control
@rate_limited
def copilot_summary():
    """Ops Copilot: a real Anthropic API call that summarizes one
    incident in plain language for an engineer. Frontend sends the
    same incident data it already has from /api/simulate."""
    incident = get_json_body()
    result = summarize_incident(incident)
    return jsonify(result)


@app.route("/api/ticket/advance", methods=["POST"])
@access_control
@rate_limited
def ticket_advance():
    body = get_json_body()
    ticket_id = body.get("ticket_id")
    ticket = advance_ticket(ticket_id)
    if not ticket:
        return jsonify({"error": "not_found", "message": "Unknown ticket_id."}), 404

    if ticket["current_stage"] == "repaired":
        ctx = ticket.get("context", {})
        pdf_dir = os.path.join(os.path.dirname(__file__), "data", "reports")
        os.makedirs(pdf_dir, exist_ok=True)
        pdf_path = os.path.join(pdf_dir, f"{ticket['id']}.pdf")
        diagnosis = ctx.get("diagnosis")
        similar = similar_past_tickets(ticket["region"], diagnosis["type"], exclude_id=ticket["id"]) if diagnosis else []
        build_incident_report(
            ticket, ctx.get("reading", {}), ctx.get("prediction", {}),
            ctx.get("dispatch", {}), ctx.get("isolation"), ctx.get("explanation"), pdf_path,
            diagnosis=diagnosis, similar_incidents=similar,
        )
        notify_result = notify_resolved_with_report(ticket["region"], ticket["id"], pdf_path)
        ticket["report_notification"] = notify_result
        ticket["report_path"] = pdf_path

    return jsonify(ticket)


@app.route("/api/tickets", methods=["GET"])
@access_control
def tickets():
    return jsonify({"open_tickets": all_open_tickets()})


@app.route("/api/ticket/<ticket_id>/report", methods=["GET"])
@access_control
def download_report(ticket_id):
    pdf_path = os.path.join(os.path.dirname(__file__), "data", "reports", f"{ticket_id}.pdf")
    if not os.path.exists(pdf_path):
        return jsonify({"error": "not_found", "message": "Report not generated yet — ticket must reach 'repaired' first."}), 404
    return send_file(pdf_path, mimetype="application/pdf", as_attachment=True, download_name=f"YAQEEN_report_{ticket_id}.pdf")


@app.route("/api/org_structure", methods=["GET"])
@access_control
def org_structure():
    return jsonify(get_org_structure())


@app.route("/api/regions_map", methods=["GET"])
@access_control
def regions_map():
    return jsonify({
        region: {**REGION_POSITIONS[region], "saidi_2024": REGION_SAIDI[region],
                 "low_automation": MODEL.is_low_automation(region)}
        for region in REGION_SAIDI
    })


@app.route("/api/region_history", methods=["POST"])
@access_control
@rate_limited
def region_history():
    body = get_json_body()
    region = body.get("region")
    if region not in REGION_SAIDI:
        return jsonify({"error": "invalid_region", "message": "Unknown region."}), 400
    return jsonify(get_history(region))


@app.route("/api/feedback", methods=["POST"])
@access_control
@rate_limited
def feedback():
    body = get_json_body()
    ticket_id = body.get("ticket_id")
    region = body.get("region")
    branch = body.get("branch")
    is_false_alarm = body.get("is_false_alarm", True)
    if not ticket_id or region not in REGION_SAIDI:
        return jsonify({"error": "invalid_input", "message": "ticket_id and a valid region are required."}), 400
    entry = log_feedback(ticket_id, region, branch, is_false_alarm)
    return jsonify(entry)


@app.route("/api/feedback/summary", methods=["GET"])
@access_control
def feedback_summary_route():
    return jsonify(feedback_summary())


if __name__ == "__main__":
    if os.environ.get("YAQEEN_ACCESS_CODE"):
        print(f"Access code enabled — open http://127.0.0.1:5000/?code={os.environ['YAQEEN_ACCESS_CODE']}")
    app.run(debug=False, port=5000)
