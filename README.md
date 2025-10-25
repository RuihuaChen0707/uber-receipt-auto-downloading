# Uber收据自动导出工具 - 163邮箱专用

[![Python Version](https://img.shields.io/badge/python-3.7+-blue.svg)](https://python.org)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![163邮箱](https://img.shields.io/badge/邮箱-163邮箱-red.svg)](https://mail.163.com)

一个专门为163邮箱用户设计的Uber收据自动导出工具，可以自动登录163邮箱，搜索Uber邮件，并将HTML内容转换为高质量的PDF和PNG文件。

## ✨ 功能特性

- 🔐 **安全登录**: 支持163邮箱授权码认证
- 🔍 **智能搜索**: 自动搜索指定日期范围内的Uber邮件
- 📄 **PDF导出**: 将邮件HTML内容转换为高质量PDF文件
- 🖼️ **图片导出**: 同时生成PNG格式的邮件截图
- 📅 **日期识别**: 自动提取邮件中的行程日期作为文件名
- 📁 **自动分类**: PDF和PNG文件分别保存在不同文件夹
- 🚀 **批量处理**: 一次性处理所有符合条件的Uber邮件

## 🎯 适用人群

**✅ 适合以下用户：**
- 使用163邮箱接收Uber收据的用户
- 需要批量导出Uber行程收据的用户
- 希望将邮件收据保存为PDF/PDF格式的用户
- 需要整理Uber行程记录的用户

**❌ 不适合以下用户：**
- 使用其他邮箱服务商（Gmail、QQ邮箱等）的用户
- 不会使用163邮箱网页版的用户
- 无法获取163邮箱授权码的用户

## 📋 系统要求

- Python 3.7 或更高版本
- 163邮箱账户（已开启IMAP服务）
- 稳定的网络连接
- Windows/macOS/Linux 操作系统

## 🚀 快速开始

### 1. 克隆项目

```bash
git clone https://github.com/RuihuaChen0707/uber-receipt-auto-downloading.git
cd uber-receipt-auto-downloading
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

或手动安装：

```bash
pip install python-dotenv beautifulsoup4 playwright imapclient
playwright install
```

### 3. 配置邮箱

#### 3.1 获取163邮箱授权码

1. 登录 [163邮箱网页版](https://mail.163.com/)
2. 点击页面顶部的 **"设置"**
3. 选择 **"POP3/SMTP/IMAP"**
4. 找到 **"IMAP/SMTP服务"**
5. 点击 **"开启"**
6. 根据提示发送短信验证
7. 记录显示的授权码（重要：请保存好这个授权码）

#### 3.2 创建环境配置文件

复制 `.env.example` 文件为 `.env`：

```bash
cp .env.example .env
```

编辑 `.env` 文件，填入您的邮箱信息：

```env
EMAIL_USER="your_email@163.com"
EMAIL_PASS="your_authorization_code"
```

**重要说明：**
- `EMAIL_USER`: 您的163邮箱地址
- `EMAIL_PASS`: **不是登录密码**，而是上一步获取的授权码

### 4. 运行脚本

```bash
python uber_receipt_exporter.py
```

## 📁 输出文件结构

运行完成后，会在项目目录下生成以下文件结构：

```
uber-receipt-auto-downloading/
├── output/
│   ├── pdfs/             # PDF格式的Uber收据
│   │   ├── Uber_收据_2025-10-07_123456.pdf
│   │   └── Uber_收据_2025-10-08_123457.pdf
│   └── pngs/             # PNG格式的收据截图
│       ├── Uber_收据_2025-10-07_123456.png
│       └── Uber_收据_2025-10-08_123457.png
├── uber_receipt_exporter.py
├── .env
└── README.md
```

## ⚙️ 配置说明

### 修改搜索日期范围

编辑 `uber_receipt_exporter.py` 文件中的日期配置：

```python
# 搜索日期范围
START_DATE = '01-Aug-2025'  # 开始日期
END_DATE = '01-Nov-2025'    # 结束日期（不包含当天）
```

**日期格式要求：**
- 使用英文月份缩写：Jan, Feb, Mar, Apr, May, Jun, Jul, Aug, Sep, Oct, Nov, Dec
- 格式：`DD-Mon-YYYY`（如：`01-Aug-2025`）

### 修改输出格式

脚本默认生成PDF和PNG两种格式，您可以根据需要修改：

```python
# 生成PDF
page.pdf(
    path=pdf_path,
    format='A4',              # 纸张格式
    print_background=True,    # 打印背景
    margin={'top': '1cm', 'right': '1cm', 'bottom': '1cm', 'left': '1cm'}  # 边距
)

# 生成PNG
page.screenshot(
    path=png_path,
    full_page=True           # 全页截图
)
```

## 🔧 常见问题

### Q1: 提示"Unsafe Login"错误

**A:** 这是163邮箱的安全机制，需要：
1. 确保163邮箱中已开启IMAP服务
2. 使用正确的授权码（不是登录密码）
3. 检查授权码是否过期

### Q2: 找不到Uber邮件

**A:** 可能的原因：
1. 指定日期范围内确实没有Uber邮件
2. Uber邮件被移动到其他文件夹
3. 邮件发件人或主题格式发生变化

**解决方案：**
- 扩大搜索日期范围
- 检查163邮箱中的邮件分类
- 手动确认Uber邮件的存在

### Q3: 安装playwright失败

**A:** 请确保网络连接正常，然后：

```bash
# 重新安装playwright
pip uninstall playwright
pip install playwright
playwright install
```

### Q4: 文件生成失败

**A:** 可能的原因：
1. 邮件没有HTML内容
2. 系统权限问题
3. 磁盘空间不足

**解决方案：**
- 检查输出文件夹权限
- 确保有足够的磁盘空间
- 查看控制台错误信息

### Q5: 脚本运行很慢

**A:** 这是正常现象，因为：
1. 需要连接邮箱并搜索邮件
2. 每封邮件都要启动浏览器进行渲染
3. 生成PDF和PNG需要一定时间

**建议：**
- 一次性处理，避免频繁运行
- 确保网络连接稳定

## 📝 脚本工作原理

1. **连接邮箱**: 使用IMAP协议连接163邮箱
2. **身份验证**: 发送ID命令满足163邮箱的安全要求
3. **搜索邮件**: 智能搜索Uber相关邮件
4. **解析内容**: 提取邮件HTML内容
5. **日期识别**: 从邮件内容中提取行程日期
6. **文件生成**: 使用Playwright渲染HTML并生成PDF/PNG

## 🛠️ 技术栈

- **Python 3.7+**: 主要编程语言
- **imapclient**: 邮箱连接和操作
- **BeautifulSoup4**: HTML内容解析
- **Playwright**: 浏览器自动化和文件生成
- **python-dotenv**: 环境变量管理

## 📄 许可证

本项目采用 [MIT 许可证](LICENSE)。

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

### 贡献指南

1. Fork 本项目
2. 创建您的特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交您的更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 打开一个 Pull Request

## ⚠️ 免责声明

- 本工具仅用于个人使用，请勿用于商业用途
- 请遵守Uber和163邮箱的相关条款
- 作者不对因使用本工具造成的任何损失负责
- 请妥善保管您的邮箱授权码，不要泄露给他人

## 📞 联系方式

- GitHub: [RuihuaChen0707](https://github.com/RuihuaChen0707)
- 项目地址: https://github.com/RuihuaChen0707/uber-receipt-auto-downloading

---

如果这个工具对您有帮助，请给个 ⭐ Star 支持一下！