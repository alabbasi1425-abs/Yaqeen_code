function yq_build_model(regionList, modelName)
% YQ_BUILD_MODEL  Builds the YAQEEN grid model programmatically.
%   yq_build_model('Riyadh')      one region first (recommended while debugging)
%   yq_build_model()              all 13 regions
%
% Per region (Simscape Electrical, Specialized Power Systems, phasor mode, 60 Hz):
%   Generation source 380 kV -> transmission line -> bulk transformer 380/132 kV ->
%   subtransmission line 132 kV -> distribution transformer 132/13.8 kV -> feeder breaker ->
%   primary feeder 13.8 kV (4 sections, loads at each node, fault block at mid/end) ->
%   secondary transformer 13.8/0.38 kV -> consumer load.
% Plus one system-level frequency model (swing equation, governor, under-frequency load
% shedding) built from core Simulink blocks.
%
% All electrical values are ASSUMED typical values (see grid_sim/regions.py, network.py).
% Every block/parameter is wrapped so that a wrong name is REPORTED (not fatal): read the
% printed list at the end and send it to me.
if nargin < 2, modelName = 'YAQEEN_Grid'; end
here = fileparts(mfilename('fullpath'));
P = readtable(fullfile(here, 'yq_region_params.csv'));
if nargin < 1 || isempty(regionList), regionList = string(P.region); end
regionList = strrep(string(regionList), ' ', '_');
global YQ_LOG; YQ_LOG = {};

if bdIsLoaded(modelName), close_system(modelName, 0); end
new_system(modelName); open_system(modelName); load_system('powerlib');
g = add(modelName, 'powerlib/powergui', 'powergui', [20 20 120 60]);
setp(g, 'SimulationMode', 'Phasor'); setp(g, 'frequency', '60');

for r = 1:numel(regionList)
    row = P(strcmp(string(P.region), regionList(r)), :);
    if isempty(row), warning('Unknown region %s', regionList(r)); continue; end
    build_region(modelName, row, r);
end
build_frequency(modelName, [20 120 + 200 * numel(regionList)]);
set_param(modelName, 'StopTime', '10', 'SolverType', 'Variable-step', 'Solver', 'ode23tb');
save_system(modelName, fullfile(here, [modelName '.slx']));
fprintf('\nModel saved: %s\n', fullfile(here, [modelName '.slx']));
if isempty(YQ_LOG)
    fprintf('Build finished with no reported problems.\n');
else
    fprintf('Build finished with %d reported problems (send me this list):\n', numel(YQ_LOG));
    for i = 1:numel(YQ_LOG), fprintf('  %d) %s\n', i, YQ_LOG{i}); end
end
end

% ------------------------------------------------------------------------------------
function build_region(model, row, k)
name = char(row.region); sys = [model '/' name];
add_block('built-in/Subsystem', sys, 'Position', [150 60 + 200 * (k - 1) 330 110 + 200 * (k - 1)]);
Pk = struct('LS', sprintf('LoadScale_%d', k), 'tC', sprintf('tClear_%d', k), ...
            'tR', sprintf('tReclose_%d', k), 'tL', sprintf('tLock_%d', k), ...
            'tFM', sprintf('tFaultMid_%d', k), 'tFMo', sprintf('tFaultMidOff_%d', k), ...
            'tFE', sprintf('tFaultEnd_%d', k), 'tFEo', sprintf('tFaultEndOff_%d', k));
defaults(k);

nSec = 4; L = row.feeder_km / nSec;
R = row.r_feeder_ohm_km; X = row.x_feeder_ohm_km; w = 2 * pi * 60;
x0 = 30; dx = 150; y0 = 60;

