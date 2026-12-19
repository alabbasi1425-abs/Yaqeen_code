function yq_build_live(region, modelName)
% YQ_BUILD_LIVE  Builds the Simulink plant used by the live link (one region, 13.8 kV feeder).
%   yq_build_live('Jazan')
% Plant = Thevenin source (the 380 kV / 132 kV chain collapsed at the 13.8 kV bus) -> CB1 -> CB2 -> bus
% -> CB3 -> feeder of 8 sections (zones A..D, two sections each) with sectionalizers S1,S2,S3 after
% sections 2,4,6 -> TIE breaker at the end of section 8 to a second source (0.97 pu).
% Each section has its load and a fault block. All breakers and faults are driven by Constant blocks whose
% values are workspace variables c_CB1 .. c_F8 (set by yq_live.m for every window), plus LoadScale and Rf_ohm.
% Impedances and loads come from yq_live_feeder.csv / yq_live_bus.csv (written by export_live_params.py
% from the same grid_sim circuit the Python side uses).
% NOT TESTED by the author (no MATLAB available): every block/parameter is wrapped so that a wrong name is
% REPORTED at the end instead of stopping the build. Send me that list.
if nargin < 1 || isempty(region), region = 'Jazan'; end
if nargin < 2, modelName = 'YAQEEN_Live'; end
here = fileparts(mfilename('fullpath'));
B = readtable(fullfile(here, 'yq_live_bus.csv'));    B = B(strcmp(string(B.region), region), :);
F = readtable(fullfile(here, 'yq_live_feeder.csv')); F = sortrows(F(strcmp(string(F.region), region), :), 'section');
assert(~isempty(B) && height(F) == 8, 'Unknown region %s (run export_live_params.py?)', region);
global YQ_LOG; YQ_LOG = {};
if bdIsLoaded(modelName), close_system(modelName, 0); end
new_system(modelName); open_system(modelName); load_system('powerlib');
g = add(modelName, 'powerlib/powergui', 'powergui', [20 20 120 60]);
setp(g, 'SimulationMode', 'Phasor'); setp(g, 'frequency', '60');
V = 13.8e3; w = 2 * pi * 60;
x = 40; y = 160; dx = 130;
% source
src = add(modelName, 'powerlib/Electrical Sources/Three-Phase Source', 'Grid', [x y x + 60 y + 60]);
setp(src, 'Voltage', sprintf('%g', B.e_pu * V)); setp(src, 'Frequency', '60'); setp(src, 'SpecifyImpedance', 'on');
setp(src, 'ShortCircuitLevel', sprintf('%g', B.scc_mva * 1e6)); setp(src, 'BaseVoltage', sprintf('%g', V)); setp(src, 'XRratio', sprintf('%g', B.xr));
% breakers CB1, CB2, bus measurement, CB3, head measurement
names = {'CB1', 'CB2'}; px = x + dx; prev = 'Grid';
for i = 1:2
    brk(modelName, names{i}, [px y px + 40 y + 60]); conn(modelName, [prev '/RConn1'], [names{i} '/LConn1']); prev = names{i}; px = px + dx;
