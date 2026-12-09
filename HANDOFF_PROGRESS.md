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

# 6. 运行 11 步真机进程全栈 E2E 联调验证（含 V2 16 招/自由构筑/五行轮换/5 人弹性匹配 + V3 手记书架/1h试穿/缺口8.5折/试炼誓约约战卡 + V4 双币隔离/双零三档礼炮福气值/永久预设槽与战报珍藏/12枚跨队友质变奇遇与乾坤倒转回溯/4仙灵小传/Steam支持者包/自定义AI编队）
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
- `server-platform/` (`lhl-java/huluqiankun-server`, 零修改上游 `xuanming-server-mmo`)：`53bf38df869f5a07b10a89d0bfcf9fe1f1c5eac4`
- `server-battle/` (`lhl-java/huluqiankun-battle-server`, 独立 Go 多人权威战斗服)：`0798faca8b94ade5c3add847e6d6bb5a9583be53`
- `client/` (`lhl-java/huluqiankun-client`, Unity 全平台客户端)：`9e6411f782eceb23db68a8ba874a27d76eebe231`

- **Git LFS 美术瘦身**：从 `lhl-java/huli-qiankun-art@70d29f12`（1,650 PNG / 1,091.91 MiB）精炼保留 **493 张无损运行 PNG（238.28 MiB，逐文件 SHA-256 100% 核验通过）** + 121 份 JSON/MD 合同，瘦身 **78.18%** 并剔除历史 `.work/` 预览包袱；小游戏首包 **2.571 MiB (< 4 MiB)**，其余 235.71 MiB 拆分 5 个远端 CDN 分包。
- **V2 玩法扩展（借鉴 `xuanming`，零数值付费、零新美术负担）**：
  - **16 招仙灵完整技能 + 跨队友破绽 + 首领明牌蓄力反制**：4 位仙灵均扩展至「1 普攻 + 3 主动绝技 + 守势化劲」（新增 `char_001` 玄镜破甲斩、`char_002` 花影迷踪步、`char_003` 山岳反震壁、`char_004` 生生不息印）；支持跨队友破绽叠层追击、首领墨沼魁明牌蓄力【墨海倾天】破盾打断与守势化劲反震、规则表智能托管（`toggle_auto`）与 AI 灵偶协作。
  - **100% 免费构筑槽 + 5 套免费阵法**：每只仙灵自由配置「1 开场技 + 2 互斥被动」（4 组 `exclusiveGroup` 服务端强校验，严守不无限叠速/控/减伤/自回 4 条红线）与 5 套免费道家阵法（天覆/地载/风扬/云垂/虎翼）。
  - **周常五行对称轮换 + 往季追忆**：UTC+8 周一 `05:00` 确定性轮换金/木/水/火/土（含水周【灵气激荡/剑意锋芒】每 2 轮易势、建房即冻结 `weeklyAffixId`）+ 永不过期通行证满 4 档溢出追忆兑换（`/api/pass/claim-overflow`，0 数值）。
  - **现有人数秒开 + 1~5 人弹性上限 + 不可拆预组队补位匹配 + 灵偶 AI 补位**：保留 6 位房号（支持 1~5 人随时开打、允许好友任选重复仙灵五黑，6 秘境均配 5 友方不重叠站位 + 4 敌方站位 + 4 职能【五行圆满阵】羁绊；匹配补位默认 4 人目标不增加凑人门槛，并支持 2~5 人自由切换、4 人车队自动寻找第 5 人与一键灵偶 AI 补位）。
