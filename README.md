# 《葫里乾坤》(`huluqiankun`) 全平台多人联机主控仓

道家 Q 版新春仙灵策略回合与多人实时协作游戏（**3 大运行时底座：PC 桌面端 + 原生移动端/鸿蒙 + WebGL/WASM 国内外小游戏，预留主机平台**）。

> 换电脑无缝接续指南与全量核验回执请查看：[`HANDOFF_PROGRESS.md`](HANDOFF_PROGRESS.md)
> 完整架构评估与「不肝、不氪、不像上班、随时玩」良心商业化规范：[`docs/ARCHITECTURE_AND_MONETIZATION.md`](docs/ARCHITECTURE_AND_MONETIZATION.md)

## 仓库与 Submodule 拓扑（统一位于 `lhl-java` 账号下）

| 目录 | 仓库（`lhl-java`） | 可见性 | 职责 |
|---|---|---|---|
| `.` | `lhl-java/huluqiankun` | Public | 主控仓：Submodule 指针、架构与商业化文档、同步/分包/启服/全栈 E2E/推送脚本 |
| `art/` | `lhl-java/huluqiankun-art` | **Private** | **Git LFS 瘦身正式运行时美术源仓**（源自 `lhl-java/huli-qiankun-art@70d29f12` 391 项全过审终版；保留全部 493 张无损运行 PNG 含 68 组动作图集/22 组特效图集/6 战区/273 复用控件 + 121 份 JSON 合同，较原始交付瘦身 78.18%，运行画质零损失） |
| `server-platform/` | `lhl-java/huluqiankun-server` | Public | 局外平台服（纯净跟踪 `luyuan-cpp/xuanming-server-mmo` 上游基线，**零修改上游文件**；独立新增 `go/huli_lobby`、`go/huli_ws_gateway`、`proto/huli/` 与 `tools/sync_upstream_bugfix.ps1`） |
| `server-battle/` | `lhl-java/huluqiankun-battle-server` | Public | **全新独立 Go 1.24 零外部依赖多人权威战斗服**（WSS/HTTPS、1~5 人弹性实时协作 ATB、4 仙灵 16 招、6 秘境 5 友方站位、4 条正交试炼誓约、共享乾坤共鸣、波次联机奇遇重随/按需自愿激励第 4 次重随/跳过、词缀/无尽试炼、4 格防刷屏信号、0 数值全队共享新春道场主题、防竞态重连与结算回调） |
| `client/` | `lhl-java/huluqiankun-client` | Public | Unity 全平台跨端客户端（3 大运行时底座 + `IPlatformService` + 主机预留 + `EventSystem` 完整挂载 + `HuliWebSocket.jslib` 零裸 TCP + `< 4 MiB` 小游戏首包与 CDN 分包加载器） |

## 换电脑一键拉起与全栈联调（全部相对路径）

```powershell
# 1. 克隆主控仓与 4 个子模块（自动拉取 Git LFS 实图）
git clone --recurse-submodules https://github.com/lhl-java/huluqiankun.git
cd huluqiankun

# 2. 为 server-platform 挂接上游 xuanming-server-mmo 远端（同步 Bug 修复用）
pwsh ./tools/setup_remotes.ps1

# 3. 同步 493 张无损正式运行时贴图到 Unity client/Assets/Art/（不膨胀客户端仓库）
python ./tools/sync_art_to_unity.py

# 4. 生成 < 4 MiB 小游戏首包与远端 CDN 分包清单 (client/Assets/StreamingAssets/cdn_manifest.json)
python ./tools/build_cdn_bundles.py

# 5. 一键编译并启动本地全栈服务端 (battle :19300 + lobby :19280 + ws_gateway :19290)
pwsh ./tools/dev_stack.ps1

# 6. 运行 11 步真机进程全栈 E2E 验证（含 V2~V4 全栈能力 + V5 拟人化双脑 PvE 战术 AI 意图与动向校验）
python ./tools/e2e_fullstack_test.py

# （可选）启用免费本地 Ollama 或免费 OpenAI 兼容大模型作为「慢脑战术导演」（不配置则 100% 离线运行本地快脑 Utility AI）
# $env:HULI_AI_LLM_URL="http://127.0.0.1:11434/v1/chat/completions"
# $env:HULI_AI_LLM_MODEL="qwen2.5:3b"
# pwsh ./tools/dev_stack.ps1
```

## Unity 客户端打开与本地双开联机步骤

1. 用 Unity 打开 `client/` 目录（`HuliArtAssetPostprocessor` 自动完成角色脚点 Pivot `(0.5, 0.15625)`、640×640 动作图集 344 帧切片、22 组特效图集 396 帧精切、九宫格 Border 与 ASTC/WebGL 压缩导入）。
2. 点击顶部菜单：
   - **`葫里乾坤 / 1. 扫描 Assets/Art 并生成联机主场景`** 生成 `Assets/Scenes/HuliQiankunMain.unity`；
   - **`葫里乾坤 / 2. 生成场景并编译 Windows 测试客户端`** 编译 `client/Builds/Windows/HuliQiankun.exe`；
   - **`葫里乾坤 / 3. 生成场景并编译 WebGL 客户端`** 导出 `client/Builds/WebGL`。
3. 编译出 Windows 客户端后，直接在主控仓运行 `pwsh ./tools/play_local_coop.ps1` 即可一键拉起本地全栈服务端并双开两个窗口体验 2 人联机开黑！
