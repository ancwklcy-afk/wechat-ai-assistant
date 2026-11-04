param([int]$Port = 8767, [switch]$NoBrowser, [switch]$Demo)
$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'
$python = Join-Path $PSScriptRoot 'pywechat-main\.venv\Scripts\python.exe'
Push-Location -LiteralPath $PSScriptRoot
try {
    $panelArgs = @('-m','wechat_panel','--channel','wecom','--port',"$Port")
    if ($NoBrowser) { $panelArgs += '--no-browser' }
    if ($Demo) { $panelArgs += '--demo' }
    & $python @panelArgs
} finally { Pop-Location }
