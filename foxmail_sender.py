# -*- coding: utf-8 -*-
"""
Foxmail 自动化发送邮件脚本
功能：从Excel读取客户邮箱信息，匹配对应文件夹的附件，发送邮件

两种发送方式：
1. SMTP直接发送 - 推荐，需要配置SMTP服务器
2. 通过Foxmail打开新邮件窗口 - 使用mailto协议

使用方法：
    python foxmail_sender.py
"""

import os
import re
import sys
import subprocess
import time
import pandas as pd
from pathlib import Path
import webbrowser
import urllib.parse
import smtplib
import imaplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from pypinyin import lazy_pinyin

# 设置输出编码
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

def name_to_email(name):
    """将中文姓名转换为拼音邮箱格式
    例如：李岩冰 -> yanbing.li@bangcle.com (名.姓@bangcle.com)
    """
    if not name or pd.isna(name):
        return None

    name = str(name).strip()

    # 如果已经是邮箱格式，直接返回
    if '@' in name:
        # 提取邮箱地址
        emails = parse_emails(name)
        return emails[0] if emails else None

    # 转换为拼音
    pinyin_list = lazy_pinyin(name)

    # 分离姓和名 - 姓在前，名在后
    if len(pinyin_list) >= 2:
        surname = pinyin_list[0]  # 姓（第一个）
        given_name = ''.join(pinyin_list[1:])  # 名（后面所有）
        # 格式：名.姓@bangcle.com (yanbing.li)
        email = f"{given_name}.{surname}@bangcle.com"
    else:
        # 只有一个字
        email = f"{pinyin_list[0]}@bangcle.com"

    return email

# ==================== 配置区域 ====================
# Excel文件路径
EXCEL_FILE = r"Z:\工作\4月\sh\4月15日31\4月15日31\2026年4月渠道监测报告排期.xlsx"
# 附件文件夹
ATTACHMENT_FOLDER = r"Z:\工作\4月\sh\4月15日31\4月15日31"

# SMTP配置（如果使用SMTP发送方式）
SMTP_SERVER = "smtp.qiye.163.com"  # 替换为你的SMTP服务器
SMTP_PORT = 465  # 端口号
SMTP_USER = "jiance@bangcle.com"  # 你的邮箱
SMTP_PASSWORD = "Jan@1234"  # 你的密码或授权码
FROM_EMAIL = "jiance@bangcle.com"  # 发件人邮箱

# 发送方式: "smtp" 或 "foxmail"
SEND_METHOD = "smtp"

# SMTP发送选项: True=保存到草稿箱, False=直接发送
SAVE_TO_DRAFT = True  # True=保存到草稿箱, False=直接发送

# 是否仅预览模式（不实际发送）
PREVIEW_MODE = False  # 建议先用True测试

def parse_emails(email_str):
    """解析邮箱字符串，返回邮箱列表"""
    if pd.isna(email_str) or not email_str:
        return []

    # 替换各种分隔符为空格
    email_str = str(email_str)
    email_str = email_str.replace('，', ' ').replace('；', ' ').replace('；', ' ').replace(',', ' ').replace(';', ' ')

    # 提取邮箱地址
    email_pattern = r'[\w\.-]+@[\w\.-]+\.\w+'
    emails = re.findall(email_pattern, email_str)

    # 清理邮箱
    valid_emails = []
    for e in emails:
        e = e.strip()
        # 排除一些无效格式
        if '@' in e and '.' in e.split('@')[1]:
            # 移除括号等
            e = re.sub(r'[（）()]', '', e)
            if e and e not in valid_emails:
                valid_emails.append(e)

    return valid_emails

def get_customer_info():
    """从Excel读取客户信息（按监测应用维度）"""
    xl = pd.ExcelFile(EXCEL_FILE)
    df = pd.read_excel(xl, sheet_name='渠道监测报告对接人信息')

    # 特殊处理：国泰君安需要按监测应用维度区分
    # 其他客户按客户名称去重
    customers = {}
    guotai_guotai = {}  # 国泰君安按邮箱分组

    for i, row in df.iterrows():
        customer = row.get('Unnamed: 0', '')
        if pd.isna(customer) or not str(customer).strip():
            continue

        customer = str(customer).strip()
        email = row.get('接收人邮箱', '')
        sales = row.get('销售接收人', '')
        pm = row.get('项目经理接收人', '')
        app = row.get('监测应用', '')  # 监测应用

        emails = parse_emails(email)

        if not emails:
            continue

        # 国泰君安特殊处理：按邮箱分组，相同邮箱的应用合并发送
        if '国泰君安' in customer:
            email_key = tuple(sorted(emails))  # 用邮箱作为key
            if email_key not in guotai_guotai:
                guotai_guotai[email_key] = {
                    'customer': customer,
                    'apps': [],  # 合并多个监测应用
                    'emails': emails,
                    'sales': str(sales) if pd.notna(sales) else '',
                    'pm': str(pm) if pd.notna(pm) else ''
                }
            if app:
                guotai_guotai[email_key]['apps'].append(app)
        else:
            # 其他客户按客户名称去重
            if customer not in customers:
                customers[customer] = {
                    'customer': customer,
                    'app': '',
                    'emails': emails,
                    'sales': str(sales) if pd.notna(sales) else '',
                    'pm': str(pm) if pd.notna(pm) else ''
                }

    # 将国泰君安的记录加入（按邮箱分组的）
    for key, info in guotai_guotai.items():
        # 用客户名+邮箱作为key
        customers[f"{info['customer']}|{','.join(info['emails'])}"] = info

    return customers

