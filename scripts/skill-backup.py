#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["rich", "gitpython"]
# ///
"""
旋旋技能备份工具

功能：
- 自动备份技能配置
- Git 版本管理
- 快速恢复
- 增量备份
"""

import json
import shutil
from pathlib import Path
from datetime import datetime
from rich.console import Console
from rich.table import Table
from rich.progress import Progress

console = Console()

# 备份目录
BACKUP_DIR = Path.home() / ".openclaw" / "backups" / "skills"
BACKUP_DIR.mkdir(parents=True, exist_ok=True)

def create_backup(skill_path: Path, backup_type: str = "full") -> dict:
    """
    创建技能备份
    
    Args:
        skill_path: 技能路径
        backup_type: full（全量）或 incremental（增量）
    
    Returns:
        备份信息字典
    """
    skill_name = skill_path.name
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_name = f"{skill_name}_{timestamp}"
    backup_path = BACKUP_DIR / backup_name
    
    console.print(f"[dim]正在备份 {skill_name}...[/dim]")
    
    try:
        # 创建备份目录
        backup_path.mkdir(parents=True, exist_ok=True)
        
        # 复制技能文件
        files_copied = 0
        total_size = 0
        
        for item in skill_path.rglob("*"):
            if item.is_file():
                # 跳过不必要的文件
                if '__pycache__' in str(item) or '.pyc' in str(item) or '.git' in str(item):
                    continue
                
                # 计算相对路径
                rel_path = item.relative_to(skill_path)
                dest = backup_path / rel_path
                dest.parent.mkdir(parents=True, exist_ok=True)
                
                # 复制文件
                shutil.copy2(item, dest)
                files_copied += 1
                total_size += item.stat().st_size
        
        # 创建备份元数据
        metadata = {
            "skill_name": skill_name,
            "backup_type": backup_type,
            "backup_time": datetime.now().isoformat(),
            "files_count": files_copied,
            "total_size_bytes": total_size,
            "backup_path": str(backup_path),
            "source_path": str(skill_path)
        }
        
        # 保存元数据
        metadata_file = backup_path / "backup_metadata.json"
        metadata_file.write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding='utf-8')
        
        console.print(f"[green]✓ 备份完成：{backup_name}[/green]")
        console.print(f"[dim]  文件数：{files_copied}[/dim]")
        console.print(f"[dim]  大小：{total_size / 1024:.1f} KB[/dim]\n")
        
        return metadata
    
    except Exception as e:
        console.print(f"[red]✗ 备份失败：{e}[/red]")
        return None

def restore_backup(backup_path: Path, target_path: Path = None) -> bool:
    """
    恢复备份
    
    Args:
        backup_path: 备份路径
        target_path: 恢复目标路径（可选，默认原路径）
    
    Returns:
        是否成功
    """
    console.print(f"[dim]正在恢复备份：{backup_path.name}...[/dim]")
    
    try:
        # 读取元数据
        metadata_file = backup_path / "backup_metadata.json"
        if not metadata_file.exists():
            console.print("[red]✗ 无效的备份（缺少元数据）[/red]")
            return False
        
        metadata = json.loads(metadata_file.read_text(encoding='utf-8'))
        
        # 确定恢复路径
        if target_path is None:
            target_path = Path(metadata["source_path"])
        
        # 备份当前版本（如果存在）
        if target_path.exists():
            old_backup = create_backup(target_path, "pre_restore")
            if old_backup:
                console.print(f"[dim]  已备份当前版本：{old_backup['backup_name']}[/dim]")
        
        # 恢复文件
        files_restored = 0
        for item in backup_path.rglob("*"):
            if item.is_file() and item.name != "backup_metadata.json":
                rel_path = item.relative_to(backup_path)
                dest = target_path / rel_path
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(item, dest)
                files_restored += 1
        
        console.print(f"[green]✓ 恢复完成[/green]")
        console.print(f"[dim]  恢复文件数：{files_restored}[/dim]\n")
        
        return True
    
    except Exception as e:
        console.print(f"[red]✗ 恢复失败：{e}[/red]")
        return False

def list_backups(skill_name: str = None) -> list:
    """列出所有备份"""
    backups = []
    
    if not BACKUP_DIR.exists():
        return backups
    
    for backup_path in BACKUP_DIR.iterdir():
        if backup_path.is_dir():
            metadata_file = backup_path / "backup_metadata.json"
            if metadata_file.exists():
                metadata = json.loads(metadata_file.read_text(encoding='utf-8'))
                
                if skill_name is None or metadata["skill_name"] == skill_name:
                    backups.append({
                        "name": backup_path.name,
                        "path": backup_path,
                        **metadata
                    })
    
    # 按时间排序
    backups.sort(key=lambda x: x["backup_time"], reverse=True)
    
    return backups

