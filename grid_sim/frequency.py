"""System frequency response to a sudden generation loss: single-area swing equation with
first-order governor and under-frequency load shedding (UFLS).

    2H d(dw)/dt = Pm - Pe - D*dw          (per unit on system load base, dw = df/f0)
    Tg d(Pgov)/dt = clip(-dw/R, <= headroom) - Pgov

Limits are from the Saudi Arabian Grid Code (May 2026), clause 2.10.2:
nominal 60 Hz, normal band 59.9-60.1 Hz; Table 1 ride-through bands down to 57.0 Hz.
UFLS stages are NOT given in the Grid Code (clause 2.13: set in the Connection
Agreement), so the stage table below is an ASSUMPTION (NERC/ERCOT-style pattern).
All system parameters (H, D, R, Tg, headroom) are ASSUMED typical values.
"""
import numpy as np

F0 = 60.0
SAGC_NORMAL_BAND = (59.9, 60.1)
SAGC_TABLE1_BELOW = [(58.8, 60.0, "continuous"), (57.5, 58.7, "30 minutes"), (57.0, 57.4, "30 seconds")]
UFLS_STAGES = [(59.3, 0.05), (59.0, 0.10), (58.7, 0.10)]   # (Hz threshold, fraction of load shed) ASSUMED
UFLS_DELAY_S = 0.15


def simulate(gen_loss_pu, H=4.0, D=1.0, R=0.05, Tg=1.0, headroom=0.25, t_end=60.0, dt=0.005,
             ufls=UFLS_STAGES, ufls_delay=UFLS_DELAY_S):
    """gen_loss_pu: lost generation as a fraction of system load (e.g. 0.10).
    Returns dict: t, f (Hz), nadir_hz, t_nadir, rocof0_hz_s, f_ss_hz, shed_pu, stages, t_below_599."""
    n = int(t_end / dt)
    w = 0.0; pgov = 0.0; shed = 0.0
    pending = []      # (trigger_time, stage index)
    fired = set(); stages = []
    t = np.arange(n) * dt; f = np.empty(n)
    for i in range(n):
        f[i] = F0 * (1.0 + w)
        for si, (thr, frac) in enumerate(ufls):
            if si not in fired and f[i] <= thr:
                fired.add(si); pending.append((t[i] + ufls_delay, si))
        for (tt, si) in list(pending):
            if t[i] >= tt:
                shed += ufls[si][1]; stages.append((round(float(tt), 3), ufls[si][0])); pending.remove((tt, si))
        pm = (1.0 - gen_loss_pu) + pgov
        pe = 1.0 - shed
        dw = (pm - pe - D * w) / (2.0 * H)
        gov_target = min(max(-w / R, 0.0), headroom)
        dg = (gov_target - pgov) / Tg
        w += dw * dt; pgov += dg * dt
    i0 = int(np.argmin(f))
    # initial RoCoF over the first 0.5 s (SAGC measures RoCoF over a sliding 500 ms window)
    k = max(int(0.5 / dt), 2)
    rocof0 = float((f[k] - f[0]) / (k * dt))
    return dict(t=t, f=f, nadir_hz=float(f[i0]), t_nadir=float(t[i0]), rocof0_hz_s=rocof0,
                f_ss_hz=float(f[-int(5 / dt):].mean()), shed_pu=float(shed), stages=stages,
                t_below_599=float(np.sum(f < SAGC_NORMAL_BAND[0]) * dt))


def sagc_check(res):
    """Plain-language compliance flags against SAGC clause 2.10.2."""
    nadir = res["nadir_hz"]
    band = "within 59.9-60.1 Hz" if res["f_ss_hz"] >= SAGC_NORMAL_BAND[0] else "outside the normal band"
    exceptional = "inside Table 1 ride-through" if nadir >= 57.0 else "BELOW 57.0 Hz (outside Table 1)"
    return band, exceptional
