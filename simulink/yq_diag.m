function yq_diag(modelName)
% YQ_DIAG  Runs four states through the plant and prints raw results or the full error for each.
if nargin < 1, modelName = 'YAQEEN_Live'; end
if ~bdIsLoaded(modelName), load_system(fullfile(fileparts(mfilename('fullpath')), modelName)); end
base = struct('CB1', true, 'CB2', true, 'CB3', true, 'S1', true, 'S2', true, 'S3', true, 'TIE', false);
cases = {'healthy', base, []; ...
         'cb3_open', setfield(base, 'CB3', false), []; ...
         'tie_closed', setfield(base, 'TIE', true), []; ...
         'fault_sec5', base, struct('node', 5, 'rf_ohm', 1)};
cal = struct('kV', 1, 'kI', 1);
for k = 1:size(cases, 1)
    c = struct('switches', cases{k, 2}, 'upstream_loss', false, 'tie_available', true, 'load_scale', 1.0, 'fault', cases{k, 3});
    try
        m = yq_window(modelName, c, cal);
        fprintf('%-12s OK   I=%10.3f  V=%8.5f  zones [%s]\n', cases{k, 1}, m.i, m.v, num2str(m.zv, '%.4f '));
    catch err
        fprintf('%-12s FAIL %s\n', cases{k, 1}, err.message);
    end
end
fprintf('powergui: mode=%s, frequency=%s\n', get_param([modelName '/powergui'], 'SimulationMode'), get_param([modelName '/powergui'], 'frequency'));
fprintf('Grid: Frequency=%s, Voltage=%s\n', get_param([modelName '/Grid'], 'Frequency'), get_param([modelName '/Grid'], 'Voltage'));
end
