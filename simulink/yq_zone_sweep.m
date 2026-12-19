function yq_zone_sweep(region, modelName, outFile)
% YQ_ZONE_SWEEP  Runs 40 fault states (8 sections x 5 fault resistances) through the Simulink plant, no panel needed,
%   and writes simulink_zone_sweep.csv.   Takes a few minutes.   Then:  python simulink/zone_sweep_score.py Jazan
%   Usage:  yq_zone_sweep('Jazan')
if nargin < 1 || isempty(region), region = 'Jazan'; end
if nargin < 2 || isempty(modelName), modelName = 'YAQEEN_Live'; end
here = fileparts(mfilename('fullpath'));
if nargin < 3 || isempty(outFile), outFile = fullfile(here, 'simulink_zone_sweep.csv'); end
if ~isfile(fullfile(here, [modelName '.slx'])), yq_build_live(region, modelName); end
if ~bdIsLoaded(modelName), load_system(fullfile(here, modelName)); end
B = readtable(fullfile(here, 'yq_live_bus.csv')); F = readtable(fullfile(here, 'yq_live_feeder.csv'));
b = B(strcmp(string(B.region), region), :); f = F(strcmp(string(F.region), region), :);
cal = yq_calibrate(modelName, b, f);
fprintf('Calibration: kV = %.4f, kI = %.4f\n', cal.kV, cal.kI);
S = readtable(fullfile(here, 'zone_sweep_states.csv'));
rows = cell(height(S), 9);
for r = 1:height(S)
    s = S(r, :);
    sw = struct('CB1', s.cb1 > 0, 'CB2', s.cb2 > 0, 'CB3', s.cb3 > 0, 'S1', s.s1 > 0, 'S2', s.s2 > 0, 'S3', s.s3 > 0, 'TIE', s.tie > 0);
    fl = struct('node', s.fault_node, 'rf_ohm', s.rf_ohm);
    c = struct('switches', sw, 'upstream_loss', s.upstream_loss > 0, 'tie_available', true, 'load_scale', s.load_scale, 'fault', fl);
    nm = char(string(s.name));
    try
        m = yq_window(modelName, c, cal);
    catch err
        fprintf('%-12s FAILED: %s\n', nm, strtok(err.message, newline));
        m = struct('i', NaN, 'v', NaN, 'zv', NaN(1, 4));
    end
    rows(r, :) = {nm, s.fault_node, s.rf_ohm, m.i, m.v, m.zv(1), m.zv(2), m.zv(3), m.zv(4)};
    fprintf('%2d/%d %-12s I_head %8.1f A   V_bus %.3f pu\n', r, height(S), nm, m.i, m.v);
end
T = cell2table(rows, 'VariableNames', {'name', 'fault_node', 'rf_ohm', 'i_head_a', 'v_bus_pu', 'zv1', 'zv2', 'zv3', 'zv4'});
writetable(T, outFile);
fprintf('Wrote %s\n', outFile);
end
