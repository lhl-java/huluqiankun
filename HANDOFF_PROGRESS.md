# 《葫里乾坤》(huluqiankun) 全栈进度与换电脑无缝接续指南

> 本文件与主控仓及 4 个子模块严格使用**仓库相对路径**，不包含任何本机盘符、用户名或明文 API Key。换一台新电脑只需按下方步骤操作即可直接编译、联调与继续开发。

---

## 一、仓库拓扑（统一归属美术对应账号 `lhl-java`）

| 相对目录 | GitHub 仓库（`lhl-java`） | 可见性 | 核心职责 |
|---|---|---|---|
| `.` | `https://github.com/lhl-java/huluqiankun.git` | Public | 主控仓：Submodule 指针、架构与良心商业化文档、同步/分包/启服/E2E/推送工具 |
| `art/` | `https://github.com/lhl-java/huluqiankun-art.git` | **Private** | **Git LFS 瘦身正式运行时美术源仓**（源自 `lhl-java/huli-qiankun-art@70d29f12` 391 项全过审终版；493 张无损运行 PNG = 238.28 MiB，瘦身 78.18%，运行画质零损失） |
| `server-platform/` | `https://github.com/lhl-java/huluqiankun-server.git` | Public | 局外平台服（纯净跟踪 `luyuan-cpp/xuanming-server-mmo` 上游基线，**0 上游文件修改**；独立目录 `go/huli_lobby` + `go/huli_ws_gateway` + `proto/huli/` + `tools/sync_upstream_bugfix.ps1`） |
| `server-battle/` | `https://github.com/lhl-java/huluqiankun-battle-server.git` | Public | **独立 Go 1.24 零外部依赖多人联机权威战斗服**（WSS/HTTPS、1~5 人弹性协作 ATB、4 仙灵 16 招、6 秘境 5 友方站位、乾坤共鸣、波次联机奇遇重随/跳过、秘境词缀与无尽试炼、4 格防刷屏信号、0 数值全队共享新春道场主题、防竞态重连与结算回调） |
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

# 6. 运行 9 步真机进程全栈 E2E 联调验证（含 16 招技能/自由构筑/周常五行轮换/不可拆车队补位与 AI 灵偶补位）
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
- `server-platform/` (`lhl-java/huluqiankun-server`, 零修改上游 `xuanming-server-mmo`)：`b17839945663ea22e03944e85f807161a349c30c`
- `server-battle/` (`lhl-java/huluqiankun-battle-server`, 独立 Go 多人权威战斗服)：`53e615bf853bf9e1da5907628c1a1fefa283555f`
- `client/` (`lhl-java/huluqiankun-client`, Unity 全平台客户端)：`bc035493f6f3952118cd596c000f80c605993c03`

- **Git LFS 美术瘦身**：从 `lhl-java/huli-qiankun-art@70d29f12`（1,650 PNG / 1,091.91 MiB）精炼保留 **493 张无损运行 PNG（238.28 MiB，逐文件 SHA-256 100% 核验通过）** + 121 份 JSON/MD 合同，瘦身 **78.18%** 并剔除历史 `.work/` 预览包袱；小游戏首包 **2.571 MiB (< 4 MiB)**，其余 235.71 MiB 拆分 5 个远端 CDN 分包。
- **V2 玩法扩展（借鉴 `xuanming`，零数值付费、零新美术负担）**：
  - **16 招仙灵完整技能 + 跨队友破绽 + 首领明牌蓄力反制**：4 位仙灵均扩展至「1 普攻 + 3 主动绝技 + 守势化劲」（新增 `char_001` 玄镜破甲斩、`char_002` 花影迷踪步、`char_003` 山岳反震壁、`char_004` 生生不息印）；支持跨队友破绽叠层追击、首领墨沼魁明牌蓄力【墨海倾天】破盾打断与守势化劲反震、规则表智能托管（`toggle_auto`）与 AI 灵偶协作。
  - **100% 免费构筑槽 + 5 套免费阵法**：每只仙灵自由配置「1 开场技 + 2 互斥被动」（4 组 `exclusiveGroup` 服务端强校验，严守不无限叠速/控/减伤/自回 4 条红线）与 5 套免费道家阵法（天覆/地载/风扬/云垂/虎翼）。
  - **周常五行对称轮换 + 往季追忆**：UTC+8 周一 `05:00` 确定性轮换金/木/水/火/土（含水周【灵气激荡/剑意锋芒】每 2 轮易势、建房即冻结 `weeklyAffixId`）+ 永不过期通行证满 4 档溢出追忆兑换（`/api/pass/claim-overflow`，0 数值）。
  - **现有人数秒开 + 1~5 人弹性上限 + 不可拆预组队补位匹配 + 灵偶 AI 补位**：保留 6 位房号（支持 1~5 人随时开打、允许好友任选重复仙灵五黑，6 秘境均配 5 友方不重叠站位 + 4 敌方站位 + 4 职能【五行圆满阵】羁绊；匹配补位默认 4 人目标不增加凑人门槛，并支持 2~5 人自由切换、4 人车队自动寻找第 5 人与一键灵偶 AI 补位）。
- **服务端全栈验证**：
  - `server-battle`：`go vet` + 7 项单元与真实 RFC 6455 WebSocket 集成测试全过（覆盖 16 招技能/破绽追击/首领蓄力打断/回生免死/周常五行与互斥被动/智能托管 AI 通关/5 人不重叠站位与 6 人拒入）。
  - `server-platform`：`huli_lobby` + `huli_ws_gateway` 单元测试全过（含自由构筑校验、不可拆车队补位与双向同意、AI 补位、通行证溢出追忆），**0 上游文件修改**。
  - 全栈 9 步真机 E2E (`python ./tools/e2e_fullstack_test.py`)：**9/9 全部通过**。
- **Unity 客户端验证**：
  - Unity 7000 批处理全量编译通过、重新生成 `Assets/Scenes/HuliQiankunMain.unity` 与 `client/Builds/Windows/HuliQiankun.exe`（核验 `Builds/Windows/Managed/Assembly-CSharp.dll` 完整包含全部 V2 接口与 UI 逻辑）；已接线 4 绝技动态按钮名称、守势/智能托管快捷键（`1~5` / `A` / `R`）、头顶破绽/蓄力/回生/反震/灵偶徽标、大厅周常五行/阵法/匹配补位与灵偶补位入口，以及仙灵页免费构筑切换按钮。
