@echo off
cd /d %~dp0
python -m scada.server
pause
