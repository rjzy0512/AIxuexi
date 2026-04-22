#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
微信机器人 - 每日5点向霜华发送日报
"""

import itchat
import time
import os
import sys
from datetime import datetime

FRIEND_NAME = "霜华"
TARGET_HOUR = 17
TARGET_MINUTE = 0

LOVE_MESSAGES = [
    "霜华～我好喜欢你呀！💕",
    "呜呜呜，真的好喜欢你！🥰",
    "I love you so much, Shuanghua! 💖",
    "Je t'aime tellement! 💝",
    "最爱霜华啦！💗",
]

def is_time_to_send():
    now = datetime.now()
    return now.hour == TARGET_HOUR and now.minute == TARGET_MINUTE

def was_already_executed_today():
    today_file = f"last_run_{datetime.now().strftime('%Y%m%d')}.txt"
    return os.path.exists(today_file)

def mark_executed_today():
    today_file = f"last_run_{datetime.now().strftime('%Y%m%d')}.txt"
    with open(today_file, 'w') as f:
        f.write(datetime.now().strftime('%Y-%m-%d %H:%M:%S'))

def clean_old_mark_files():
    try:
        for f in os.listdir('.'):
            if f.startswith('last_run_') and f.endswith('.txt'):
                date_str = f.replace('last_run_', '').replace('.txt', '')
                try:
                    file_date = datetime.strptime(date_str, '%Y%m%d')
                    if (datetime.now() - file_date).days > 7:
                        os.remove(f)
                except:
                    pass
    except:
        pass

def polish_content(content):
    """润色日报内容 - 口语化+emoji"""
    lines = content.strip().split('\n')
    polished = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        # 口语化润色
        if '花了' in line or '买了' in line or '弄了' in line:
            line = line + ' 😂'
        elif any(word in line for word in ['开心', '高兴', '快乐', '爽']):
            line = line + ' 🎉'
        elif any(word in line for word in ['累', '辛苦', '忙']):
            line = line + ' 😫'
        elif any(word in line for word in ['新', '第一次', '首次']):
            line = line + ' ✨'
        # 首字母大写
        if not line.startswith(('1', '2', '3', '4', '5', '6', '7', '8', '9', '0', '-', '*', '。', '：')):
            line = line[0].upper() + line[1:] if line else line
        polished.append(line)
    return '\n'.join(polished)

def send_to_shuanghua(itchat_instance, friend_username):
    for msg in LOVE_MESSAGES:
        itchat_instance.send(msg, toUserName=friend_username)
        time.sleep(0.5)

def job(content):
    print("=" * 50)
    print(f"开始执行每日任务 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 50)

    if was_already_executed_today():
        print("今日已执行过，跳过")
        return

    print("正在登录微信...")
    try:
        itchat.auto_login(hotReload=True)
        print("登录成功！")
    except Exception as e:
        print(f"登录失败: {e}")
        return

    friends = itchat.search_friends(name=FRIEND_NAME)
    if not friends:
        print(f"未找到好友: {FRIEND_NAME}")
        itchat.logout()
        return

    friend = friends[0]
    print(f"找到好友: {friend['NickName']}")

    if not content:
        print("没有输入内容，跳过发送")
        itchat.logout()
        return

    polished = polish_content(content)
    print(f"润色后的内容:\n{polished}")

    timestamp = datetime.now().strftime("%Y年%m月%d日")
    full_message = f"📅 {timestamp} 日报\n\n{polished}"

    timestamp = datetime.now().strftime("%Y年%m月%d日")
    full_message = f"{timestamp} 日报\n\n{polished}"

    print("正在发送给霜华...")
    try:
        itchat.send(full_message, toUserName=friend['UserName'])
        time.sleep(1)
        send_to_shuanghua(itchat, friend['UserName'])
        print("发送完成！")
        mark_executed_today()
    except Exception as e:
        print(f"发送失败: {e}")

    itchat.logout()

def run_scheduler():
    print("=" * 50)
    print("  微信机器人 - 每日5点发送给霜华")
    print("=" * 50)
    print(f"目标时间: 每天下午{TARGET_HOUR}:{TARGET_MINUTE:02d}")
    print("程序将持续运行，按 Ctrl+C 退出")
    print("=" * 50)

    clean_old_mark_files()
    last_check = datetime.now()

    while True:
        try:
            now = datetime.now()
            if now.minute != last_check.minute:
                last_check = now
                clean_old_mark_files()

            if is_time_to_send() and not was_already_executed_today():
                print("检测到5点整，开始执行任务...")

            time.sleep(60)
        except KeyboardInterrupt:
            print("\n程序已退出")
            break
        except Exception as e:
            print(f"主循环出错: {e}")
            time.sleep(60)

if __name__ == "__main__":
    if len(sys.argv) > 1:
        content = sys.argv[1]
        if os.path.isfile(content):
            with open(content, 'r', encoding='utf-8') as f:
                content = f.read()
        job(content)
    else:
        run_scheduler()