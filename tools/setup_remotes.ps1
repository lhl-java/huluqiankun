$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$platformDir = Join-Path $root "server-platform"
$upstreamUrl = "https://github.com/luyuan-cpp/xuanming-server-mmo.git"

if (-not (Test-Path (Join-Path $platformDir ".git"))) {
    throw "server-platform submodule not initialized. Run: git submodule update --init --recursive"
}

Push-Location $platformDir
$remotes = git remote
if ($remotes -notcontains "upstream") {
    git remote add upstream $upstreamUrl
    Write-Host "Added upstream remote in server-platform -> $upstreamUrl"
} else {
    git remote set-url upstream $upstreamUrl
    Write-Host "Verified upstream remote in server-platform -> $upstreamUrl"
}
git remote -v
Pop-Location
