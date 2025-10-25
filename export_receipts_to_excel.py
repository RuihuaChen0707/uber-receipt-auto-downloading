#!/usr/bin/env python3
"""
Uber收据Excel导出工具
将8月、9月、10月的Uber收据整理成Excel文件，包含支付时间、支付金额和图片

作者: Ruihua Chen
版本: 1.0.0
更新时间: 2025-10-25
"""

import os
import re
import pandas as pd
from PIL import Image
from bs4 import BeautifulSoup
import xml.etree.ElementTree as ET
from openpyxl import Workbook
from openpyxl.drawing.image import Image as OpenpyxlImage
from openpyxl.utils import get_column_letter
from openpyxl.styles import Font, Alignment, PatternFill
import zipfile
from datetime import datetime

def extract_receipt_data_from_html(html_content):
    """从HTML内容中提取收据数据"""
    try:
        soup = BeautifulSoup(html_content, 'html.parser')
        text_content = soup.get_text()

        # 提取支付金额 - 查找JOD金额模式
        amount_patterns = [
            r'(\d+\.?\d*)\s*JOD',
            r'JOD\s*(\d+\.?\d*)',
            r'(\d+\.?\d*)\s*ج.د',
            r'ج.د\s*(\d+\.?\d*)',
        ]

        amount = None
        for pattern in amount_patterns:
            matches = re.findall(pattern, text_content)
            if matches:
                # 取第一个匹配的金额
                amount_value = float(matches[0])
                # 检查金额是否合理（通常Uber金额不会太大）
                if 0.1 <= amount_value <= 1000:  # 合理范围检查
                    amount = f"{amount_value:.2f} JOD"
                    break

        # 提取支付时间 - 查找日期时间模式
        time_patterns = [
            r'(\d{1,2}:\d{2})\s*(?:AM|PM|am|pm)',
            r'(\d{1,2}:\d{2})',
            r'(\d{4})-(\d{1,2})-(\d{1,2})\s+(\d{1,2}:\d{2})',
            r'(\d{1,2})/(\d{1,2})/(\d{4})\s+(\d{1,2}:\d{2})',
        ]

        payment_time = None
        for pattern in time_patterns:
            matches = re.findall(pattern, text_content)
            if matches:
                match = matches[0]
                if isinstance(match, tuple):
                    if len(match) == 4:  # YYYY-MM-DD HH:MM
                        year, month, day, time = match
                        payment_time = f"{year}-{month.zfill(2)}-{day.zfill(2)} {time}"
                    elif len(match) == 2:  # MM/DD/YYYY HH:MM
                        month, day, year, time = match
                        payment_time = f"{year}-{month.zfill(2)}-{day.zfill(2)} {time}"
                else:
                    # 只有时间，没有日期
                    time_str = match
                    payment_time = f"{time_str}"
                break

        # 如果没有找到时间，尝试从文本中提取日期
        if not payment_time:
            date_patterns = [
                r'(\d{4})-(\d{1,2})-(\d{1,2})',
                r'(\d{1,2})/(\d{1,2})/(\d{4})',
                r'(\d{1,2})\s*(?:Aug|Sep|Oct)\s*(\d{4})',
            ]
            for pattern in date_patterns:
                matches = re.findall(pattern, text_content)
                if matches:
                    match = matches[0]
                    if isinstance(match, tuple):
                        if len(match) == 3:
                            if len(match[0]) == 4:  # YYYY-MM-DD
                                year, month, day = match
                            else:  # MM/DD/YYYY
                                month, day, year = match
                            payment_time = f"{year}-{month.zfill(2)}-{day.zfill(2)}"
                        break

        return {
            'payment_time': payment_time or '未知时间',
            'amount': amount or '未知金额'
        }

    except Exception as e:
        print(f"解析HTML内容时出错: {e}")
        return {
            'payment_time': '解析失败',
            'amount': '解析失败'
        }

