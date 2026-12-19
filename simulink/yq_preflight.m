function ok = yq_preflight()
% YQ_PREFLIGHT  Checks that MATLAB can build the YAQEEN model. Run this first.
%   ok = yq_preflight();   prints a table; send me the printed output if anything is MISSING.
ok = true;
fprintf('MATLAB %s\n', version);
need = {'Simulink','Simulink'; 'Simscape Electrical (Specialized Power Systems)','power_system_blocks'};
for i = 1:size(need,1)
    has = license('test', need{i,2});
    fprintf('  %-52s %s\n', need{i,1}, ternary(has,'OK','MISSING (license/toolbox)'));
    ok = ok && has;
end
if verLessThan('matlab','9.9')   % R2020b
    fprintf('  WARNING: R2020b or newer is recommended.\n');
end
try
    load_system('powerlib');
catch err
    fprintf('  Cannot load powerlib: %s\n', err.message); ok = false; return;
end
blocks = { ...
 'powerlib/powergui', ...
 'powerlib/Electrical Sources/Three-Phase Source', ...
 'powerlib/Elements/Three-Phase PI Section Line', ...
 'powerlib/Elements/Three-Phase Transformer (Two Windings)', ...
 'powerlib/Elements/Three-Phase Series RLC Load', ...
 'powerlib/Elements/Three-Phase Breaker', ...
 'powerlib/Elements/Three-Phase Fault', ...
 'powerlib/Measurements/Three-Phase V-I Measurement', ...
 'simulink/Sources/Step', 'simulink/Sources/Constant', ...
 'simulink/Math Operations/Sum', 'simulink/Math Operations/Gain', 'simulink/Math Operations/Abs', ...
 'simulink/Continuous/Integrator', 'simulink/Continuous/Transfer Fcn', 'simulink/Continuous/Transport Delay', ...
 'simulink/Discontinuities/Saturation', 'simulink/Discontinuities/Relay', ...
 'simulink/Sinks/To Workspace', 'simulink/Sinks/Scope'};
for i = 1:numel(blocks)
    h = getSimulinkBlockHandle(blocks{i});
    st = ternary(h > 0, 'OK', 'MISSING');
    if h <= 0, ok = false; end
    fprintf('  %-70s %s\n', blocks{i}, st);
end
P = fullfile(fileparts(mfilename('fullpath')), 'yq_region_params.csv');
fprintf('  %-70s %s\n', 'yq_region_params.csv', ternary(isfile(P),'OK','MISSING (run python -m grid_sim.export_for_matlab)'));
ok = ok && isfile(P);
fprintf('\nPreflight: %s\n', ternary(ok,'READY - run yq_build_model(''Riyadh'') next','NOT READY - fix the MISSING items'));
end

function s = ternary(c, a, b)
if c, s = a; else, s = b; end
end
