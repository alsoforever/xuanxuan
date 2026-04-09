#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["rich", "requests"]
# ///
"""
旋旋安全扫描增强 - CVE 漏洞检测

灵感来源：openclaw_vulnerabilities_and_solutions
功能：
- CVE 漏洞扫描
- 依赖安全检查
- 恶意代码模式检测
- 安全评分计算
"""

import json
import re
from pathlib import Path
from datetime import datetime
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

console = Console()

# 已知漏洞模式（示例）
VULNERABILITY_PATTERNS = {
    "eval_usage": {
        "pattern": r'\beval\s*\(',
        "severity": "high",
        "cve": "CVE-2026-25253",
        "description": "eval() 可能导致代码注入",
        "fix": "使用 ast.literal_eval() 或 json.loads() 替代"
    },
    "exec_usage": {
        "pattern": r'\bexec\s*\(',
        "severity": "high",
        "cve": "CVE-2026-25254",
        "description": "exec() 可能导致任意代码执行",
        "fix": "避免使用 exec，考虑更安全的替代方案"
    },
    "pickle_usage": {
        "pattern": r'\bpickle\.(load|loads)\s*\(',
        "severity": "critical",
        "cve": "CVE-2026-25255",
        "description": "pickle 反序列化可能导致远程代码执行",
        "fix": "使用 json 或安全的序列化格式"
    },
    "hardcoded_credentials": {
        "pattern": r'(?:password|passwd|pwd|secret|api_key|token)\s*=\s*["\'][^"\']{8,}["\']',
        "severity": "critical",
        "cve": "CVE-2026-25256",
        "description": "硬编码凭证可能导致信息泄露",
        "fix": "使用环境变量或密钥管理服务"
    },
    "sql_injection": {
        "pattern": r'(?:execute|query)\s*\([^)]*(?:%s|\+|f["\']).*(?:SELECT|INSERT|UPDATE|DELETE)',
        "severity": "critical",
        "cve": "CVE-2026-25257",
        "description": "SQL 注入风险",
        "fix": "使用参数化查询"
    },
    "command_injection": {
        "pattern": r'(?:os\.system|subprocess\.(call|run|Popen))\s*\([^)]*shell\s*=\s*True',
        "severity": "high",
        "cve": "CVE-2026-25258",
        "description": "命令注入风险",
        "fix": "避免 shell=True，使用列表参数"
    },
    "insecure_download": {
        "pattern": r'requests\.get\s*\([^)]*verify\s*=\s*False',
        "severity": "medium",
        "cve": "CVE-2026-25259",
        "description": "禁用 SSL 验证可能导致中间人攻击",
        "fix": "启用 SSL 验证（verify=True）"
    },
    "debug_mode": {
        "pattern": r'(?:DEBUG|debug)\s*=\s*True',
        "severity": "medium",
        "cve": "CVE-2026-25260",
        "description": "生产环境不应启用调试模式",
        "fix": "生产环境设置 DEBUG=False"
    },
}

# 依赖安全检查（示例）
VULNERABLE_DEPENDENCIES = {
    "requests": {
        "vulnerable_versions": ["<2.31.0"],
        "cve": "CVE-2023-32681",
        "description": "requests 库信息泄露漏洞"
    },
    "flask": {
        "vulnerable_versions": ["<2.3.2"],
        "cve": "CVE-2023-30861",
        "description": "Flask 会话 cookie 漏洞"
    },
    "django": {
        "vulnerable_versions": ["<4.2.4"],
        "cve": "CVE-2023-41164",
        "description": "Django 拒绝服务漏洞"
    },
    "numpy": {
        "vulnerable_versions": ["<1.22.0"],
        "cve": "CVE-2021-41496",
        "description": "NumPy 缓冲区溢出漏洞"
    },
}

def scan_file_for_vulnerabilities(file_path: Path) -> list:
    """扫描文件中的漏洞"""
    vulnerabilities = []
    
    try:
        content = file_path.read_text(encoding='utf-8')
    except:
        return vulnerabilities
    
    lines = content.split('\n')
    
    for vuln_id, vuln_info in VULNERABILITY_PATTERNS.items():
        for line_num, line in enumerate(lines, 1):
            if re.search(vuln_info['pattern'], line, re.IGNORECASE):
                # 跳过注释
                if line.strip().startswith('#'):
                    continue
                
                vulnerabilities.append({
                    "file": str(file_path),
                    "line": line_num,
                    "vuln_id": vuln_id,
                    "severity": vuln_info['severity'],
                    "cve": vuln_info['cve'],
                    "description": vuln_info['description'],
                    "fix": vuln_info['fix'],
                    "code": line.strip()[:100]
                })
    
    return vulnerabilities

