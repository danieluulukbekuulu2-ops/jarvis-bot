@echo off
cd /d "%~dp0"
if not exist logs mkdir logs
echo ========================================
echo   Personal Assistant Bot
echo   Web: http://localhost:8000
echo   Telegram: активен
echo ========================================
py -u -m bot.main
pause
