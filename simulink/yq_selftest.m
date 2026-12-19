function yq_selftest(region, modelName)
% YQ_SELFTEST  Runs the reference states in selftest_states.csv through the Simulink plant, with no panel needed,
%   and writes simulink_selftest.csv. Then:  python simulink/compare_plants.py   (compares with the Python circuit)
%   yq_build_live('Jazan'); yq_selftest('Jazan')
if nargin < 1 || isempty(region), region = 'Jazan'; end
if nargin < 2, modelName = 'YAQEEN_Live'; end
here = fileparts(mfilename('fullpath'));
if ~isfile(fullfile(here, [modelName '.slx'])), yq_build_live(region, modelName); end
if ~bdIsLoaded(modelName), load_system(fullfile(here, modelName)); end
B = readtable(fullfile(here, 'yq_live_bus.csv')); F = readtable(fullfile(here, 'yq_live_feeder.csv'));
b = B(strcmp(string(B.region), region), :); f = F(strcmp(string(F.region), region), :);
cal = yq_calibrate(modelName, b, f);
fprintf('Calibration: kV = %.4f, kI = %.4f\n', cal.kV, cal.kI);
S = readtable(fullfile(here, 'selftest_states.csv'));
rows = cell(height(S), 8);
for r = 1:height(S)
    s = S(r, :);
    sw = struct('CB1', s.cb1 > 0, 'CB2', s.cb2 > 0, 'CB3', s.cb3 > 0, 'S1', s.s1 > 0, 'S2', s.s2 > 0, 'S3', s.s3 > 0, 'TIE', s.tie > 0);
    fl = [];
    if s.fault_node > 0, fl = struct('node', s.fault_node, 'rf_ohm', s.rf_ohm); end
    c = struct('switches', sw, 'upstream_loss', s.upstream_loss > 0, 'tie_available', true, 'load_scale', s.load_scale, 'fault', fl);
    nm = char(string(s.name));
    try
        m = yq_window(modelName, c, cal);
    catch err
        fprintf('%-16s FAILED: %s\n', nm, strtok(err.message, newline));
        m = struct('i', NaN, 'v', NaN, 'zv', NaN(1, 4));
    end
    rows(r, :) = {nm, m.i, m.v, m.zv(1), m.zv(2), m.zv(3), m.zv(4), region};
    fprintf('%-16s I_head %8.1f A   V_bus %.3f pu   zones [%s]\n', nm, m.i, m.v, num2str(m.zv, '%.3f '));
end
T = cell2table(rows, 'VariableNames', {'name', 'i_head_a', 'v_bus_pu', 'zv1', 'zv2', 'zv3', 'zv4', 'region'});
writetable(T, fullfile(here, 'simulink_selftest.csv'));
fprintf('Wrote %s\n', fullfile(here, 'simulink_selftest.csv'));
end
