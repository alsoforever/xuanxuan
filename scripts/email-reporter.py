#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["rich"]
# ///
"""
旋旋邮件报告功能

功能：
- 技能使用报告邮件
- 异常通知
- 定期总结
- 自定义报告模板
"""

import json
import smtplib
from pathlib import Path
from datetime import datetime, timedelta
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from rich.console import Console
from rich.table import Table

console = Console()

# 配置目录
CONFIG_DIR = Path.home() / ".openclaw" / "config"
CONFIG_DIR.mkdir(parents=True, exist_ok=True)
CONFIG_FILE = CONFIG_DIR / "email_config.json"

def load_email_config() -> dict:
    """加载邮件配置"""
    if CONFIG_FILE.exists():
        return json.loads(CONFIG_FILE.read_text(encoding='utf-8'))
    return {}

def save_email_config(config: dict):
    """保存邮件配置"""
    CONFIG_FILE.write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding='utf-8')

def setup_email_config():
    """设置邮件配置"""
    console.print("\n[bold]📧 旋旋邮件配置[/bold]\n")
    
    config = {
        "smtp_server": input("SMTP 服务器 (如 smtp.gmail.com): "),
        "smtp_port": int(input("SMTP 端口 (如 587): ")),
        "username": input("邮箱地址: "),
        "password": input("邮箱密码/授权码: "),
        "from_email": input("发件人邮箱: "),
        "to_emails": input("收件人邮箱（多个用逗号分隔）: ").split(","),
        "use_tls": input("使用 TLS? (y/n): ").lower() == 'y'
    }
    
    save_email_config(config)
    console.print("[green]✓ 邮件配置已保存[/green]\n")

def generate_usage_report(days: int = 7) -> str:
    """生成使用报告"""
    from skill_tracker import load_usage_history, analyze_usage_patterns
    
    USAGE_DIR = Path.home() / ".openclaw" / "data" / "gungun" / "skill-usage"
    
    records = []
    cutoff = datetime.now() - timedelta(days=days)
    
    for file in USAGE_DIR.glob("*.jsonl"):
        for line in file.read_text(encoding='utf-8').splitlines():
            try:
                record = json.loads(line)
                record_time = datetime.fromisoformat(record["timestamp"])
                if record_time >= cutoff:
                    records.append(record)
            except:
                continue
    
    if not records:
        return "暂无使用数据"
    
    # 统计
    by_skill = {}
    for record in records:
        skill = record["skill"]
        if skill not in by_skill:
            by_skill[skill] = {"total": 0, "success": 0, "failures": 0}
        by_skill[skill]["total"] += 1
        if record["success"]:
            by_skill[skill]["success"] += 1
        else:
            by_skill[skill]["failures"] += 1
    
    # 生成 HTML 报告
    html = f"""
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; }}
            h1 {{ color: #2c3e50; }}
            h2 {{ color: #34495e; }}
            table {{ border-collapse: collapse; width: 100%; }}
            th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
            th {{ background-color: #3498db; color: white; }}
            tr:nth-child(even) {{ background-color: #f2f2f2; }}
            .success {{ color: green; }}
            .failure {{ color: red; }}
            .warning {{ color: orange; }}
        </style>
    </head>
    <body>
        <h1>🌪️ 旋旋技能使用报告</h1>
        <p><strong>报告周期：</strong>过去 {days} 天</p>
        <p><strong>生成时间：</strong>{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        
        <h2>📊 总体统计</h2>
        <ul>
            <li>总调用次数：<strong>{len(records)}</strong></li>
            <li>使用技能数：<strong>{len(by_skill)}</strong></li>
            <li>平均成功率：<strong>{sum(d['success'] for d in by_skill.values()) / len(records) * 100:.1f}%</strong></li>
        </ul>
        
        <h2>📈 技能使用详情</h2>
        <table>
            <tr>
                <th>技能</th>
                <th>总次数</th>
                <th>成功</th>
                <th>失败</th>
                <th>成功率</th>
            </tr>
    """
    
    for skill, data in sorted(by_skill.items(), key=lambda x: x[1]["total"], reverse=True)[:20]:
        success_rate = data["success"] / data["total"] * 100 if data["total"] > 0 else 0
        success_class = "success" if success_rate >= 90 else "warning" if success_rate >= 70 else "failure"
        
        html += f"""
            <tr>
                <td>{skill}</td>
                <td>{data['total']}</td>
                <td class="success">{data['success']}</td>
                <td class="failure">{data['failures']}</td>
                <td class="{success_class}">{success_rate:.1f}%</td>
            </tr>
        """
    
    html += """
        </table>
        
        <h2>💡 建议</h2>
        <ul>
    """
    
    # 生成建议
    for skill, data in by_skill.items():
        if data["total"] > 0:
            success_rate = data["success"] / data["total"] * 100
            if success_rate < 80:
                html += f"<li class='warning'>⚠️ {skill} 成功率较低（{success_rate:.1f}%），建议检查</li>"
    
    html += """
        </ul>
        
        <hr>
        <p style="color: #7f8c8d; font-size: 12px;">
            此报告由旋旋（XuanXuan）自动生成 | 
            <a href="https://github.com/alsoforever/xuanxuan">GitHub</a>
        </p>
    </body>
    </html>
    """
    
    return html

