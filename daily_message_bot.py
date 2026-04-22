#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
每日消息自动发送脚本
每天下午5点提醒用户输入当日内容，润色后准备发送给霜华
"""
import io
import sys
import subprocess
from datetime import datetime
from pathlib import Path

# 修复 Windows 终端编码问题
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

# ========== 配置区 ==========
YOUR_NAME = "我"
FRIEND_NAME = "霜华"
SCHEDULE_HOUR = 17  # 下午5点
MESSAGE_TEMPLATE = """亲爱的霜华，今天我想和你分享我的一天：

{content}

霜华，我爱你。❤️"""

CONTENT_FILE = Path(__file__).parent / "daily_content.txt"
OUTPUT_FILE = Path(__file__).parent / "message_to_send.txt"
# ============================

def ask_daily_content():
    """获取用户今天做了什么"""
    today = datetime.now().strftime("%Y年%m月%d日")

    # 支持命令行参数传入内容
    if len(sys.argv) > 1:
        return " ".join(sys.argv[1:])

    print(f"\n{today}")
    print("告诉我，你今天都干了什么？(输入后按回车)")
    print("-" * 40)
    content = input("> ")
    return content.strip()

def polish_content(raw_content):
    """润色内容"""
    if not raw_content:
        return "今天过得平淡但充实"

    # 简单润色
    if raw_content.startswith("今天"):
        polished = f"我{raw_content}"
    else:
        polished = f"今天我{raw_content}"
    return polished

def generate_message(content):
    """生成最终消息"""
    return MESSAGE_TEMPLATE.format(content=content)

def copy_to_clipboard(text):
    """复制内容到剪贴板（跨平台）"""
    try:
        if sys.platform == "win32":
            subprocess.run(["powershell", "-Command",
                f"Set-Clipboard -Value '{text.replace(chr(39), chr(39)*2)}'"],
                check=True, capture_output=True)
        elif sys.platform == "darwin":
            subprocess.run(["pbcopy"], input=text.encode(), check=True)
        else:
            subprocess.run(["xclip", "-selection", "clipboard"],
                input=text.encode(), check=True)
        return True
    except Exception as e:
        print(f"复制到剪贴板失败: {e}")
        return False

def main():
    print("=" * 40)
    print("每日消息生成器")
    print(f"当前时间: {datetime.now().strftime('%H:%M')}")
    print("=" * 40)

    # 1. 获取今日内容
    raw_content = ask_daily_content()

    # 2. 保存原始内容
    with open(CONTENT_FILE, "a", encoding="utf-8") as f:
        f.write(f"\n{datetime.now().date()}: {raw_content}\n")

    # 3. 润色内容
    polished = polish_content(raw_content)
    print(f"\n润色后: {polished}")

    # 4. 生成最终消息
    final_message = generate_message(polished)
    print(f"\n最终消息:\n{'-' * 40}\n{final_message}\n{'-' * 40}")

    # 5. 保存到文件
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(final_message)
    print(f"消息已保存到: {OUTPUT_FILE}")

    # 6. 复制到剪贴板
    if copy_to_clipboard(final_message):
        print("消息已复制到剪贴板！")
        print("\n现在打开微信，找到霜华，粘贴发送即可！")

if __name__ == "__main__":
    main()