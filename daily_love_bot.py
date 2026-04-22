"""
每日情话机器人
每天17:00提醒用户输入今日事项，润色后发送给霜华
"""

import schedule
import time
import datetime
import json
import os
import glob
import re
import sys
import io
from datetime import date

# Windows 终端 emoji 编码兼容
if hasattr(sys.stdout, 'buffer'):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

# ============== 配置区 ==============
FRIEND_NAME = "霜华"  # 收消息的好友昵称
ASK_HOUR = 17        # 每天几点询问 (24小时制，17 = 下午5点)
# ====================================


def get_today_cc_creations():
    """从 cc-connect 会话记录里提取今天生成的脚本/工具"""
    today = date.today().isoformat()
    session_dir = os.path.expanduser("~/.cc-connect/sessions")
    creations = []

    keywords = ["已创建", "已生成", "已完成", "已写好", "已更新", "脚本", "工具", "函数", "已添加", "已修改"]
    file_pattern = re.compile(r'`([^`]+\.(py|js|ts|sh|bat|json|toml|md|txt|html|css))`')

    for path in glob.glob(os.path.join(session_dir, "*.json")):
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            for session in data.get("sessions", {}).values():
                for msg in session.get("history", []):
                    ts = msg.get("timestamp", "")
                    if not ts.startswith(today):
                        continue
                    if msg.get("role") != "assistant":
                        continue
                    content = msg.get("content", "")
                    files = file_pattern.findall(content)
                    for fname, _ in files:
                        if fname not in creations:
                            creations.append(fname)
                    if not files and any(kw in content for kw in keywords):
                        first_line = content.strip().splitlines()[0][:20]
                        if first_line and first_line not in creations:
                            creations.append(first_line)
        except Exception:
            continue

    return creations


def ask_daily_input():
    """每天17点执行：询问用户今天做了什么"""
    print("\n" + "✨"*25)
    print(f"🗓️  {datetime.datetime.now().strftime('%Y年%m月%d日 %H:%M')}")
    print(f"💬 嘿嘿～告诉我呀，你今天都干了啥？🥰")
    print("(输完直接回车就行啦，按 Ctrl+C 可以退出~)")
    print("✨"*25 + "\n")


def polish_text(raw_text):
    """润色文字"""
    lines = raw_text.strip().split('\n')
    polished = []

    for line in lines:
        line = line.strip()
        if line:
            polished.append(line)

    return ' '.join(polished)


def send_to_weixin(message):
    """打印消息供手动复制（微信推送已由 cc-connect cron 任务接管）"""
    print("\n📋 复制下方消息发给霜华吧～💕")
    print("-" * 40)
    print(message)
    print("-" * 40)
    print("\n💡 提示：每天17:00微信 clawbot 也会主动来问你哦（cron ID: fced3e14）")


def generate_message(raw_text, other_projects=""):
    """生成发送给霜华的消息"""
    polished = polish_text(raw_text)

    # 构建消息内容
    content_parts = []

    if polished:
        content_parts.append(polished)

    if other_projects.strip():
        # 限制在20字左右
        project_summary = other_projects.strip()
        if len(project_summary) > 20:
            project_summary = project_summary[:18] + "..."
        content_parts.append(f"还搞了个：{project_summary}")

    content = "\n".join(content_parts)

    messages = [
        f"💖 霜华，今天又在想你啦 💖\n\n{content}\n\n",
        f"✨ 霜华看过来～ ✨\n\n{content}\n\n",
        f"🌸 亲爱的霜华呀 🌸\n\n{content}\n\n",
    ]

    love_messages = [
        "我今天又是爱你的一天哟 🥰",
        "今天也好爱你呀，嘻嘻 💕",
        "呜呜，又是想你的一天 😭💗",
        "今天也在偷偷爱你呢 🤭",
        "呜呜呜我好爱你呀 💗💗💗",
    ]

    import random
    msg = random.choice(messages)
    love = random.choice(love_messages)

    return msg + love


def job():
    """定时任务主函数"""
    ask_daily_input()

    # 获取用户输入
    try:
        raw_input = input("📝 说说今天都忙啥啦：\n> ")
    except KeyboardInterrupt:
        print("\n\n👋 好啦好啦，下次再说哦～")
        return

    # 自动读取今天用 cc-connect 生成的脚本/工具
    cc_creations = get_today_cc_creations()
    if cc_creations:
        print(f"\n🤖 检测到今天用 Claude 生成了：{', '.join(cc_creations)}")

    try:
        extra = input("💻 还有其他项目/脚本要补充吗？（没有就回车跳过）：\n> ")
    except KeyboardInterrupt:
        print("\n\n👋 好啦好啦，下次再说哦～")
        return

    all_creations = cc_creations + ([extra.strip()] if extra.strip() else [])
    other_projects = "、".join(all_creations) if all_creations else ""

    if not raw_input.strip() and not other_projects.strip():
        print("😢 什么都没写呢，跳过这次啦")
        return

    # 生成消息
    final_message = generate_message(raw_input, other_projects)

    print("\n" + "💌"*25)
    print("📤 即将发送给【霜华】的消息：")
    print("💌"*25)
    print(final_message)
    print("💌"*25)

    # 确认发送
    confirm = input("\n✅ 确定发送吗？(y/n)：").strip().lower()
    if confirm == 'y':
        send_to_weixin(final_message)
    else:
        print("\n😢 那好吧，这次不发啦")


def main():
    """主函数"""
    print("💕"*25)
    print("🌟 每日情话机器人启动啦 🌟")
    print(f"⏰ 每天 {ASK_HOUR}:00 会提醒你输入哦～")
    print(f"💌 消息会发给：【{FRIEND_NAME}】")
    print("💕"*25)
    print("\n按 Ctrl+C 就可以停止程序~\n")

    # 设置每天的定时任务
    schedule.every().day.at(f"{ASK_HOUR:02d}:00").do(job)

    # 保持程序运行
    while True:
        schedule.run_pending()
        time.sleep(60)


if __name__ == "__main__":
    main()
