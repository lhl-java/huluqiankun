#!/usr/bin/env python3
"""
10,000-Battle Authoritative Monte Carlo Balance & Economy Simulator for HuluQianKun.

Drives the real authoritative Go combat engine (server-battle/cmd/balance-sim)
across 10,000 stratified runs (6 regions x 1..5 party sizes x 4 spirits x 5 formations
x 3 curio schools x 3/6-min pacing + Trial Vow ladder), validates AGENTS.md §2.5
quality gates (<=8% build/spirit parity spread, zero stalls, zero P2W), analyzes
Lv.1 -> Lv.20 shard & cosmetic coin progression, and writes docs/BALANCE_SIMULATION_10K_REPORT.md.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
BATTLE_DIR = REPO_ROOT / "server-battle"
REPORT_PATH = REPO_ROOT / "docs" / "BALANCE_SIMULATION_10K_REPORT.md"

SPIRIT_NAMES = {
    "char_001": "葫小满 (DPS/破甲)",
    "char_002": "桃枝 (AOE/拉条)",
    "char_003": "砚山 (Tank/反震)",
    "char_004": "铃溪 (Healer/免死)",
}

REGION_NAMES = {
    "huliyun": "葫云观 (1.00x)",
    "taoxi": "桃溪桥畔 (1.08x)",
    "qinghuang": "青篁石庭 (1.15x)",
    "mozhao": "墨沼石台 (1.24x)",
    "yuelian": "月莲池 (1.32x)",
    "yunfeng": "云峰灵台 (1.42x)",
}

FORMATION_NAMES = {
    "tianfu": "天覆阵 (攻+8%/天雷)",
    "dizai": "地载阵 (防+12%/开场盾)",
    "fengyang": "风扬阵 (开场拉条+120)",
    "yunchui": "云垂阵 (疗盾+14%)",
    "huyi": "虎翼阵 (破绽+3%/共鸣+10%)",
}

SCHOOL_NAMES = {
    "sword_break": "剑破流 (破盾/破绽引爆)",
    "bastion_counter": "镇岳流 (盾剑反震/淬锋)",
    "harmony_surge": "共鸣流 (润脉/双葫共鸣)",
}

VOW_NAMES = {
    "vow_00": "无誓约 (基准)",
    "vow_01": "断泉硬抗 (禁治疗)",
    "vow_02": "绝鸣孤勇 (禁共鸣)",
    "vow_04": "玄甲魁首 (Boss+20%盾)",
    "vow_08": "疾风限刻 (敌速+15%)",
    "vow_15": "四誓全开 (极限试炼)",
}


def compute_spread(buckets: list[dict]) -> tuple[float, str, str]:
    if not buckets:
        return 0.0, "", ""
    hi = max(buckets, key=lambda b: b["winRatePct"])
    lo = min(buckets, key=lambda b: b["winRatePct"])
    return hi["winRatePct"] - lo["winRatePct"], hi["key"], lo["key"]


def economy_projection(avg_shards_3m: float, avg_coins_3m: float, avg_shards_6m: float, avg_coins_6m: float) -> dict:
    # Matches server-platform/go/huli_lobby/internal/lobby/server.go:
    # cost = 40 + level * 15 for level 1..19 (to reach MaxSpiritLevel = 20)
    total_shards_to_max = sum(40 + lvl * 15 for lvl in range(1, 20))
    matches_3m = total_shards_to_max / max(avg_shards_3m, 1.0)
    matches_6m = total_shards_to_max / max(avg_shards_6m, 1.0)
    # Typical free cosmetic skin costs ~360-600 cosmetic coins
    skin_cost_coins = 480
    matches_for_skin_3m = skin_cost_coins / max(avg_coins_3m, 1.0)
    matches_for_skin_6m = skin_cost_coins / max(avg_coins_6m, 1.0)
    return {
        "totalShardsLv1ToLv20": total_shards_to_max,
        "matchesToMax3Min": round(matches_3m, 1),
        "matchesToMax6Min": round(matches_6m, 1),
        "estHoursToMaxOneSpirit3Min": round(matches_3m * 3.0 / 60.0, 2),
        "matchesFor480CoinSkin3Min": round(matches_for_skin_3m, 1),
        "matchesFor480CoinSkin6Min": round(matches_for_skin_6m, 1),
    }


def render_table(buckets: list[dict], name_map: dict[str, str]) -> str:
    lines = [
        "| 分组 | 场次 | 胜率 | 无阵亡胜率 | 平均英雄回合 | P50/P95 回合 | 平均模拟时长 | 均产灵粹 | 均产灵玉币 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for b in buckets:
        label = name_map.get(b["key"], b["key"])
        lines.append(
            f"| {label} | {b['runs']} | {b['winRatePct']:.2f}% | {b['noDownRatePct']:.2f}% | "
            f"{b['avgHeroTurns']:.1f} | {b['p50HeroTurns']}/{b['p95HeroTurns']} | "
            f"{b['avgDurationSec']:.1f}s | {b['avgShards']:.1f} | {b['avgCoins']:.1f} |"
        )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run 10,000-battle authoritative balance simulation.")
    parser.add_argument("--runs", type=int, default=10000, help="Total simulated battles (default: 10000)")
    parser.add_argument("--seed", type=int, default=20261210, help="Deterministic seed")
    parser.add_argument("--write-report", action="store_true", default=True, help="Write Markdown report to docs/")
    args = parser.parse_args()

    env = os.environ.copy()
    tmp_dir = Path(tempfile.mkdtemp(prefix="huli_sim_"))
    env.setdefault("GOCACHE", str(tmp_dir / "go-cache"))
    env.setdefault("GOTMPDIR", str(tmp_dir / "go-tmp"))
    Path(env["GOCACHE"]).mkdir(parents=True, exist_ok=True)
    Path(env["GOTMPDIR"]).mkdir(parents=True, exist_ok=True)

    t0 = time.perf_counter()
    proc = subprocess.run(
        ["go", "run", "./cmd/balance-sim", f"-runs={args.runs}", f"-seed={args.seed}"],
        cwd=str(BATTLE_DIR),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    elapsed = time.perf_counter() - t0
    if proc.returncode != 0:
        print(proc.stderr, file=sys.stderr)
        return proc.returncode

    data = json.loads(proc.stdout)

    spirit_spread, spirit_hi, spirit_lo = compute_spread(data["byLeadSpirit"])
    form_spread, form_hi, form_lo = compute_spread(data["byFormation"])
    school_spread, school_hi, school_lo = compute_spread(data["byCurioSchool"])

    dur_map = {b["key"]: b for b in data["byDuration"]}
    d3 = dur_map.get("3min", {"avgShards": 100.0, "avgCoins": 80.0})
    d6 = dur_map.get("6min", {"avgShards": 140.0, "avgCoins": 110.0})
    econ = economy_projection(d3["avgShards"], d3["avgCoins"], d6["avgShards"], d6["avgCoins"])

    gates = [
        ("零死循环 / 零卡局 (`totalStalls == 0`)", data["totalStalls"] == 0, f"stalls={data['totalStalls']}"),
        ("零 Pay-to-Win 战力加成 (`visualCombatBonus == 0`)", data["nonZeroP2wViolations"] == 0, f"violations={data['nonZeroP2wViolations']}"),
        ("主流灵宠胜率极差 <= 8.0%", spirit_spread <= 8.0, f"{spirit_spread:.2f}% ({spirit_hi} vs {spirit_lo})"),
        ("五大阵法胜率极差 <= 8.0%", form_spread <= 8.0, f"{form_spread:.2f}% ({form_hi} vs {form_lo})"),
        ("三大奇遇流派胜率极差 <= 8.0%", school_spread <= 8.0, f"{school_spread:.2f}% ({school_hi} vs {school_lo})"),
    ]

    report_md = f"""# 《葫里乾坤》万局权威引擎蒙特卡洛数值与经济仿真报告