% 1 generation
gen = add(sys, 'powerlib/Electrical Sources/Three-Phase Source', 'Gen', [x0 y0 x0 + 60 y0 + 60]);
setp(gen, 'Voltage', '1.04*380e3'); setp(gen, 'Frequency', '60'); setp(gen, 'SpecifyImpedance', 'on');
setp(gen, 'ShortCircuitLevel', '20e9'); setp(gen, 'BaseVoltage', '380e3'); setp(gen, 'XRratio', '15');
% 2 transmission line 380 kV (0.03 + j0.32 ohm/km)
txl = add(sys, 'powerlib/Elements/Three-Phase PI Section Line', 'TX_Line_380kV', [x0 + dx y0 x0 + dx + 60 y0 + 60]);
setp(txl, 'Frequency', '60'); setp(txl, 'Resistances', '[0.03 0.3]');
setp(txl, 'Inductances', sprintf('[%g %g]', 0.32 / w, 3 * 0.32 / w)); setp(txl, 'Capacitances', '[12.9e-9 7.8e-9]');
setp(txl, 'Length', num2str(row.tx_km));
% 3 bulk transformer 380/132 kV, 400 MVA, 12 percent
btx = add(sys, 'powerlib/Elements/Three-Phase Transformer (Two Windings)', 'Bulk_TX_380_132', [x0 + 2 * dx y0 x0 + 2 * dx + 60 y0 + 60]);
setp(btx, 'NominalPower', '[400e6 60]'); setp(btx, 'Winding1Connection', 'Yg'); setp(btx, 'Winding2Connection', 'Yg');
setp(btx, 'Winding1', '[380e3 0.003 0.12]'); setp(btx, 'Winding2', '[132e3 0.003 0.12]');
% 4 subtransmission line 132 kV, 30 km (0.08 + j0.40 ohm/km)
stl = add(sys, 'powerlib/Elements/Three-Phase PI Section Line', 'Sub_Line_132kV', [x0 + 3 * dx y0 x0 + 3 * dx + 60 y0 + 60]);
setp(stl, 'Frequency', '60'); setp(stl, 'Resistances', '[0.08 0.8]');
setp(stl, 'Inductances', sprintf('[%g %g]', 0.40 / w, 3 * 0.40 / w)); setp(stl, 'Capacitances', '[10e-9 6e-9]'); setp(stl, 'Length', '30');
% 5 distribution transformer 132/13.8 kV, 60 MVA, 12 percent
dtx = add(sys, 'powerlib/Elements/Three-Phase Transformer (Two Windings)', 'Dist_TX_132_13_8', [x0 + 4 * dx y0 x0 + 4 * dx + 60 y0 + 60]);
setp(dtx, 'NominalPower', '[60e6 60]'); setp(dtx, 'Winding1Connection', 'Yg'); setp(dtx, 'Winding2Connection', 'Yg');
setp(dtx, 'Winding1', '[132e3 0.005 0.12]'); setp(dtx, 'Winding2', '[13.8e3 0.005 0.12]');
% distribution bus measurement
mb = add(sys, 'powerlib/Measurements/Three-Phase V-I Measurement', 'Meas_DistBus', [x0 + 5 * dx y0 x0 + 5 * dx + 40 y0 + 60]);
setp(mb, 'VoltageMeasurement', 'phase-to-phase'); setp(mb, 'CurrentMeasurement', 'yes');
% 6 feeder breaker: opens at tTrip, recloses, opens again if the fault is permanent
brk = add(sys, 'powerlib/Elements/Three-Phase Breaker', 'Feeder_Breaker', [x0 + 6 * dx y0 x0 + 6 * dx + 40 y0 + 60]);
setp(brk, 'InitialState', 'closed'); setp(brk, 'External', 'off');
setp(brk, 'SwitchingTimes', sprintf('[%s %s %s]', Pk.tC, Pk.tR, Pk.tL));
% 7 primary feeder sections, loads and measurements
y1 = y0 + 160; prev = brk; prevName = 'Feeder_Breaker'; xf = x0 + 6 * dx;
pnode = row.s_feeder_mva * 1e6 * 0.95 * [2 2 2 2] / 9;     % W per node (2/9 of the feeder each, 1/9 to the secondary)
qnode = pnode * tan(acos(0.95));
for s = 1:nSec
    sec = add(sys, 'powerlib/Elements/Three-Phase PI Section Line', sprintf('Feeder_Sec_%d', s), [xf + (s - 1) * 120 y1 xf + (s - 1) * 120 + 60 y1 + 60]);
    setp(sec, 'Frequency', '60'); setp(sec, 'Resistances', sprintf('[%g %g]', R, 3 * R));
    setp(sec, 'Inductances', sprintf('[%g %g]', X / w, 3 * X / w)); setp(sec, 'Capacitances', '[10e-9 6e-9]'); setp(sec, 'Length', num2str(L));
    ld = add(sys, 'powerlib/Elements/Three-Phase Series RLC Load', sprintf('Load_%d', s), [xf + (s - 1) * 120 y1 + 120 xf + (s - 1) * 120 + 40 y1 + 170]);
    setp(ld, 'Configuration', 'Y (grounded)'); setp(ld, 'NominalVoltage', '13.8e3'); setp(ld, 'NominalFrequency', '60');
    setp(ld, 'ActivePower', sprintf('%g*%s', pnode(s), Pk.LS)); setp(ld, 'InductivePower', sprintf('%g*%s', qnode(s), Pk.LS)); setp(ld, 'CapacitivePower', '0');
