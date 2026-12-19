% YQ_WINDOW  Simulates one commanded state (phasor run) and returns calibrated measurements.
function m = yq_window(model, c, cal)
sw = c.switches;
cb1 = double(sw.CB1 && ~c.upstream_loss);
in = Simulink.SimulationInput(model);
in = in.setVariable('c_CB1', cb1);          in = in.setVariable('c_CB2', double(sw.CB2));
in = in.setVariable('c_CB3', double(sw.CB3)); in = in.setVariable('c_S1', double(sw.S1));
in = in.setVariable('c_S2', double(sw.S2));   in = in.setVariable('c_S3', double(sw.S3));
in = in.setVariable('c_TIE', double(sw.TIE && c.tie_available));
in = in.setVariable('LoadScale', double(c.load_scale));
rf = 1.0; fk = 0;
if ~isempty(c.fault), fk = c.fault.node; rf = c.fault.rf_ohm; end
in = in.setVariable('Rf_ohm', double(max(rf, 1e-3)));
for k = 1:8, in = in.setVariable(sprintf('c_F%d', k), double(k == fk)); end
out = sim(in);
m.i = cal.kI * lastmean(out, 'Ihead'); m.v = cal.kV * lastmean(out, 'Vbus') / 13.8e3;
m.zv = zeros(1, 4); for z = 1:4, m.zv(z) = cal.kV * lastmean(out, sprintf('Vz%d', z)) / 13.8e3; end
end

function v = lastmean(out, name)
ts = out.get(name); t = ts.Time(:); d = squeeze(ts.Data); if size(d, 1) ~= numel(t), d = d.'; end
sel = t >= 0.5 * t(end);
v = mean(mean(double(abs(d(sel, :))), 2));            % mean over the last half of the window and over phases
end