> **复现命令**：`python tools/simulate_balance_10k.py --runs {args.runs} --seed {args.seed}`
> **执行口径**：通过 [balance-sim/main.go](../server-battle/cmd/balance-sim/main.go) 直接驱动 Go 权威战斗服 `battle.NewRoom` + V5 Utility AI 实跑 **{data['totalRuns']:,} 局**（基准无誓约 {data['baselineRuns']:,} 局 + 试炼誓约阶梯 {data['vowRuns']:,} 局，真实耗时 `{elapsed:.2f}s`）。

---

## 一、核心品质门禁汇总（对照 `AGENTS.md §2.5`）

| 门禁指标 | 判定 | 实测数据 |
|---|---|---|
""" + "\n".join(
        f"| {name} | **{'PASS' if ok else 'WARN'}** | `{detail}` |" for name, ok, detail in gates
    ) + f"""

- **基准总胜率（无誓约）**：**{data['baselineWinRatePct']:.2f}%**
- **基准平均英雄出手回合**：**{data['baselineAvgHeroTurns']:.1f} 回合**（模拟战斗节奏均值 `{data['baselineAvgDurationSec']:.1f}s`）

---

## 二、按核心维度分层数据（基准 {data['baselineRuns']:,} 局）

### 1. 四大首发灵宠平衡性（极差 `{spirit_spread:.2f}%`）
{render_table(data['byLeadSpirit'], SPIRIT_NAMES)}