end
% two fault blocks: at mid-feeder (end of section 2) and at the feeder end (end of section 4)
fm = add(sys, 'powerlib/Elements/Three-Phase Fault', 'Fault_Mid', [xf + 2 * 120 + 60 y1 + 230 xf + 2 * 120 + 110 y1 + 290]);
fe = add(sys, 'powerlib/Elements/Three-Phase Fault', 'Fault_End', [xf + 4 * 120 + 60 y1 + 230 xf + 4 * 120 + 110 y1 + 290]);
for fb = {fm, fe}
    f = fb{1};
    setp(f, 'FaultA', 'on'); setp(f, 'FaultB', 'on'); setp(f, 'FaultC', 'on'); setp(f, 'GroundFault', 'on');
    setp(f, 'FaultResistance', '0.01'); setp(f, 'GroundResistance', '0.01'); setp(f, 'External', 'off');
end
setp(fm, 'SwitchTimes', sprintf('[%s %s]', Pk.tFM, Pk.tFMo));
setp(fe, 'SwitchTimes', sprintf('[%s %s]', Pk.tFE, Pk.tFEo));
% measurement at feeder head, secondary
mh = add(sys, 'powerlib/Measurements/Three-Phase V-I Measurement', 'Meas_FeederHead', [xf + 40 y1 - 90 xf + 80 y1 - 30]);
setp(mh, 'VoltageMeasurement', 'phase-to-phase'); setp(mh, 'CurrentMeasurement', 'yes');
% 8 secondary transformer and consumer load
stx = add(sys, 'powerlib/Elements/Three-Phase Transformer (Two Windings)', 'Sec_TX_13_8_0_38', [xf + 4 * 120 + 150 y1 xf + 4 * 120 + 210 y1 + 60]);
setp(stx, 'NominalPower', sprintf('[%g 60]', row.sec_rating_mva * 1e6)); setp(stx, 'Winding1Connection', 'Delta (D1)'); setp(stx, 'Winding2Connection', 'Yg');
setp(stx, 'Winding1', '[13.8e3 0.012 0.05]'); setp(stx, 'Winding2', '[380 0.012 0.05]');
sl = add(sys, 'powerlib/Elements/Three-Phase Series RLC Load', 'Consumer_Load', [xf + 4 * 120 + 260 y1 xf + 4 * 120 + 300 y1 + 60]);
setp(sl, 'Configuration', 'Y (grounded)'); setp(sl, 'NominalVoltage', '380'); setp(sl, 'NominalFrequency', '60');
setp(sl, 'ActivePower', sprintf('%g*%s', row.s_feeder_mva * 1e6 * 0.95 / 9, Pk.LS)); setp(sl, 'InductivePower', sprintf('%g*%s', row.s_feeder_mva * 1e6 * 0.95 / 9 * tan(acos(0.95)), Pk.LS)); setp(sl, 'CapacitivePower', '0');
ms = add(sys, 'powerlib/Measurements/Three-Phase V-I Measurement', 'Meas_Secondary', [xf + 4 * 120 + 220 y1 - 90 xf + 4 * 120 + 260 y1 - 30]);
setp(ms, 'VoltageMeasurement', 'phase-to-phase'); setp(ms, 'CurrentMeasurement', 'yes');

