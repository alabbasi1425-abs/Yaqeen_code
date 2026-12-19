function yq_run_all(region)
% YQ_RUN_ALL  One command: builds the Simulink plant if needed, runs the 40-fault zone sweep, then scores it with Python.
%   Open MATLAB in this folder (simulink) and type:   yq_run_all
if nargin < 1 || isempty(region), region = 'Jazan'; end
here = fileparts(mfilename('fullpath'));
root = fileparts(here);
if ~isfile(fullfile(here, 'YAQEEN_Live.slx')), yq_build_live(region); end
yq_zone_sweep(region);
cmd = sprintf('cd /d "%s" && python simulink\\zone_sweep_score.py %s', root, region);
[st, out] = system(cmd); disp(out);
if st ~= 0, fprintf('Python step failed. Run this yourself in CMD from the yaqeen_project folder:\n  python simulink\\zone_sweep_score.py %s\n', region); end
fprintf('Result file: %s\n', fullfile(here, 'ZONE_SWEEP.md'));
end
