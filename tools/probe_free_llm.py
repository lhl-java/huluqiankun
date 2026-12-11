#!/usr/bin/env python3
"""
Zero-dependency probe for testing any free OpenAI-compatible LLM (local Ollama,
LM Studio, vLLM, or free cloud tier like SiliconFlow / Groq / OpenRouter / Gemini)
as 《葫里乾坤》's slow-brain Tactical Director before enabling HULI_AI_LLM_URL.

Usage examples:
  python tools/probe_free_llm.py --url http://127.0.0.1:11434/v1/chat/completions --model qwen2.5:3b
  python tools/probe_free_llm.py --url https://api.siliconflow.cn/v1/chat/completions --model Qwen/Qwen2.5-7B-Instruct --api-key $env:HULI_AI_LLM_API_KEY
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request

SYSTEM_PROMPT = (
    '你是道家Q版多人回合制PvE游戏《葫里乾坤》的慢脑战术导演。'
    '只输出严格单行JSON，禁止任何多余解释、禁止修改数值，字段如下：'
    '{"enemyStrategy":"balanced|focus_healer|focus_squishy|break_shield|protect_boss",'
    '"enemyTargetRole":"healer|dps|speed_support|tank|",'
    '"enemyAggression":-0.35到0.35小数,'
    '"allyFocusMode":"balanced|burst_boss|clear_escorts|conserve_orbs|stabilize",'
    '"allySaveOrbsForBreak":true或false,'
    '"bossCallout":"<=18字道家妖怪口吻喊话",'
    '"allyCallout":"<=18字AI道友口吻喊话"}'
)

SAMPLE_CONTEXT = {
    "battleId": "probe_boss_wave",
    "reason": "wave_start",
    "wave": 2,
    "targetWaves": 2,
    "regionName": "葫里云境",
    "weeklyAffix": "火周",
    "teamOrbEnergy": 3,
    "resonance": 68,
    "playerShieldTurns": 3,
    "playerHealTurns": 2,
    "playerGuardTurns": 1,
    "playerBurstTurns": 4,
    "bossInterruptedCount": 1,
    "lastPlayerSignal": "focus_fire",
    "heroes": [
        {"role": "dps", "name": "小满", "hpPct": 82, "shield": 120},
        {"role": "tank", "name": "砚山(AI)", "hpPct": 90, "shield": 280, "reflect": True, "isAi": True, "aiStance": "defensive"},
        {"role": "healer", "name": "铃溪(AI)", "hpPct": 94, "shield": 0, "isAi": True, "aiStance": "balanced"},
    ],
    "enemies": [
        {"role": "boss", "name": "墨沼魁", "hpPct": 72, "shield": 260, "charging": True},
        {"role": "mob", "name": "苔团护卫1", "hpPct": 88, "shield": 0},
    ],
}

VALID_STRATEGIES = {"balanced", "focus_healer", "focus_squishy", "break_shield", "protect_boss"}
VALID_ROLES = {"", "healer", "dps", "speed_support", "tank"}
VALID_ALLY_MODES = {"balanced", "burst_boss", "clear_escorts", "conserve_orbs", "stabilize"}


def extract_json(text: str) -> dict:
    cleaned = text.strip()
    if "</think>" in cleaned:
        cleaned = cleaned.split("</think>", 1)[1].strip()
    if cleaned.startswith("```json"):
        cleaned = cleaned[len("```json"):]
    if cleaned.startswith("```"):
        cleaned = cleaned[3:]
    if cleaned.endswith("```"):
        cleaned = cleaned[:-3]
    cleaned = cleaned.strip()
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start < 0 or end <= start:
        raise ValueError(f"No JSON object found in model output: {text!r}")
    return json.loads(cleaned[start : end + 1])


def main() -> int:
    ap = argparse.ArgumentParser(description="Probe a free OpenAI-compatible LLM for 《葫里乾坤》 Tactical Director compatibility.")
    ap.add_argument("--url", default=os.environ.get("HULI_AI_LLM_URL", "http://127.0.0.1:11434/v1/chat/completions"))
    ap.add_argument("--model", default=os.environ.get("HULI_AI_LLM_MODEL", "qwen2.5:3b"))
    ap.add_argument("--api-key", default=os.environ.get("HULI_AI_LLM_API_KEY", ""))
    ap.add_argument("--timeout", type=float, default=6.0)
    args = ap.parse_args()

    payload = {
        "model": args.model,
        "temperature": 0.4,
        "max_tokens": 180,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": json.dumps(SAMPLE_CONTEXT, ensure_ascii=False)},
        ],
    }
    headers = {"Content-Type": "application/json"}
    if args.api_key.strip():
        headers["Authorization"] = f"Bearer {args.api_key.strip()}"

    req = urllib.request.Request(args.url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=args.timeout) as resp:
            raw = resp.read().decode("utf-8")
    except Exception as exc:
        print(f"[FAIL] Request error ({args.url}): {exc}", file=sys.stderr)
        return 1

    latency_ms = int((time.perf_counter() - t0) * 1000)
    data = json.loads(raw)
    content = data["choices"][0]["message"]["content"]
    directive = extract_json(content)

    ok_strategy = directive.get("enemyStrategy") in VALID_STRATEGIES
    ok_role = directive.get("enemyTargetRole", "") in VALID_ROLES
    ok_ally = directive.get("allyFocusMode") in VALID_ALLY_MODES
    print(f"[OK] model={args.model} latency={latency_ms}ms")
    print(json.dumps(directive, ensure_ascii=False, indent=2))
    print(f"Schema check: strategy={ok_strategy}, role={ok_role}, allyFocus={ok_ally}, bossCalloutLen={len(str(directive.get('bossCallout', '')))}")
    return 0 if (ok_strategy and ok_role and ok_ally) else 2


if __name__ == "__main__":
    raise SystemExit(main())
