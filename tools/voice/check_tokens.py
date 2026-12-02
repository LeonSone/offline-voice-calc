#!/usr/bin/env python3
"""五路比对 token：tokens.tsv、render.ps1、VoicePack.kt、res/raw 基础/晓伊/云希。"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOKENS = Path(__file__).with_name("tokens.tsv")
RENDER = Path(__file__).with_name("render.ps1")
VOICEPACK = ROOT / "app/src/main/java/com/darkempire78/opencalculator/speech/VoicePack.kt"
RAW = ROOT / "app/src/main/res/raw"

# VoicePack 里的 R.raw 前缀 -> res/raw 文件名前缀
PREFIXES = {
    "v": "v_",
    "vy": "vy_",
    "vz": "vz_",
}


def tsv_tokens() -> dict[str, str]:
    with TOKENS.open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    return {r["token"].strip(): r["file"].strip() for r in rows if r.get("token")}


def voicepack_tokens() -> dict[str, set[str]]:
    text = VOICEPACK.read_text(encoding="utf-8")
    found = {prefix: set() for prefix in PREFIXES.values()}
    # 同时校验 "token" 与资源后缀一致，避免 "d0" to R.raw.vy_d1
    for token, raw_prefix, resource_token in re.findall(
        r'"([a-z0-9]+)"\s+to\s+R\.raw\.(v|vy|vz)_([a-z0-9]+)', text
    ):
        prefix = PREFIXES[raw_prefix]
        if token != resource_token:
            raise ValueError(f"VoicePack 映射不一致: {token} -> {raw_prefix}_{resource_token}")
        found[prefix].add(token)
    return found


def render_tokens(files: set[str]) -> set[str]:
    text = RENDER.read_text(encoding="utf-8")
    found: set[str] = set()
    for f in files:
        if re.search(rf"\b{re.escape(f)}\b", text):
            found.add(f.removeprefix("v_"))
    return found


def raw_tokens(prefix: str) -> set[str]:
    if not RAW.exists():
        return set()
    return {
        p.stem.removeprefix(prefix)
        for p in RAW.glob(f"{prefix}*.pcm")
        if p.stem.startswith(prefix)
    }


def main() -> int:
    tokens = tsv_tokens()
    if not tokens:
        print("tokens.tsv 没有有效行", file=sys.stderr)
        return 1

    files = set(tokens.values())
    vp = voicepack_tokens()
    rp = render_tokens(files)
    raw_sets = {prefix: raw_tokens(prefix) for prefix in PREFIXES.values()}

    errors = []
    for prefix, actual in vp.items():
        missing = set(tokens) - actual
        extra = actual - set(tokens)
        if missing:
            errors.append(f"VoicePack[{prefix}] 缺: {', '.join(sorted(missing))}")
        if extra:
            errors.append(f"VoicePack[{prefix}] 多: {', '.join(sorted(extra))}")

    missing = set(tokens) - rp
    extra = rp - set(tokens)
    if missing:
        errors.append(f"render.ps1 缺: {', '.join(sorted(missing))}")
    if extra:
        errors.append(f"render.ps1 多: {', '.join(sorted(extra))}")

    for prefix, actual in raw_sets.items():
        missing = set(tokens) - actual
        extra = actual - set(tokens)
        if missing:
            errors.append(f"res/raw[{prefix}] 缺: {', '.join(sorted(missing))}")
        if extra:
            errors.append(f"res/raw[{prefix}] 多: {', '.join(sorted(extra))}")

    print(f"tokens.tsv: {len(tokens)}")
    print(f"render:     {len(rp)}")
    for prefix, actual in vp.items():
        print(f"VoicePack[{prefix}]: {len(actual)}")
    for prefix, actual in raw_sets.items():
        print(f"raw[{prefix}]: {len(actual)}")

    if errors:
        for e in errors:
            print("FAIL " + e, file=sys.stderr)
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
