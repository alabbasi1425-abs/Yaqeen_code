@echo off
cd /d "%~dp0"
python -m pip install -q -r requirements.txt pytest || echo pip install failed, continuing
python -m pytest -v --no-header tests grid_sim\tests scada\tests_scada.py
pause
