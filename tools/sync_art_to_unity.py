#!/usr/bin/env python3
"""Sync formal lossless runtime PNGs and contracts from art/ into client/Assets/Art/ (relative paths only)."""
import hashlib
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART_ROOT = os.path.join(ROOT, "art")
UNITY_ART = os.path.join(ROOT, "client", "Assets", "Art")
UNITY_CONTRACTS = os.path.join(ROOT, "client", "Assets", "StreamingAssets", "contracts")


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    manifest_path = os.path.join(ART_ROOT, "delivery", "runtime-manifest.json")
    if not os.path.exists(manifest_path):
        print(f"ERROR: missing {manifest_path}. Run git submodule update --init --recursive first.", file=sys.stderr)
        return 1

    with open(manifest_path, encoding="utf-8") as f:
        manifest = json.load(f)

    copied = 0
    skipped = 0
    total_bytes = 0

    for entry in manifest["files"]:
        rel = entry["file"].replace("\\", "/")
        src = os.path.join(ART_ROOT, rel)
        dst = os.path.join(UNITY_ART, rel)
        if not os.path.exists(src):
            print(f"ERROR: missing runtime art file: {src}", file=sys.stderr)
            return 1
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        sz = os.path.getsize(src)
        total_bytes += sz
        if os.path.exists(dst) and os.path.getsize(dst) == sz and sha256_file(dst) == entry["sha256"]:
            skipped += 1
            continue
        shutil.copy2(src, dst)
        copied += 1

    # Sync animation.json metadata beside FX/animation atlases so Unity slices exact rects
    anim_jsons = 0
    for sub in ("delivery/launch-art/effects", "delivery/fx", "delivery/animations"):
        abs_sub = os.path.join(ART_ROOT, sub)
        if not os.path.isdir(abs_sub):
            continue
        for dp, _, fns in os.walk(abs_sub):
            for fn in fns:
                if fn == "animation.json":
                    src = os.path.join(dp, fn)
                    rel = os.path.relpath(src, ART_ROOT).replace("\\", "/")
                    dst = os.path.join(UNITY_ART, rel)
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    shutil.copy2(src, dst)
                    anim_jsons += 1

    # Sync essential runtime placement & copy contracts into StreamingAssets/contracts
    contract_rels = [
        "delivery/launch-art/scene-placements.json",
        "delivery/launch-art/character-actions.json",
        "docs/world-map-six-region-layout.json",
        "docs/ui-core-copy.zh-CN.json",
    ]
    contracts_copied = 0
    os.makedirs(UNITY_CONTRACTS, exist_ok=True)
    for rel in contract_rels:
        src = os.path.join(ART_ROOT, rel)
        if os.path.exists(src):
            dst = os.path.join(UNITY_CONTRACTS, os.path.basename(rel))
            shutil.copy2(src, dst)
            contracts_copied += 1

    print(
        f"[sync_art_to_unity] OK: {len(manifest['files'])} formal runtime PNGs "
        f"({total_bytes / (1024 * 1024):.2f} MiB), copied={copied}, unchanged={skipped}, "
        f"anim_jsons={anim_jsons}, contracts={contracts_copied}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