def send_email(subject: str, html_content: str, attachments: list = None):
    """发送邮件"""
    config = load_email_config()
    
    if not config:
        console.print("[yellow]⚠️ 邮件配置未设置，请先运行 --setup[/yellow]\n")
        return False
    
    try:
        # 创建邮件
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = config["from_email"]
        msg["To"] = ", ".join(config["to_emails"])
        
        # HTML 内容
        msg.attach(MIMEText(html_content, "html", "utf-8"))
        
        # 附件
        if attachments:
            for attachment in attachments:
                with open(attachment, "rb") as f:
                    part = MIMEText(f.read(), "base64", "utf-8")
                    part.add_header("Content-Disposition", f"attachment; filename={Path(attachment).name}")
                    msg.attach(part)
        
        # 发送
        if config["use_tls"]:
            server = smtplib.SMTP(config["smtp_server"], config["smtp_port"])
            server.starttls()
        else:
            server = smtplib.SMTP_SSL(config["smtp_server"], config["smtp_port"])
        
        server.login(config["username"], config["password"])
        server.sendmail(config["from_email"], config["to_emails"], msg.as_string())
        server.quit()
        
        console.print(f"[green]✓ 邮件已发送到 {', '.join(config['to_emails'])}[/green]\n")
        return True
    
    except Exception as e:
        console.print(f"[red]✗ 邮件发送失败：{e}[/red]\n")
        return False

def send_usage_report(days: int = 7):
    """发送使用报告"""
    console.print(f"[dim]生成过去 {days} 天使用报告...[/dim]")
    html_content = generate_usage_report(days)
    
    subject = f"🌪️ 旋旋技能使用报告 - {datetime.now().strftime('%Y-%m-%d')}"
    
    send_email(subject, html_content)

def send_alert_notification(alert_type: str, details: dict):
    """发送异常通知"""
    html_content = f"""
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; }}
            .alert {{ background-color: #fee; border-left: 4px solid #e74c3c; padding: 10px; }}
            .warning {{ background-color: #fef9e7; border-left: 4px solid #f39c12; padding: 10px; }}
        </style>
    </head>
    <body>
        <h1>🚨 旋旋异常通知</h1>
        
        <div class="alert">
            <h2>异常类型：{alert_type}</h2>
            <p><strong>时间：</strong>{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
            <p><strong>详情：</strong></p>
            <ul>
    """
    
    for key, value in details.items():
        html_content += f"<li><strong>{key}:</strong> {value}</li>"
    
    html_content += """
            </ul>
        </div>
        
        <p>请及时检查并处理。</p>
        
        <hr>
        <p style="color: #7f8c8d; font-size: 12px;">此通知由旋旋自动生成</p>
    </body>
    </html>
    """
    
    subject = f"🚨 旋旋异常通知 - {alert_type}"
    
    send_email(subject, html_content)

def send_weekly_summary():
    """发送周报"""
    console.print("[dim]生成周报...[/dim]")
    html_content = generate_usage_report(7)
    
    # 添加到周报开头
    html_content = html_content.replace(
        "<h1>🌪️ 旋旋技能使用报告</h1>",
        "<h1>🌪️ 旋旋技能周报</h1><p>这是一份自动生成的周报，总结过去 7 天的技能使用情况。</p>"
    )
    
    subject = f"📊 旋旋技能周报 - {datetime.now().strftime('%Y-W%W')}"
    
    send_email(subject, html_content)

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="旋旋邮件报告功能")
    parser.add_argument("--setup", action="store_true", help="设置邮件配置")
    parser.add_argument("--report", action="store_true", help="发送使用报告")
    parser.add_argument("--days", type=int, default=7, help="报告天数（默认 7 天）")
    parser.add_argument("--weekly", action="store_true", help="发送周报")
    parser.add_argument("--alert", action="store_true", help="发送异常通知（测试）")
    parser.add_argument("--test", action="store_true", help="发送测试邮件")
    
    args = parser.parse_args()
    
    if args.setup:
        setup_email_config()
    elif args.report:
        send_usage_report(args.days)
    elif args.weekly:
        send_weekly_summary()
    elif args.alert:
        send_alert_notification("测试警报", {"技能": "test-skill", "失败率": "15%", "建议": "请检查"})
    elif args.test:
        html = "<h1>测试邮件</h1><p>如果您收到此邮件，说明旋旋邮件功能正常工作。</p>"
        send_email("🌪️ 旋旋邮件测试", html)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
