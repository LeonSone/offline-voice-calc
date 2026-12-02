#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""采集按键到首次 AudioTrack.write 的端到端延迟（debug 包）。

依赖 MainActivity.keyFeedback 的 `VoiceLatency: key,<ms>` 与
ClipSpeaker.play 首次 write 前的 `VoiceLatency: out,<ms>`。

用法：
    python tools\\adb\\collect_latency.py
    python tools\\adb\\collect_latency.py --count 30 --interval 1.0
    python tools\\adb\\collect_latency.py --serial <serial> --tap-rid oneButton
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

PKG = "com.darkempire78.opencalculator.debug"
ACT = f"{PKG}/com.darkempire78.opencalculator.activities.MainActivity"
LOG_TAG = "VoiceLatency"


class Adb:
    def __init__(self, serial: str | None) -> None:
        self.prefix = ["adb"] + (["-s", serial] if serial else [])

    def run(self, *args: str, timeout: float = 30) -> subprocess.CompletedProcess:
        return subprocess.run([*self.prefix, *args], capture_output=True, text=True, timeout=timeout)

    def sh(self, cmd: str, timeout: float = 30) -> subprocess.CompletedProcess:
        return self.run("shell", cmd, timeout=timeout)


def dump_ui(adb: Adb, retries: int = 3) -> ET.Element | None:
    for _ in range(retries):
        adb.sh("uiautomator dump /sdcard/ui.xml")
        result = adb.run("exec-out", "cat", "/sdcard/ui.xml")
        text = result.stdout.strip()
        if text.startswith("<?xml"):
            try:
                return ET.fromstring(text)
            except ET.ParseError:
                pass
        time.sleep(0.2)
    return None


def find_center(tree: ET.Element, rid: str) -> tuple[int, int] | None:
    for node in tree.iter("node"):
        if node.get("resource-id", "").endswith(":id/" + rid):
            bounds = node.get("bounds", "")
            if not bounds:
                return None
            left, top, right, bottom = (
                bounds.replace("[", " ").replace("]", " ").replace(",", " ").split()
            )
            return (int(left) + int(right)) // 2, (int(top) + int(bottom)) // 2
    return None


def parse_events(logcat: str) -> list[tuple[int, int]]:
    pairs: list[tuple[int, int]] = []
    pending: int | None = None
    for line in logcat.splitlines():
        match = re.search(rf"{LOG_TAG}:\s*(key|out),(\d+)", line)
        if not match:
            continue
        kind, value = match.group(1), int(match.group(2))
        if kind == "key":
            pending = value
        elif pending is not None:
            latency = value - pending
            if 0 <= latency <= 500:
                pairs.append((pending, latency))
            pending = None
    return pairs


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, int(round(p * (len(ordered) - 1)))))
    return ordered[index]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--serial", default=None)
    parser.add_argument("--count", type=int, default=20)
    parser.add_argument("--interval", type=float, default=1.0)
    parser.add_argument("--tap-rid", default="oneButton")
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    adb = Adb(args.serial)
    devices = adb.run("devices").stdout
    if "\tdevice" not in devices:
        print("没有在线设备：\n" + devices, file=sys.stderr)
        return 2

    adb.sh(f"am start -n {ACT}")
    time.sleep(1.2)
    tree = dump_ui(adb)
    if tree is None:
        print("uiautomator dump 失败", file=sys.stderr)
        return 2
    point = find_center(tree, args.tap_rid)
    if point is None:
        print(f"找不到按钮 {args.tap_rid}", file=sys.stderr)
        return 2

    adb.run("logcat", "-c")
    x, y = point
    for _ in range(max(1, args.count)):
        adb.sh(f"input tap {x} {y}")
        time.sleep(max(0.3, args.interval))

    logcat = adb.run("logcat", "-d", "-s", f"{LOG_TAG}:D", "*:S").stdout
    pairs = parse_events(logcat)
    if not pairs:
        print("未采集到 key/out 配对。确认 debug 包在前台、语音开关开启。", file=sys.stderr)
        print(logcat[-2000:], file=sys.stderr)
        return 1

    latencies = [latency for _, latency in pairs]
    summary = {
        "count": len(latencies),
        "min_ms": min(latencies),
        "p50_ms": percentile(latencies, 0.50),
        "p95_ms": percentile(latencies, 0.95),
        "max_ms": max(latencies),
        "mean_ms": round(statistics.mean(latencies), 1),
        "tap": args.tap_rid,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if args.out:
        with open(args.out, "w", encoding="utf-8") as handle:
            json.dump({"summary": summary, "samples": pairs}, handle, ensure_ascii=False, indent=2)
        print("已写入 " + args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
