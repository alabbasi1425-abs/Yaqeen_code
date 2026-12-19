function yq_bisect(model)
% YQ_BISECT  Finds which part of the plant makes the Phasor solver fail. Nothing is saved.
if nargin < 1, model = 'YAQEEN_Live'; end
here = fileparts(mfilename('fullpath'));
z = {}; for k = 1:4, z = [z, {sprintf('Meas_Z%d', k), sprintf('Abs_Vz%d', k), sprintf('Log_Vz%d', k)}]; end %#ok<AGROW>
f = {}; for k = 1:8, f = [f, {sprintf('Fault_%d', k), sprintf('Cmd_c_F%d', k)}]; end %#ok<AGROW>
exps = {'as built', {}; ...
        'without Meas_Z (zone voltage meters)', z; ...
        'without TIE + TieSource', {'TIE', 'TieSource', 'Cmd_c_TIE'}; ...
        'without Fault blocks', f; ...
        'without Meas_Z, TIE, TieSource and Faults', [z, {'TIE', 'TieSource', 'Cmd_c_TIE'}, f]};
for e = 1:size(exps, 1)
    if bdIsLoaded(model), close_system(model, 0); end
    load_system(fullfile(here, [model '.slx']));
    for b = exps{e, 2}
        try, rmblk([model '/' b{1}]); catch err, fprintf('   (could not remove %s: %s)\n', b{1}, strtok(err.message, newline)); end
    end
    try
        sim(model);
        fprintf('%-45s -> RUNS\n', exps{e, 1});
    catch err
        fprintf('%-45s -> FAIL: %s\n', exps{e, 1}, strtok(err.message, newline));
    end
    close_system(model, 0);
end
end

function rmblk(blk)
lh = get_param(blk, 'LineHandles'); fn = fieldnames(lh);
for i = 1:numel(fn)
    h = lh.(fn{i});
    for j = 1:numel(h)
        if h(j) > 0 && ishandle(h(j)), try, delete_line(h(j)); catch, end, end
    end
end
delete_block(blk);
end
