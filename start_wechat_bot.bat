@echo off
title 微信机器人 - 每日5点发送给霜华
cd /d D:\aiCC
echo ======================================
echo   微信机器人 - 每日5点发送给霜华
echo ======================================
echo.
echo 程序将持续运行，每天下午5点自动执行
echo 按 Ctrl+C 可以退出程序
echo.
python wechat_daily_bot.py
pause