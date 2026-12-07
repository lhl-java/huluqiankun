# 《葫里乾坤》全栈架构评估、跨平台规范与良心商业化设计

> 本设计文档为《葫里乾坤》（`huliqk` / `huluqiankun`）主控仓权威架构规范，对应服务端接口校验逻辑与 Unity 客户端 UI 均严格受本规范约束。

---

## 一、服务端架构评估与结论

### 1.1 架构选型评估

| 维度 | 局外平台服（`server-platform`） | 独立多人战斗服（`server-battle`） |
|---|---|---|
| 代码基线 | 纯净跟踪 `luyuan-cpp/xuanming-server-mmo`（`d2e7c20ca19b669aed2e3872407e13962d6280aa`） | **全新独立 Go 1.24 零外部依赖服务** |
| 上游隔离策略 | **零修改任何上游文件**；《葫里乾坤》专属逻辑独立放在 `go/huli_lobby`、`go/huli_ws_gateway`、`proto/huli/` 与 `docs/huli/` | 彻底不依赖原 MMO 仓库旧战斗服，无耦合包袱 |
| 上游 Bug 修复同步 | 保留 `upstream` 远端与 `tools/sync_upstream_bugfix.ps1`，支持按 SHA 或日期低冲突 `cherry-pick` | 独立演进，仅维护本游戏多人联机战斗协议 |
| 协议与跨端兼容 | HTTPS/HTTP JSON（全接口默认放行 CORS 预检，**扁平数组结构兼容 Unity `JsonUtility`**） + WSS 网关 | 原生 RFC 6455 **WSS / WS** + HTTPS JSON（零裸 TCP，天然兼容微信/抖音/快手/WebGL 与移动端） |
| 职责边界 | 多平台账号登录、版本化云存档防冲突、仙灵图鉴与无痛成长、6 位房号多人组队、秘境/词缀/时长选择、良心商城与永不过期通行证（`combat_bonus == 0` 强校验）、HMAC 战斗票据签发/重连补票、战后结算入账与成就解锁 | 1~4 人实时权威联机 ATB 回合协作战斗（4 仙灵 + 6 秘境 + 苔团/墨沼魁）、共享乾坤共鸣、波次间联机奇遇投票（含权威 3 次灵骰重随 + 2 次跳过换灵粹）、房主秘境词缀与无尽试炼、4 格防刷屏联机快捷信号、全队共享春节招财道场视觉主题（0 数值）、`sessionID` 防断线重连竞态踢出、Ping/Pong 延迟探测、战后回调平台服结算 |

**评估结论：完全合适且最优。**
- 局外账号、云存档、好友房间、商城与成就共享成熟底座的同时，通过目录硬隔离确保上游严重 Bug 修复可秒级零冲突同步；
- 独立 Go 多人战斗服零 CGO/零外部依赖，单二进制跨平台编译极快，内置 WSS 协议与高频状态快照同步，完全避免把旧 MMO 回合制战斗服的重度耦合带入新项目。

### 1.2 平台服 ↔ 战斗服轻量解耦契约

1. **建房与开局（`huli_lobby` → `server-battle`）**：
   - `POST /internal/rooms`（HMAC-SHA256 / 共享内网密钥校验）：传入 `roomCode`、`regionId`、`durationMinutes`（3 / 6 / 12）、`affixes[]`、`sharedVisualTheme`、`sharedVisualOwner`、`players[]`（含 `playerId`、`nickname`、`spiritId`、`equippedSkinId`）。
   - 返回权威 `battleId`、`wsPath` 及每位成员的短期签名 `ticket`。
2. **鉴权与断线重连补票**：
   - 客户端携带 `battleId` + `playerId` + `ticket` 连接战斗服 `/ws`。
   - 若网络闪断，客户端向平台服 `POST /api/rooms/{code}/reconnect-ticket` 重领新票据；战斗服为每次连接分配递增 `sessionID`，旧连接退出清理时比对 `sessionID`，**杜绝旧连接 `defer` 误踢新重连会话**。
3. **战后结算回调（`server-battle` → `huli_lobby`）**：
   - `POST /internal/settlement`（幂等 `battleId` 去重）：回传胜负、通关波次、耗时、全队伤害/治疗/护盾/共鸣贡献、MVP 玩家、获得灵石与游历通行证经验，平台服原子更新云存档、无痛成长材料、永不过期通行证经验与成就进度。

---

## 二、全主流热门平台 Unity 客户端（3 大底座 + `IPlatformService` + 主机预留）

1. **PC / 桌面端底座（`DesktopPlatformService`）**：Steam（含 Steam Deck）、WeGame、Epic Games Store、TapTap PC、itch.io；键鼠 + 手柄双输入，预留 Steamworks 票据登录、好友联机邀请码、成就上报、云存档及 16:9 / 16:10 宽屏安全区。
2. **原生移动端底座（`MobilePlatformService`）**：TapTap、好游快爆、B 站游戏中心、4399、App Store（国区/海外）、Google Play、华为/小米/OPPO/vivo/应用宝及鸿蒙原生（HarmonyOS NEXT `OpenHarmony`）；适配触控手势、刘海屏/折叠屏安全区、ASTC 压缩与分包热更。
3. **WebGL / WASM 小游戏与网页底座（`WebMiniGamePlatformService`）**：微信（`wx.*`）、抖音（`tt.*`）、快手（`ks.*`）、QQ、B 站、支付宝、手机厂商快游戏（`qg.*`）、Discord Activities、YouTube Playables、Poki、CrazyGames、Telegram Mini Apps；全链路 **WSS / HTTPS**（零裸 TCP），`HuliWebSocket.jslib` 自动识别宿主 Socket API，首包严格控制在 **< 4 MiB**，战斗场景、68 组角色图集与 22 组特效图集通过 `cdn_manifest.json` 按需远端加载。
4. **主机平台预留（`ConsolePlatformService`）**：Nintendo Switch（含 Switch 2）、PlayStation 5、Xbox Series X|S；统一手柄映射与 UGUI 焦点导航循环，场景默认挂载 `EventSystem` 与输入模块。

