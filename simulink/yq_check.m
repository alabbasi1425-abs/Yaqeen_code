function yq_check(region)
% YQ_CHECK  One command: rebuild the plant model and run the self-test.   yq_check('Jazan')
if nargin < 1, region = 'Jazan'; end
clear functions
yq_build_live(region);
yq_selftest(region);
end
