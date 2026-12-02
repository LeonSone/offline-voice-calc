#!/usr/bin/env python3
"""用 Edge 神经语音逐条合成 tokens.tsv，输出到 tools/voice/build/edge/。

这是构建期合成，不进入 App 运行时；APK 仍然只读 res/raw 里的预录 PCM。
"""
from __future__ import annotations

import argparse
import asyncio
import csv
import sys
from pathlib import Path

import edge_tts

ROOT = Path(__file__).resolve().parents[2]
TOKENS = Path(__file__).with_name("tokens.tsv")
DEFAULT_OUT_DIR = Path(__file__).with_name("build") / "edge"


async def synth_one(text: str, out: Path, voice: str, rate: str, pitch: str) -> None:
    communicator = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch)
    await communicator.save(str(out))


async def main_async(args: argparse.Namespace) -> int:
    rows = []
    with TOKENS.open(encoding="utf-8-sig") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            if row.get("token"):
                rows.append(row)

    out_dir = Path(args.out_dir) if args.out_dir else DEFAULT_OUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    sem = asyncio.Semaphore(args.jobs)

    async def job(row: dict[str, str]) -> tuple[str, Path, bool]:
        out = out_dir / f"{row['file']}.mp3"
        if out.exists() and not args.force:
            return row["token"], out, False
        async with sem:
            for attempt in range(3):
                try:
                    await synth_one(row["text"], out, args.voice, args.rate, args.pitch)
                    return row["token"], out, True
                except Exception as exc:  # noqa: BLE001
                    if attempt == 2:
                        print(f"FAIL {row['token']}: {exc}", file=sys.stderr)
                        return row["token"], out, False
                    await asyncio.sleep(1.5 * (attempt + 1))
        return row["token"], out, False

    results = await asyncio.gather(*(job(r) for r in rows))
    ok = sum(1 for _, p, made in results if p.exists())
    made = sum(1 for _, _, m in results if m)
    print(f"voice={args.voice} rate={args.rate} pitch={args.pitch}")
    print(f"完成 {ok}/{len(rows)} 段（新生成 {made} 段），输出：{out_dir}")
    return 0 if ok == len(rows) else 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--voice", default="zh-CN-XiaoxiaoNeural")
    parser.add_argument("--rate", default="-10%")
    parser.add_argument("--pitch", default="-2Hz")
    parser.add_argument("--out-dir", default="")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    return asyncio.run(main_async(args))


if __name__ == "__main__":
    raise SystemExit(main())