def extract_receipt_data_from_png(png_path):
    """从PNG文件中提取收据数据（备用方法）"""
    try:
        # 这里可以添加OCR功能，目前只返回基本信息
        filename = os.path.basename(png_path)
        # 从文件名中提取日期信息
        date_match = re.search(r'(\d{4}-\d{2}-\d{2})', filename)
        if date_match:
            return {
                'payment_time': date_match.group(1),
                'amount': '需要手动填写'
            }
        else:
            return {
                'payment_time': '未知时间',
                'amount': '需要手动填写'
            }
    except Exception as e:
        print(f"从PNG提取数据时出错: {e}")
        return {
            'payment_time': '解析失败',
            'amount': '解析失败'
        }

def create_excel_with_images(folder_path, month_name, excel_filename):
    """创建包含图片的Excel文件"""
    print(f"正在处理 {month_name} 的收据...")

    # 检查文件夹是否存在
    if not os.path.exists(folder_path):
        print(f"❌ 文件夹不存在: {folder_path}")
        return False

    # 获取所有PNG文件
    png_files = [f for f in os.listdir(folder_path) if f.endswith('.png')]
    png_files.sort()

    if not png_files:
        print(f"❌ 在 {folder_path} 中没有找到PNG文件")
        return False

    print(f"找到 {len(png_files)} 个PNG文件")

    # 创建Excel工作簿
    wb = Workbook()
    ws = wb.active
    ws.title = f"{month_name}收据"

    # 设置列宽
    ws.column_dimensions['A'].width = 20  # 支付时间
    ws.column_dimensions['B'].width = 15  # 支付金额
    ws.column_dimensions['C'].width = 50  # 图片

    # 设置标题行
    headers = ['支付时间', '支付金额', '收据图片']
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = Font(bold=True, size=12)
        cell.fill = PatternFill(start_color="DDDDDD", end_color="DDDDDD", fill_type="solid")
        cell.alignment = Alignment(horizontal='center')

    # 处理每个收据
    row = 2
    for png_file in png_files:
        png_path = os.path.join(folder_path, png_file)

        print(f"处理文件: {png_file}")

        # 尝试从对应的HTML文件提取数据
        html_file = png_file.replace('.png', '.pdf') + '.html'  # 理论上应该有HTML文件
        html_path = png_path.replace('/pngs/', '/htmls/').replace('.png', '.html')

        # 先尝试从PNG文件名推断信息
        receipt_data = extract_receipt_data_from_png(png_path)

        # 写入数据到Excel
        ws.cell(row=row, column=1, value=receipt_data['payment_time'])
        ws.cell(row=row, column=2, value=receipt_data['amount'])

        # 插入图片
        try:
            # 调整图片大小以适应单元格
            img = OpenpyxlImage(png_path)
            img.width = 400  # 设置图片宽度
            img.height = 300  # 设置图片高度
            ws.add_image(img, f'C{row}')  # 放在C列

            # 调整行高以适应图片
            ws.row_dimensions[row].height = 225  # 行高 (约300px * 0.75)

        except Exception as e:
            print(f"❌ 插入图片失败 {png_file}: {e}")
            ws.cell(row=row, column=3, value=f"图片插入失败: {str(e)}")
            ws.row_dimensions[row].height = 30

        row += 1

    # 保存Excel文件
    try:
        wb.save(excel_filename)
        print(f"✅ Excel文件已保存: {excel_filename}")
        return True
    except Exception as e:
        print(f"❌ 保存Excel文件失败: {e}")
        return False

def analyze_receipts_from_folder(folder_path):
    """分析收据文件夹，提取收据信息"""
    print(f"分析收据文件夹: {folder_path}")

    # 检查PNG和PDF文件夹
    png_folder = os.path.join(folder_path, 'pngs')
    pdf_folder = os.path.join(folder_path, 'pdfs')

    receipts_data = []

    if os.path.exists(png_folder):
        png_files = [f for f in os.listdir(png_folder) if f.endswith('.png')]
        png_files.sort()

        print(f"找到 {len(png_files)} 个PNG文件")

        for png_file in png_files:
            png_path = os.path.join(png_folder, png_file)

            # 从文件名提取基本信息
            date_match = re.search(r'(\d{4}-\d{2}-\d{2})', png_file)
            email_id_match = re.search(r'(\d+)$', png_file.replace('.png', ''))

            receipt_info = {
                'filename': png_file,
                'date': date_match.group(1) if date_match else '未知日期',
                'email_id': email_id_match.group(1) if email_id_match else '未知ID',
                'png_path': png_path
            }

            receipts_data.append(receipt_info)

    return receipts_data

