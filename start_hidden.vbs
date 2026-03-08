Set WshShell = CreateObject("WScript.Shell")
WshShell.Run "cmd /c cd /d ""C:\Users\HP\Projects\assistant-bot"" && py -u -m bot.main >> logs\bot.log 2>&1", 0, False