---

## 三、游戏体验红线与良心商业化体系（「不肝、不氪、不像上班、随时玩」）

### 3.1 四条硬红线（已写入服务端与客户端代码强校验）

1. **不像上班（绝不逼打卡）**：无定点领体力、无强制每日一条龙、无错过血亏限时日常、无滚服战力榜逼氪。
2. **不氪（零 Pay-to-Win）**：
   - 商城/通行证/DLC 数据模型硬约束 **`combat_bonus == 0`**（服务端启动自检 + 购买校验 + 单元测试 + E2E 校验四重守护，任何非零数值商品直接拒绝加载与售卖）；
   - **绝不做概率抽卡赌数值**：全部 4 位首发仙灵（葫小满、桃枝、砚山、铃溪）及局外成长/法印均通过正常游玩自然解锁与无痛积累，结缘界面仅展示 100% 确定性结缘进度与纯外观收藏。
3. **不肝（随时玩、随时停）**：
   - 支持 **3 / 6 / 12 分钟** 灵活单局节奏（或无尽试炼随时结算保留奖励），**零体力卡死限制**（`staminaUnlimited: true`）；
   - 支持单人秒开与 2~4 人好友 6 位房号随时开黑，久未上线再回归完全不掉队。
4. **无痛成长**：局外灵粹、法印与游历通行证经验随每局自然积累，无卡死数值墙。

### 3.2 按端分层的良心变现体系

| 端型 / 场景 | 商业化形态 | 数值加成 | 校验要点 |
|---|---|---|---|
| PC / 主机端 | 低价买断本体 + 高性价比内容扩展 DLC（如 `dlc_spring_realm` 新春秘境与经典角色扩展包） | `combat_bonus == 0`（不提供数值碾压，联机房主拥有 DLC 秘境可免费带好友同游） | `tier == "pc_console_dlc"` |
| 小游戏 / 网页端 | 绝无强制插屏与误触诱导；仅提供**纯自愿激励视频**（锦上添花外观币/灵粹）+ **一次性低价「永久免广告特权卡」**（`card_permanent_ad_free`，买断后直接跳过广告领奖励） | `combat_bonus == 0` | `forcedInterstitialAllowed == false` |
| 全平台长期营收 | 明码标价 **0 数值纯外观直购**（道家 Q 版新春招财皮肤、技能/共鸣特效皮肤、入场战旗、结算 MVP 动作、头像框、称号、聊天气泡、联机快捷表情包，支持组合包折扣） | `combat_bonus == 0` | 明码标价、无概率抽卡 |
| 永不过期通行证 | **「永不过期」轻量游历通行证**（`pass_spring_journey`）：购买后永久有效、绝不赛季清零逼肝，随时打几局自然累积经验顺序解锁 1→4 档纯外观奖励 | `combat_bonus == 0` | `neverExpires == true`, `seasonReset == false` |
| 多人开黑视觉共享裂变 | 房间内任一成员拥有春节招财道场主题（`room_spring_fortune`）或新春灯笼共鸣特效（`resonance_spring_lantern`），全队在房内与战斗场景实时共享节庆视觉氛围，并支持好友赠礼 | `combat_bonus == 0` | 透传至战斗服快照 `sharedVisualTheme` |

---

## 四、克制且高乐趣的多人联机扩展设计

基于《葫里乾坤》已有 4 仙灵、6 秘境、68 组正式动作与 22 组特效，我们只做真正放大开黑策略乐趣的扩展，绝不堆砌冗余系统：
- **四仙灵职能互补**：葫小满（青玉剑诀主攻）、桃枝（桃华群攻破阵）、砚山（玄砚护盾与专属 `guard` 援护）、铃溪（清铃治疗与莲华净化），多人小队天然形成攻/群/盾/奶协作。
- **共享乾坤共鸣（`fx_001_summon`）**：全队行动共同积攒 0~100 乾坤灵气，满格时任一成员可呼唤队友触发全队连携共鸣技。
- **波次间联机奇遇三选一 + 权威重随/跳过**：每波通关弹出 3 选 1 葫芦赐福投票，每局自带权威 3 次「灵骰重随」与 2 次「跳过换灵粹」（零付费墙），兼顾策略与防卡手。
- **房主秘境词缀与无尽试炼**：可选 `swift_tide`（灵流急涌）、`twin_boss`（双墨沼魁）、`endless`（无尽试炼，每波递增并随时保留收益结算）。
- **4 格联机快捷信号**：`[1]集火 / [2]求盾奶 / [3]开共鸣 / [4]稳住`（1.5s 防刷屏，联动新春贺岁气泡外观）。