def create_detailed_excel(folder_path, month_name, excel_filename):
    """创建详细的Excel文件，包含图片和提取的信息"""
    print(f"正在为 {month_name} 创建详细Excel文件...")

    # 分析收据
    receipts_data = analyze_receipts_from_folder(folder_path)

    if not receipts_data:
        print(f"❌ 在 {folder_path} 中没有找到收据")
        return False

    # 创建Excel工作簿
    wb = Workbook()
    ws = wb.active
    ws.title = f"{month_name}收据详情"

    # 设置列宽
    ws.column_dimensions['A'].width = 15  # 日期
    ws.column_dimensions['B'].width = 15  # 邮件ID
    ws.column_dimensions['C'].width = 20  # 支付时间
    ws.column_dimensions['D'].width = 15  # 支付金额
    ws.column_dimensions['E'].width = 60  # 图片

    # 设置标题行
    headers = ['收据日期', '邮件ID', '支付时间', '支付金额', '收据图片']
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = Font(bold=True, size=12)
        cell.fill = PatternFill(start_color="DDDDDD", end_color="DDDDDD", fill_type="solid")
        cell.alignment = Alignment(horizontal='center')

    # 处理每个收据
    row = 2
    for receipt in receipts_data:
        print(f"处理收据: {receipt['filename']}")

        # 写入基本信息
        ws.cell(row=row, column=1, value=receipt['date'])
        ws.cell(row=row, column=2, value=receipt['email_id'])

        # 默认值，如果解析成功会被覆盖
        ws.cell(row=row, column=3, value='需要查看图片')
        ws.cell(row=row, column=4, value='需要查看图片')

        # 插入图片
        try:
            img = OpenpyxlImage(receipt['png_path'])
            img.width = 500  # 设置图片宽度
            img.height = 400  # 设置图片高度
            ws.add_image(img, f'E{row}')  # 放在E列

            # 调整行高以适应图片
            ws.row_dimensions[row].height = 300  # 行高

        except Exception as e:
            print(f"❌ 插入图片失败 {receipt['filename']}: {e}")
            ws.cell(row=row, column=5, value=f"图片插入失败: {str(e)}")
            ws.row_dimensions[row].height = 30

        row += 1

    # 保存Excel文件
    try:
        wb.save(excel_filename)
        print(f"✅ Excel文件已保存: {excel_filename}")
        return True
    except Exception as e:
        print(f"❌ 保存Excel文件失败: {e}")
        return False

def main():
    """主函数"""
    print("=== Uber收据Excel导出工具 ===")

    # 定义要处理的月份
    months = [
        {'name': '8月', 'folder': '8月收据'},
        {'name': '9月', 'folder': '9月收据'},
        {'name': '10月', 'folder': 'output'}  # 10月的在output文件夹
    ]

    success_count = 0

    for month in months:
        folder_path = month['folder']
        month_name = month['name']
        excel_filename = f"{month_name}收据.xlsx"

        print(f"\n{'='*50}")
        print(f"处理 {month_name} 收据...")
        print(f"文件夹: {folder_path}")
        print(f"输出文件: {excel_filename}")
        print(f"{'='*50}")

        # 创建Excel文件
        if create_detailed_excel(folder_path, month_name, excel_filename):
            success_count += 1
        else:
            print(f"❌ 处理 {month_name} 收据失败")

    print(f"\n{'='*50}")
    print(f"处理完成!")
    print(f"成功处理: {success_count}/{len(months)} 个月份")
    print(f"生成的Excel文件:")

    for month in months:
        excel_filename = f"{month['name']}收据.xlsx"
        if os.path.exists(excel_filename):
            print(f"  ✅ {excel_filename}")
        else:
            print(f"  ❌ {excel_filename} (生成失败)")

if __name__ == "__main__":
    main()