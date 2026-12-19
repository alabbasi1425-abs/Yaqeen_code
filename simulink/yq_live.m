function yq_live(url, region, modelName)
% YQ_LIVE  Live link: Simulink is the plant, the Python panel + AI is the controller.
%   1) python -m scada.server          (panel at http://127.0.0.1:5050; tick "live link to Simulink")
%   2) yq_build_live('Jazan')          (once)
%   3) yq_live                         (this loop; stop with Ctrl+C)
% Loop: read the commanded state (breakers, fault, load) from the panel -> simulate it (phasor, 0.8 s,
% steady state of that configuration) -> send head current, bus voltage and zone-end voltages back.
% The panel's protection and AI act on THESE numbers. Each state is a quasi-static solution: Python owns the
% clock, the protection timing and the decisions; Simulink supplies the electrical solution for every state.
% Units are calibrated from two reference runs (open circuit: bus = source EMF; healthy feeder: head current
% = apparent power / (sqrt(3) V)), so no assumption about rms/peak/sqrt(3) scaling is needed.
% Not yet run by the author (no MATLAB available): run yq_selftest first.
if nargin < 1 || isempty(url), url = 'http://127.0.0.1:5050'; end
if nargin < 2 || isempty(region), region = 'Jazan'; end
if nargin < 3, modelName = 'YAQEEN_Live'; end
here = fileparts(mfilename('fullpath'));
wo = weboptions('Timeout', 10, 'MediaType', 'application/json', 'ContentType', 'json');
if ~bdIsLoaded(modelName)
    if ~isfile(fullfile(here, [modelName '.slx'])), yq_build_live(region, modelName); end
    load_system(fullfile(here, modelName));
end
B = readtable(fullfile(here, 'yq_live_bus.csv')); F = readtable(fullfile(here, 'yq_live_feeder.csv'));
cal = yq_calibrate(modelName, B(strcmp(string(B.region), region), :), F(strcmp(string(F.region), region), :));
fprintf('Calibration: kV = %.4f, kI = %.4f (should be explainable by rms/peak and sqrt(3) factors)\n', cal.kV, cal.kI);
last = '';
fprintf('Live link to %s ... waiting for "live link" to be ticked in the panel.\n', url);
while true
    try
        c = webread([url '/api/live/commands'], wo);
    catch err
        fprintf('Panel not reachable (%s). Retrying.\n', strtok(err.message, newline)); pause(2); continue;
    end
    if ~c.live_enabled || strcmp(c.sid, last), pause(0.2); continue; end
    if ~strcmp(c.region, region)
        region = c.region; fprintf('Region changed to %s: rebuilding the plant model.\n', region);
        yq_build_live(region, modelName); load_system(fullfile(here, modelName));
        cal = yq_calibrate(modelName, B(strcmp(string(B.region), region), :), F(strcmp(string(F.region), region), :));
    end
    m = yq_window(modelName, c, cal);
    webwrite([url '/api/live/measure'], struct('sid', c.sid, 'i_head_a', m.i, 'v_bus_pu', m.v, 'zone_v_pu', m.zv), wo);
    last = c.sid;
    fprintf('%s  state %s -> I_head %.0f A, V_bus %.3f pu, zones [%s]\n', datestr(now, 'HH:MM:SS'), c.sid, m.i, m.v, num2str(m.zv, '%.2f '));
end
end
