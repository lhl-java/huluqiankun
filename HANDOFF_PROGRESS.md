# 《葫里乾坤》(huluqiankun) 全栈进度与换电脑无缝接续指南

> 本文件与主控仓及 4 个子模块严格使用**仓库相对路径**，不包含任何本机盘符、用户名或明文 API Key。换一台新电脑只需按下方步骤操作即可直接编译、联调与继续开发。

---

## 一、仓库拓扑（统一归属美术对应账号 `lhl-java`）

| 相对目录 | GitHub 仓库（`lhl-java`） | 可见性 | 核心职责 |
|---|---|---|---|
| `.` | `https://github.com/lhl-java/huluqiankun.git` | Public | 主控仓：Submodule 指针、架构与良心商业化文档、同步/分包/启服/E2E/推送工具 |
| `art/` | `https://github.com/lhl-java/huluqiankun-art.git` | **Private** | **Git LFS 瘦身正式运行时美术源仓**（源自 `lhl-java/huli-qiankun-art@70d29f12` 391 项全过审终版；493 张无损运行 PNG = 238.28 MiB，瘦身 78.18%，运行画质零损失） |
| `server-platform/` | `https://github.com/lhl-java/huluqiankun-server.git` | Public | 局外平台服（纯净跟踪 `luyuan-cpp/xuanming-server-mmo` 上游基线，**0 上游文件修改**；独立目录 `go/huli_lobby` + `go/huli_ws_gateway` + `proto/huli/` + `tools/sync_upstream_bugfix.ps1`） |
| `server-battle/` | `https://github.com/lhl-java/huluqiankun-battle-server.git` | Public | **独立 Go 1.24 零外部依赖多人联机权威战斗服**（WSS/HTTPS、1~4 人协作 ATB、4 仙灵、6 秘境、乾坤共鸣、波次联机奇遇重随/跳过、秘境词缀与无尽试炼、4 格防刷屏信号、0 数值全队共享新春道场主题、防竞态重连与结算回调） |
| `client/` | `https://github.com/lhl-java/huluqiankun-client.git` | Public | Unity 全平台跨端客户端（3 大运行时底座 + `IPlatformService` + 主机预留 + `EventSystem` 完整挂载 + `HuliWebSocket.jslib` 零裸 TCP；`Assets/Art/` 忽略不重复占仓） |

---

## 二、新电脑一键环境恢复（换电脑无缝接续）

### 1. 基础环境依赖
- `git` + `git-lfs`
- `Go 1.24+`（编译运行 `server-battle`、`server-platform/go/huli_lobby`、`server-platform/go/huli_ws_gateway`）
- `Python 3.10+`（执行相对路径美术同步、小游戏 `< 4 MiB` 分包与全栈 E2E 测试）
- `Unity`（本项目已通过 Unity `7000.0.0a22` 批处理编译与主场景生成验证，同时兼容 Unity 6 / 2022.3 LTS UGUI + URP 2D）
- 如后续需补充新 UI / 美术图：在新电脑通过 `%LOCALAPPDATA%\DaoGameImageApi\Manage-Keys.ps1 -Action Set -Slot 1 -Label "account-1"` 加密保存密钥（严禁将明文 Key 写入 Git）。

### 2. 克隆、同步运行图、分包、启动与全栈联调

```powershell
# 1. 克隆主控仓与 4 个子模块（自动拉取 Git LFS 实图）
git clone --recurse-submodules https://github.com/lhl-java/huluqiankun.git
cd huluqiankun

# 2. 为 server-platform 挂接上游 xuanming-server-mmo 远端（同步 Bug 修复用）
pwsh ./tools/setup_remotes.ps1

# 3. 同步 493 张无损正式运行 PNG 到 client/Assets/Art/（SHA-256 增量核验）
python ./tools/sync_art_to_unity.py

# 4. 生成 < 4 MiB 小游戏首包与远端 CDN 分包清单（当前首包 2.571 MiB < 4.000 MiB）
python ./tools/build_cdn_bundles.py

# 5. 一键启动本地全栈服务端 (battle :19300 + lobby :19280 + ws_gateway :19290)
pwsh ./tools/dev_stack.ps1

# 6. 运行 8 步真机进程全栈 E2E 联调验证
python ./tools/e2e_fullstack_test.py
```

