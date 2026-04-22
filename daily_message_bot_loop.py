#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
每日消息自动发送脚本 - 持续运行版
每天下午5点自动提醒用户输入内容并准备发送给霜华
"""
import io
import sys
import time
import subprocess
from datetime import datetime, timedelta
from pathlib import Path

# 修复 Windows 终端编码问题
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

# ========== 配置区 ==========
FRIEND_NAME = "霜华"
SCHEDULE_HOUR = 17  # 下午5点
SCHEDULE_MINUTE = 0
CHECK_INTERVAL = 60  # 每60秒检查一次
# ============================

MESSAGE_TEMPLATE = """霜华～ 🌸

{content}

{other}

我好喜欢你呀 ❤️"""

OUTPUT_FILE = Path(__file__).parent / "message_to_send.txt"
LAST_RUN_FILE = Path(__file__).parent / "last_run.txt"


def is_time_to_run():
    """检查是否到了运行时间（每天只执行一次）"""
    now = datetime.now()

    # 检查是否接近5点（5:00-5:01）
    if now.hour == SCHEDULE_HOUR and now.minute <= 1:
        # 检查今天是否已经执行过
        try:
            with open(LAST_RUN_FILE, "r") as f:
                last_run = f.read().strip()
            today = now.strftime("%Y-%m-%d")
            if last_run == today:
                return False  # 今天已执行
        except FileNotFoundError:
            pass
        return True
    return False


def mark_run_today():
    """标记今天已执行"""
    with open(LAST_RUN_FILE, "w") as f:
        f.write(datetime.now().strftime("%Y-%m-%d"))


def ask_daily_content():
    """询问用户今天做了什么"""
    print("\n" + "🌟" * 25)
    print("每 日 消 息 时 间 到 啦 ！")
    print("🌟" * 25)
    print(f"现在是 {datetime.now().strftime('%H:%M')} 哦～")
    print("来，跟我说说你今天都干啥啦？")
    print("（直接回车就发默认消息～）")
    print("-" * 50)

    try:
        content = input("今天主要干了啥？> ").strip()
        if not content:
            content = "今天过得普普通通但挺开心的"

        print("-" * 50)
        other = input("还有呢？写代码/做项目/其他事情～（可空格）> ").strip()
        return content, other
    except EOFError:
        return "今天过得普普通通但挺开心的", ""


def polish_content(raw_content, other=""):
    """润色内容"""
    if not raw_content:
        raw_content = "今天过得普普通通但挺开心的"

    if raw_content.startswith("今天"):
        content = f"我{raw_content}"
    else:
        content = f"今天我{raw_content}"

    # 汇总其他事情，控制在20字左右
    other_summary = ""
    if other:
        # 简单处理，多个事情用空格分隔
        parts = other.split()
        if len(parts) > 3:
            other_summary = "另外还做了" + "、".join(parts[:3])
            if len(other_summary) > 20:
                other_summary = other_summary[:17] + "..."
        else:
            other_summary = "另外还做了" + "、".join(parts) if parts else ""

    return content, other_summary


def generate_message(content, other=""):
    """生成最终消息"""
    return MESSAGE_TEMPLATE.format(content=content, other=other)


def copy_to_clipboard(text):
    """复制内容到剪贴板（跨平台）"""
    try:
        if sys.platform == "win32":
            subprocess.run(["powershell", "-Command",
                f"Set-Clipboard -Value '{text.replace(chr(39), chr(39)*2)}'"],
                check=True, capture_output=True, timeout=10)
        elif sys.platform == "darwin":
            subprocess.run(["pbcopy"], input=text.encode(), check=True, timeout=10)
        else:
            subprocess.run(["xclip", "-selection", "clipboard"],
                input=text.encode(), check=True, timeout=10)
        return True
    except Exception as e:
        print(f"哎呀，复制失败了: {e}")
        return False


def run_daily_task():
    """执行每日任务"""
    print("\n" + "🎉" * 20)
    print("开始执行今日份的消息啦～")
    print("🎉" * 20)

    # 1. 获取内容
    raw_content, other = ask_daily_content()

    # 2. 润色
    polished, other_summary = polish_content(raw_content, other)
    print(f"\n✨ 润色一下: {polished}")
    if other_summary:
        print(f"✨ 汇总: {other_summary}")

    # 3. 生成消息
    final_message = generate_message(polished, other_summary)
    print(f"\n📝 生成的消息在这里：\n{'-' * 40}\n{final_message}\n{'-' * 40}")

    # 4. 保存
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(final_message)

    # 5. 复制到剪贴板
    if copy_to_clipboard(final_message):
        print("\n📋 已经帮你复制好啦！")
        print(f"快去微信找 {FRIEND_NAME} 粘贴发送吧～")
    else:
        print("\n📄 复制有点问题，不过消息已经存到文件里了：")
        print(f"   {OUTPUT_FILE}")

    # 6. 标记今天已执行
    mark_run_today()
    print("\n" + "🎊" * 20)
    print("今日份完成！明天见啦～")
    print("🎊" * 20)


def wait_until_tomorrow():
    """等待到明天"""
    now = datetime.now()
    tomorrow = now.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
    wait_seconds = (tomorrow - now).total_seconds()
    next_time = f"{SCHEDULE_HOUR}:{SCHEDULE_MINUTE:02d}"
    print(f"[{now.strftime('%H:%M:%S')}] 这次完成啦，{next_time} 再来找我吧～")
    time.sleep(min(wait_seconds, CHECK_INTERVAL))


def main():
    print("=" * 50)
    print("🌙 每日消息自动发送脚本")
    print(f"⏰ 每天 {SCHEDULE_HOUR}:{SCHEDULE_MINUTE:02d} 准时运行")
    print("=" * 50)
    print(f"[{datetime.now().strftime('%H:%M:%S')}] 嘿嘿，脚本启动成功～")

    while True:
        try:
            if is_time_to_run():
                run_daily_task()
                wait_until_tomorrow()
            else:
                time.sleep(CHECK_INTERVAL)
        except KeyboardInterrupt:
            print("\n\n👋 拜拜～脚本已停止。")
            sys.exit(0)
        except Exception as e:
            print(f"哎呀出错了: {e}")
            time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    main()