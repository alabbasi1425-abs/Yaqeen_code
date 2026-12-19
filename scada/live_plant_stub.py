"""Stand-in for the Simulink plant, used to test the live-link protocol without MATLAB.

It speaks exactly the protocol that simulink/yq_live.m speaks (GET /api/live/commands, POST /api/live/measure)
but computes the head current and bus voltage with the grid_sim circuit, adding a current gain error and noise.
It proves the protocol and the closed loop; it does NOT validate the Simulink model.

Run against a running panel:   python -m scada.live_plant_stub http://127.0.0.1:5050
"""
import sys, time
import numpy as np
from scada.engine import Scada, SWITCHES
from grid_sim import network

_SCRATCH = {}


def measure(cmd, gain_i=1.0, noise=0.0, rng=None):
    """Head current (A) and bus voltage (pu) for the commanded configuration."""
    rng = rng or np.random.default_rng(0)
    reg = cmd["region"]
    if reg not in _SCRATCH:
        _SCRATCH[reg] = Scada(reg)
    sc = _SCRATCH[reg]
    sc.sw = dict(cmd["switches"]); sc.upstream_loss = cmd["upstream_loss"]; sc.tie_available = cmd["tie_available"]
    sc.load_mode = "manual"; sc.load_manual = cmd["load_scale"]; sc.load_factor = 1.0
    sc.fault = None; sc.live = False
    f = cmd.get("fault")
    sc._tick_measure(record=False)
    _, rm, _ = sc._reach()
    if f and rm[f["zone"]]:
        ih, vb = sc.plant.primary_signature(f["node"], f["rf_ohm"], cmd["load_scale"])
        i_a, v = ih * sc.plant.rated, vb * network.V_SRC     # like a real plant: voltage against its 1.04 pu source set point
    else:
        i_a, v = sc.meas["i_head_a"], sc.meas["v_bus"]
    i_a *= gain_i * (1 + noise * rng.standard_normal())
    v += 0.3 * noise * rng.standard_normal()
    return dict(sid=cmd["sid"], i_head_a=float(i_a), v_bus_pu=float(v))


def run(url, gain_i=1.04, noise=0.01, poll_s=0.25):
    import requests
    rng = np.random.default_rng(1); last = None
    print("stub plant connected to", url)
    while True:
        c = requests.get(url + "/api/live/commands", timeout=5).json()
        if c["live_enabled"] and c["sid"] != last:
            r = requests.post(url + "/api/live/measure", json=measure(c, gain_i, noise, rng), timeout=5).json()
            last = c["sid"]
        time.sleep(poll_s)


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:5050")
