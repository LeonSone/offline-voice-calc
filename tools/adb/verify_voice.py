#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Android 真机语音验收驱动（debug 包）。

原理：uiautomator dump 取按钮坐标 -> adb input tap -> 从
files/voice_capture/last.pcm 取回 VoiceCapture 旁路 -> 按 `PcmMixer` 的
15ms 交叉淡化规则重建期望 PCM，再逐字节比对。比对通过即说明该键确实
触发了正确的片段拼接（不是“听到响”）。

用法：
    python tools\\adb\\verify_voice.py            # 全量：按键矩阵 + 结果 + 音色 + 语速 + 打断
    python tools\\adb\\verify_voice.py --quick    # 只跑按键矩阵与结果
    python tools\\adb\\verify_voice.py --skip-speed --skip-timbre

前提：debug 包已安装、应用在前台或可被 am start 拉起、屏幕解锁。
坐标按测试机（1264x2780 / density 560）实测校准，换机型需重新取。
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

PKG = "com.darkempire78.opencalculator.debug"
ACT = f"{PKG}/com.darkempire78.opencalculator.activities.MainActivity"
CAP = "files/voice_capture/last.pcm"
PREFS = f"shared_prefs/{PKG}_preferences.xml"

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW = os.path.join(ROOT, "app", "src", "main", "res", "raw")

VOICE_PREFIX = {"xiaoxiao": "v_", "xiaoyi": "vy_", "yunxi": "vz_"}
VOICE_LABEL = {"xiaoxiao": "晓晓", "xiaoyi": "晓伊", "yunxi": "云希"}
RATE_LABEL = {0: "慢", 1: "标准", 2: "快"}
RATE_VALUE = {v: k for k, v in RATE_LABEL.items()}

# 主界面键位（resource-id -> 期望 token 列表）
KEY_TOKENS = {
    "clearButton": ["clr"],
    "divideBy100Button": ["percent"],
    "divideButton": ["div"],
    "sevenButton": ["d7"],
    "eightButton": ["d8"],
    "nineButton": ["d9"],
    "multiplyButton": ["mul"],
    "fourButton": ["d4"],
    "fiveButton": ["d5"],
    "sixButton": ["d6"],
    "subtractButton": ["sub"],
    "oneButton": ["d1"],
    "twoButton": ["d2"],
    "threeButton": ["d3"],
    "addButton": ["add"],
    "zeroButton": ["d0"],
    "pointButton": ["dot"],
    "backspaceButton": ["del"],
}

# 结果流：输入键序列（主界面 rid）-> 结果的期望 token（在 eq 之后）
RESULT_FLOWS = [
    ("15", ["oneButton", "twoButton", "addButton", "threeButton"], ["ten", "d5"]),
    ("1234", ["oneButton", "twoButton", "threeButton", "fourButton"],
     ["d1", "qian", "d2", "bai", "d3", "ten", "d4"]),
    ("3.14", ["threeButton", "pointButton", "oneButton", "fourButton"],
     ["d3", "dot", "d1", "d4"]),
    ("-7", ["zeroButton", "subtractButton", "sevenButton"], ["neg", "d7"]),
    ("1/0", ["oneButton", "divideButton", "zeroButton"], ["err"]),
]

LONG_FLOW = ["nineButton"] * 8 + ["multiplyButton"] + ["nineButton"] * 8


class Report:
    def __init__(self) -> None:
        self.rows: list[tuple[str, bool, str]] = []

    def add(self, name: str, ok: bool, detail: str = "") -> None:
        self.rows.append((name, ok, detail))
        mark = "PASS" if ok else "FAIL"
        print(f"[{mark}] {name}" + (f"  {detail}" if detail else ""))

    def failed(self) -> int:
        return sum(1 for _, ok, _ in self.rows if not ok)

    def summary(self) -> None:
        total = len(self.rows)
        fail = self.failed()
        print(f"\n== 合计 {total} 项，通过 {total - fail}，失败 {fail} ==")


# ---------- adb 基础 ----------

def adb(*args: str, timeout: float = 30) -> subprocess.CompletedProcess:
    return subprocess.run(["adb", *args], capture_output=True, text=True, timeout=timeout)


def sh(cmd: str, timeout: float = 30) -> subprocess.CompletedProcess:
    return subprocess.run(["adb", "shell", cmd], capture_output=True, text=True, timeout=timeout)


