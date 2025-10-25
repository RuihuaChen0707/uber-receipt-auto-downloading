#!/usr/bin/env python3
"""
Uber收据自动导出工具 - 163邮箱专用
自动登录163邮箱，搜索Uber邮件，并将HTML内容转换为PDF和PNG文件

作者: Ruihua Chen
版本: 1.0.0
更新时间: 2025-10-23
"""

import os
import re
import email
from email.header import decode_header
from datetime import datetime
from dotenv import load_dotenv
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright
from imapclient import IMAPClient

# 加载环境变量
load_dotenv()

# 配置参数
EMAIL_USER = os.getenv('EMAIL_USER')
EMAIL_PASS = os.getenv('EMAIL_PASS')
IMAP_SERVER = 'imap.163.com'
IMAP_PORT = 993

# 搜索日期范围 (注意：IMAP的BEFORE不包含当天，所以结束日期要+1天)
START_DATE = '01-Aug-2025'
END_DATE = '01-Nov-2025'  # 搜索到10月31日

def decode_mime_words(s):
    """解码MIME编码的文本"""
    if s is None:
        return ""
    decoded = decode_header(s)
    result = ""
    for part, encoding in decoded:
        if isinstance(part, bytes):
            try:
                result += part.decode(encoding or 'utf-8', errors='ignore')
            except:
                result += part.decode('utf-8', errors='ignore')
        else:
            result += part
    return result

def extract_trip_date_from_html(html_content):
    """从HTML内容中提取行程日期"""
    try:
        soup = BeautifulSoup(html_content, 'html.parser')

        # 查找包含日期的文本
        # 根据Uber邮件的格式，日期通常在"付款"标题下方
        date_patterns = [
            r'(\d{4}[/-]\d{1,2}[/-]\d{1,2})\s+(\d{1,2}:\d{2})',
            r'(\d{1,2}[/-]\d{1,2}[/-]\d{4})\s+(\d{1,2}:\d{2})',
            r'(\d{4})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日',
            r'(\d{4})-(\d{1,2})-(\d{1,2})',
            r'(\d{1,2})/(\d{1,2})/(\d{4})',
        ]

        # 在整个HTML文本中搜索日期模式
        text_content = soup.get_text()

        for pattern in date_patterns:
            matches = re.findall(pattern, text_content)
            if matches:
                match = matches[0]
                if len(match) == 2:  # YYYY/MM/DD HH:MM 格式
                    date_part, time_part = match
                    # 标准化日期格式
                    date_part = date_part.replace('/', '-')
                    time_part = time_part.replace(':', '-')
                    return f"{date_part}_{time_part}"
                elif len(match) == 3:  # YYYY年MM月DD日 格式
                    year, month, day = match
                    return f"{year}-{month.zfill(2)}-{day.zfill(2)}"

        # 如果找不到具体日期，尝试查找邮件日期
        return None

    except Exception as e:
        print(f"提取日期时出错: {e}")
        return None

def clean_filename(filename):
    """清理文件名，移除不安全字符"""
    # 移除或替换不安全的字符
    filename = re.sub(r'[<>:"/\\|?*]', '', filename)
    filename = filename.replace(' ', '_')
    return filename[:100]  # 限制文件名长度

def search_uber_emails(server):
    """搜索Uber邮件 - 智能搜索方法"""
    print("正在搜索Uber邮件...")

    # 方法1: 直接搜索noreply@uber.com
    uber_emails = server.search(['FROM', 'noreply@uber.com', 'SINCE', START_DATE, 'BEFORE', END_DATE])

    if len(uber_emails) == 0:
        print("直接搜索未找到Uber邮件，尝试智能搜索...")

        # 方法2: 搜索最新邮件中的Uber内容
        all_messages = server.search(['SINCE', START_DATE, 'BEFORE', END_DATE])
        print(f"在{len(all_messages)}封邮件中搜索Uber相关内容...")

        uber_candidates = []

        # 检查最新200封邮件
        recent_messages = all_messages[-200:] if len(all_messages) > 200 else all_messages

        for msg_id in recent_messages:
            try:
                msg_data = server.fetch([msg_id], ['ENVELOPE'])
                if msg_id not in msg_data:
                    continue

                envelope = msg_data[msg_id][b'ENVELOPE']

                # 检查发件人
                sender = '未知'
                if envelope.from_ and len(envelope.from_) > 0:
                    addr = envelope.from_[0]
                    if addr.mailbox and addr.host:
                        mailbox = addr.mailbox.decode('utf-8', errors='replace') if isinstance(addr.mailbox, bytes) else addr.mailbox
                        host = addr.host.decode('utf-8', errors='replace') if isinstance(addr.host, bytes) else addr.host
                        sender = f"{mailbox}@{host}"

                # 检查主题
                subject = decode_mime_words(envelope.subject) if envelope.subject else ''

                # Uber相关检测
                is_uber = ('uber' in sender.lower() or
                          any(keyword in subject.lower() for keyword in ['uber', '优步', 'personal', '行程']))

                if is_uber:
                    uber_candidates.append(msg_id)

            except Exception as e:
                continue

        uber_emails = uber_candidates

    return uber_emails