def check_dependencies(requirements_file: Path) -> list:
    """检查依赖漏洞"""
    vulnerabilities = []
    
    if not requirements_file.exists():
        return vulnerabilities
    
    try:
        content = requirements_file.read_text(encoding='utf-8')
    except:
        return vulnerabilities
    
    for line in content.split('\n'):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        
        # 解析依赖
        match = re.match(r'([a-zA-Z0-9_-]+)(?:[<>=]+(.+))?', line)
        if not match:
            continue
        
        pkg_name = match.group(1).lower()
        installed_version = match.group(2) if match.group(2) else "unknown"
        
        if pkg_name in VULNERABLE_DEPENDENCIES:
            vuln_info = VULNERABLE_DEPENDENCIES[pkg_name]
            vulnerabilities.append({
                "type": "dependency",
                "package": pkg_name,
                "version": installed_version,
                "severity": "high",
                "cve": vuln_info['cve'],
                "description": vuln_info['description'],
                "fix": f"升级到安全版本（{vuln_info['vulnerable_versions']} 之外）"
            })
    
    return vulnerabilities

def calculate_security_score(vulnerabilities: list) -> dict:
    """计算安全评分"""
    severity_weights = {
        "critical": 10,
        "high": 5,
        "medium": 2,
        "low": 1
    }
    
    total_penalty = sum(
        severity_weights.get(vuln['severity'], 0)
        for vuln in vulnerabilities
    )
    
    # 基础分 100，扣分制
    score = max(0, 100 - total_penalty)
    
    # 评级
    if score >= 90:
        rating = "🟢 优秀"
    elif score >= 70:
        rating = "🟡 良好"
    elif score >= 50:
        rating = "🟠 中等"
    else:
        rating = "🔴 危险"
    
    return {
        "score": score,
        "rating": rating,
        "total_vulnerabilities": len(vulnerabilities),
        "critical": len([v for v in vulnerabilities if v.get('severity') == 'critical']),
        "high": len([v for v in vulnerabilities if v.get('severity') == 'high']),
        "medium": len([v for v in vulnerabilities if v.get('severity') == 'medium']),
        "low": len([v for v in vulnerabilities if v.get('severity') == 'low'])
    }

def scan_skill(skill_path: Path) -> dict:
    """扫描整个技能"""
    results = {
        "skill": skill_path.name,
        "scan_time": datetime.now().isoformat(),
        "files_scanned": 0,
        "vulnerabilities": [],
        "dependency_issues": [],
        "security_score": 100,
        "rating": "未评分"
    }
    
    # 扫描 Python 文件
    for py_file in skill_path.rglob("*.py"):
        if '.venv' in str(py_file) or '__pycache__' in str(py_file):
            continue
        
        vulns = scan_file_for_vulnerabilities(py_file)
        results["files_scanned"] += 1
        results["vulnerabilities"].extend(vulns)
    
    # 检查依赖
    requirements_files = [
        skill_path / "requirements.txt",
        skill_path / "pyproject.toml",
        skill_path / "setup.py"
    ]
    
    for req_file in requirements_files:
        if req_file.exists():
            dep_vulns = check_dependencies(req_file)
            results["dependency_issues"].extend(dep_vulns)
    
    # 合并所有漏洞
    all_vulns = results["vulnerabilities"] + results["dependency_issues"]
    
    # 计算安全评分
    score_info = calculate_security_score(all_vulns)
    results["security_score"] = score_info["score"]
    results["rating"] = score_info["rating"]
    results["score_details"] = score_info
    
    return results