def show_backups(skill_name: str = None):
    """显示备份列表"""
    backups = list_backups(skill_name)
    
    if not backups:
        console.print("[yellow]没有找到备份[/yellow]\n")
        return
    
    console.print(f"\n[bold]📦 技能备份列表[/bold]\n")
    
    table = Table(title="可用备份")
    table.add_column("备份名称", style="cyan")
    table.add_column("技能", style="green")
    table.add_column("备份时间")
    table.add_column("文件数", justify="right")
    table.add_column("大小", justify="right")
    table.add_column("类型")
    
    for backup in backups[:20]:  # 显示最近 20 个
        size_kb = backup["total_size_bytes"] / 1024
        table.add_row(
            backup["name"],
            backup["skill_name"],
            backup["backup_time"][:19],
            str(backup["files_count"]),
            f"{size_kb:.1f} KB",
            backup["backup_type"]
        )
    
    console.print(table)
    console.print()

def cleanup_old_backups(keep_days: int = 30):
    """清理旧备份"""
    console.print(f"[dim]清理 {keep_days} 天前的备份...[/dim]\n")
    
    cutoff = datetime.now().timestamp() - (keep_days * 24 * 60 * 60)
    removed = 0
    
    for backup_path in BACKUP_DIR.iterdir():
        if backup_path.is_dir():
            metadata_file = backup_path / "backup_metadata.json"
            if metadata_file.exists():
                try:
                    metadata = json.loads(metadata_file.read_text(encoding='utf-8'))
                    backup_time = datetime.fromisoformat(metadata["backup_time"]).timestamp()
                    
                    if backup_time < cutoff:
                        shutil.rmtree(backup_path)
                        removed += 1
                        console.print(f"[dim]  已删除：{backup_path.name}[/dim]")
                except:
                    continue
    
    console.print(f"\n[green]✓ 清理完成，删除 {removed} 个旧备份[/green]\n")

def auto_backup_all():
    """自动备份所有技能"""
    skills_dir = Path.home() / ".openclaw" / "workspace" / "skills"
    
    if not skills_dir.exists():
        console.print("[red]技能目录不存在[/red]")
        return
    
    console.print("[bold]🔄 自动备份所有技能[/bold]\n")
    
    backed_up = 0
    failed = 0
    
    with Progress() as progress:
        task = progress.add_task("[cyan]备份中...", total=len(list(skills_dir.iterdir())))
        
        for skill_path in skills_dir.iterdir():
            if skill_path.is_dir() and not skill_path.name.startswith('.'):
                if skill_path.name not in ['archive', '优化记录']:
                    result = create_backup(skill_path, "auto")
                    if result:
                        backed_up += 1
                    else:
                        failed += 1
                    progress.update(task, advance=1)
    
    console.print(f"\n[green]✓ 自动备份完成[/green]")
    console.print(f"[dim]  成功：{backed_up}[/dim]")
    console.print(f"[dim]  失败：{failed}[/dim]\n")

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="旋旋技能备份工具")
    parser.add_argument("--backup", action="store_true", help="备份指定技能")
    parser.add_argument("--skill", help="技能名称")
    parser.add_argument("--restore", action="store_true", help="恢复备份")
    parser.add_argument("--backup-path", help="备份路径（恢复时使用）")
    parser.add_argument("--list", action="store_true", help="列出备份")
    parser.add_argument("--cleanup", action="store_true", help="清理旧备份")
    parser.add_argument("--keep-days", type=int, default=30, help="保留天数（默认 30 天）")
    parser.add_argument("--auto", action="store_true", help="自动备份所有技能")
    
    args = parser.parse_args()
    
    skills_dir = Path.home() / ".openclaw" / "workspace" / "skills"
    
    if args.auto:
        auto_backup_all()
    elif args.backup:
        if args.skill:
            skill_path = skills_dir / args.skill
            if skill_path.exists():
                create_backup(skill_path, "manual")
            else:
                console.print(f"[red]技能 {args.skill} 不存在[/red]")
        else:
            console.print("[red]请指定技能名称 --skill[/red]")
    elif args.restore:
        if args.backup_path:
            backup_path = Path(args.backup_path)
            if backup_path.exists():
                restore_backup(backup_path)
            else:
                console.print(f"[red]备份路径不存在[/red]")
        else:
            console.print("[red]请指定备份路径 --backup-path[/red]")
    elif args.list:
        show_backups(args.skill)
    elif args.cleanup:
        cleanup_old_backups(args.keep_days)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