def run_as(cmd: str, timeout: float = 30) -> subprocess.CompletedProcess:
    return subprocess.run(["adb", "shell", f"run-as {PKG} {cmd}"],
                          capture_output=True, text=True, timeout=timeout)


def dump_ui(retries: int = 3) -> ET.Element | None:
    for _ in range(retries):
        sh("uiautomator dump /sdcard/ui.xml")
        result = subprocess.run(["adb", "exec-out", "cat", "/sdcard/ui.xml"],
                                capture_output=True, text=True)
        text = result.stdout.strip()
        if text.startswith("<?xml"):
            try:
                return ET.fromstring(text)
            except ET.ParseError:
                pass
        time.sleep(0.2)
    return None


def node_bounds(node: ET.Element) -> tuple[int, int, int, int] | None:
    bounds = node.get("bounds", "")
    if not bounds:
        return None
    left, top, right, bottom = (
        bounds.replace("[", " ").replace("]", " ").replace(",", " ").split()
    )
    return int(left), int(top), int(right), int(bottom)


def center(node: ET.Element) -> tuple[int, int] | None:
    b = node_bounds(node)
    if not b:
        return None
    return (b[0] + b[2]) // 2, (b[1] + b[3]) // 2


def find(tree: ET.Element, rid: str | None = None,
         text: str | None = None, contains: str | None = None) -> ET.Element | None:
    for node in tree.iter("node"):
        if rid is not None:
            if node.get("resource-id", "").endswith(":id/" + rid):
                return node
        if text is not None and node.get("text", "") == text:
            return node
        if contains is not None and contains in node.get("text", ""):
            return node
    return None


def tap_xy(x: int, y: int) -> None:
    sh(f"input tap {x} {y}")


def snapshot(tree: ET.Element) -> dict[str, tuple[int, int]]:
    coords: dict[str, tuple[int, int]] = {}
    for rid in KEY_TOKENS:
        node = find(tree, rid=rid)
        c = center(node) if node is not None else None
        if c:
            coords[rid] = c
    parent = find(tree, rid="parenthesesButton")
    if parent is not None:
        c = center(parent)
        if c:
            coords["parenthesesButton"] = c
    equals = find(tree, rid="equalsButton")
    if equals is not None:
        c = center(equals)
        if c:
            coords["equalsButton"] = c
    return coords


# ---------- 抓包 ----------

def clear_capture() -> None:
    run_as(f"rm -f {CAP}")


def wait_capture(timeout: float = 8.0) -> int | None:
    deadline = time.time() + timeout
    last: int | None = None
    stable = 0
    while time.time() < deadline:
        result = run_as(f"stat -c %s {CAP}")
        raw = result.stdout.strip()
        if raw.isdigit():
            size = int(raw)
            if size > 0 and size == last:
                stable += 1
                if stable >= 2:
                    return size
            else:
                stable = 0
            last = size
        else:
            last = None
            stable = 0
        time.sleep(0.05)
    return last


def pull_capture() -> bytes:
    result = subprocess.run(["adb", "exec-out", "run-as", PKG, "cat", CAP],
                            capture_output=True, timeout=60)
    return result.stdout


