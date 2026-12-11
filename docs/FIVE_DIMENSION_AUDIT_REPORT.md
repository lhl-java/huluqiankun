# 《葫里乾坤》（HuluQianKun）五维度深度审计与优化报告

> 审计依据：`AGENTS.md` 5 维度优先级、`§2.5` 品质门禁及 `gamedev-skills-hub` 专项规范（`manage-sprite-atlas`、`optimize-web`、`gamedev-perf-profile`、`gamedev-security-audit`、`gamedev-soak-test`、`gamedev-balance-check`、`roguelike`、`card-game`、`game-ui-workflow`、`game-ui-ux`、`optimize-text-mesh-pro`、`spine-animation-ai`、`create-vfx-effects`、`game-feel`、`audio-design`、`craft-game-floors`、`unity-input-system`）。
> 说明：总控已在 `server-battle/internal/battle/server.go` (`corsMiddleware`) 补齐 `http.MaxBytesReader` (1 MiB) 防护；本报告记录其余全部 P0/P1/P2 问题与实际落地闭环状态。

---

## 一、P0 / P1 / P2 问题总览与执行状态

### 维度 ①：代码、联机架构与客户端/服务端性能

| 级别 | 模块 / 文件 | 观察到的问题与根因 | 对应 Skill | 处置状态 |
|---|---|---|---|---|
| **P0** | `server-battle/internal/battle/server.go` (`handleWS`) & `engine.go` (`Broadcast`) | `Broadcast` 解锁后向 `outCh` 写入与断开时 `close(outCh)` 存在 `send on closed channel` panic 竞争。 | `gamedev-soak-test`、`gamedev-security-audit` | **已完成并加单测**（改用 `stopCh` 安全停写） |
| **P0** | `client/Assets/Scripts/Battle/HuliBattleClient.cs` | ① 重连 `_transport.Connect` 立即返回导致握手失败时 `_reconnecting` 死锁；② 服务端 `"type":"error"` 被静默丢弃。 | `multiplayer-networking` | **已完成**（加入 `_connectEpoch` + 握手等待 + 错误透传） |
| **P0** | `client/Assets/Editor/HuliSceneGenerator.cs` & `HuliRemoteAssetLoader.cs` & `HuliSpriteAtlasBuilder.cs` | WebGL 首包被静态打入全量贴图、`DownloadRemoteTextureAsync` 未接通、未建 SpriteAtlas V2、发布压缩强制 `Disabled`/`Development`。 | `optimize-web`、`manage-sprite-atlas` | **已完成工程闭环**（`HuliRemoteAssetLoader` 补齐缓存式按需加载；`HuliGameController` 接入空引用远端回退；`BuildWebGLClient` 切至 `Brotli` Release + 自动剥离非首包大底图/立绘；新增 `HuliSpriteAtlasBuilder` 自动生成并配置 `SpriteAtlas V2`） |
| **P1** | `server-battle/internal/battle/server.go` (`runRoomLoop`) | 完赛房间长期滞留 `s.rooms` 造成内存累积。 | `gamedev-soak-test` | **已完成并加单测**（完赛宽限后自动回收） |
| **P1** | `server-platform/go/huli_lobby` & `huli_ws_gateway` & `server-battle/internal/ws/ws.go` | ① 大厅服/网关缺 1 MiB 请求体保护；② 缺少生产 `ProductionMode` 安全守卫（强校验 `authTicket`、禁 `?token=` 查询串、强制支付回执与非默认密钥）；③ `huli_lobby` 内存 Map 无上限且持锁同步全量写盘；④ `ws.go` 缺 `OpContinuation` 分片拼包与连接级限流；⑤ 网关缺握手写超时与 `IdleTimeout`。 | `gamedev-security-audit`、`gamedev-soak-test` | **全部已完成并加单测**（新增 `ws_test.go`、WS 令牌桶限流、生产模式守卫、有界淘汰 `pruneRuntimeStateLocked` 与非阻塞原子写盘 `persistenceLoop`） |
| **P1** | `client/Assets/Scripts/Data/HuliArtSpriteRegistry.cs` & `Assets/link.xml` & `QualitySettings.asset` | 热路径每帧线性扫描图集并拼接字符串；`link.xml` 缺少 UI/InputSystem/Audio/TMP/WebRequest 保护；WebGL 默认画质为 `High (3)`。 | `gamedev-perf-profile`、`optimize-web` | **全部已完成**（O(1) 零分配三层字典缓存、加固 `link.xml`、WebGL 默认画质下调为 `Low (1)`） |

