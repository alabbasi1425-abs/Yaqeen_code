function met = yq_analyze(out, k, tFault)
% YQ_ANALYZE  Extracts outage metrics for region k from one simulation output.
%   met.sustained      : supply to the consumer not restored by the end of the run (lockout)
%   met.interruption_s : seconds with the secondary voltage below 10 percent of its pre-fault value
%   met.sag_dist_ratio : lowest 13.8 kV bus voltage during the fault / pre-fault value
%   met.i_fault_ratio  : peak feeder-head current / pre-fault current   (compare with
%                        i_fault_ka*1000/head_current_a in yq_expected_values.csv)
% Values are ratios to the pre-fault window (0.5-1.5 s), so they do not depend on whether the
% block outputs RMS or peak values.
if nargin < 3, tFault = 2.0; end
Vs = getmag(out, sprintf('Vsec_%d', k));   Vd = getmag(out, sprintf('Vdist_%d', k));   Ih = getmag(out, sprintf('Ihead_%d', k));
pre = @(s) mean(s.v(s.t >= 0.5 & s.t <= 1.5));
met.v_sec_pre = pre(Vs); met.i_head_pre = pre(Ih);
r = Vs.v / max(met.v_sec_pre, eps);
after = Vs.t > tFault;
low = (r < 0.1) & after;
met.interruption_s = trapz_time(Vs.t, double(low));
met.sustained = any(low) && (r(end) < 0.1);
fw = Vd.t > tFault & Vd.t < tFault + 0.5;                  % first 0.5 s after fault inception
met.sag_dist_ratio = min(Vd.v(fw)) / max(pre(Vd), eps);
iw = Ih.t > tFault & Ih.t < tFault + 0.5;
met.i_fault_ratio = max(Ih.v(iw)) / max(met.i_head_pre, eps);
end

function s = getmag(out, name)
ts = out.get(name);
t = ts.Time(:); d = squeeze(ts.Data);
if size(d, 1) ~= numel(t), d = d.'; end
s.t = t; s.v = double(abs(d(:, 1)));             % phase A (column 1)
end

function x = trapz_time(t, y)
x = trapz(t, y);
end