- **V3 良心拉收与口碑裂变闭环（全部 0 数值付费、零新增美术负担）**：
  - **① 永不绝版手记书架（4 册独立永不过期）**：新增 `pass_peach_rain` / `pass_moon_lotus` / `pass_cloud_autumn` 与 `pass_spring_journey` 共 4 册永久手记，`POST /api/pass/select` 零冷却切换在研册，结算经验注入在研册并保留满档溢出追忆。
  - **② 1 小时免费实战试穿**：`POST /api/cosmetics/trial` 首次 1h 免费试穿皮肤/道场主题/脚底阵纹/表情包，开房直接带进实战且不授予永久拥有；续穿走周上限自愿激励视频（7 次/周）或永久免广卡直跳。
  - **③ Steam 式缺口 8.5 折补齐包 + 排面轻外观 + 定时自选匣 + 渠道合规门控**：新增脚底阵纹（`sigil_wuxing_gold` / `sigil_lotus_jade`）与约战卡底纹（`card_frame_fortune`）；`POST /api/shop/buy-bundle` 仅按未拥有缺口计价 8.5 折并做 `409` 防漂移；`POST /api/shop/buy-festival-box` 确定性四选一零抽卡；`ChannelComplianceFor` 支持 `HULI_MINIGAME_IAA_ONLY=1` 隐藏国内无版号小游戏全部内购/赠礼并保持 Steam/PC 纯净无广告。
  - **④ 开黑房请客礼炮**：30 外观币可重复购买消耗品 `party_firework_pack`，`POST /api/rooms/{code}/celebrate` 触发房内喜庆特效，队友调用 `/celebrate/claim` 领 +20 纯外观币（单号周领上限 200 币，UTC+8 周一 `05:00` 刷新）。
  - **⑤ 局内第 4 次按需自愿激励奇遇重随 + 免广卡直跳**：战斗服新增 `curio_reroll_ad`（每局最多 1 次，拒绝强制广告），永久免广卡直接秒刷；`/api/ads/rewarded` 增加周上限（14 次/周，UTC+8 周一 `05:00` 刷新）。
  - **⑥ 自选「试炼誓约」（4 条正交词条 `vowMask 0..15`）+ 权威「好友约战分享卡」**：支持断药守心/孤剑破阵/铁壁妖魁/紧锣密鼓自由组合，胜局经服务端结算记录签发 `#HULI:TJC_...#` 约战卡（`POST /api/challenges/create`），好友一键应战同配置开房（`POST /api/challenges/{cardId}/accept`），更少回合破阵解锁 `vow_record_breaker` 荣誉成就。
- **V4 商业化止漏、时间保值便利与跨队友质变留存闭环（全部 0 数值付费、零新增美术成本）**：
  - **① 双币物理隔离（堵死单币白嫖穿货架漏洞）**：新增官方灵石 `SpiritJades` 与合规充入 `/api/shop/topup`（`HULI_MINIGAME_IAA_ONLY=1` 返回 `403`）；`ValidateFairCatalog` 硬校验 4 册永不过期手记、永久免广卡、DLC、双零庆功礼炮、永久构筑预设槽与战报珍藏扩容位强制仅扣 `SpiritJades`（`PriceCoins == 0`），彻底防止免费币与通行证返币滚雪球买穿全部付费货架。
  - **② 双零三档庆功礼炮 + 永久福气值（借鉴 `xuanming` 2026-12-08）**：砍除礼炮印币发红包漏洞，升级为 0 概率 + 0 经济发币（`rewardCoins == 0`）三档阶梯（¥1 `firework_cracker` / ¥6 `firework_lion_dance` / ¥30 `firework_grand_sky`）+ 8 条白名单吉利话；队友抱拳/摸狮头得 15~20 分钟纯视觉趣味头饰并点赞；施放者永久 `FortunePoints` 达 `10 / 100 / 300` 自动解锁「迎春福气气泡 / 祥狮贺岁约战帖 / 万家灯火阵纹」。
  - **③ 时间保值永久买断槽位 + 高 ROI 轻外观货架 + 真灵石赠礼退款收回**：免费自带 2 套流派预设槽，第 3~6 套单套 ¥6 永久买断永不锁槽（`/api/loadout/presets/unlock|save|apply`）；免费珍藏 5 场战报，¥6 永久扩容 +10 格（`/api/replays/favorite|unlock-slots`）；扩充 3 套四季共享道场主题、2 套高频暴击飘字皮肤、开黑整活语录包、桃枝/砚山/铃溪新春皮肤与四仙灵 8.5 折合篇补齐包，以及 Steam/海外 **「留灯创始支持者典藏包 DLC (¥48)」** 与 **「电子设定集与原声 DLC (¥18)」**；好友赠礼扣真实灵石并落审计 `GiftRecord`，支持 `/internal/gift-revoke` 黑卡退款精准回收受赠外观。
  - **④ 4 仙灵「仙灵小传」（`/api/spirits/chronicle`）**：补齐葫小满、桃枝、砚山、铃溪人物背景、观内互怼轶事与语音（纯叙事 0 数值），建立情感收藏锚点。
  - **⑤ 12 枚跨队友机制质变奇遇（3 流派共鸣）+ 局内「乾坤倒转」1 回合回溯 + 单人自定义 AI 灵偶战术编队**：奇遇升级为剑破/镇岳/共鸣三流派 12 枚机制质变连招（含盾剑同鸣、破势回潮、破绽引爆、山岳连震、甘露淬锋、绝处逢生印、润脉连珠、双葫同鸣，全链路 `procDepth <= 1` 防递归）且同流派 ≥2 激活流派共鸣；战斗服新增 `rewind_turn` 每局 1 次自愿激励/免广卡直跳回溯上一回合（约战竞速房物理禁用）；大厅新增 `/api/rooms/{code}/ai-config` 支持房主自定义 AI 灵偶仙灵、构筑与 `balanced/aggressive/defensive` 战术倾向（并同步修复了 `char_003`/`char_004` 默认被动同组冲突）。
