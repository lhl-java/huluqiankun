param(
    [int]$BattlePort = 19300,
    [int]$LobbyPort = 19280,
    [int]$GatewayPort = 19290,
    [string]$Secret = "huli-dev-shared-secret",
    [string]$AiLlmUrl = $env:HULI_AI_LLM_URL,
    [string]$AiLlmModel = $(if ($env:HULI_AI_LLM_MODEL) { $env:HULI_AI_LLM_MODEL } else { "qwen2.5:3b" }),
    [string]$AiLlmScope = $(if ($env:HULI_AI_LLM_SCOPE) { $env:HULI_AI_LLM_SCOPE } else { "boss_or_vow" }),
    [int]$AiLlmMaxRpm = $(if ($env:HULI_AI_LLM_MAX_RPM) { [int]$env:HULI_AI_LLM_MAX_RPM } else { 20 })
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$localDir = Join-Path $root ".local"
New-Item -ItemType Directory -Force -Path $localDir | Out-Null

$battleBin = Join-Path $localDir "huli-battle-server.exe"
$lobbyBin = Join-Path $localDir "huli-lobby.exe"
$gwBin = Join-Path $localDir "huli-ws-gateway.exe"

Write-Host "[1/4] Building server-battle..."
Push-Location (Join-Path $root "server-battle")
go build -o $battleBin ./cmd/battle-server
Pop-Location

Write-Host "[2/4] Building huli_lobby..."
Push-Location (Join-Path $root "server-platform\go\huli_lobby")
go build -o $lobbyBin ./cmd/huli-lobby
Pop-Location

Write-Host "[3/4] Building huli_ws_gateway..."
Push-Location (Join-Path $root "server-platform\go\huli_ws_gateway")
go build -o $gwBin .
Pop-Location

Write-Host "[4/4] Starting local full-stack services..."
$battleArgs = @("-addr", ":$BattlePort", "-secret", $Secret, "-platform-url", "http://127.0.0.1:$LobbyPort")
if (-not [string]::IsNullOrWhiteSpace($AiLlmUrl)) {
    $battleArgs += @("-ai-llm-url", $AiLlmUrl, "-ai-llm-model", $AiLlmModel, "-ai-llm-scope", $AiLlmScope, "-ai-llm-max-rpm", "$AiLlmMaxRpm")
}
$p1 = Start-Process -FilePath $battleBin -ArgumentList $battleArgs -PassThru -NoNewWindow
$p2 = Start-Process -FilePath $lobbyBin -ArgumentList "-addr", ":$LobbyPort", "-secret", $Secret, "-battle-url", "http://127.0.0.1:$BattlePort", "-battle-ws-url", "ws://127.0.0.1:$GatewayPort", "-data-file", (Join-Path $localDir "lobby_data.json") -PassThru -NoNewWindow
$p3 = Start-Process -FilePath $gwBin -ArgumentList "-addr", ":$GatewayPort", "-lobby-url", "http://127.0.0.1:$LobbyPort", "-battle-url", "http://127.0.0.1:$BattlePort" -PassThru -NoNewWindow

Write-Host ""
Write-Host "=== 《葫里乾坤》本地全栈服务端已启动 ==="
Write-Host "  Gateway (Unity统一入口 HTTPS/WSS): http://127.0.0.1:$GatewayPort (PID $($p3.Id))"
Write-Host "  Platform Lobby (huli_lobby)     : http://127.0.0.1:$LobbyPort (PID $($p2.Id))"
Write-Host "  Battle Server (server-battle)   : http://127.0.0.1:$BattlePort (PID $($p1.Id))"
Write-Host "按 Ctrl+C 退出，或使用 Stop-Process -Id $($p1.Id),$($p2.Id),$($p3.Id) 停止。"

try {
    Wait-Process -Id $p1.Id, $p2.Id, $p3.Id
} finally {
    Stop-Process -Id $p1.Id, $p2.Id, $p3.Id -Force -ErrorAction SilentlyContinue
}