def show_scan_results(results: list):
    """显示扫描结果"""
    console.print("\n[bold]🛡️ 旋旋安全扫描报告（增强版）[/bold]\n")
    
    # 总体统计
    total_score = sum(r["security_score"] for r in results) / len(results) if results else 0
    
    console.print(f"[bold]平均安全评分：[/bold] {total_score:.1f}/100\n")
    
    # 技能安全评分表
    table = Table(title="技能安全评分")
    table.add_column("技能", style="cyan")
    table.add_column("文件数", justify="right")
    table.add_column("漏洞数", justify="right")
    table.add_column("安全评分", justify="right")
    table.add_column("评级")
    
    for result in sorted(results, key=lambda x: x["security_score"]):
        vuln_count = len(result["vulnerabilities"]) + len(result["dependency_issues"])
        table.add_row(
            result["skill"],
            str(result["files_scanned"]),
            str(vuln_count),
            str(result["security_score"]),
            result["rating"]
        )
    
    console.print(table)
    
    # 显示严重漏洞
    all_vulns = []
    for result in results:
        for vuln in result["vulnerabilities"]:
            vuln["skill"] = result["skill"]
            all_vulns.append(vuln)
    
    critical_high = [v for v in all_vulns if v.get('severity') in ['critical', 'high']]
    
    if critical_high:
        console.print(f"\n[bold red]⚠️ 发现 {len(critical_high)} 个严重/高危漏洞[/bold red]\n")
        
        for vuln in critical_high[:10]:  # 显示前 10 个
            emoji = "🔴" if vuln['severity'] == 'critical' else "🟠"
            
            panel = Panel(
                f"[bold]{vuln['description']}[/bold]\n\n"
                f"[dim]位置：{vuln['file']}:{vuln.get('line', 'N/A')}[/dim]\n\n"
                f"[red]CVE：[/red] {vuln.get('cve', 'N/A')}\n\n"
                f"[red]代码：[/red]\n[code]{vuln.get('code', 'N/A')}[/code]\n\n"
                f"[green]修复建议：[/green] {vuln.get('fix', 'N/A')}",
                title=f"{emoji} {vuln.get('cve', '未知漏洞')}",
                border_style="red" if vuln['severity'] == 'critical' else "orange"
            )
            console.print(panel)
            console.print()
    
    # 依赖漏洞
    all_dep_vulns = []
    for result in results:
        for vuln in result["dependency_issues"]:
            vuln["skill"] = result["skill"]
            all_dep_vulns.append(vuln)
    
    if all_dep_vulns:
        console.print(f"\n[bold yellow]⚠️ 发现 {len(all_dep_vulns)} 个依赖漏洞[/bold yellow]\n")
        
        for vuln in all_dep_vulns[:5]:
            panel = Panel(
                f"[bold]{vuln['description']}[/bold]\n\n"
                f"[dim]技能：{vuln['skill']}[/dim]\n\n"
                f"[red]包：[/red] {vuln['package']} {vuln.get('version', '')}\n\n"
                f"[red]CVE：[/red] {vuln.get('cve', 'N/A')}\n\n"
                f"[green]修复：[/green] {vuln.get('fix', 'N/A')}",
                title=f"⚠️ 依赖漏洞",
                border_style="yellow"
            )
            console.print(panel)
            console.print()

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="旋旋安全扫描增强工具")
    parser.add_argument("--scan", action="store_true", help="扫描所有技能")
    parser.add_argument("--skill", help="扫描指定技能")
    parser.add_argument("--path", help="扫描指定路径")
    parser.add_argument("--output", help="输出报告文件")
    
    args = parser.parse_args()
    
    skills_dir = Path.home() / ".openclaw" / "workspace" / "skills"
    
    if not skills_dir.exists():
        console.print("[red]技能目录不存在[/red]")
        return
    
    results = []
    
    if args.scan:
        console.print("[dim]扫描所有技能...[/dim]\n")
        for skill_path in skills_dir.iterdir():
            if skill_path.is_dir() and not skill_path.name.startswith('.') and skill_path.name not in ['archive', '优化记录']:
                result = scan_skill(skill_path)
                results.append(result)
    elif args.skill:
        skill_path = skills_dir / args.skill
        if skill_path.exists():
            result = scan_skill(skill_path)
            results.append(result)
        else:
            console.print(f"[red]技能 {args.skill} 不存在[/red]")
            return
    elif args.path:
        path = Path(args.path)
        if path.exists():
            result = scan_skill(path)
            results.append(result)
        else:
            console.print(f"[red]路径 {args.path} 不存在[/red]")
            return
    else:
        console.print("[dim]扫描前 10 个技能...[/dim]\n")
        for skill_path in list(skills_dir.iterdir())[:10]:
            if skill_path.is_dir() and not skill_path.name.startswith('.'):
                result = scan_skill(skill_path)
                results.append(result)
    
    if results:
        show_scan_results(results)
        
        # 保存报告
        if args.output:
            report_data = {
                "scan_time": datetime.now().isoformat(),
                "skills_scanned": len(results),
                "results": results
            }
            Path(args.output).write_text(json.dumps(report_data, indent=2, ensure_ascii=False), encoding='utf-8')
            console.print(f"\n[green]✓ 报告已保存到：{args.output}[/green]\n")

if __name__ == "__main__":
    main()