- **V5 拟人化双脑 PvE 战术 AI（快脑效用 AI + 可选免费异步大模型慢脑导演，零外部依赖、零数值作弊）**：
  - **快脑层 (`server-battle/internal/battle/ai_tactics.go`)**：以连续效用评分（Utility AI）+ 战术黑板替代机械规则/随机选靶；小怪拥有 4 招战术技能（妖煞扑击/破甲妖爪/迷烟扰心/苔盾护主），首领新增 `墨刃点杀` 动态博弈，自动规避反震/守势目标并 100% 硬遵守嘲讽 `TauntTurns`；AI 队友支持 ATB 下一动灵火前瞻留豆给主攻打断首领蓄力、响应全部 4 格玩家信号与拟人化思考节拍。
  - **慢脑层 (`server-battle/internal/battle/ai_director.go`)**：支持通过环境变量 `HULI_AI_LLM_URL`（默认关闭）接入本机免费 Ollama（如 `qwen2.5:3b`）或免费 OpenAI 兼容云端模型；后台非阻塞 goroutine 仅在低频节点（波次开场 / 每 5 手）输出宏观权重向量与道家喊话，带**波次纪元防过期锁**、权重钳位、超时/429 秒回退本地快脑与**约战竞速房物理禁用**。
  - **客户端可视化接线**：Unity 战斗顶部 HUD 展示敌阵动向（`enemyDirective`）、敌方血条展示明牌战术意图（`intentTag`），并支持敌方与 AI 队友头顶气泡喊话。
- **服务端全栈验证**：
  - `server-battle`：`go vet` + 11 项单元与真实 RFC 6455 WebSocket 集成测试全过（新增 `TestV5UtilityAIHumanLikeTacticsAndTauntInvariant` 与 `TestV5AsyncFreeLLMDirectorNonBlockingEpochGuardAndFallback` 验证效用评分、嘲讽铁律、ATB 留豆、非阻塞异步、波次防过期与约战禁用）。
  - `server-platform`：`huli_lobby`（含 `TestV4DualCurrencyCelebrationMilestonesPresetsReplaysGiftRevokeAndAIConfig`）+ `huli_ws_gateway` 全部测试通过，**0 上游文件修改**。
  - 全栈 11 步真机 E2E (`python ./tools/e2e_fullstack_test.py`)：**11/11 全部通过**。
- **Unity 客户端验证**：
  - Unity 7000 批处理全量编译零报错（`GenerateMainSceneBatch` 退出码 `0`，重新生成 `Assets/Scenes/HuliQiankunMain.unity`，`regions=6, actions=70 [344f], fx=22 [396f], shopIcons=10`）；已完成双币顶部 HUD、双零三档礼炮/抱拳头饰、自定义 AI 灵偶编队、局内流派共鸣与乾坤倒转回溯、飘字皮肤染色、战报永久珍藏、4 仙灵小传、永久构筑预设槽与合规灵石充入的全量 UI 接线。
