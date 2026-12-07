#!/usr/bin/env python3
"""Split formal runtime art into a strictly < 4 MiB MiniGame initial pack + remote CDN packs."""
import json
import os
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART_ROOT = os.path.join(ROOT, "art")
OUT_MANIFEST = os.path.join(ROOT, "client", "Assets", "StreamingAssets", "cdn_manifest.json")

INITIAL_LIMIT_BYTES = 4 * 1024 * 1024  # 4 MiB hard cap for WeChat / Douyin / Kuaishou MiniGames

# Essential boot UI files needed on frame 1 before remote packs stream in
INITIAL_BOOT_WHITELIST_PREFIXES = (
    "delivery/ui/button-primary-",
    "delivery/ui/panel-main-blank.png",
    "delivery/ui/lock-overlay.png",
    "delivery/ui/batch05/icons/",
    "delivery/launch-art/assets/avatar_frames/",
    "delivery/launch-art/assets/b06_ui_badge_",
    "delivery/launch-art/assets/b06_ui_battle_",
)


def classify_pack(rel: str, kind: str) -> tuple[str, bool]:
    if rel.startswith(INITIAL_BOOT_WHITELIST_PREFIXES):
        return "initial_minigame_boot", True
    if kind == "animation_atlas":
        return "pack_characters_actions", False
    if kind == "fx_atlas":
        return "pack_fx_atlases", False
    if kind in ("scene_layer", "scene_prop") or rel.startswith("delivery/scenes/"):
        return "pack_scenes", False
    if kind == "static_art":
        return "pack_portraits_items", False
    return "pack_ui_extended", False


def main() -> int:
    manifest_path = os.path.join(ART_ROOT, "delivery", "runtime-manifest.json")
    if not os.path.exists(manifest_path):
        print(f"ERROR: missing {manifest_path}", file=sys.stderr)
        return 1

    with open(manifest_path, encoding="utf-8") as f:
        runtime = json.load(f)

    packs_map: dict[str, dict] = {}
    initial_bytes = 0
    remote_bytes = 0

    for entry in runtime["files"]:
        rel = entry["file"].replace("\\", "/")
        kind = entry["kind"]
        sz = int(entry["bytes"])
        pack_id, is_initial = classify_pack(rel, kind)

        # Safety valve: never allow initial pack to cross 3.6 MiB
        if is_initial and initial_bytes + sz > int(3.6 * 1024 * 1024):
            pack_id = "pack_ui_extended"
            is_initial = False

        p = packs_map.setdefault(
            pack_id,
            {
                "packId": pack_id,
                "category": "bootstrap" if is_initial else "remote_cdn",
                "fileCount": 0,
                "totalBytes": 0,
                "inInitialMiniGameBundle": is_initial,
                "files": [],
            },
        )
        p["fileCount"] += 1
        p["totalBytes"] += sz
        p["files"].append(rel)
        if is_initial:
            initial_bytes += sz
        else:
            remote_bytes += sz

    packs = sorted(packs_map.values(), key=lambda x: (not x["inInitialMiniGameBundle"], x["packId"]))
    under_4mib = initial_bytes < INITIAL_LIMIT_BYTES

    cdn_manifest = {
        "projectId": "huliqk",
        "generatedAtUtc": datetime.now(timezone.utc).isoformat(),
        "initialBundleBytes": initial_bytes,
        "initialBundleLimitBytes": INITIAL_LIMIT_BYTES,
        "initialBundleUnder4MiB": under_4mib,
        "remotePacksTotalBytes": remote_bytes,
        "packs": packs,
    }

    os.makedirs(os.path.dirname(OUT_MANIFEST), exist_ok=True)
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(cdn_manifest, f, ensure_ascii=False, indent=2)

    print(
        f"[build_cdn_bundles] initial_minigame_boot = {initial_bytes / (1024 * 1024):.3f} MiB "
        f"({initial_bytes} bytes, limit 4.000 MiB, pass={under_4mib}); "
        f"remote packs = {remote_bytes / (1024 * 1024):.2f} MiB across {len(packs) - 1} CDN packs"
    )
    if not under_4mib:
        print("ERROR: initial MiniGame bundle exceeds 4 MiB limit!", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