% ---- electrical connections (physical ports) ----
conn(sys, 'Gen/RConn1', 'TX_Line_380kV/LConn1', 1);
conn(sys, 'TX_Line_380kV/RConn1', 'Bulk_TX_380_132/LConn1', 1);
conn(sys, 'Bulk_TX_380_132/RConn1', 'Sub_Line_132kV/LConn1', 1);
conn(sys, 'Sub_Line_132kV/RConn1', 'Dist_TX_132_13_8/LConn1', 1);
conn(sys, 'Dist_TX_132_13_8/RConn1', 'Meas_DistBus/LConn1', 1);
conn(sys, 'Meas_DistBus/RConn1', 'Feeder_Breaker/LConn1', 1);
conn(sys, 'Feeder_Breaker/RConn1', 'Meas_FeederHead/LConn1', 1);
conn(sys, 'Meas_FeederHead/RConn1', 'Feeder_Sec_1/LConn1', 1);
for s = 1:nSec
    if s < nSec, conn(sys, sprintf('Feeder_Sec_%d/RConn1', s), sprintf('Feeder_Sec_%d/LConn1', s + 1), 1); end
    conn(sys, sprintf('Feeder_Sec_%d/RConn1', s), sprintf('Load_%d/LConn1', s), 1);
end
conn(sys, 'Feeder_Sec_2/RConn1', 'Fault_Mid/LConn1', 1);
conn(sys, 'Feeder_Sec_4/RConn1', 'Fault_End/LConn1', 1);
conn(sys, 'Feeder_Sec_4/RConn1', 'Sec_TX_13_8_0_38/LConn1', 1);
conn(sys, 'Sec_TX_13_8_0_38/RConn1', 'Meas_Secondary/LConn1', 1);
conn(sys, 'Meas_Secondary/RConn1', 'Consumer_Load/LConn1', 1);

% ---- logging: magnitudes to the workspace ----
logsig(sys, 'Meas_DistBus', 1, sprintf('Vdist_%d', k), [x0 + 5 * dx y0 + 140]);
logsig(sys, 'Meas_DistBus', 2, sprintf('Idist_%d', k), [x0 + 5 * dx y0 + 200]);
logsig(sys, 'Meas_FeederHead', 1, sprintf('Vhead_%d', k), [xf + 40 y1 - 200]);
logsig(sys, 'Meas_FeederHead', 2, sprintf('Ihead_%d', k), [xf + 40 y1 - 260]);
logsig(sys, 'Meas_Secondary', 1, sprintf('Vsec_%d', k), [xf + 4 * 120 + 220 y1 - 200]);
end