def find_attachments(customer_name, app_name=''):
    """查找客户对应的附件文件夹"""
    # 检查是否是国泰君安特殊处理格式
    if '|' in customer_name and '国泰君安' in customer_name:
        # 格式：客户名|邮箱
        parts = customer_name.split('|')
        customer_name = parts[0]

    # 如果有监测应用，针对国泰君安进行精确匹配
    if app_name and '国泰君安' in customer_name:
        # 在国泰君安文件夹下匹配包含监测应用名称的PDF
        customer_path = os.path.join(ATTACHMENT_FOLDER, customer_name)
        if os.path.exists(customer_path) and os.path.isdir(customer_path):
            pdf_files = []
            for f in os.listdir(customer_path):
                if f.endswith('.pdf') and app_name in f:
                    pdf_files.append(os.path.join(customer_path, f))
            return pdf_files

    # 原有的匹配逻辑
    customer_path = os.path.join(ATTACHMENT_FOLDER, customer_name)

    if os.path.exists(customer_path) and os.path.isdir(customer_path):
        # 查找PDF文件
        pdf_files = []
        for f in os.listdir(customer_path):
            if f.endswith('.pdf'):
                pdf_files.append(os.path.join(customer_path, f))
        return pdf_files

    # 如果没有文件夹，尝试精确匹配客户名称
    # 从客户名称提取关键词
    keywords = []
    # 移除常见后缀
    name_simple = customer_name.replace('股份有限公司', '').replace('有限公司', '').replace('银行', '').replace('证券', '').replace('（自贡银行）', '')

    # 添加完整名称作为关键词
    keywords.append(customer_name)
    keywords.append(name_simple)

    # 如果包含特定关键词也加入
    if '银行' in customer_name:
        keywords.append(customer_name.replace('银行股份有限公司', '银行'))
        keywords.append(customer_name.replace('股份有限公司', ''))

    # 查找匹配的文件
    matches = []
    for f in os.listdir(ATTACHMENT_FOLDER):
        if f.endswith('.pdf') and '渠道监测报告' in f:
            # 检查文件名是否包含客户名称关键词
            for kw in keywords:
                if kw and len(kw) >= 2 and kw in f and f not in matches:
                    matches.append(os.path.join(ATTACHMENT_FOLDER, f))
                    break

    return matches

def send_email_via_foxmail_mailto(to_emails, cc_emails, subject, body, attachments):
    """通过Foxmail的mailto协议打开新邮件窗口"""
    try:
        # 构建邮件链接
        mailto_params = {
            'to': ','.join(to_emails),
            'subject': subject,
            'body': body
        }
        # 如果有抄送人，添加到CC
        if cc_emails:
            mailto_params['cc'] = ','.join(cc_emails)

        mailto_url = f"mailto:{urllib.parse.urlencode(mailto_params, doseq=True)}"

        # 打开默认邮件客户端
        webbrowser.open(mailto_url)

        return True, "邮件窗口已打开，请在Foxmail中手动添加附件并发送"
    except Exception as e:
        return False, str(e)