end
mb = add(modelName, 'powerlib/Measurements/Three-Phase V-I Measurement', 'Meas_Bus', [px y px + 40 y + 60]);
setp(mb, 'VoltageMeasurement', 'phase-to-phase'); setp(mb, 'CurrentMeasurement', 'no'); conn(modelName, [prev '/RConn1'], 'Meas_Bus/LConn1'); px = px + dx;
brk(modelName, 'CB3', [px y px + 40 y + 60]); conn(modelName, 'Meas_Bus/RConn1', 'CB3/LConn1'); px = px + dx;
mh = add(modelName, 'powerlib/Measurements/Three-Phase V-I Measurement', 'Meas_Head', [px y px + 40 y + 60]);
setp(mh, 'VoltageMeasurement', 'no'); setp(mh, 'CurrentMeasurement', 'yes'); conn(modelName, 'CB3/RConn1', 'Meas_Head/LConn1'); px = px + dx;
prev = 'Meas_Head';
sectNext = containers.Map({'2', '4', '6'}, {'S1', 'S2', 'S3'});
for k = 1:8
    sec = sprintf('Sec_%d', k);
    ln = add(modelName, 'powerlib/Elements/Three-Phase PI Section Line', sec, [px y px + 60 y + 60]);
    setp(ln, 'Frequency', '60'); setp(ln, 'Resistances', sprintf('[%g %g]', F.r_ohm(k), 3 * F.r_ohm(k)));
    setp(ln, 'Inductances', sprintf('[%g %g]', F.x_ohm(k) / w, 3 * F.x_ohm(k) / w)); setp(ln, 'Capacitances', '[10e-9 6e-9]'); setp(ln, 'Length', '1');
    conn(modelName, [prev '/RConn1'], [sec '/LConn1']);
    ld = add(modelName, 'powerlib/Elements/Three-Phase Series RLC Load', sprintf('Load_%d', k), [px y + 140 px + 40 y + 190]);
    setp(ld, 'Configuration', 'Y (grounded)'); setp(ld, 'NominalVoltage', sprintf('%g', V)); setp(ld, 'NominalFrequency', '60');
    setp(ld, 'ActivePower', sprintf('%g*LoadScale', F.p_mw(k) * 1e6)); setp(ld, 'InductivePower', sprintf('%g*LoadScale', F.q_mvar(k) * 1e6)); setp(ld, 'CapacitivePower', '0');
    conn(modelName, [sec '/RConn1'], sprintf('Load_%d/LConn1', k));
    ft = add(modelName, 'powerlib/Elements/Three-Phase Fault', sprintf('Fault_%d', k), [px y + 240 px + 50 y + 300]);
    setp(ft, 'FaultA', 'on'); setp(ft, 'FaultB', 'on'); setp(ft, 'FaultC', 'on'); setp(ft, 'GroundFault', 'on');
    setp(ft, 'FaultResistance', 'Rf_ohm'); setp(ft, 'GroundResistance', 'Rf_ohm'); setp(ft, 'External', 'on');
    conn(modelName, [sec '/RConn1'], sprintf('Fault_%d/LConn1', k));
    cst(modelName, sprintf('c_F%d', k), [px y + 330 px + 40 y + 350]); sig(modelName, sprintf('Cmd_c_F%d/1', k), sprintf('Fault_%d/1', k));
    prev = sec; px = px + dx;
    if mod(k, 2) == 0 && k < 8                               % sectionalizer between zones
        sn = sectNext(num2str(k)); brk(modelName, sn, [px y px + 40 y + 60]); conn(modelName, [prev '/RConn1'], [sn '/LConn1']); prev = sn; px = px + dx;
    end
    if mod(k, 2) == 0                                        % zone-end voltage measurement (supply check)
        zm = sprintf('Meas_Z%d', k / 2);
        mz = add(modelName, 'powerlib/Measurements/Three-Phase V-I Measurement', zm, [px - dx + 70 y - 100 px - dx + 110 y - 40]);
        setp(mz, 'VoltageMeasurement', 'phase-to-phase'); setp(mz, 'CurrentMeasurement', 'no'); conn(modelName, [sec '/RConn1'], [zm '/LConn1']);
        logsig(modelName, zm, sprintf('Vz%d', k / 2), [px - dx + 70 y - 200]);
    end
end
% tie feeder
brk(modelName, 'TIE', [px y px + 40 y + 60]); conn(modelName, 'Sec_8/RConn1', 'TIE/LConn1');
ts = add(modelName, 'powerlib/Electrical Sources/Three-Phase Source', 'TieSource', [px + dx y px + dx + 60 y + 60]);
setp(ts, 'Voltage', sprintf('%g', B.tie_pu * V)); setp(ts, 'Frequency', '60'); setp(ts, 'SpecifyImpedance', 'on');
setp(ts, 'ShortCircuitLevel', '150e6'); setp(ts, 'BaseVoltage', sprintf('%g', V)); setp(ts, 'XRratio', '5');
conn(modelName, 'TIE/RConn1', 'TieSource/RConn1');
% command constants for breakers
cmdNames = {'CB1', 'CB2', 'CB3', 'S1', 'S2', 'S3', 'TIE'};
for i = 1:numel(cmdNames)
    cst(modelName, ['c_' cmdNames{i}], [40 + 80 * (i - 1) 20 + 0 80 + 80 * (i - 1) 40]);
    sig(modelName, ['Cmd_c_' cmdNames{i} '/1'], [cmdNames{i} '/1']);
