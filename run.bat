@echo off
title Джарвис — личный ИИ
cd /d "%~dp0"

if not exist ".env" (
    echo ОШИБКА: файл .env не найден!
    echo Создай .env с токенами.
    pause
    exit /b 1
)

echo =====================================
echo   ДЖАРВИС запускается...
echo   Не закрывай это окно!
echo =====================================
echo.

:loop
echo [%date% %time%] Запуск...
py -u -m bot.main
echo.
echo [%date% %time%] Остановился. Перезапуск через 5 сек...
timeout /t 5 /nobreak >nul
goto loop
