"""Tests the claim "the Simulink head current differs from the Python (fault-only) circuit because Simulink also carries the load".
For every region and each of the 40 faults it solves the Simulink plant analytically (phasors): Thevenin source, 8 feeder
sections, constant-impedance loads at 13.8 kV, fault of Rf at the end of section k, and compares three head currents with
the MATLAB measurement: (a) Python circuit (fault only, no load), (b) this analytic plant WITH loads, (c) same WITHOUT loads."""
import os, sys, csv, numpy as np
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(here))
from grid_sim import ai_controller as A
bus = {r['region']: r for r in csv.DictReader(open(os.path.join(here, 'yq_live_bus.csv')))}
fe = {}
for r in csv.DictReader(open(os.path.join(here, 'yq_live_feeder.csv'))): fe.setdefault(r['region'], []).append(r)
cal = {r['region']: r for r in csv.DictReader(open(os.path.join(here, 'results_13', 'calibration_13_regions.csv')))}
def ihead(reg, k, rf, loads):
    b = bus[reg]; E = float(b['e_pu']) * 13800 / np.sqrt(3); scc = float(b['scc_mva']) * 1e6; xr = float(b['xr'])
    zth = (13800 ** 2 / scc) * complex(1, xr) / np.sqrt(1 + xr ** 2)
    zs = [complex(float(r['r_ohm']), float(r['x_ohm'])) for r in fe[reg]]
    # nodal solution of a ladder: unknown V1..V8 (phase voltages), source behind zth feeding node 0 -> section1 -> node1 ...
    n = 8; Y = np.zeros((n + 1, n + 1), complex); I = np.zeros(n + 1, complex)
    y0 = 1 / zth; Y[0, 0] += y0; I[0] = E * y0
    for i in range(n):
        y = 1 / zs[i]; Y[i, i] += y; Y[i + 1, i + 1] += y; Y[i, i + 1] -= y; Y[i + 1, i] -= y
        if loads:
            s = complex(float(fe[reg][i]['p_mw']), float(fe[reg][i]['q_mvar'])) * 1e6
            Y[i + 1, i + 1] += np.conj(s) / (13800 ** 2)          # constant impedance, nominal voltage, whole 3-phase S
    Y[k, k] += 1 / rf
    V = np.linalg.solve(Y, I)
    return abs((V[0] - V[1]) / zs[0])
ref = {}; out = []
for reg in cal:
    p = A.Plant(reg); kk = float(cal[reg]['kI'])
    for r in csv.DictReader(open(os.path.join(here, 'results_13', f'zone_sweep_{reg.replace(" ", "_").replace("-", "_")}.csv'))):
        k = int(r['fault_node']); rf = float(r['rf_ohm']); sim = float(r['i_head_a'])
        py = A.Plant.primary_signature(p, k, rf, 1)[0] * p.rated
        out.append((reg, k, rf, sim, py, ihead(reg, k, rf, True), ihead(reg, k, rf, False)))
a = np.array([o[3:] for o in out]); rfs = np.array([o[2] for o in out])
def st(x, m): e = (x / a[:, 0] - 1) * 100; return f"{np.mean(np.abs(e)):.2f} / {np.max(np.abs(e)):.2f}"
print('files', sorted(os.listdir(os.path.join(here, 'results_13')))[:3])
print('N =', len(out)); print('mean|err| / max|err| (%) against the MATLAB head current')
for i, nme in ((1, 'Python circuit (fault only)'), (2, 'analytic plant WITH loads'), (3, 'analytic plant WITHOUT loads')):
    print(f'{nme:32s}', st(a[:, i], i))
for rf in (0.5, 1, 2, 5, 10):
    m = rfs == rf; e = lambda i: (a[m, i] / a[m, 0] - 1) * 100
    print(f'Rf {rf:>4}: Python {np.mean(e(1)):+.1f}%  with-load {np.mean(e(2)):+.2f}% (max {np.max(np.abs(e(2))):.2f})  no-load {np.mean(e(3)):+.1f}%')
