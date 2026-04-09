#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["rich"]
# ///
"""
滚滚技能安全扫描工具 - 旋旋的安全卫士

灵感来源：Tencent/AI-Infra-Guard

扫描内容：
- 危险命令使用（eval、exec、shell 等）
- 敏感信息泄露（密码、密钥、token 等）
- 权限滥用风险
- 外部依赖安全

安全级别：
- 🟢 安全 - 无风险
- 🟡 低风险 - 需要注意
- 🟠 中风险 - 建议审查
- 🔴 高风险 - 立即处理
"""

import re
from pathlib import Path
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

console = Console()

# 危险模式定义
DANGEROUS_PATTERNS = {
    "code_execution": {
        "patterns": [
            (r'\beval\s*\(', 'eval() 代码执行'),
            (r'\bexec\s*\(', 'exec() 代码执行'),
            (r'\bcompile\s*\(', 'compile() 代码编译'),
            (r'\b__import__\s*\(', '__import__() 动态导入'),
        ],
        "risk": "high",
        "description": "代码执行风险"
    },
    "shell_command": {
        "patterns": [
            (r'\bos\.system\s*\(', 'os.system() 系统命令'),
            (r'\bos\.popen\s*\(', 'os.popen() 系统命令'),
            (r'\bsubprocess\..*shell\s*=\s*True', 'subprocess shell=True'),
            (r'\bcommands\.getoutput\s*\(', 'commands 模块'),
        ],
        "risk": "high",
        "description": "Shell 命令执行风险"
    },
    "sensitive_data": {
        "patterns": [
            (r'(?:password|passwd|pwd)\s*=\s*["\'][^"\']+["\']', '硬编码密码'),
            (r'(?:api_key|apikey|secret_key)\s*=\s*["\'][^"\']+["\']', '硬编码 API 密钥'),
            (r'(?:token|auth_token|access_token)\s*=\s*["\'][^"\']+["\']', '硬编码令牌'),
            (r'(?:private_key|priv_key)\s*=\s*["\'][^"\']+["\']', '硬编码私钥'),
        ],
        "risk": "critical",
        "description": "敏感数据泄露风险"
    },
    "file_operation": {
        "patterns": [
            (r'\bopen\s*\([^)]*/etc/', '访问系统目录'),
            (r'\bopen\s*\([^)]*\.\./', '路径遍历风险'),
            (r'\bshutil\.rmtree\s*\(', '递归删除目录'),
        ],
        "risk": "medium",
        "description": "文件操作风险"
    },
    "network": {
        "patterns": [
            (r'\brequests\.(get|post|put|delete)\s*\([^)]*user', '用户输入网络请求'),
            (r'\burllib\.request\.urlopen\s*\([^)]*user', '用户输入 URL 访问'),
        ],
        "risk": "medium",
        "description": "网络安全风险"
    },
}

def scan_file(file_path: Path) -> list:
    """扫描单个文件"""
    issues = []
    
    try:
        content = file_path.read_text(encoding='utf-8')
    except:
        return issues
    
    lines = content.split('\n')
    
    for category, config in DANGEROUS_PATTERNS.items():
        for pattern, desc in config['patterns']:
            for line_num, line in enumerate(lines, 1):
                if re.search(pattern, line, re.IGNORECASE):
                    # 跳过注释行
                    if line.strip().startswith('#'):
                        continue
                    
                    # 跳过测试文件中的模式
                    if 'test' in file_path.name.lower() and 'example' in line.lower():
                        continue
                    
                    issues.append({
                        "file": str(file_path),
                        "line": line_num,
                        "category": category,
                        "description": desc,
                        "risk": config['risk'],
                        "code": line.strip()[:100],
                        "risk_desc": config['description']
                    })
    
    return issues