def send_email_via_smtp(to_emails, cc_emails, subject, body, attachments, save_to_draft=False):
    """通过SMTP服务器发送邮件或保存到草稿箱"""
    try:
        # 创建邮件对象
        msg = MIMEMultipart()
        msg['From'] = FROM_EMAIL
        msg['To'] = ', '.join(to_emails)
        if cc_emails:
            msg['CC'] = ', '.join(cc_emails)
        msg['Subject'] = subject

        # 添加正文
        msg.attach(MIMEText(body, 'plain', 'utf-8'))

        # 添加附件
        for att_path in attachments:
            if os.path.exists(att_path):
                with open(att_path, 'rb') as f:
                    part = MIMEBase('application', 'octet-stream')
                    part.set_payload(f.read())
                encoders.encode_base64(part)
                filename = os.path.basename(att_path)
                part.add_header('Content-Disposition', f'attachment; filename={filename}')
                msg.attach(part)

        if save_to_draft:
            # 保存到草稿箱
            # IMAP服务器配置
            IMAP_SERVER = "imap.qiye.163.com"
            IMAP_PORT = 993
            # 163企业邮箱的草稿箱IMAP名称
            DRAFT_FOLDER = "&XfJT0ZAB-"

            # 连接IMAP服务器
            mail = imaplib.IMAP4_SSL(IMAP_SERVER, IMAP_PORT)
            mail.login(SMTP_USER, SMTP_PASSWORD)
            mail.select(DRAFT_FOLDER)

            # 将邮件保存为草稿
            msg_str = msg.as_string()
            mail.append(DRAFT_FOLDER, None, None, msg_str.encode('utf-8'))
            mail.logout()

            return True, "已保存到草稿箱"
        else:
            # 直接发送
            server = smtplib.SMTP_SSL(SMTP_SERVER, SMTP_PORT)
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.sendmail(FROM_EMAIL, to_emails + cc_emails, msg.as_string())
            server.quit()

            return True, ""
    except Exception as e:
        return False, str(e)

