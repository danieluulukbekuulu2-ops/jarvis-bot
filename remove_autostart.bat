@echo off
set "STARTUP=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
del "%STARTUP%\assistant-bot.vbs" 2>nul && echo [OK] Автозапуск удалён. || echo Файл не найден.
pause
