@echo off
echo Настройка автозапуска бота при входе в Windows...

set "SCRIPT=%~dp0start_hidden.vbs"
set "STARTUP=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"

copy "%SCRIPT%" "%STARTUP%\assistant-bot.vbs" >nul

if not exist "%~dp0logs" mkdir "%~dp0logs"

echo.
echo [OK] Готово! Бот будет запускаться автоматически при входе в Windows.
echo     Ярлык: %STARTUP%\assistant-bot.vbs
echo     Логи:  %~dp0logs\bot.log
echo.
echo Для удаления автозапуска запусти remove_autostart.bat
pause