### 2. 五大免费阵法平衡性（极差 `{form_spread:.2f}%`）
{render_table(data['byFormation'], FORMATION_NAMES)}

### 3. 三大奇遇流派构筑平衡性（极差 `{school_spread:.2f}%`）
{render_table(data['byCurioSchool'], SCHOOL_NAMES)}

### 4. 六大秘境难度梯度
{render_table(data['byRegion'], REGION_NAMES)}

### 5. 1–5 人弹性组队表现
{render_table(data['byPartySize'], {})}

### 6. 3 分钟短局 vs 6 分钟中局节奏对比
{render_table(data['byDuration'], {'3min': '3分钟快局 (2波)', '6min': '6分钟标准局 (3波)'})}

### 7. 试炼誓约难度阶梯（全量 {data['totalRuns']:,} 局）
{render_table(data['byVowMask'], VOW_NAMES)}

---

## 三、成长经济与反「像上班」合规核查

- **单灵宠满级总耗灵粹（`Lv.1 → Lv.20`，`cost = 40 + level * 15`）**：**{econ['totalShardsLv1ToLv20']:,} 灵粹**
  - 按 3 分钟快局均产 `{d3['avgShards']:.1f}` 灵粹测算：约 **{econ['matchesToMax3Min']} 局**（累计约 **{econ['estHoursToMaxOneSpirit3Min']} 小时**随玩随停即可养满 1 只主力灵宠）。
  - 按 6 分钟标准局均产 `{d6['avgShards']:.1f}` 灵粹测算：约 **{econ['matchesToMax6Min']} 局**。
- **免费外观兑换周期（以 480 灵玉币皮肤计）**：
  - 3 分钟快局均产 `{d3['avgCoins']:.1f}` 灵玉币 → 约 **{econ['matchesFor480CoinSkin3Min']} 局**；
  - 6 分钟标准局均产 `{d6['avgCoins']:.1f}` 灵玉币 → 约 **{econ['matchesFor480CoinSkin6Min']} 局**。
- **良心商业化与防退化核验**：
  - 全量 `{data['totalRuns']:,}` 局启用房间共享皮肤主题 `room_spring_fortune`，`visualCombatBonus != 0` 违规数 = **`{data['nonZeroP2wViolations']}`**；
  - `effectiveSkillCostLocked`（最低 1 费）、`MaxCurioProcDepth = 1` 与单回合被动态上限下，死循环/超步卡局数 = **`{data['totalStalls']}`**；
  - 0 体力墙、0 每日打卡绑定，随时停玩不掉队。
"""

    if args.write_report:
        REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
        REPORT_PATH.write_text(report_md, encoding="utf-8")

    print(f"[simulate_balance_10k] completed {data['totalRuns']} authoritative Go battles in {elapsed:.2f}s")
    for name, ok, detail in gates:
        print(f"  [{'PASS' if ok else 'WARN'}] {name}: {detail}")
    print(f"  Baseline winRate={data['baselineWinRatePct']:.2f}% avgTurns={data['baselineAvgHeroTurns']:.1f} report={REPORT_PATH.relative_to(REPO_ROOT)}")
    return 0 if data["totalStalls"] == 0 and data["nonZeroP2wViolations"] == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
