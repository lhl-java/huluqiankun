param(
    [string]$Message = "chore: update submodule pointers"
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$submodules = @("art", "server-platform", "server-battle", "client")

foreach ($sub in $submodules) {
    $dir = Join-Path $root $sub
    if (-not (Test-Path (Join-Path $dir ".git"))) { continue }
    Push-Location $dir
    $dirty = git status --porcelain
    if ($dirty) {
        Write-Host "[$sub] Pushing local committed changes (uncommitted changes detected, please commit explicitly first)..."
    } else {
        Write-Host "[$sub] Pushing origin/main..."
        if ($sub -eq "art") {
            git lfs push --all origin main
        }
        git push origin main
    }
    Pop-Location
}

Push-Location $root
git add .gitmodules art server-platform server-battle client
$mainDirty = git status --porcelain
if ($mainDirty) {
    git commit -m $Message
}
git push origin main
Pop-Location
