"""SCADA panel server.  Run:  python -m scada.server   then open http://127.0.0.1:5050
Local single-operator tool: one simulation held in memory, no authentication (do not expose it)."""
import os, sys, webbrowser, threading
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from flask import Flask, jsonify, request, send_from_directory, send_file
from scada.engine import Scada, SWITCHES

HERE = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, static_folder=os.path.join(HERE, "static"))
SIM = {"s": None}
HISTORY = os.path.join(HERE, "history", "event_history.csv")
LOCK = threading.Lock()


def sim():
    if SIM["s"] is None:
        os.makedirs(os.path.dirname(HISTORY), exist_ok=True)
        SIM["s"] = Scada("Jazan")
        SIM["s"].history_path = HISTORY
        SIM["s"]._note("INFO", "Panel started (history is saved to scada/history/event_history.csv).")
    return SIM["s"]


def ok():
    return jsonify(sim().snapshot())


@app.route("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/api/state")
def state():
    with LOCK:
        return ok()


@app.post("/api/step")
def step():
    d = request.get_json(silent=True) or {}
    with LOCK:
        sim().step(max(0.0, min(float(d.get("dt", 5)), 600.0)))
        return ok()


@app.post("/api/region")
def region():
    d = request.get_json(silent=True) or {}
    with LOCK:
        sim().load_region(d.get("region", "Jazan"))
        return ok()


@app.post("/api/switch")
def switch():
    d = request.get_json(silent=True) or {}
    if d.get("id") not in SWITCHES:
        return jsonify(error="unknown switch"), 400
    with LOCK:
        sim().operate(d["id"], bool(d.get("closed")))
        return ok()


@app.post("/api/fault")
def fault():
    d = request.get_json(silent=True) or {}
    try:
        with LOCK:
            sim().inject(d.get("kind", "feeder"), node=int(d.get("node", 6)), rf=float(d.get("rf", 2.0)), transient=bool(d.get("transient", True)))
            return ok()
    except ValueError as e:
        return jsonify(error=str(e)), 400


@app.post("/api/gen_trip")
def gen_trip():
    d = request.get_json(silent=True) or {}
    with LOCK:
        sim().trip_generator(float(d.get("loss", 0.1)))
        return ok()


@app.post("/api/repair")
def repair():
    with LOCK:
        sim().repair(); return ok()


@app.post("/api/crew")
def crew():
    d = request.get_json(silent=True) or {}
    with LOCK:
        z = d.get("zone"); sim().dispatch_crew(None if z in (None, "") else int(z)); return ok()


@app.post("/api/normalize")
def normalize():
    with LOCK:
        sim().normalize(); return ok()


@app.post("/api/ai_mode")
def ai_mode():
    d = request.get_json(silent=True) or {}
    m = d.get("mode", "auto")
    if m not in ("off", "advisory", "auto"):
        return jsonify(error="bad mode"), 400
    with LOCK:
        sim().ai_mode = m; sim()._note("CMD", f"OPERATOR: AI mode set to {m.upper()}"); return ok()


@app.post("/api/approve")
def approve():
    with LOCK:
        sim().approve(); return ok()


@app.post("/api/load")
def load():
    d = request.get_json(silent=True) or {}
    with LOCK:
        s = sim(); s.load_mode = d.get("mode", "auto")
        if "scale" in d: s.load_manual = max(0.2, min(float(d["scale"]), 2.5))
        if "factor" in d: s.load_factor = max(0.3, min(float(d["factor"]), 1.0))
        return ok()


@app.post("/api/tie")
def tie():
    d = request.get_json(silent=True) or {}
    with LOCK:
        sim().tie_available = bool(d.get("available", True)); return ok()


@app.post("/api/live/enable")
def live_enable():
    d = request.get_json(silent=True) or {}
    with LOCK:
        sim().live_enable(bool(d.get("enabled", True))); return ok()


@app.get("/api/live/commands")
def live_commands():
    with LOCK:
        return jsonify(sim().live_commands())


@app.post("/api/live/measure")
def live_measure():
    d = request.get_json(silent=True) or {}
    try:
        float(d["i_head_a"]); float(d["v_bus_pu"]); str(d["sid"])
    except (KeyError, TypeError, ValueError):
        return jsonify(error="need sid, i_head_a, v_bus_pu"), 400
    with LOCK:
        sim().live_ingest(d)
        return jsonify(ok=True, synced=sim()._ext_ok(), sid=sim().state_id())


@app.post("/api/fpi")
def fpi():
    d = request.get_json(silent=True) or {}
    with LOCK:
        sim().fpi = bool(d.get("enabled", True)); sim()._note("CMD", "OPERATOR: fault passage indicators " + ("ON" if sim().fpi else "OFF")); return ok()


@app.get("/api/history")
def history():
    if not os.path.exists(HISTORY):
        return jsonify(error="no history yet"), 404
    return send_file(HISTORY, as_attachment=True, download_name="event_history.csv", mimetype="text/csv")


@app.post("/api/reset")
def reset():
    with LOCK:
        sim().reset(); return ok()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5050))
    print(f"YAQEEN control panel: http://127.0.0.1:{port}  (training the AI for Jazan, a few seconds)")
    sim()
    if os.environ.get("NO_BROWSER") != "1":
        threading.Timer(1.0, lambda: webbrowser.open(f"http://127.0.0.1:{port}")).start()
    app.run(host="127.0.0.1", port=port, debug=False, threaded=True)
