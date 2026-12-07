param(
    [int]$GatewayPort = 19290,
    [int]$LobbyPort = 19280,
    [int]$BattlePort = 19300,
    [int]$Clients = 2
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$exe = Join-Path $root "client\Builds\Windows\HuliQiankun.exe"

if (-not (Test-Path $exe)) {
    throw "未找到 Windows 客户端 $exe。请在 Unity 菜单执行「葫里乾坤 / 2. 生成场景并编译 Windows 测试客户端」后再启动。"
}

Write-Host "[1/2] 启动本地全栈服务端 (battle :$BattlePort / lobby :$LobbyPort / gateway :$GatewayPort)..."
$stackProc = Start-Process -FilePath "pwsh" -ArgumentList "-NoProfile","-File",(Join-Path $PSScriptRoot "dev_stack.ps1"),"-BattlePort",$BattlePort,"-LobbyPort",$LobbyPort,"-GatewayPort",$GatewayPort -PassThru

# Wait for gateway health
$deadline = (Get-Date).AddSeconds(20)
$ready = $false
while ((Get-Date) -lt $deadline) {
    try {
        $resp = Invoke-WebRequest -Uri "http://127.0.0.1:$GatewayPort/health" -TimeoutSec 2 -UseBasicParsing
        if ($resp.StatusCode -eq 200) { $ready = $true; break }
    } catch {}
    Start-Sleep -Milliseconds 300
}
if (-not $ready) {
    Stop-Process -Id $stackProc.Id -Force -ErrorAction SilentlyContinue
    throw "本地服务端未在 20 秒内就绪"
}

Write-Host "[2/2] 启动 $Clients 个本地联机客户端窗口..."
$nicks = @("小满道友", "砚山道友", "桃枝道友", "铃溪道友", "青葫道友")
for ($i = 0; $i -lt $Clients; $i++) {
    $nick = $nicks[$i % $nicks.Length]
    $pidTag = "local_p$($i+1)"
    Start-Process -FilePath $exe -ArgumentList "--gateway","http://127.0.0.1:$GatewayPort","--pid",$pidTag,"--nick",$nick
}
Write-Host "已启动 $Clients 个联机窗口！窗口 1 点「创建开黑房」，窗口 2 输入 6 位房号点「加入房间」，随后房主点「立即开战」即可双开联机！"