def scan_skill(skill_path: Path) -> dict:
    """扫描整个技能"""
    results = {
        "skill": skill_path.name,
        "files_scanned": 0,
        "issues": [],
        "risk_level": "🟢 安全",
        "security_score": 10
    }
    
    # 扫描所有 Python 文件
    for py_file in skill_path.rglob("*.py"):
        # 跳过虚拟环境和缓存
        if '.venv' in str(py_file) or '__pycache__' in str(py_file):
            continue
        
        issues = scan_file(py_file)
        results["files_scanned"] += 1
        results["issues"].extend(issues)
    
    # 计算风险等级
    critical = len([i for i in results["issues"] if i["risk"] == "critical"])
    high = len([i for i in results["issues"] if i["risk"] == "high"])
    medium = len([i for i in results["issues"] if i["risk"] == "medium"])
    
    if critical > 0:
        results["risk_level"] = "🔴 严重风险"
        results["security_score"] = 2
    elif high > 0:
        results["risk_level"] = "🟠 高风险"
        results["security_score"] = 4
    elif medium > 0:
        results["risk_level"] = "🟡 中风险"
        results["security_score"] = 7
    else:
        results["risk_level"] = "🟢 安全"
        results["security_score"] = 10
    
    return results

def show_scan_results(results: list):
    """显示扫描结果"""
    console.print("\n[bold]🛡️ 技能安全扫描报告[/bold]\n")
    
    table = Table(title="安全扫描摘要")
    table.add_column("技能", style="cyan")
    table.add_column("文件数", justify="right")
    table.add_column("问题数", justify="right")
    table.add_column("风险等级")
    table.add_column("安全分", justify="right")
    
    for result in results:
        table.add_row(
            result["skill"],
            str(result["files_scanned"]),
            str(len(result["issues"])),
            result["risk_level"],
            str(result["security_score"])
        )
    
    console.print(table)
    
    # 显示详细问题
    all_issues = []
    for result in results:
        for issue in result["issues"]:
            issue["skill"] = result["skill"]
            all_issues.append(issue)
    
    if all_issues:
        console.print(f"\n[bold]发现 {len(all_issues)} 个安全问题[/bold]\n")
        
        # 按风险等级排序
        risk_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        all_issues.sort(key=lambda x: risk_order.get(x["risk"], 4))
        
        for issue in all_issues[:20]:  # 只显示前 20 个
            emoji = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🟢"}.get(issue["risk"], "⚪")
            
            panel = Panel(
                f"[bold]{issue['description']}[/bold]\n\n"
                f"[dim]位置：{issue['file']}:{issue['line']}[/dim]\n\n"
                f"[red]代码：[/red]\n[code]{issue['code']}[/code]\n\n"
                f"[green]建议：[/green]审查此代码，确认是否必要，考虑更安全的替代方案",
                title=f"{emoji} {issue['risk_desc']}",
                border_style=issue["risk"]
            )
            console.print(panel)
            console.print()
    else:
        console.print("\n[green]✅ 未发现安全问题！[/green]\n")

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="滚滚技能安全扫描工具")
    parser.add_argument("--scan", action="store_true", help="扫描所有技能")
    parser.add_argument("--skill", help="扫描指定技能")
    parser.add_argument("--path", help="扫描指定路径")
    
    args = parser.parse_args()
    
    skills_dir = Path.home() / ".openclaw" / "workspace" / "skills"
    
    if not skills_dir.exists():
        console.print("[red]技能目录不存在[/red]")
        return
    
    results = []
    
    if args.scan:
        # 扫描所有技能
        console.print("[dim]扫描所有技能...[/dim]\n")
        for skill_path in skills_dir.iterdir():
            if skill_path.is_dir() and not skill_path.name.startswith('.') and skill_path.name not in ['archive', '优化记录']:
                result = scan_skill(skill_path)
                results.append(result)
    elif args.skill:
        # 扫描指定技能
        skill_path = skills_dir / args.skill
        if skill_path.exists():
            result = scan_skill(skill_path)
            results.append(result)
        else:
            console.print(f"[red]技能 {args.skill} 不存在[/red]")
            return
    elif args.path:
        # 扫描指定路径
        path = Path(args.path)
        if path.exists():
            result = scan_skill(path)
            results.append(result)
        else:
            console.print(f"[red]路径 {args.path} 不存在[/red]")
            return
    else:
        # 默认扫描前 10 个技能
        console.print("[dim]扫描前 10 个技能...[/dim]\n")
        for skill_path in list(skills_dir.iterdir())[:10]:
            if skill_path.is_dir() and not skill_path.name.startswith('.'):
                result = scan_skill(skill_path)
                results.append(result)
    
    if results:
        show_scan_results(results)

if __name__ == "__main__":
    main()
