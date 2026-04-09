#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["rich"]
# ///
"""
旋旋浏览器自动化集成

功能：
- 自动搜索技能文档
- 网页数据抓取
- 自动化测试
- Playwright 集成
"""

import json
import subprocess
from pathlib import Path
from datetime import datetime
from rich.console import Console
from rich.table import Table

console = Console()

# 配置目录
CONFIG_DIR = Path.home() / ".openclaw" / "config"
CONFIG_DIR.mkdir(parents=True, exist_ok=True)
BROWSER_CONFIG = CONFIG_DIR / "browser_config.json"

def check_playwright_installed() -> bool:
    """检查 Playwright 是否安装"""
    try:
        result = subprocess.run(
            ["playwright", "--version"],
            capture_output=True,
            text=True,
            timeout=10
        )
        return result.returncode == 0
    except:
        return False

def install_playwright():
    """安装 Playwright"""
    console.print("[dim]正在安装 Playwright...[/dim]")
    
    try:
        subprocess.run(["pip", "install", "playwright"], check=True)
        subprocess.run(["playwright", "install"], check=True)
        console.print("[green]✓ Playwright 安装完成[/green]\n")
        return True
    except Exception as e:
        console.print(f"[red]✗ Playwright 安装失败：{e}[/red]\n")
        return False

def search_skill_docs(query: str, max_results: int = 10) -> list:
    """搜索技能文档（模拟）"""
    # 实际实现需要使用 Playwright 搜索 GitHub/ClawHub
    # 这里提供框架
    
    console.print(f"[dim]搜索技能文档：{query}[/dim]")
    
    # 本地搜索
    skills_dir = Path.home() / ".openclaw" / "workspace" / "skills"
    results = []
    
    for skill_path in skills_dir.iterdir():
        if skill_path.is_dir() and skill_path.name.startswith('.'):
            continue
        
        # 搜索 SKILL.md
        skill_doc = skill_path / "SKILL.md"
        if skill_doc.exists():
            content = skill_doc.read_text(encoding='utf-8').lower()
            if query.lower() in content:
                results.append({
                    "skill": skill_path.name,
                    "path": str(skill_path),
                    "relevance": "high" if query.lower() in skill_path.name.lower() else "medium"
                })
    
    # 按相关度排序
    results.sort(key=lambda x: (0 if x["relevance"] == "high" else 1))
    
    return results[:max_results]

def scrape_webpage(url: str, selector: str = None) -> dict:
    """抓取网页数据（框架）"""
    console.print(f"[dim]抓取网页：{url}[/dim]")
    
    # 实际实现需要使用 Playwright
    # 这里提供框架
    
    result = {
        "url": url,
        "scraped_at": datetime.now().isoformat(),
        "title": "示例标题",
        "content": "示例内容",
        "links": [],
        "images": []
    }
    
    return result

def automate_skill_testing(skill_path: Path) -> dict:
    """自动化技能测试"""
    console.print(f"[dim]测试技能：{skill_path.name}[/dim]")
    
    test_result = {
        "skill": skill_path.name,
        "test_time": datetime.now().isoformat(),
        "tests_run": 0,
        "tests_passed": 0,
        "tests_failed": 0,
        "errors": []
    }
    
    # 查找测试文件
    test_files = list(skill_path.rglob("test_*.py")) + list(skill_path.rglob("*_test.py"))
    
    for test_file in test_files:
        test_result["tests_run"] += 1
        
        try:
            # 运行测试
            result = subprocess.run(
                ["python", str(test_file)],
                capture_output=True,
                text=True,
                timeout=60,
                cwd=str(skill_path)
            )
            
            if result.returncode == 0:
                test_result["tests_passed"] += 1
            else:
                test_result["tests_failed"] += 1
                test_result["errors"].append({
                    "file": str(test_file),
                    "error": result.stderr
                })
        except Exception as e:
            test_result["tests_failed"] += 1
            test_result["errors"].append({
                "file": str(test_file),
                "error": str(e)
            })
    
    return test_result

