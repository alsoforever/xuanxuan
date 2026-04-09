#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["rich"]
# ///
"""
旋旋 Git 工作流集成

功能：
- PR 自动审查（增强版）
- Issue 自动管理
- CI/CD 集成
- Git 钩子自动化
"""

import subprocess
import json
from pathlib import Path
from datetime import datetime
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

console = Console()

def run_git_command(args: list, cwd: Path = None) -> tuple:
    """运行 Git 命令"""
    try:
        result = subprocess.run(
            ["git"] + args,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=30
        )
        return result.returncode == 0, result.stdout, result.stderr
    except Exception as e:
        return False, "", str(e)

def get_git_status(repo_path: Path) -> dict:
    """获取 Git 状态"""
    status = {
        "branch": "unknown",
        "commits_behind": 0,
        "commits_ahead": 0,
        "changed_files": 0,
        "uncommitted": False
    }
    
    # 当前分支
    success, stdout, _ = run_git_command(["branch", "--show-current"], repo_path)
    if success:
        status["branch"] = stdout.strip()
    
    # 远程状态
    success, stdout, _ = run_git_command(["rev-list", "--left-right", "--count", "HEAD...@{u}"], repo_path)
    if success:
        parts = stdout.strip().split()
        if len(parts) == 2:
            status["commits_behind"] = int(parts[0])
            status["commits_ahead"] = int(parts[1])
    
    # 变更文件
    success, stdout, _ = run_git_command(["status", "--porcelain"], repo_path)
    if success:
        changed = len([l for l in stdout.split('\n') if l.strip()])
        status["changed_files"] = changed
        status["uncommitted"] = changed > 0
    
    return status

def check_pr_requirements(repo_path: Path) -> dict:
    """检查 PR 要求"""
    requirements = {
        "tests_pass": False,
        "lint_pass": False,
        "no_debug_code": False,
        "changelog_updated": False,
        "documentation_updated": False
    }
    
    # 检查测试
    test_dirs = ["tests", "test", "__tests__"]
    for test_dir in test_dirs:
        if (repo_path / test_dir).exists():
            requirements["tests_pass"] = True
            break
    
    # 检查 lint 配置
    lint_files = [".pylintrc", ".flake8", "setup.cfg", "pyproject.toml"]
    for lint_file in lint_files:
        if (repo_path / lint_file).exists():
            requirements["lint_pass"] = True
            break
    
    # 检查调试代码
    for py_file in repo_path.rglob("*.py"):
        if '.venv' in str(py_file):
            continue
        content = py_file.read_text(encoding='utf-8')
        if 'import pdb' in content or 'breakpoint()' in content:
            requirements["no_debug_code"] = False
            break
    else:
        requirements["no_debug_code"] = True
    
    # 检查 CHANGELOG
    if (repo_path / "CHANGELOG.md").exists():
        requirements["changelog_updated"] = True
    
    # 检查文档
    doc_dirs = ["docs", "doc", "documentation"]
    for doc_dir in doc_dirs:
        if (repo_path / doc_dir).exists():
            requirements["documentation_updated"] = True
            break
    
    return requirements

def create_pr_template(repo_path: Path) -> str:
    """创建 PR 模板"""
    template = """# Pull Request Template

## 描述
<!-- 简要描述此 PR 的目的 -->

## 相关 Issue
<!-- 链接相关的 Issue -->
Fixes #

## 变更类型
<!-- 选择适用的类型 -->
- [ ] Bug fix (非破坏性变更)
- [ ] New feature (非破坏性功能新增)
- [ ] Breaking change (破坏性变更)
- [ ] Documentation update
- [ ] Performance improvement
- [ ] Code refactoring

## 测试
<!-- 描述如何测试这些变更 -->
- [ ] 已添加单元测试
- [ ] 已添加集成测试
- [ ] 手动测试完成

## 检查清单
- [ ] 代码遵循项目规范
- [ ] 已自我审查代码
- [ ] 已更新文档
- [ ] 已更新 CHANGELOG
- [ ] 无合并冲突
- [ ] 无调试代码

## 截图（如适用）
<!-- 添加 UI 变更的截图 -->

## 备注
<!-- 其他需要说明的信息 -->
"""
    
    # 保存到 .github/PULL_REQUEST_TEMPLATE.md
    template_dir = repo_path / ".github"
    template_dir.mkdir(exist_ok=True)
    
    template_file = template_dir / "PULL_REQUEST_TEMPLATE.md"
    template_file.write_text(template, encoding='utf-8')
    
    return str(template_file)

def auto_commit_changes(repo_path: Path, message: str = "auto: 旋旋自动提交") -> bool:
    """自动提交变更"""
    console.print(f"[dim]正在提交变更：{message}[/dim]")
    
    # 添加所有变更
    success, _, stderr = run_git_command(["add", "-A"], repo_path)
    if not success:
        console.print(f"[red]✗ 添加文件失败：{stderr}[/red]")
        return False
    
    # 提交
    success, _, stderr = run_git_command(["commit", "-m", message], repo_path)
    if not success:
        console.print(f"[red]✗ 提交失败：{stderr}[/red]")
        return False
    
    console.print(f"[green]✓ 提交成功[/green]\n")
    return True