def crossfade_bytes(clips: list[bytes], fade_samples: int = 240) -> bytes:
    """与 PcmMixer.crossfade 相同的 15ms 线性交叉淡化。"""
    if not clips:
        return b""
    out = bytearray()
    for clip in clips:
        if not clip:
            continue
        if not out:
            out.extend(clip)
            continue
        fade = min(fade_samples, len(out) // 2, len(clip) // 2)
        if fade > 0:
            denom = fade - 1 if fade > 1 else 1
            base = len(out) - 2 * fade
            for i in range(fade):
                a = int.from_bytes(out[base + 2 * i: base + 2 * i + 2], "little", signed=True)
                b = int.from_bytes(clip[2 * i: 2 * i + 2], "little", signed=True)
                mixed = b if fade == 1 else int((a * (denom - i) + b * i) / denom)
                out[base + 2 * i: base + 2 * i + 2] = mixed.to_bytes(2, "little", signed=True)
        out.extend(clip[2 * fade:])
    return bytes(out)


def clips_bytes(voice: str, tokens: list[str]) -> bytes:
    clips: list[bytes] = []
    for token in tokens:
        path = os.path.join(RAW, f"{VOICE_PREFIX[voice]}{token}.pcm")
        with open(path, "rb") as handle:
            clips.append(handle.read())
    return crossfade_bytes(clips)


def capture_once(name: str, x: int, y: int,
                 voice: str, expected_tokens: list[str],
                 report: Report, timeout: float = 8.0,
                 save_to: str | None = None) -> bytes | None:
    clear_capture()
    tap_xy(x, y)
    size = wait_capture(timeout)
    if size is None:
        report.add(name, False, "未抓到 voice_capture（可能未发声/开关关闭）")
        return None
    data = pull_capture()
    expected = clips_bytes(voice, expected_tokens)
    ok = data == expected and len(data) == size
    detail = f"{len(data)}B vs {len(expected)}B"
    if ok and save_to:
        os.makedirs(os.path.dirname(save_to), exist_ok=True)
        with open(save_to, "wb") as handle:
            handle.write(data)
        detail += " (已存样)"
    report.add(name, ok, detail)
    return data if ok else None


# ---------- 页面 ----------

def ensure_main() -> ET.Element:
    for _ in range(4):
        tree = dump_ui()
        if tree is not None and find(tree, rid="equalsButton") is not None:
            return tree
        sh("input keyevent 4")
        time.sleep(0.5)
    sh(f"am start -W -n {ACT}")
    time.sleep(1.0)
    tree = dump_ui()
    if tree is None or find(tree, rid="equalsButton") is None:
        raise RuntimeError("无法回到计算器主界面")
    return tree


def open_settings() -> ET.Element:
    ensure_main()
    tree = dump_ui()
    assert tree is not None
    menu = find(tree, rid="menuButton")
    if menu is None:
        raise RuntimeError("找不到菜单按钮")
    tap_xy(*center(menu))
    time.sleep(0.6)
    # 测试机弹出菜单第二行“设置”，像素位置见 dist/cap/menu_now2.png 分析
    tap_xy(795, 535)
    time.sleep(0.9)
    tree = dump_ui()
    if tree is None or find(tree, text="设置") is None:
        # 兜底：菜单没弹开时重试一次
        sh("input keyevent 4")
        time.sleep(0.4)
        tree = dump_ui()
        if tree is not None:
            menu = find(tree, rid="menuButton")
            if menu is not None:
                tap_xy(*center(menu))
                time.sleep(0.6)
                tap_xy(795, 535)
                time.sleep(1.0)
                tree = dump_ui()
    if tree is None or find(tree, text="设置") is None:
        raise RuntimeError("未能打开设置页")
    return tree


def scroll_to_voice() -> ET.Element:
    tree = dump_ui()
    assert tree is not None
    for _ in range(4):
        if find(tree, text="语速") is not None or find(tree, contains="语速") is not None:
            return tree
        sh("input swipe 600 2400 600 700 320")
        time.sleep(0.5)
        tree = dump_ui()
        assert tree is not None
    if find(tree, text="语速") is None and find(tree, contains="语速") is None:
        raise RuntimeError("设置页滚不到语音分类")
    return tree


def select_pref(tree: ET.Element, title: str, option: str) -> None:
    node = find(tree, text=title)
    if node is None:
        raise RuntimeError(f"找不到设置项 {title}")
    tap_xy(*center(node))
    time.sleep(0.7)
    dialog = dump_ui()
    assert dialog is not None
    opt = find(dialog, text=option)
    if opt is None:
        opt = find(dialog, contains=option)
    if opt is None:
        raise RuntimeError(f"下拉框里找不到 {option}")
    tap_xy(*center(opt))
    time.sleep(0.6)


def read_pref(name: str) -> str | None:
    result = run_as(f"cat {PREFS}")
    if not result.stdout.strip():
        return None
    try:
        root = ET.fromstring(result.stdout)
    except ET.ParseError:
        return None
    for child in root:
        if child.get("name") == f"darkempire78.opencalculator.{name}":
            # boolean/int 用 value 属性，string 用元素文本
            value = child.get("value")
            if value is None and child.text:
                value = child.text.strip()
            return value
    return None


def restart_app() -> None:
    sh(f"am force-stop {PKG}")
    time.sleep(0.5)
    sh(f"am start -W -n {ACT}")
    time.sleep(1.0)


def configure(rate: int | None = None, timbre: str | None = None) -> None:
    tree = open_settings()
    tree = scroll_to_voice()
    if rate is not None:
        select_pref(tree, "语速", RATE_LABEL[rate])
        tree = scroll_to_voice()
    if timbre is not None:
        select_pref(tree, "音色", VOICE_LABEL[timbre])
    sh("input keyevent 4")
    time.sleep(0.5)


# ---------- 测试主体 ----------

def run_key_matrix(report: Report, voice: str) -> None:
    tree = ensure_main()
    coords = snapshot(tree)
    for rid, tokens in KEY_TOKENS.items():
        if rid not in coords:
            report.add(f"按键 {rid}", False, "界面没有该按钮")
            continue
        capture_once(f"按键 {rid}", *coords[rid], voice, tokens, report)
    # 括号：空输入时第一下 "("，输入 1 后第二下 ")"
    if "parenthesesButton" in coords:
        capture_once("括号 左", *coords["parenthesesButton"], voice, ["lparen"], report)
        capture_once("括号内数字", *coords["oneButton"], voice, ["d1"], report)
        capture_once("括号 右", *coords["parenthesesButton"], voice, ["rparen"], report)
    # 长按退格 = 清空
    if "backspaceButton" in coords:
        bx, by = coords["backspaceButton"]
        clear_capture()
        sh(f"input swipe {bx} {by} {bx} {by} 700")
        size = wait_capture(4)
        data = pull_capture() if size else b""
        expected = clips_bytes(voice, ["clr"])
        report.add("长按退格=清空", size is not None and data == expected,
                   f"{len(data)}B vs {len(expected)}B")


def run_result_flows(report: Report, voice: str) -> bytes | None:
    tree = ensure_main()
    coords = snapshot(tree)
    sample = None
    for label, keys, tokens in RESULT_FLOWS:
        # 先 AC 清空
        capture_once(f"[{label}] AC 清空", *coords["clearButton"], voice, ["clr"], report)
        for key in keys:
            capture_once(f"[{label}] {key}", *coords[key], voice, KEY_TOKENS[key], report)
        expected_tokens = ["err"] if tokens == ["err"] else ["eq"] + tokens
        data = capture_once(f"[{label}] =", *coords["equalsButton"], voice,
                            expected_tokens, report, timeout=9,
                            save_to=os.path.join(ROOT, "dist", "cap",
                                                 f"verify_{label.replace('.', '_')}.pcm"))
        if label == "1234" and data:
            sample = data
    # 长结果：99999999 × 99999999 -> 结果过长
    capture_once("[long] AC 清空", *coords["clearButton"], voice, ["clr"], report)
    for key in LONG_FLOW:
        capture_once(f"[long] {key}", *coords[key], voice, KEY_TOKENS[key], report)
    capture_once("[long] =", *coords["equalsButton"], voice, ["eq", "long"], report, timeout=9)
    return sample


def measure_equals(coords: dict[str, tuple[int, int]], report: Report, name: str,
                   repeat: int = 3) -> list[int]:
    ex, ey = coords["equalsButton"]
    values = []
    for _ in range(repeat):
        elapsed = 0
        # 上一次按键播报可能还在收尾；计时前多等一会，避免旧请求的 finish() 抢先落盘
        for attempt in range(6):
            tap_xy(*coords["clearButton"])
            time.sleep(0.35)
            for key in ("oneButton", "twoButton", "threeButton", "fourButton"):
                tap_xy(*coords[key])
                time.sleep(0.12)
            time.sleep(1.0)
            cmd = (f"run-as {PKG} rm -f {CAP}; t0=$(date +%s%3N); "
                   f"input tap {ex} {ey}; "
                   f"i=0; while [ $i -lt 350 ] && ! run-as {PKG} test -f {CAP}; "
                   f"do i=$((i+1)); sleep 0.02; done; "
                   f"t1=$(date +%s%3N); echo $((t1-t0))")
            result = sh(cmd, timeout=20)
            raw = result.stdout.strip().splitlines()
            if not raw or not raw[-1].isdigit():
                report.add(f"{name} 计时", False, result.stdout.strip()[:60])
                return values
            elapsed = int(raw[-1])
            if elapsed >= 1500:
                break
            time.sleep(0.5)
        if elapsed < 1500:
            report.add(f"{name} 计时", False, f"多次仅抓到 {elapsed}ms 残包")
            return values
        values.append(elapsed)
    return values


def base_duration_ms(voice: str) -> int:
    tokens = ["eq", "d1", "qian", "d2", "bai", "d3", "ten", "d4"]
    total = 0
    for token in tokens:
        path = os.path.join(RAW, f"{VOICE_PREFIX[voice]}{token}.pcm")
        total += os.path.getsize(path) // 2 * 1000 // 16000
    return total


def run_speed(report: Report, voice: str) -> None:
    base = base_duration_ms(voice)
    results: dict[int, list[int]] = {}
    for rate in (0, 1, 2):
        configure(rate=rate)
        tree = ensure_main()
        coords = snapshot(tree)
        vals = measure_equals(coords, report, f"语速{RATE_LABEL[rate]}")
        results[rate] = vals
        report.add(f"语速 {RATE_LABEL[rate]} 实测", bool(vals), str(vals) + " ms")
    slow = sorted(results.get(0, []))
    normal = sorted(results.get(1, []))
    fast = sorted(results.get(2, []))
    if slow and normal and fast:
        ok = slow[len(slow) // 2] > normal[len(normal) // 2] > fast[len(fast) // 2]
        report.add("语速单调（慢>标准>快）", ok,
                   f"慢{slow[len(slow)//2]} 标准{normal[len(normal)//2]} 快{fast[len(fast)//2]} / 基准{base}ms")


def run_timbre(report: Report) -> None:
    for timbre, key in (("xiaoyi", "twoButton"), ("yunxi", "threeButton"),
                        ("xiaoxiao", "oneButton")):
        configure(timbre=timbre)
        tree = ensure_main()
        coords = snapshot(tree)
        capture_once(f"音色 {VOICE_LABEL[timbre]}", *coords[key], timbre,
                     KEY_TOKENS[key], report)


def run_interruption(report: Report, voice: str) -> None:
    tree = ensure_main()
    coords = snapshot(tree)
    x, y = coords["oneButton"]
    clear_capture()
    cmd = "; ".join([f"input tap {x} {y}"] * 20)
    sh(cmd, timeout=15)
    time.sleep(2.0)
    size = wait_capture(8)
    if size is None:
        report.add("连按 20 次打断", False, "未抓到包")
        return
    data = pull_capture()
    expected = clips_bytes(voice, ["d1"])
    ok = data == expected and size <= 16000 * 1.5 * 2
    report.add("连按 20 次打断", ok, f"{len(data)}B vs {len(expected)}B")


def set_switch(title: str, key: str, enabled: bool) -> None:
    tree = open_settings()
    tree = scroll_to_voice()
    node = find(tree, text=title)
    if node is None:
        raise RuntimeError(f"找不到开关 {title}")
    current = read_pref(key) == "true"
    if current != enabled:
        # 整行可点，点右侧开关区域
        tap_xy(1100, center(node)[1])
        time.sleep(0.6)
    if (read_pref(key) == "true") != enabled:
        raise RuntimeError(f"{title} 未切换到 {'开' if enabled else '关'}")
    sh("input keyevent 4")
    time.sleep(0.5)


def has_capture() -> bool:
    return run_as(f"test -f {CAP}").returncode == 0


def run_switches(report: Report) -> None:
    key_name = "按键播报"
    key_pref = "KEY_VOICE_KEY_ENABLED"
    result_name = "结果播报"
    result_pref = "KEY_VOICE_RESULT_ENABLED"
    master_name = "语音播报"
    master_pref = "KEY_VOICE_ENABLED"
    try:
        # 1) 按键播报：关掉后点键不应有抓包
        set_switch(key_name, key_pref, False)
        tree = ensure_main()
        coords = snapshot(tree)
        clear_capture()
        tap_xy(*coords["oneButton"])
        time.sleep(1.2)
        report.add("按键播报关闭后不发声", not has_capture(), "无抓包" if not has_capture() else "仍有抓包")

        set_switch(key_name, key_pref, True)
        tree = ensure_main()
        coords = snapshot(tree)
        clear_capture()
        tap_xy(*coords["oneButton"])
        size = wait_capture(4)
        report.add("按键播报开启后发声", size is not None, f"{size}B" if size else "无抓包")

        # 2) 结果播报：关掉后按等号不应有抓包（先输入 1+1，等按键播完再清包）
        coords = snapshot(ensure_main())
        for k in ("clearButton", "oneButton", "addButton", "oneButton"):
            tap_xy(*coords[k])
            time.sleep(0.25)
        time.sleep(1.2)
        set_switch(result_name, result_pref, False)
        coords = snapshot(ensure_main())
        clear_capture()
        tap_xy(*coords["equalsButton"])
        time.sleep(1.5)
        report.add("结果播报关闭后不发声", not has_capture(), "无抓包" if not has_capture() else "仍有抓包")

        set_switch(result_name, result_pref, True)
        coords = snapshot(ensure_main())
        clear_capture()
        tap_xy(*coords["equalsButton"])
        size = wait_capture(6)
        report.add("结果播报开启后发声", size is not None, f"{size}B" if size else "无抓包")

        # 3) 总开关：关掉后按键与等号都不应发声
        set_switch(master_name, master_pref, False)
        coords = snapshot(ensure_main())
        clear_capture()
        tap_xy(*coords["oneButton"])
        time.sleep(1.0)
        tap_xy(*coords["equalsButton"])
        time.sleep(1.5)
        report.add("总开关关闭后不发声", not has_capture(), "无抓包" if not has_capture() else "仍有抓包")

        set_switch(master_name, master_pref, True)
        coords = snapshot(ensure_main())
        clear_capture()
        tap_xy(*coords["oneButton"])
        size = wait_capture(4)
        report.add("总开关开启后发声", size is not None, f"{size}B" if size else "无抓包")
    finally:
        # 无论成败，三个开关都恢复为开
        for title, key in ((master_name, master_pref), (key_name, key_pref), (result_name, result_pref)):
            try:
                set_switch(title, key, True)
            except Exception:
                pass


def run_persistence(report: Report) -> None:
    configure(rate=2, timbre="yunxi")
    restart_app()
    rate = read_pref("KEY_VOICE_RATE")
    timbre = read_pref("KEY_VOICE_TIMBRE")
    report.add("重启后偏好保持", rate == "2" and timbre == "yunxi", f"rate={rate} timbre={timbre}")
    tree = ensure_main()
    coords = snapshot(tree)
    capture_once("重启后音色生效", *coords["oneButton"], "yunxi", ["d1"], report)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true", help="只跑按键矩阵与结果")
    parser.add_argument("--skip-speed", action="store_true")
    parser.add_argument("--skip-timbre", action="store_true")
    parser.add_argument("--skip-persist", action="store_true")
    parser.add_argument("--skip-switches", action="store_true")
    args = parser.parse_args()

    devices = adb("devices").stdout
    if PKG not in sh("pm list packages").stdout:
        print("设备上未安装 debug 包")
        return 2
    print(devices.strip())

    report = Report()
    # 记录进入测试前的偏好，结束时原样恢复（并按原音色验一次）
    original_rate_raw = read_pref("KEY_VOICE_RATE")
    original_timbre = read_pref("KEY_VOICE_TIMBRE") or "xiaoxiao"
    original_rate = int(original_rate_raw) if original_rate_raw in ("0", "1", "2") else 1
    # 基线：晓晓 + 标准（重启一次，确保 Activity 从干净状态开始）
    configure(rate=1, timbre="xiaoxiao")
    restart_app()
    assert read_pref("KEY_VOICE_RATE") == "1", "语速未设为标准"
    assert read_pref("KEY_VOICE_TIMBRE") == "xiaoxiao", "音色未设为晓晓"
    run_key_matrix(report, "xiaoxiao")
    sample = run_result_flows(report, "xiaoxiao")
    if sample is not None:
        out = os.path.join(ROOT, "dist", "cap", "verify_1234_std.pcm")
        with open(out, "wb") as handle:
            handle.write(sample)
        print(f"已保存 1234 标准语速样片: {out}")

    if not args.quick:
        if not args.skip_timbre:
            run_timbre(report)
        if not args.skip_speed:
            configure(timbre="xiaoxiao")
            run_speed(report, "xiaoxiao")
        if not args.skip_persist:
            run_persistence(report)
        run_interruption(report, read_pref("KEY_VOICE_TIMBRE") or "xiaoxiao")
        if not args.skip_switches:
            run_switches(report)

    # 恢复原设置
    configure(rate=original_rate, timbre=original_timbre)
    restart_app()
    restored_rate = read_pref("KEY_VOICE_RATE")
    restored_timbre = read_pref("KEY_VOICE_TIMBRE")
    report.add("恢复原设置", restored_rate == str(original_rate) and restored_timbre == original_timbre,
               f"rate={restored_rate} timbre={restored_timbre}")
    tree = ensure_main()
    coords = snapshot(tree)
    capture_once("恢复后按键", *coords["oneButton"], original_timbre, ["d1"], report)

    report.summary()
    return 1 if report.failed() else 0


if __name__ == "__main__":
    sys.exit(main())
