#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["rich"]
# ///
"""
滚滚技能关联分析 - 旋旋的进阶能力

发现哪些技能经常一起使用，优化技能组合！
"""

import json
from pathlib import Path
from datetime import datetime, timedelta
from collections import defaultdict
from rich.console import Console
from rich.table import Table

console = Console()

# 数据目录
DATA_DIR = Path.home() / ".openclaw" / "data" / "gungun"
USAGE_DIR = DATA_DIR / "skill-usage"

def load_usage_data(days: int = 30):
    """加载使用数据"""
    records = []
    cutoff = datetime.now() - timedelta(days=days)
    
    for file in USAGE_DIR.glob("*.jsonl"):
        for line in file.read_text(encoding="utf-8").splitlines():
            try:
                record = json.loads(line)
                record_time = datetime.fromisoformat(record["timestamp"])
                if record_time >= cutoff:
                    records.append(record)
            except:
                continue
    
    return records

def find_skill_pairs(records: list, time_window_minutes: int = 5):
    """
    查找经常一起使用的技能对
    
    Args:
        records: 使用记录
        time_window_minutes: 时间窗口（默认 5 分钟内算一次会话）
    
    Returns:
        list: 技能对及其共现次数
    """
    # 按时间排序
    records.sort(key=lambda x: x["timestamp"])
    
    # 分组会话（5 分钟内的算一次会话）
    sessions = []
    current_session = []
    last_time = None
    
    for record in records:
        record_time = datetime.fromisoformat(record["timestamp"])
        
        if last_time is None or (record_time - last_time).total_seconds() > time_window_minutes * 60:
            # 新会话
            if current_session:
                sessions.append(current_session)
            current_session = [record]
        else:
            # 同一会话
            current_session.append(record)
        
        last_time = record_time
    
    if current_session:
        sessions.append(current_session)
    
    # 统计技能对
    pair_counts = defaultdict(int)
    
    for session in sessions:
        skills_in_session = set(r["skill"] for r in session)
        skills_list = list(skills_in_session)
        
        # 生成所有技能对
        for i in range(len(skills_list)):
            for j in range(i + 1, len(skills_list)):
                pair = tuple(sorted([skills_list[i], skills_list[j]]))
                pair_counts[pair] += 1
    
    return pair_counts, len(sessions)

def show_skill_associations(days: int = 30):
    """显示技能关联"""
    records = load_usage_data(days)
    
    if not records:
        console.print("[yellow]暂无使用数据[/yellow]")
        return
    
    console.print(f"\n[bold]技能关联分析（过去 {days} 天，{len(records)} 条记录）[/bold]\n")
    
    pair_counts, session_count = find_skill_pairs(records)
    
    if not pair_counts:
        console.print("[dim]数据不足，无法分析关联[/dim]\n")
        return
    
    console.print(f"[dim]共 {session_count} 次会话，发现 {len(pair_counts)} 个技能对[/dim]\n")
    
    # 显示 Top 10 技能对
    table = Table(title="最常一起使用的技能对")
    table.add_column("技能 1", style="cyan")
    table.add_column("技能 2", style="cyan")
    table.add_column("共现次数", justify="right")
    table.add_column("占会话比", justify="right")
    
    sorted_pairs = sorted(pair_counts.items(), key=lambda x: x[1], reverse=True)[:10]
    
    for (skill1, skill2), count in sorted_pairs:
        percentage = count / session_count * 100
        table.add_row(
            skill1,
            skill2,
            str(count),
            f"{percentage:.1f}%"
        )
    
    console.print(table)
    
    # 建议技能组合
    if sorted_pairs:
        console.print(f"\n[bold]💡 建议的技能组合[/bold]\n")
        
        for (skill1, skill2), count in sorted_pairs[:5]:
            percentage = count / session_count * 100
            if percentage > 30:
                console.print(f"🔗 **{skill1} + {skill2}** （{percentage:.0f}% 的会话一起使用）")
                console.print(f"   建议：考虑将这两个技能集成为工作流\n")

def show_skill_usage_patterns(records: list):
    """显示使用模式"""
    # 按技能分组
    by_skill = defaultdict(list)
    for record in records:
        by_skill[record["skill"]].append(record)
    
    console.print(f"\n[bold]技能使用模式[/bold]\n")
    
    table = Table(title="技能使用情况")
    table.add_column("技能", style="cyan")
    table.add_column("使用次数", justify="right")
    table.add_column("成功率", justify="right")
    table.add_column("平均耗时", justify="right")
    
    for skill, skill_records in sorted(by_skill.items(), key=lambda x: len(x[1]), reverse=True)[:15]:
        count = len(skill_records)
        success_rate = len([r for r in skill_records if r["success"]]) / count * 100
        avg_duration = sum(r.get("duration_ms", 0) for r in skill_records) / count
        
        table.add_row(
            skill,
            str(count),
            f"{success_rate:.0f}%",
            f"{avg_duration:.0f}ms"
        )
    
    console.print(table)

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="滚滚技能关联分析")
    parser.add_argument("--analyze", action="store_true", help="分析技能关联")
    parser.add_argument("--days", type=int, default=30, help="分析天数")
    
    args = parser.parse_args()
    
    if args.analyze:
        records = load_usage_data(args.days)
        if records:
            show_skill_associations(args.days)
            show_skill_usage_patterns(records)
    else:
        parser.print_help()