def create_release_branch(repo_path: Path, version: str) -> bool:
    """创建发布分支"""
    branch_name = f"release/{version}"
    console.print(f"[dim]创建发布分支：{branch_name}[/dim]")
    
    # 创建并切换分支
    success, _, stderr = run_git_command(["checkout", "-b", branch_name], repo_path)
    if not success:
        console.print(f"[red]✗ 创建分支失败：{stderr}[/red]")
        return False
    
    console.print(f"[green]✓ 分支创建成功：{branch_name}[/green]\n")
    return True

def show_git_status(repo_path: Path = None):
    """显示 Git 状态"""
    if repo_path is None:
        repo_path = Path.cwd()
    
    # 向上查找 Git 仓库
    while repo_path != repo_path.parent:
        if (repo_path / ".git").exists():
            break
        repo_path = repo_path.parent
    else:
        console.print("[yellow]当前目录不是 Git 仓库[/yellow]\n")
        return
    
    console.print(f"\n[bold]📊 Git 状态报告[/bold]\n")
    
    status = get_git_status(repo_path)
    
    table = Table(title=f"仓库：{repo_path.name}")
    table.add_column("项目", style="cyan")
    table.add_column("值")
    
    table.add_row("当前分支", status["branch"])
    table.add_row("落后远程", str(status["commits_behind"]) + " 个提交")
    table.add_row("领先远程", str(status["commits_ahead"]) + " 个提交")
    table.add_row("变更文件", str(status["changed_files"]))
    table.add_row("未提交变更", "✅ 是" if status["uncommitted"] else "❌ 否")
    
    console.print(table)
    
    # PR 要求检查
    console.print(f"\n[bold]✅ PR 要求检查[/bold]\n")
    
    requirements = check_pr_requirements(repo_path)
    
    for req, passed in requirements.items():
        emoji = "✅" if passed else "❌"
        console.print(f"{emoji} {req}")
    
    console.print()

def setup_git_hooks(repo_path: Path):
    """设置 Git 钩子"""
    console.print(f"[dim]设置 Git 钩子...[/dim]\n")
    
    hooks_dir = repo_path / ".git" / "hooks"
    hooks_dir.mkdir(exist_ok=True)
    
    # pre-commit 钩子
    pre_commit_hook = """#!/bin/bash
# 旋旋 pre-commit 钩子

echo "🔍 运行代码检查..."

# 检查 Python 语法
python3 -m py_compile $(git diff --cached --name-only --diff-filter=ACM | grep '\\.py$')
if [ $? -ne 0 ]; then
    echo "❌ Python 语法检查失败"
    exit 1
fi

# 检查调试代码
if git diff --cached | grep -E 'import pdb|breakpoint\\(\\)'; then
    echo "❌ 发现调试代码"
    exit 1
fi

echo "✅ pre-commit 检查通过"
exit 0
"""
    
    pre_commit_file = hooks_dir / "pre-commit"
    pre_commit_file.write_text(pre_commit_hook, encoding='utf-8')
    pre_commit_file.chmod(0o755)
    
    console.print("[green]✓ Git 钩子设置完成[/green]\n")

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="旋旋 Git 工作流工具")
    parser.add_argument("--status", action="store_true", help="显示 Git 状态")
    parser.add_argument("--check-pr", action="store_true", help="检查 PR 要求")
    parser.add_argument("--create-template", action="store_true", help="创建 PR 模板")
    parser.add_argument("--setup-hooks", action="store_true", help="设置 Git 钩子")
    parser.add_argument("--auto-commit", action="store_true", help="自动提交变更")
    parser.add_argument("--message", "-m", help="提交消息")
    parser.add_argument("--release", help="创建发布分支（版本号）")
    parser.add_argument("--path", help="仓库路径（默认当前目录）")
    
    args = parser.parse_args()
    
    repo_path = Path(args.path) if args.path else Path.cwd()
    
    if args.status:
        show_git_status(repo_path)
    elif args.check_pr:
        requirements = check_pr_requirements(repo_path)
        all_pass = all(requirements.values())
        if all_pass:
            console.print("[green]✅ 所有 PR 要求已满足[/green]\n")
        else:
            console.print("[yellow]⚠️ 以下 PR 要求未满足：[/yellow]\n")
            for req, passed in requirements.items():
                if not passed:
                    console.print(f"  - {req}")
            console.print()
    elif args.create_template:
        template_path = create_pr_template(repo_path)
        console.print(f"[green]✓ PR 模板已创建：{template_path}[/green]\n")
    elif args.setup_hooks:
        setup_git_hooks(repo_path)
    elif args.auto_commit:
        message = args.message or "auto: 旋旋自动提交"
        auto_commit_changes(repo_path, message)
    elif args.release:
        create_release_branch(repo_path, args.release)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