### 3. 上游 `xuanming-server-mmo` Bug 修复同步
```powershell
cd server-platform
.\tools\sync_upstream_bugfix.ps1 -Commit <upstream_sha>
```
详见 [`server-platform/UPSTREAM_SYNC.md`](server-platform/UPSTREAM_SYNC.md)。

---

## 三、已完成里程碑与验证记录

### 已推送远端提交 SHA（`lhl-java`）
- `art/` (`lhl-java/huluqiankun-art`, Private, Git LFS 470 唯一对象覆盖 493 张无损 PNG)：`39067d0bd543e7bea803080638f2b30936e626c1`
- `server-platform/` (`lhl-java/huluqiankun-server`, 零修改上游 `xuanming-server-mmo`)：`c41cc7bd688f8255bb311ad82e3b96e2d4cdbcb0`
- `server-battle/` (`lhl-java/huluqiankun-battle-server`, 独立 Go 多人权威战斗服)：`6cb1b2c2a527015848794f5b7c1fa46122d7083b`
- `client/` (`lhl-java/huluqiankun-client`, Unity 全平台客户端)：`53b2162cd0ea2bc55318d4943bbaca0003c79b00`

- **Git LFS 美术瘦身**：从 `lhl-java/huli-qiankun-art@70d29f12`（1,650 PNG / 1,091.91 MiB）精炼保留 **493 张无损运行 PNG（238.28 MiB，逐文件 SHA-256 100% 核验通过）** + 121 份 JSON/MD 合同，瘦身 **78.18%** 并剔除历史 `.work/` 预览包袱；小游戏首包 **2.571 MiB (< 4 MiB)**，其余 235.71 MiB 拆分 5 个远端 CDN 分包。
- **服务端全栈验证**：
  - `server-battle`：`go vet` + 3 项单元与真实 RFC 6455 WebSocket 集成测试全过。
  - `server-platform`：`huli_lobby` + `huli_ws_gateway` 单元测试全过，**0 上游文件修改**。
  - 全栈 8 步真机 E2E (`python ./tools/e2e_fullstack_test.py`)：**8/8 全部通过**（CORS 预检、微信小游戏+Steam 多端登录、云存档 409 冲突检测、0 数值良心商业化/免广告跳过/拦截强制广告/永不过期通行证、6 位房号共享春节道场主题、双人真实 WS+Ping/Pong+断线重领票据重连、奇遇重随投票通关、战后回调与自动成就解锁）。
- **Unity 客户端验证**：
  - Unity 7000 批处理全量编译、导入 493 张正式运行图、精切全部 70 组角色动作图集（**344 帧**）与全部 22 组特效图集（按 `animation.json` 精切 **396 帧**），绑定 6 秘境战区、庭院主背景、横版 Logo、6 角色立绘与 10 枚商城图标；生成 `Assets/Generated/HuliURPAsset.asset`、`Assets/Generated/HuliArtSpriteRegistry.asset` 与 `Assets/Scenes/HuliQiankunMain.unity`（含完整 UGUI `Canvas` + `EventSystem` + `StandaloneInputModule`）。
  - 战场与界面精修：接入 [HuliVfxAndPopupLayer.cs](client/Assets/Scripts/Battle/HuliVfxAndPopupLayer.cs) 实现 22 组特效多帧实播、伤害/暴击/治疗/护盾飘字、暴击微震屏、角色头顶血条/护盾/ATB 条、快捷信号气泡、全队共享春节招财主题红灯笼/云雾循环特效（0 数值），以及角色立绘卡片、霓裳阁图标卡片与断线重连遮罩。
  - 提供 Unity 菜单一键编译 Windows (`Builds/Windows/HuliQiankun.exe`) 与 WebGL (`Builds/WebGL`) 客户端，以及主控仓一键双开本地联机脚本 `pwsh ./tools/play_local_coop.ps1`。
