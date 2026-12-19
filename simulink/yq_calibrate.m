% YQ_CALIBRATE  Unit calibration from two reference runs (open circuit, healthy feeder).
function cal = yq_calibrate(model, b, f)
base = struct('CB1', true, 'CB2', true, 'CB3', true, 'S1', true, 'S2', true, 'S3', true, 'TIE', false);
c0 = struct('switches', base, 'upstream_loss', false, 'tie_available', true, 'load_scale', 1.0, 'fault', []);
c1 = c0; c1.switches.CB3 = false;                      % open circuit: bus voltage = source EMF
m1 = yq_window(model, c1, struct('kV', 1, 'kI', 1));
kV = b.e_pu * 13.8e3 / (m1.v * 13.8e3);
m2 = yq_window(model, c0, struct('kV', kV, 'kI', 1));    % healthy feeder, nominal load
S = hypot(sum(f.p_mw), sum(f.q_mvar)) * 1e6;
iExp = S / (sqrt(3) * m2.v * 13.8e3);
cal = struct('kV', kV, 'kI', iExp / m2.i);
end