end
logsig(modelName, 'Meas_Bus', 'Vbus', [x + 3 * dx y - 200]);
logsig(modelName, 'Meas_Head', 'Ihead', [x + 5 * dx y - 200]);
assignin('base', 'LoadScale', 1.0); assignin('base', 'Rf_ohm', 1.0);
for nm = {'CB1', 'CB2', 'CB3', 'S1', 'S2', 'S3', 'TIE'}, assignin('base', ['c_' nm{1}], 1); end
assignin('base', 'c_TIE', 0);
for k = 1:8, assignin('base', sprintf('c_F%d', k), 0); end
set_param(modelName, 'StopTime', '0.8', 'SolverType', 'Variable-step', 'Solver', 'ode23tb');
save_system(modelName, fullfile(here, [modelName '.slx']));
fprintf('\nModel saved: %s\n', fullfile(here, [modelName '.slx']));
if isempty(YQ_LOG), fprintf('Build finished with no reported problems.\n');
else, fprintf('Build finished with %d reported problems (send me this list):\n', numel(YQ_LOG)); for i = 1:numel(YQ_LOG), fprintf('  %d) %s\n', i, YQ_LOG{i}); end, end
end

% ----------------------------------------------------------------------------------------
function brk(model, name, pos)
b = add(model, 'powerlib/Elements/Three-Phase Breaker', name, pos);
setp(b, 'InitialState', 'closed'); setp(b, 'External', 'on');
end

function cst(model, var, pos)
c = add(model, 'simulink/Sources/Constant', ['Cmd_' var], pos);
setp(c, 'Value', var);
end

function logsig(model, measBlock, varName, pos)
ab = add(model, 'simulink/Math Operations/Abs', ['Abs_' varName], [pos(1) pos(2) pos(1) + 30 pos(2) + 20]);
tw = add(model, 'simulink/Sinks/To Workspace', ['Log_' varName], [pos(1) + 60 pos(2) pos(1) + 130 pos(2) + 20]);
setp(tw, 'VariableName', varName); setp(tw, 'SaveFormat', 'Timeseries');
if isempty(ab) || isempty(tw), return; end
% the V-I measurement block has signal outputs: port 1 = voltage, port 2 = current when both are enabled;
% with only one enabled, that one is port 1.
sig(model, [measBlock '/1'], ['Abs_' varName '/1']); sig(model, ['Abs_' varName '/1'], ['Log_' varName '/1']);
end

function h = add(sys, src, name, pos)
global YQ_LOG;
dst = [sys '/' name];
try, add_block(src, dst, 'Position', pos); h = dst;
catch err, YQ_LOG{end + 1} = sprintf('add_block %s -> %s failed: %s', src, dst, strtok(err.message, newline)); h = ''; end
end

function setp(blk, param, value)
global YQ_LOG;
if isempty(blk), return; end
try, set_param(blk, param, value);
catch err, YQ_LOG{end + 1} = sprintf('set_param %s : %s = %s failed: %s', blk, param, value, strtok(err.message, newline)); end
end

function conn(sys, a, b)
global YQ_LOG;
ta = regexp(a, '^(.*)/([LR])Conn1$', 'tokens', 'once');
tb = regexp(b, '^(.*)/([LR])Conn1$', 'tokens', 'once');
if ~isempty(ta) && ~isempty(tb)
    try
        pa = get_param([sys '/' ta{1}], 'PortHandles'); pb = get_param([sys '/' tb{1}], 'PortHandles');
        n = min(numel(pa.([ta{2} 'Conn'])), numel(pb.([tb{2} 'Conn'])));
    catch, n = 1; end
    n = max(n, 1);
    for k = 1:n
        pk = sprintf('%s/%sConn%d', ta{1}, ta{2}, k); qk = sprintf('%s/%sConn%d', tb{1}, tb{2}, k);
        try, add_line(sys, pk, qk, 'autorouting', 'on');
        catch err, YQ_LOG{end + 1} = sprintf('connect %s -> %s : %s', pk, qk, strtok(err.message, newline)); end
    end
else
    try, add_line(sys, a, b, 'autorouting', 'on');
    catch err, YQ_LOG{end + 1} = sprintf('connect %s -> %s : %s', a, b, strtok(err.message, newline)); end
end
end

function sig(sys, a, b)
conn(sys, a, b);
end
