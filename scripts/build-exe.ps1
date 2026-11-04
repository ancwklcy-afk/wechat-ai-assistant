$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath (Split-Path $PSScriptRoot -Parent)
try {
    $python = '.\pywechat-main\.venv\Scripts\python.exe'
    & $python -m PyInstaller --noconfirm --clean --onefile --console --name Relay-Desktop --paths pywechat-main/src `
        --collect-all wechat_panel --collect-all pyweixin --collect-all wecom_automation `
        --collect-data comtypes --collect-all uiautomation --collect-data jsonschema_specifications `
        --collect-all emoji --hidden-import comtypes.client `
        --add-data 'presets;presets' --add-data 'scripts/wake_uia.py;scripts' `
        --add-data 'scripts/wake_uia.LICENSE;scripts' --add-data 'pywechat-main/LICENSE;licenses/pywechat' `
        --add-data 'pywechat-main/NOTICE.md;licenses/pywechat' desktop_entry.py
    if ($LASTEXITCODE -ne 0) { throw 'EXE build failed' }
} finally { Pop-Location }