% ------------------------------------------------------------------------------------
function build_frequency(model, pos)
% System frequency: 2H dw/dt = Pm - Pe - D w ; governor droop with first-order lag ;
% under-frequency load shedding stages latched by relays (Grid Code gives no stage
% settings: the 59.3/59.0/58.7 Hz table is an ASSUMPTION).
sys = [model '/System_Frequency'];
add_block('built-in/Subsystem', sys, 'Position', [pos(1) pos(2) pos(1) + 180 pos(2) + 50]);
defaults_freq();
H = 4; D = 1; Rg = 0.05; Tg = 1; headroom = 0.25; f0 = 60; delay = 0.15;
one = add(sys, 'simulink/Sources/Constant', 'One', [20 20 50 40]); setp(one, 'Value', '1');
gl = add(sys, 'simulink/Sources/Step', 'GenLoss', [20 80 60 110]); setp(gl, 'Time', 'tGenLoss'); setp(gl, 'Before', '0'); setp(gl, 'After', 'GenLossPU');
pm = add(sys, 'simulink/Math Operations/Sum', 'Pm', [150 20 180 70]); setp(pm, 'Inputs', '+-+');
pe = add(sys, 'simulink/Math Operations/Sum', 'Pe', [150 140 180 180]); setp(pe, 'Inputs', '+-');
pn = add(sys, 'simulink/Math Operations/Sum', 'Pnet', [250 20 280 70]); setp(pn, 'Inputs', '+--');
gi = add(sys, 'simulink/Math Operations/Gain', 'InvTwoH', [320 30 380 60]); setp(gi, 'Gain', sprintf('1/(2*%g)', H));
iw = add(sys, 'simulink/Continuous/Integrator', 'Omega_pu', [420 30 450 60]);
gd = add(sys, 'simulink/Math Operations/Gain', 'Damping', [420 110 480 140]); setp(gd, 'Gain', num2str(D)); setp(gd, 'Orientation', 'left');
gr = add(sys, 'simulink/Math Operations/Gain', 'MinusInvR', [420 190 480 220]); setp(gr, 'Gain', sprintf('-1/%g', Rg)); setp(gr, 'Orientation', 'left');
sa = add(sys, 'simulink/Discontinuities/Saturation', 'GovLimit', [320 190 380 220]); setp(sa, 'UpperLimit', num2str(headroom)); setp(sa, 'LowerLimit', '0'); setp(sa, 'Orientation', 'left');
tf = add(sys, 'simulink/Continuous/Transfer Fcn', 'Governor', [220 190 280 220]); setp(tf, 'Numerator', '[1]'); setp(tf, 'Denominator', sprintf('[%g 1]', Tg)); setp(tf, 'Orientation', 'left');
fs = add(sys, 'simulink/Math Operations/Sum', 'OnePlusW', [520 30 550 60]); setp(fs, 'Inputs', '++');
fg = add(sys, 'simulink/Math Operations/Gain', 'F_Hz', [590 30 640 60]); setp(fg, 'Gain', num2str(f0));
lg = logsig_raw(sys, 'F_Hz', 'f_Hz', [690 30]);                                    %#ok<NASGU>
neg = add(sys, 'simulink/Math Operations/Gain', 'NegF', [590 120 640 150]); setp(neg, 'Gain', '-1');
thr = [59.3 59.0 58.7]; frac = [0.05 0.10 0.10];
sh = add(sys, 'simulink/Math Operations/Sum', 'ShedTotal', [800 200 830 260]); setp(sh, 'Inputs', '+++');
for i = 1:3
    rl = add(sys, 'simulink/Discontinuities/Relay', sprintf('UFLS_%d', i), [680 100 + 40 * i 720 130 + 40 * i]);
    setp(rl, 'OnSwitchValue', sprintf('-%g', thr(i))); setp(rl, 'OffSwitchValue', '-1000');
    setp(rl, 'OnOutputValue', num2str(frac(i))); setp(rl, 'OffOutputValue', '0');
    td = add(sys, 'simulink/Continuous/Transport Delay', sprintf('Delay_%d', i), [750 100 + 40 * i 790 130 + 40 * i]); setp(td, 'DelayTime', num2str(delay));
    conn_sig(sys, 'NegF/1', sprintf('UFLS_%d/1', i)); conn_sig(sys, sprintf('UFLS_%d/1', i), sprintf('Delay_%d/1', i));
    conn_sig(sys, sprintf('Delay_%d/1', i), sprintf('ShedTotal/%d', i));
end
logsig_raw(sys, 'ShedTotal', 'shed_pu', [880 200]);
conn_sig(sys, 'One/1', 'Pm/1'); conn_sig(sys, 'GenLoss/1', 'Pm/2'); conn_sig(sys, 'Governor/1', 'Pm/3');
conn_sig(sys, 'One/1', 'Pe/1'); conn_sig(sys, 'ShedTotal/1', 'Pe/2');
conn_sig(sys, 'Pm/1', 'Pnet/1'); conn_sig(sys, 'Pe/1', 'Pnet/2'); conn_sig(sys, 'Damping/1', 'Pnet/3');
conn_sig(sys, 'Pnet/1', 'InvTwoH/1'); conn_sig(sys, 'InvTwoH/1', 'Omega_pu/1');
conn_sig(sys, 'Omega_pu/1', 'Damping/1'); conn_sig(sys, 'Omega_pu/1', 'MinusInvR/1');
conn_sig(sys, 'MinusInvR/1', 'GovLimit/1'); conn_sig(sys, 'GovLimit/1', 'Governor/1');
conn_sig(sys, 'One/1', 'OnePlusW/1'); conn_sig(sys, 'Omega_pu/1', 'OnePlusW/2');
conn_sig(sys, 'OnePlusW/1', 'F_Hz/1'); conn_sig(sys, 'F_Hz/1', 'NegF/1');
end