def main():
    """主函数"""
    print("=" * 60)
    print("Foxmail 自动化邮件发送工具")
    print("=" * 60)
    print(f"发送方式: {SEND_METHOD}")
    print("-" * 60)

    # 读取客户信息
    print("\n[1/4] 读取客户信息...")
    customers = get_customer_info()
    print(f"共读取到 {len(customers)} 个客户")

    # 分类客户
    print("\n[2/4] 匹配附件...")
    print("-" * 60)

    matched_customers = []  # 有附件的客户
    unmatched_customers = []  # 无附件的客户

    for customer, info in customers.items():
        # 国泰君安特殊处理：根据apps列表匹配多个PDF
        apps = info.get('apps', [])
        if apps and '国泰君安' in customer:
            # 匹配国泰君安文件夹下包含这些应用名称的PDF
            customer_path = os.path.join(ATTACHMENT_FOLDER, info['customer'])
            attachments = []
            if os.path.exists(customer_path) and os.path.isdir(customer_path):
                for app in apps:
                    # 精确匹配：文件名包含应用名称
                    # 例如：应用"国泰君安资管" 对应 PDF "国泰海通资管"
                    # 应用"国泰君安期货" 对应 PDF "国泰君安期货"
                    app_mappings = {
                        '国泰君安资管': '国泰海通资管',
                        '国泰君安期货': '国泰君安期货',
                        '国泰君安期货': '国泰君安期货'
                    }
                    search_name = app_mappings.get(app, app.replace('国泰君安', '国泰海通'))

                    for f in os.listdir(customer_path):
                        if f.endswith('.pdf') and search_name in f:
                            attachments.append(os.path.join(customer_path, f))
                            break
        else:
            app_name = info.get('app', '')
            attachments = find_attachments(customer, app_name)

        if attachments:
            matched_customers.append((customer, info, attachments))
        else:
            unmatched_customers.append((customer, info))

    print(f"有附件可发送: {len(matched_customers)} 个客户")
    print(f"无附件跳过: {len(unmatched_customers)} 个客户")

    # 显示有附件的客户列表
    print("\n" + "=" * 60)
    print(f">>> 已匹配到附件的客户 ({len(matched_customers)}个):")
    print("=" * 60)
    for i, (name, info, atts) in enumerate(matched_customers, 1):
        pdf_names = [os.path.basename(a) for a in atts]
        # 如果有监测应用（国泰君安），显示合并的应用名称
        apps = info.get('apps', [])
        if apps:
            display_name = f"{info['customer']} ({', '.join(apps)})"
        else:
            display_name = name

        print(f"\n{i}. {display_name}")
        print(f"   收件人: {', '.join(info['emails'][:2])}...")

        # 销售：如果是人名，转换为邮箱
        if info['sales']:
            sales_email = name_to_email(info['sales'])
            if sales_email:
                print(f"   销售: {sales_email}")
            else:
                print(f"   销售: {info['sales']}")

        # 项目经理：解析邮箱或转换人名
        if info['pm']:
            pm_emails = parse_emails(info['pm'])
            if pm_emails:
                print(f"   项目经理(抄送): {', '.join(pm_emails[:2])}")
            else:
                # 尝试转换为人名邮箱
                pm_email = name_to_email(info['pm'])
                if pm_email:
                    print(f"   项目经理(抄送): {pm_email}")

        print(f"   附件({len(atts)}个): {', '.join(pdf_names[:3])}")
        if len(atts) > 3:
            print(f"            ... 还有{len(atts)-3}个")

    # 显示无附件的客户（只显示前20个）
    print("\n" + "=" * 60)
    print(f">>> 无附件的客户 ({len(unmatched_customers)}个):")
    print("=" * 60)
    for i, (name, info) in enumerate(unmatched_customers[:20], 1):
        print(f"{i}. {name} - {', '.join(info['emails'][:2])}...")
    if len(unmatched_customers) > 20:
        print(f"... 还有 {len(unmatched_customers) - 20} 个客户无附件")
    print()

    # 预览模式
    if PREVIEW_MODE:
        print("[3/4] 预览模式 - 不实际发送邮件")
        print("-" * 60)
        print("前5封邮件内容预览：\n")

        for idx, (customer, info, atts) in enumerate(matched_customers[:5]):
            # 国泰君安特殊显示
            apps = info.get('apps', [])
            if apps:
                subject = f"梆梆安全渠道监测报告-{info['customer']}({', '.join(apps)})"
            else:
                subject = f"梆梆安全渠道监测报告-{customer}"

            body = """亲爱的梆梆客户您好：

本月在互联网上未发现您的应用存在盗版、仿冒情况，说明您在移动应用防护方面做得不错。恭喜您，继续加油哦!

附件是本月渠道监测报告，请您注意查收，如有问题请与梆梆安全客服中心联系，谢谢！审核人：白雨童"""

            print(f"--- 邮件 {idx+1} ---")
            print(f"收件人: {', '.join(info['emails'])}")

            # 抄送处理：优先使用项目经理邮箱，如果没有则转换人名
            cc_list = []
            pm_emails = parse_emails(info['pm'])
            if pm_emails:
                cc_list = pm_emails
            else:
                pm_email = name_to_email(info['pm'])
                if pm_email:
                    cc_list = [pm_email]

            if cc_list:
                print(f"抄送: {', '.join(cc_list)}")
            print(f"主题: {subject}")
            print(f"正文: {body.strip()}")
            print(f"附件: {len(atts)} 个")
            for a in atts:
                print(f"  - {os.path.basename(a)}")
            print()

        print(f"共 {len(matched_customers)} 封邮件待发送")
        print("\n如需实际发送，请设置 PREVIEW_MODE = False")

    else:
        print("\n[3/4] 开始发送...")
        print("-" * 60)

        success_count = 0
        error_count = 0

        for idx, (customer, info, atts) in enumerate(matched_customers, 1):
            # 构建邮件
            apps = info.get('apps', [])
            if apps:
                subject = f"梆梆安全渠道监测报告-{info['customer']}({', '.join(apps)})"
            else:
                subject = f"梆梆安全渠道监测报告-{customer}"

            body = """亲爱的梆梆客户您好：

本月在互联网上未发现您的应用存在盗版、仿冒情况，说明您在移动应用防护方面做得不错。恭喜您，继续加油哦!

附件是本月渠道监测报告，请您注意查收，如有问题请与梆梆安全客服中心联系，谢谢！审核人：白雨童"""

            # 处理抄送：优先使用项目经理邮箱，如果没有则转换人名
            cc_emails = []
            pm_emails = parse_emails(info['pm'])
            if pm_emails:
                cc_emails = pm_emails
            else:
                pm_email = name_to_email(info['pm'])
                if pm_email:
                    cc_emails = [pm_email]

            # 发送
            if SEND_METHOD == "smtp":
                success, error = send_email_via_smtp(
                    to_emails=info['emails'],
                    cc_emails=cc_emails,
                    subject=subject,
                    body=body,
                    attachments=atts,
                    save_to_draft=SAVE_TO_DRAFT
                )
            else:
                success, error = send_email_via_foxmail_mailto(
                    to_emails=info['emails'],
                    cc_emails=cc_emails,
                    subject=subject,
                    body=body,
                    attachments=atts
                )

            if success:
                print(f"[{idx}/{len(matched_customers)}] ✓ {customer}")
                success_count += 1
            else:
                print(f"[{idx}/{len(matched_customers)}] ✗ {customer}: {error}")
                error_count += 1

            time.sleep(0.5)

    print("\n[4/4] 完成")
    print("=" * 60)
    print(f"有附件可发送: {len(matched_customers)}")
    print(f"无附件跳过: {len(unmatched_customers)}")
    if not PREVIEW_MODE:
        print(f"成功: {success_count}")
        print(f"失败: {error_count}")
    else:
        print("预览模式: True")
        print("修改 PREVIEW_MODE = False 即可实际发送")

if __name__ == "__main__":
    main()