def main():
    print("Uber收据导出工具启动...")
    print(f"搜索日期范围: {START_DATE} 到 {END_DATE}")
    print(f"目标邮箱: {EMAIL_USER[:3]}***@{EMAIL_USER.split('@')[1] if EMAIL_USER else '163.com'}")

    # 检查环境变量
    if not EMAIL_USER or not EMAIL_PASS:
        print("❌ 错误: 请在.env文件中配置邮箱地址和授权码")
        print("请参考 README.md 进行配置")
        return

    # 确保输出目录存在
    os.makedirs('output/pdfs', exist_ok=True)
    os.makedirs('output/pngs', exist_ok=True)

    # 连接到邮箱
    try:
        print("正在连接到163邮箱...")
        server = IMAPClient(IMAP_SERVER, ssl=True, port=IMAP_PORT)
        print("连接成功!")

        # 登录邮箱
        print(f"正在登录邮箱 {EMAIL_USER[:3]}***...")
        server.login(EMAIL_USER, EMAIL_PASS)
        print("邮箱登录成功！")

        # 发送ID命令 - 关键步骤：必须在login之后，select之前
        print("发送客户端身份信息...")
        id_response = server.id_({
            "name": "UberReceiptExporter",
            "version": "1.0.0",
            "vendor": "CustomScript",
            "contact": EMAIL_USER
        })
        print("ID命令发送成功!")

        # 选择收件箱
        print("选择收件箱...")
        messages_count = server.select_folder('INBOX')
        print(f"成功选择收件箱! 邮件数量: {messages_count[b'EXISTS']}")

        # 搜索Uber邮件
        email_ids = search_uber_emails(server)
        print(f"找到 {len(email_ids)} 封符合条件的Uber邮件")

        if not email_ids:
            print("没有找到符合条件的邮件")
            print("可能的原因:")
            print("1. 指定日期范围内没有Uber邮件")
            print("2. Uber邮件可能被移动到其他文件夹")
            print("3. 邮件主题或发件人格式发生变化")
            return

        # 使用Playwright处理邮件
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)

            try:
                success_count = 0
                failed_emails = []

                for i, email_id in enumerate(email_ids, 1):
                    print(f"正在处理第 {i}/{len(email_ids)} 封邮件...")

                    try:
                        # 获取邮件内容
                        msg_data = server.fetch([email_id], ['RFC822', 'ENVELOPE'])

                        if email_id not in msg_data:
                            print(f"获取邮件 {email_id} 失败")
                            failed_emails.append(email_id)
                            continue

                        # 获取邮件基本信息
                        envelope = msg_data[email_id][b'ENVELOPE']
                        date = envelope.date if hasattr(envelope, 'date') else '未知日期'

                        print(f"邮件日期: {date}")

                        # 解析邮件内容
                        msg = email.message_from_bytes(msg_data[email_id][b'RFC822'])

                        # 提取HTML内容
                        html_content = None
                        if msg.is_multipart():
                            for part in msg.walk():
                                if part.get_content_type() == 'text/html':
                                    try:
                                        html_content = part.get_payload(decode=True).decode('utf-8', errors='ignore')
                                        break
                                    except:
                                        continue
                        else:
                            if msg.get_content_type() == 'text/html':
                                try:
                                    html_content = msg.get_payload(decode=True).decode('utf-8', errors='ignore')
                                except:
                                    pass

                        if not html_content:
                            print(f"邮件 {email_id} 没有HTML内容，跳过")
                            failed_emails.append(email_id)
                            continue

                        # 提取行程日期作为文件名
                        trip_date = extract_trip_date_from_html(html_content)

                        if trip_date:
                            filename = clean_filename(f"Uber_收据_{trip_date}")
                        else:
                            # 使用邮件ID作为备用文件名
                            if date and hasattr(date, 'strftime'):
                                date_str = date.strftime('%Y-%m-%d')
                            else:
                                date_str = "unknown"
                            filename = f"Uber_收据_{date_str}_{email_id}"

                        print(f"生成文件名: {filename}")

                        # 创建浏览器页面
                        page = browser.new_page()

                        try:
                            # 设置HTML内容
                            page.set_content(html_content)

                            # 等待页面加载完成
                            page.wait_for_load_state('networkidle')

                            # 生成PDF
                            pdf_path = f"output/pdfs/{filename}.pdf"
                            page.pdf(
                                path=pdf_path,
                                format='A4',
                                print_background=True,
                                margin={'top': '1cm', 'right': '1cm', 'bottom': '1cm', 'left': '1cm'}
                            )

                            # 生成PNG截图
                            png_path = f"output/pngs/{filename}.png"
                            page.screenshot(
                                path=png_path,
                                full_page=True
                            )

                            print(f"✅ 成功保存: {filename}.pdf 和 {filename}.png")
                            success_count += 1

                        except Exception as e:
                            print(f"生成文件时出错: {e}")
                            failed_emails.append(email_id)
                        finally:
                            page.close()

                    except Exception as e:
                        print(f"处理邮件 {email_id} 时出错: {e}")
                        failed_emails.append(email_id)

                print(f"\n{'='*50}")
                print(f"导出完成!")
                print(f"✅ 成功导出: {success_count}/{len(email_ids)} 封邮件")

                if failed_emails:
                    print(f"❌ 失败的邮件: {len(failed_emails)} 封")
                    print(f"失败邮件ID: {failed_emails}")

            finally:
                browser.close()

    except Exception as e:
        print(f"程序执行出错: {e}")
        print("请检查:")
        print("1. 邮箱地址和授权码是否正确")
        print("2. 网络连接是否正常")
        print("3. 163邮箱IMAP服务是否已开启")
    finally:
        # 关闭邮箱连接
        try:
            server.logout()
            print("邮箱连接已关闭")
        except:
            pass

    print("所有邮件处理完成！")
    print(f"PDF文件保存在: output/pdfs/")
    print(f"PNG文件保存在: output/pngs/")

if __name__ == "__main__":
    main()