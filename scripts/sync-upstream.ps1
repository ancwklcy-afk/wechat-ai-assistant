param([switch]$Merge)
$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath (Split-Path $PSScriptRoot -Parent)
try {
    if (-not (git remote get-url upstream 2>$null)) {
        git remote add upstream https://github.com/XiaoyeCodes/wechat-ai-reply.git
    }
    git -c http.version=HTTP/1.1 fetch upstream --tags
    if ($LASTEXITCODE -ne 0) { throw 'Fetch failed' }
    git log --oneline HEAD..upstream/main
    if ($Merge) {
        if (git status --porcelain) { throw 'Commit or stash local changes before merging' }
        git merge --no-edit upstream/main
        if ($LASTEXITCODE -ne 0) { throw 'Resolve merge conflicts; no files have been force-reset' }
    }
} finally { Pop-Location }
