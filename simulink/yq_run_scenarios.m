function T = yq_run_scenarios(nScen, seed, modelName)
% YQ_RUN_SCENARIOS  Runs random fault scenarios on the YAQEEN_Grid model.
%   T = yq_run_scenarios(20, 1);      % 20 simulations, each drives all regions in the model
% In every simulation each region gets: a load scale (0.3-1.5 of design), and one of
%   none / transient fault (auto-reclose succeeds) / permanent fault (reclose fails, lockout),
%   at mid-feeder or at the feeder end. Fault at t = 2 s. Relay clearing time comes from the
%   IEC standard-inverse relay computed in Python (yq_region_params.csv); dead time 1 s (ASSUMED).
% Restoration time after a lockout is NOT physics: it is drawn from the SERA-calibrated
% distribution in yq_cause_means.csv (5 min + lognormal tail, sigma 0.9, ASSUMED).
if nargin < 1, nScen = 20; end
if nargin < 2, seed = 1; end
if nargin < 3, modelName = 'YAQEEN_Grid'; end
here = fileparts(mfilename('fullpath'));
P = readtable(fullfile(here, 'yq_region_params.csv'));
C = readtable(fullfile(here, 'yq_cause_means.csv'));
load_system(modelName);
regs = find_regions(modelName, P);          % indices k (rows of P) that exist in the model
rng(seed);
tF = 2.0; deadTime = 1.0; tStop = 10; sigma = 0.9;
rows = {};
for sc = 1:nScen
    in = Simulink.SimulationInput(modelName);
    in = in.setModelParameter('StopTime', num2str(tStop));
    meta = struct('k', {}, 'ls', {}, 'type', {}, 'loc', {}, 'tClear', {});
    for k = regs(:)'
        ls = 0.3 + 1.2 * rand;
        u = rand;
        if u < 0.30, type = 'none'; elseif u < 0.65, type = 'transient'; else, type = 'permanent'; end
        if rand < 0.5, loc = 'mid'; tc = P.t_clear_mid_s(k); else, loc = 'end'; tc = P.t_clear_end_s(k); end
        in = in.setVariable(sprintf('LoadScale_%d', k), ls);
        tFM = 1e3; tFMo = 1e3 + 1; tFE = 1e3; tFEo = 1e3 + 1; tClr = 1e3; tRec = 1e3 + 1; tLck = 1e3 + 2;
        if ~strcmp(type, 'none')
            tClr = tF + tc; tRec = tClr + deadTime; tLck = tRec + tc;
            if strcmp(type, 'transient'), off = tClr; else, off = 1e3; end
            if strcmp(loc, 'mid'), tFM = tF; tFMo = off; else, tFE = tF; tFEo = off; end
        end
        in = in.setVariable(sprintf('tFaultMid_%d', k), tFM);    in = in.setVariable(sprintf('tFaultMidOff_%d', k), tFMo);
        in = in.setVariable(sprintf('tFaultEnd_%d', k), tFE);    in = in.setVariable(sprintf('tFaultEndOff_%d', k), tFEo);
        in = in.setVariable(sprintf('tClear_%d', k), tClr);      in = in.setVariable(sprintf('tReclose_%d', k), tRec);
        in = in.setVariable(sprintf('tLock_%d', k), tLck);
        meta(end + 1) = struct('k', k, 'ls', ls, 'type', type, 'loc', loc, 'tClear', tClr); %#ok<AGROW>
    end
    try
        out = sim(in);
    catch err
        fprintf('Scenario %d failed: %s\n', sc, strtok(err.message, newline));
        continue;
    end
    for m = meta
        met = yq_analyze(out, m.k, tF);
        d_min = NaN; cls = 'none';
        if strcmp(m.type, 'transient') && ~met.sustained, cls = 'momentary'; d_min = met.interruption_s / 60; end
        if met.sustained
            mean_min = C.mean_min(C.idx == m.k & strcmp(string(C.cause), 'primary_fault'));
            d_min = 5 + exp(log(mean_min - 5) - sigma ^ 2 / 2 + sigma * randn);
            cls = 'sustained';
        end
        rows(end + 1, :) = {sc, string(P.region(m.k)), m.ls, string(m.type), string(m.loc), m.tClear, ...
            met.v_sec_pre, met.i_head_pre, met.sag_dist_ratio, met.i_fault_ratio, met.interruption_s, ...
            met.sustained, string(cls), d_min}; %#ok<AGROW>
    end
end
T = cell2table(rows, 'VariableNames', {'scenario', 'region', 'load_scale', 'event', 'location', 't_clear_s', ...
    'v_sec_pre', 'i_head_pre', 'sag_dist_ratio', 'i_fault_ratio', 'interruption_sim_s', 'sustained', 'class', 'duration_min'});
writetable(T, fullfile(here, 'yq_scenarios.csv'));
fprintf('Wrote %d rows to %s\n', height(T), fullfile(here, 'yq_scenarios.csv'));
end

function regs = find_regions(modelName, P)
regs = [];
for k = 1:height(P)
    if ~isempty(find_system(modelName, 'SearchDepth', 1, 'Name', char(string(P.region(k)))))
        regs(end + 1) = k; %#ok<AGROW>
    end
end
end