### 维度 ②：策划文档、数值平衡与商业化合规

| 级别 | 模块 / 文件 | 观察到的问题与根因 | 对应 Skill | 处置状态 |
|---|---|---|---|---|
| **P1** | `server-battle/internal/battle/engine.go` (`rewind_turn`, `rollCurioOptionsLocked`, `wuxing_wood`) | ① 奇谋残局遗漏禁悔棋拦截；② 奇珍三选一可重复抽到已持有奇珍；③ 万局仿真抓出 `wuxing_wood` 首领无限回血在单辅助 + `vow_no_resonance` 下触发 **41/10,000 局死锁僵局**。 | `gamedev-balance-check`、`roguelike`、`card-game` | **全部已修复并加单测**（残局禁悔棋、奇珍去重、木周回血封顶 4 次 + 18 手破僵机制使万局卡局降至 **0/10,000**） |
| **P1** | `server-battle/cmd/balance-sim/main.go` & `tools/simulate_balance_10k.py` | 缺少 `AGENTS.md §2.5` 要求的 Python 万局蒙特卡洛仿真与曲线报告。 | `gamedev-balance-check`、`roguelike` | **已完成**（直驱 Go 权威战斗服实跑 **10,000 局**，产出 [BALANCE_SIMULATION_10K_REPORT.md](BALANCE_SIMULATION_10K_REPORT.md)） |
| **P1** | `server-platform/go/huli_lobby/internal/lobby/server.go` & `catalog.go` | 大厅服灵宠升级未封顶 20 级导致溢出扣灵粹；`ValidateFairCatalog` 未校验 V6 `LightPrivilegeCatalog`。 | `gamedev-balance-check`、`gamedev-launch-checklist` | **已完成并加单测**（统一 `MaxSpiritLevel = 20` 与 `ValidateLightPrivilegeCatalog`） |

### 维度 ③：UI / UX 与字体排版

| 级别 | 模块 / 文件 | 观察到的问题与根因 | 对应 Skill | 处置状态 |
|---|---|---|---|---|
| **P1** | `client/Assets/Scripts/UI/HuliGameController.cs` & `HuliSafeAreaFitter.cs` | ① 奇遇弹窗缺少自动聚焦与关闭焦点恢复；② 顶部 HUD 13 项堆砌单行、底部 13 按钮挤压单排且缺 `Sig3`/`Sig4`；③ 商店硬截断前 8 件商品缺分类分页；④ 缺技能说明提示条；⑤ `HuliSafeAreaFitter` 每帧轮询。 | `game-ui-ux`、`game-ui-workflow` | **全部已完成**（三区结构化 HUD、双排战术指令栏含 F1–F4、技能战术提示条、商店 5 分类分页浏览全部商品、奇遇焦点接管、事件化安全区适配） |
| **P1** | `client/Assets/Scripts/Input/HuliUnifiedInputController.cs` & `HuliSceneGenerator.cs` | 仅支持旧版 `Input.GetKeyDown` 且挂载 `StandaloneInputModule`，缺失 `InputSystem` 手柄与 UI 导航。 | `unity-input-system`、`game-ui-ux` | **已完成**（支持 `UnityEngine.InputSystem` 键鼠 + 手柄 D-Pad/摇杆/肩键/面板键及 `InputSystemUIInputModule`） |
| **P1** | `client/Assets/Editor/HuliTmpFontBuilder.cs` | 缺少 TMP 中文字符子集提取与 SDF 字体资产烘焙工具。 | `optimize-text-mesh-pro` | **已落地烘焙工具**（提供菜单一键提取 `ui-core-copy.zh-CN.json` + 脚本全量汉字并烘焙 `Assets/Resources/Fonts/HuliCJK_SDF.asset`；实机切换 TMP 资产需在 Unity 编辑器内执行一次烘焙菜单） |

### 维度 ④ & ⑤：角色、动作、特效、场景、手感与音频