def monitor_webpage_changes(url: str, check_interval: int = 3600) -> dict:
    """监控网页变化（框架）"""
    console.print(f"[dim]监控网页变化：{url}[/dim]")
    
    # 实际实现需要：
    # 1. 定期抓取网页
    # 2. 比较内容变化
    # 3. 发送通知
    
    return {
        "url": url,
        "monitoring": True,
        "check_interval": check_interval,
        "last_check": datetime.now().isoformat(),
        "changes_detected": 0
    }

def show_browser_status():
    """显示浏览器状态"""
    console.print("\n[bold]🌐 旋旋浏览器自动化状态[/bold]\n")
    
    # Playwright 状态
    playwright_installed = check_playwright_installed()
    
    table = Table(title="浏览器组件状态")
    table.add_column("组件", style="cyan")
    table.add_column("状态")
    table.add_column("说明")
    
    table.add_row(
        "Playwright",
        "✅ 已安装" if playwright_installed else "❌ 未安装",
        "浏览器自动化核心"
    )
    
    # 配置状态
    config_exists = BROWSER_CONFIG.exists()
    table.add_row(
        "配置文件",
        "✅ 存在" if config_exists else "❌ 不存在",
        str(BROWSER_CONFIG)
    )
    
    console.print(table)
    
    if not playwright_installed:
        console.print("\n[yellow]⚠️ Playwright 未安装，运行 --install 安装[/yellow]\n")

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="旋旋浏览器自动化集成")
    parser.add_argument("--install", action="store_true", help="安装 Playwright")
    parser.add_argument("--status", action="store_true", help="显示浏览器状态")
    parser.add_argument("--search", help="搜索技能文档")
    parser.add_argument("--scrape", help="抓取网页数据")
    url_group = parser.add_argument_group('scrape 选项')
    url_group.add_argument("--url", help="网页 URL")
    url_group.add_argument("--selector", help="CSS 选择器")
    parser.add_argument("--test", help="测试技能")
    parser.add_argument("--monitor", help="监控网页变化")
    
    args = parser.parse_args()
    
    if args.install:
        install_playwright()
    elif args.status:
        show_browser_status()
    elif args.search:
        results = search_skill_docs(args.search)
        if results:
            console.print(f"\n[bold]找到 {len(results)} 个相关技能[/bold]\n")
            table = Table()
            table.add_column("技能", style="cyan")
            table.add_column("路径")
            table.add_column("相关度")
            
            for result in results:
                table.add_row(result["skill"], result["path"], result["relevance"])
            
            console.print(table)
        else:
            console.print("[yellow]未找到相关技能[/yellow]\n")
    elif args.scrape:
        if args.url:
            result = scrape_webpage(args.url, args.selector)
            console.print(f"\n[bold]抓取结果：[/bold]\n{json.dumps(result, indent=2, ensure_ascii=False)}\n")
        else:
            console.print("[yellow]请提供 --url 参数[/yellow]\n")
    elif args.test:
        skill_path = Path.home() / ".openclaw" / "workspace" / "skills" / args.test
        if skill_path.exists():
            result = automate_skill_testing(skill_path)
            console.print(f"\n[bold]测试结果：[/bold]\n")
            console.print(f"运行测试：{result['tests_run']}")
            console.print(f"通过：{result['tests_passed']}")
            console.print(f"失败：{result['tests_failed']}")
            if result["errors"]:
                console.print(f"\n[red]错误：[/red]")
                for error in result["errors"]:
                    console.print(f"  - {error['file']}: {error['error'][:100]}")
            console.print()
        else:
            console.print(f"[yellow]技能 {args.test} 不存在[/yellow]\n")
    elif args.monitor:
        result = monitor_webpage_changes(args.monitor)
        console.print(f"\n[bold]监控设置：[/bold]\n{json.dumps(result, indent=2, ensure_ascii=False)}\n")
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
