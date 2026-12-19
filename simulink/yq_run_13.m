function yq_run_13(regions)
% YQ_RUN_13  Simulink only, all 13 regions. For each region: builds the plant from yq_live_bus.csv / yq_live_feeder.csv,
%   calibrates, runs the 40 fault states (8 sections x 5 fault resistances), and records the measurements.
%   Open MATLAB in this folder (simulink) and type:   yq_run_13
%   One region only:   yq_run_13({'Riyadh'})
% Output folder results_13:
%   zone_sweep_<Region>.csv   40 rows per region: head current, bus voltage, four zone-end voltages
%   measurements_13_regions.csv   the same for all regions in one table (column region)
%   calibration_13_regions.csv    kV, kI and the healthy-feeder head current and bus voltage per region
%   status_13_regions.csv         ok / error message per region
% Takes a few minutes per region. A failure in one region does not stop the others.
here = fileparts(mfilename('fullpath'));
B = readtable(fullfile(here, 'yq_live_bus.csv')); F = readtable(fullfile(here, 'yq_live_feeder.csv'));
if nargin < 1 || isempty(regions), regions = cellstr(string(B.region)); end
outDir = fullfile(here, 'results_13'); if ~isfolder(outDir), mkdir(outDir); end
model = 'YAQEEN_Live';
allT = table(); cal = table(); st = table();
base = struct('CB1', true, 'CB2', true, 'CB3', true, 'S1', true, 'S2', true, 'S3', true, 'TIE', false);
c0 = struct('switches', base, 'upstream_loss', false, 'tie_available', true, 'load_scale', 1.0, 'fault', []);
for i = 1:numel(regions)
    r = regions{i}; tag = regexprep(r, '[^A-Za-z0-9]', '_');
    fprintf('\n===== %d/%d  %s =====\n', i, numel(regions), r);
    try
        yq_build_live(r, model);
        f = fullfile(outDir, ['zone_sweep_' tag '.csv']);
        yq_zone_sweep(r, model, f);
        T = readtable(f); T.region = repmat({r}, height(T), 1); T = movevars(T, 'region', 'Before', 1);
        allT = [allT; T]; %#ok<AGROW>
        b = B(strcmp(string(B.region), r), :); ff = F(strcmp(string(F.region), r), :);
        k = yq_calibrate(model, b, ff); m = yq_window(model, c0, k);
        cal = [cal; table({r}, k.kV, k.kI, m.i, m.v, 'VariableNames', {'region', 'kV', 'kI', 'healthy_i_head_a', 'healthy_v_bus_pu'})]; %#ok<AGROW>
        st = [st; table({r}, {'ok'}, 'VariableNames', {'region', 'status'})]; %#ok<AGROW>
    catch err
        fprintf('Region %s FAILED: %s\n', r, err.message);
        st = [st; table({r}, {strtok(err.message, newline)}, 'VariableNames', {'region', 'status'})]; %#ok<AGROW>
    end
    if bdIsLoaded(model), close_system(model, 0); end
    writetable(allT, fullfile(outDir, 'measurements_13_regions.csv'));
    if ~isempty(cal), writetable(cal, fullfile(outDir, 'calibration_13_regions.csv')); end
    writetable(st, fullfile(outDir, 'status_13_regions.csv'));
end
disp(st);
fprintf('\nDone. Send me the whole folder: %s\n', outDir);
end