% ------------------------------------------------------------------------------------
function defaults(k)
assignin('base', sprintf('LoadScale_%d', k), 1.0);
assignin('base', sprintf('tFaultMid_%d', k), 1e3);
assignin('base', sprintf('tFaultMidOff_%d', k), 1e3 + 1);
assignin('base', sprintf('tFaultEnd_%d', k), 1e3);
assignin('base', sprintf('tFaultEndOff_%d', k), 1e3 + 1);
assignin('base', sprintf('tClear_%d', k), 1e3);
assignin('base', sprintf('tReclose_%d', k), 1e3 + 1);
assignin('base', sprintf('tLock_%d', k), 1e3 + 2);
end

function defaults_freq()
assignin('base', 'tGenLoss', 2.0); assignin('base', 'GenLossPU', 0.0);
end

function h = add(sys, src, name, pos)
% add a block, return its full path (empty on failure)
global YQ_LOG;
dst = [sys '/' name];
try
    add_block(src, dst, 'Position', pos);
    h = dst;
catch err
    YQ_LOG{end + 1} = sprintf('add_block %s -> %s failed: %s', src, dst, strtok(err.message, newline)); %#ok<AGROW>
    h = '';
end
end

function setp(blk, param, value)
global YQ_LOG;
if isempty(blk), return; end
try
    set_param(blk, param, value);
catch err
    YQ_LOG{end + 1} = sprintf('set_param %s : %s = %s failed: %s', blk, param, value, strtok(err.message, newline)); %#ok<AGROW>
end
end

function conn(sys, a, b, real)
% physical (electrical) connection a -> b, both given as 'Block/Port'
global YQ_LOG;
if ~real, return; end
try
    add_line(sys, a, b, 'autorouting', 'on');
catch err
    YQ_LOG{end + 1} = sprintf('connect %s/%s -> %s : %s', sys, a, b, strtok(err.message, newline)); %#ok<AGROW>
end
end

function conn_sig(sys, a, b)
global YQ_LOG;
try
    add_line(sys, a, b, 'autorouting', 'on');
catch err
    YQ_LOG{end + 1} = sprintf('signal %s -> %s : %s', a, b, strtok(err.message, newline)); %#ok<AGROW>
end
end

function logsig(sys, measBlock, port, varName, pos)
% magnitude of a (complex phasor) measurement -> To Workspace (timeseries)
ab = add(sys, 'simulink/Math Operations/Abs', ['Abs_' varName], [pos(1) pos(2) pos(1) + 30 pos(2) + 20]);
tw = add(sys, 'simulink/Sinks/To Workspace', ['Log_' varName], [pos(1) + 60 pos(2) pos(1) + 130 pos(2) + 20]);
setp(tw, 'VariableName', varName); setp(tw, 'SaveFormat', 'Timeseries');
if isempty(ab) || isempty(tw), return; end
% three-phase measurement outputs are 3-element vectors (phases A,B,C); yq_analyze uses column 1
conn_sig(sys, sprintf('%s/%d', measBlock, port), sprintf('Abs_%s/1', varName));
conn_sig(sys, sprintf('Abs_%s/1', varName), sprintf('Log_%s/1', varName));
end

function tw = logsig_raw(sys, srcBlock, varName, pos)
tw = add(sys, 'simulink/Sinks/To Workspace', ['Log_' varName], [pos(1) pos(2) pos(1) + 70 pos(2) + 20]);
setp(tw, 'VariableName', varName); setp(tw, 'SaveFormat', 'Timeseries');
conn_sig(sys, sprintf('%s/1', srcBlock), sprintf('Log_%s/1', varName));
end
