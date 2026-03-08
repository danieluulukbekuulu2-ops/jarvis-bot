$soffice = 'C:\Program Files\LibreOffice\program\soffice.exe'

$assoc = @{
    'LibreOffice.Calc'    = @('.xlsx', '.xls', '.xlsm', '.ods', '.csv')
    'LibreOffice.Writer'  = @('.docx', '.doc', '.odt', '.rtf')
    'LibreOffice.Impress' = @('.pptx', '.ppt', '.odp')
}

foreach ($progId in $assoc.Keys) {
    $cmd = "`"$soffice`" `"%1`""
    New-Item -Path "HKCU:\Software\Classes\$progId" -Force | Out-Null
    New-Item -Path "HKCU:\Software\Classes\$progId\shell\open\command" -Force | Out-Null
    Set-ItemProperty -Path "HKCU:\Software\Classes\$progId\shell\open\command" -Name '(default)' -Value $cmd

    foreach ($ext in $assoc[$progId]) {
        New-Item -Path "HKCU:\Software\Classes\$ext" -Force | Out-Null
        Set-ItemProperty -Path "HKCU:\Software\Classes\$ext" -Name '(default)' -Value $progId
    }
}

# Force refresh
Stop-Process -Name explorer -Force -ErrorAction SilentlyContinue
Start-Process explorer

Write-Host 'LibreOffice set as default for: xlsx, xls, docx, doc, pptx, ppt, ods, odt, csv'
