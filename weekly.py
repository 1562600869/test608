#!/usr/bin/env python3
import json
import os
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

DATA_FILE = Path(__file__).parent / "weekly_data.json"

QUESTIONS = [
    ("highlight", "本周亮点"),
    ("regret", "本周遗憾"),
    ("learned", "学到了什么"),
    ("next_week", "下周重点"),
    ("mood", "心情评分 (1-5)"),
]


def load_data():
    if not DATA_FILE.exists():
        return []
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
            if isinstance(data, list):
                return data
            return []
        except json.JSONDecodeError:
            return []


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def week_key(d):
    """返回该日期所在周的周一 (ISO 周)。"""
    return d - timedelta(days=d.weekday())


def format_week(d):
    mon = week_key(d)
    sun = mon + timedelta(days=6)
    return mon.isoformat() + " ~ " + sun.isoformat()


def prompt(prefix):
    try:
        return input(prefix).strip()
    except EOFError:
        return ""


def cmd_new():
    today = date.today()
    wk = week_key(today)
    wk_str = format_week(today)

    data = load_data()
    existing = next((e for e in data if e.get("week") == wk.isoformat()), None)
    if existing:
        print(f"该周已有记录: {wk_str}")
        confirm = prompt("覆盖重写? (y/N): ").lower()
        if confirm != "y":
            print("已取消。")
            return

    print(f"=== 每周回顾 ===")
    print(f"周: {wk_str}")
    print("逐行输入内容,留空直接回车。\n")

    entry = {
        "week": wk.isoformat(),
        "created_at": today.isoformat(),
        "highlight": "",
        "regret": "",
        "learned": "",
        "next_week": "",
        "mood": None,
    }

    for key, label in QUESTIONS:
        if key == "mood":
            while True:
                score = prompt("心情评分(1-5)：")
                if score.isdigit() and 1 <= int(score) <= 5:
                    entry["mood"] = int(score)
                    break
                print("请输入1到5之间的整数")
        else:
            entry[key] = prompt(f"{label}: ")

    if existing:
        existing.update(entry)
    else:
        data.append(entry)

    data.sort(key=lambda e: e.get("week", ""))
    save_data(data)
    print(f"\n已保存到 {DATA_FILE}")


def cmd_show(date_str=None):
    if date_str:
        try:
            d = datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            print(f"日期格式错误: {date_str}, 请使用 YYYY-MM-DD")
            sys.exit(1)
    else:
        d = date.today() - timedelta(days=7)

    wk = week_key(d)
    data = load_data()
    entry = next((e for e in data if e.get("week") == wk.isoformat()), None)

    if not entry:
        print(f"未找到 {format_week(d)} 的回顾记录。")
        return

    print(f"=== 每周回顾: {format_week(d)} ===")
    print(f"创建于: {entry.get('created_at', '-')}")
    for key, label in QUESTIONS:
        val = entry.get(key, "")
        if key == "mood":
            val = str(val) if val is not None else "-"
        print(f"\n【{label}】")
        print(val if val else "(空)")


def cmd_history():
    data = load_data()
    if not data:
        print("暂无回顾记录。")
        return

    print(f"{'周':<28} {'心情':<6}")
    print("-" * 36)
    for e in sorted(data, key=lambda x: x.get("week", "")):
        wk = e.get("week", "")
        try:
            d = datetime.strptime(wk, "%Y-%m-%d").date()
            wk_label = format_week(d)
        except ValueError:
            wk_label = wk
        mood = e.get("mood")
        mood_str = str(mood) if mood is not None else "-"
        print(f"{wk_label:<28} {mood_str:<6}")


def cmd_trend():
    data = load_data()
    today = date.today()
    weeks = []
    for i in range(11, -1, -1):
        wk = week_key(today - timedelta(weeks=i))
        weeks.append(wk.isoformat())

    mood_map = {e.get("week"): e.get("mood") for e in data}

    values = []
    labels = []
    for wk in weeks:
        values.append(mood_map.get(wk))
        labels.append(wk[5:])  # MM-DD

    width = len(values)
    min_v = 1
    max_v = 5

    print("心情评分趋势 (最近 12 周)")
    print("  y 轴: 1-5, x 轴: 周(周一), - 表示无数据")
    print()

    for row in range(max_v, min_v - 1, -1):
        line = f"{row} |"
        for v in values:
            if v == row:
                line += " * "
            elif v is not None and v > row:
                line += " | "
            else:
                line += "   "
        print(line)
    print("   +" + "---" * width)

    footer = "    "
    for v in values:
        if v is None:
            footer += " - "
        else:
            footer += "   "
    print(footer)

    label_line = "    "
    for lbl in labels:
        label_line += lbl + " "
    print(label_line)


USAGE = """用法:
  python weekly.py new                开始一次新的引导式回顾
  python weekly.py show [日期]         查看某周的回顾(默认上周,日期格式 YYYY-MM-DD)
  python weekly.py history            列出所有回顾和心情评分
  python weekly.py trend              显示最近 12 周心情评分 ASCII 折线图
"""


def main():
    if len(sys.argv) < 2:
        print(USAGE)
        sys.exit(0)

    cmd = sys.argv[1].lower()
    if cmd == "new":
        cmd_new()
    elif cmd == "show":
        date_str = sys.argv[2] if len(sys.argv) >= 3 else None
        cmd_show(date_str)
    elif cmd == "history":
        cmd_history()
    elif cmd == "trend":
        cmd_trend()
    else:
        print(f"未知命令: {cmd}")
        print(USAGE)
        sys.exit(1)


if __name__ == "__main__":
    main()
