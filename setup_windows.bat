@echo off
echo ========================================
echo  Настройка Windows для работы Джарвиса
echo ========================================
echo.

echo [1/4] Ноутбук никогда не засыпает (от сети)...
powercfg /change standby-timeout-ac 0
powercfg /change hibernate-timeout-ac 0
powercfg /change monitor-timeout-ac 0

echo [2/4] Закрытие крышки = ничего не делать...
:: Lid close action: 0 = do nothing
powercfg /SETACVALUEINDEX SCHEME_CURRENT 4f971e89-eebd-4455-a8de-9e59040e7347 5ca83367-6e45-459f-a27b-476b1d01c936 0
powercfg /setactive SCHEME_CURRENT

echo [3/4] Добавляем бота в автозапуск Windows...
set STARTUP=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup
copy "%~dp0start_hidden.vbs" "%STARTUP%\jarvis_bot.vbs" >nul
echo    Скопировано в: %STARTUP%\jarvis_bot.vbs

echo [4/4] Создаём .env если не существует...
if not exist "%~dp0.env" (
    echo TELEGRAM_BOT_TOKEN=ВСТАВЬ_ТОКЕН_СЮДА > "%~dp0.env"
    echo OPENAI_API_KEY=ВСТАВЬ_GROQ_КЛЮЧ_СЮДА >> "%~dp0.env"
    echo OWNER_CHAT_ID=ВСТАВЬ_ТВОЙ_ID_СЮДА >> "%~dp0.env"
    echo    .env создан — заполни его!
) else (
    echo    .env уже существует — OK
)

echo.
echo ========================================
echo  ГОТОВО! Перезагрузи ноутбук.
echo  После перезагрузки Джарвис запустится
echo  автоматически и будет работать даже
echo  с закрытой крышкой (пока есть питание)
echo ========================================
echo.
pause