| 级别 | 模块 / 文件 | 观察到的问题与根因 | 对应 Skill | 处置状态 |
|---|---|---|---|---|
| **P0** | `client/Assets/Scripts/Audio/HuliAudioManager.cs` & `HuliGameController.cs` & `HuliSceneGenerator.cs` | 全工程原先无任何 `AudioSource`/总线/音效，全程静音。 | `audio-design`、`optimize-audio` | **已完成**（Master/BGM/SFX 分贝总线 + `PlayerPrefs` 持久化 + 可选 `AudioMixer` 路由 + 8 声道音效池 ±4% 变调 + 暴击/共鸣 BGM Ducking + 五声道家程序合成兜底与 `Resources/Audio/` 覆盖 + 顶栏音量档位按钮） |
| **P1** | `client/Assets/Scripts/Battle/HuliVfxAndPopupLayer.cs` & `HuliGameController.cs` | ① 特效与飘字无对象池频繁 GC；② 震屏缺 `trauma^2` 阻尼与顿帧；③ 角色动作固定 6 FPS 无限循环、缺受击白闪/击退/挤压拉伸与脚底接地投影、背景无三层明暗分离。 | `create-vfx-effects`、`game-feel`、`craft-game-floors` | **全部已完成**（32 上限特效/飘字对象池、无缩放 `trauma^2` 谐波震屏 + 45ms 顿帧 + 弹跳飘字、10–12 FPS 单次动作回落 `idle`、0.085s 受击白闪 + 水平击退 + 攻防挤压拉伸、脚底柔和投影 + 底图 0.84 明度分离） |

---

## 二、最终实际验证记录

| 检查项 | 执行命令 / 方式 | 结果 | 备注 |
|---|---|---|---|
| **战斗服单元测试** | `go test -C server-battle -count=1 ./...` | **PASS**（`internal/battle` 1.965s，`internal/ws` 1.330s） | 覆盖广播退房、房间回收、WS 限流、WS 分片重组、残局禁悔棋、奇珍去重、木周防僵局 |
| **平台大厅服单元测试** | `go test -C server-platform/go/huli_lobby -count=1 ./...` | **PASS**（2.085s） | 覆盖灵宠 20 级封顶、礼遇防 P2W、1 MiB 拦截、`ProductionMode` 守卫、异步原子持久化与内存裁剪 |
| **WS 网关单元测试** | `go test -C server-platform/go/huli_ws_gateway -count=1 ./...` | **PASS**（1.965s） | 覆盖路由、`/internal/*` 403、1 MiB HTTP 拦截 |
| **万局权威蒙特卡洛仿真** | `python ./tools/simulate_balance_10k.py --runs 10000 --seed 20261210` | **PASS**（10,000 局，10.29s） | `stalls=0`（修复前 41 局）、`nonZeroP2wViolations=0`、灵宠/阵法/流派极差均为 `0.00% <= 8.0%` |
| **全栈端到端联调** | `python ./tools/e2e_fullstack_test.py` | **PASS**（11/11 checks） | 实测三服务编译起服、跨端登录、WS 网关重连、联机奇遇、结算与反 P2W 全闭环 |
| **小游戏首包清单验证** | `python ./tools/build_cdn_bundles.py` | **PASS** | `initial_minigame_boot = 2.571 MiB <= 4.000 MiB` |
| **Unity 客户端双程序集离线编译** | 以 Unity 7000.0.0a22 的 `Assembly-CSharp.rsp` 与 `Assembly-CSharp-Editor.rsp` 调用 .NET 10 Roslyn `csc.dll` 全量编译 Runtime + Editor（含新增 3 份脚本） | **PASS**（exit 0，0 错误，0 新增警告） | 仅既有 `IPlatformService.cs` / `HuliArtAssetPostprocessor.cs` 存在 4 条原生 UAL 警告 |
| **未自动执行项** | `go test -race` & Unity Editor 图形实机/PlayMode 截屏 | **未运行** | 宿主机缺少 `gcc` 无法跑 `-race`；`client/Temp/UnityLockfile` 存在（尊重编辑器锁未强杀），SpriteAtlas V2 / TMP 字体烘焙菜单与实机画面/音画手感需在 Unity 编辑器内执行验收 |
