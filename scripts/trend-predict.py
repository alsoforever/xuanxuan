#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["rich"]
# ///
"""
滚滚技能趋势预测 - 旋旋的进阶能力

基于历史数据预测技能健康度走向，提前发现问题！
"""

import json
from pathlib import Path
from datetime import datetime, timedelta
from rich.console import Console
from rich.table import Table

console = Console()

# 数据目录
DATA_DIR = Path.home() / ".openclaw" / "data" / "gungun"
HEALTH_DIR = DATA_DIR / "health-scores"

def load_health_history(days: int = 30):
    """加载历史健康度数据"""
    all_scores = []
    cutoff = datetime.now() - timedelta(days=days)
    
    for file in HEALTH_DIR.glob("*.json"):
        try:
            data = json.loads(file.read_text(encoding="utf-8"))
            if isinstance(data, dict) and "skills" in data:
                for skill_data in data.get("skills", []):
                    try:
                        score_time = datetime.strptime(skill_data["timestamp"][:19], "%Y-%m-%dT%H:%M:%S")
                        if score_time >= cutoff:
                            all_scores.append({
                                **skill_data,
                                "date": score_time.date().isoformat()
                            })
                    except:
                        continue
        except:
            continue
    
    return all_scores

def calculate_trend(skill_name: str, history: list, days: int = 7):
    """
    计算技能健康度趋势
    
    Returns:
        dict: 趋势分析结果
    """
    # 筛选该技能的数据
    skill_data = [d for d in history if d["skill"] == skill_name]
    
    if len(skill_data) < 2:
        return None
    
    # 按日期排序
    skill_data.sort(key=lambda x: x["timestamp"])
    
    # 计算最近 N 天和之前 N 天的平均分
    recent = skill_data[-days:]
    previous = skill_data[:-days] if len(skill_data) > days else skill_data[:len(skill_data)//2]
    
    if not recent or not previous:
        return None
    
    recent_avg = sum(d["total"] for d in recent) / len(recent)
    previous_avg = sum(d["total"] for d in previous) / len(previous)
    
    # 计算趋势
    change = recent_avg - previous_avg
    change_rate = (change / previous_avg * 100) if previous_avg > 0 else 0
    
    # 判断趋势方向
    if change > 0.5:
        trend = "up"
        emoji = "📈"
    elif change < -0.5:
        trend = "down"
        emoji = "📉"
    else:
        trend = "stable"
        emoji = "➡️"
    
    # 预测未来 7 天
    if trend == "up":
        predicted = min(10, recent_avg + change)
    elif trend == "down":
        predicted = max(0, recent_avg - abs(change) * 1.5)  # 下降趋势加速
    else:
        predicted = recent_avg
    
    return {
        "skill": skill_name,
        "current": recent_avg,
        "previous": previous_avg,
        "change": change,
        "change_rate": change_rate,
        "trend": trend,
        "emoji": emoji,
        "predicted": predicted,
        "data_points": len(skill_data)
    }

def show_trend_analysis(days: int = 30):
    """显示趋势分析"""
    history = load_health_history(days)
    
    if not history:
        console.print("[yellow]暂无历史数据[/yellow]")
        return
    
    # 获取所有技能
    skills = set(d["skill"] for d in history)
    
    console.print(f"\n[bold]技能趋势分析（过去 {days} 天）[/bold]\n")
    
    table = Table(title="健康度趋势")
    table.add_column("技能", style="cyan")
    table.add_column("当前", justify="right")
    table.add_column("趋势")
    table.add_column("变化", justify="right")
    table.add_column("预测", justify="right")
    table.add_column("数据点", justify="right")
    
    trends = []
    
    for skill in sorted(skills):
        trend_data = calculate_trend(skill, history, min(7, len(history)//3))
        if trend_data:
            trends.append(trend_data)
    
    # 按变化率排序
    trends.sort(key=lambda x: x["change_rate"], reverse=True)
    
    for trend in trends[:15]:  # 显示前 15 个
        table.add_row(
            trend["skill"],
            f"{trend['current']:.1f}",
            f"{trend['emoji']} {trend['trend']}",
            f"{trend['change_rate']:+.1f}%",
            f"{trend['predicted']:.1f}",
            str(trend['data_points'])
        )
    
    console.print(table)
    
    # 警告：下降趋势的技能
    declining = [t for t in trends if t["trend"] == "down" and t["change_rate"] < -10]
    
    if declining:
        console.print(f"\n[bold red]⚠️ 注意：{len(declining)} 个技能健康度下降超过 10%[/bold red]\n")
        for trend in declining[:5]:
            console.print(f"- {trend['skill']}: {trend['current']:.1f} → {trend['predicted']:.1f} ({trend['change_rate']:.1f}%)")

def show_improvement_opportunities(days: int = 30):
    """显示改进机会"""
    history = load_health_history(days)
    
    if not history:
        return
    
    skills = set(d["skill"] for d in history)
    
    console.print(f"\n[bold]💡 改进机会[/bold]\n")
    
    opportunities = []
    
    for skill in skills:
        trend_data = calculate_trend(skill, history, 7)
        if trend_data and trend_data["trend"] == "down":
            # 分析下降原因
            reasons = []
            
            if trend_data["current"] < 5:
                reasons.append("健康度已低于 5 分")
            if trend_data["change_rate"] < -20:
                reasons.append("下降速度较快")
            if trend_data["data_points"] < 5:
                reasons.append("数据点较少")
            
            if reasons:
                opportunities.append({
                    "skill": skill,
                    "reasons": reasons,
                    "priority": "high" if trend_data["current"] < 5 else "medium"
                })
    
    if opportunities:
        # 按优先级排序
        opportunities.sort(key=lambda x: (0 if x["priority"] == "high" else 1))
        
        for opp in opportunities[:10]:
            priority_emoji = "🔴" if opp["priority"] == "high" else "🟡"
            console.print(f"{priority_emoji} **{opp['skill']}**")
            for reason in opp["reasons"]:
                console.print(f"   - {reason}")
            console.print()
    else:
        console.print("[green]✅ 暂无明显改进机会，所有技能状态良好！[/green]\n")

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="滚滚技能趋势预测")
    parser.add_argument("--trend", action="store_true", help="显示趋势分析")
    parser.add_argument("--opportunities", action="store_true", help="显示改进机会")
    parser.add_argument("--days", type=int, default=30, help="分析天数")
    
    args = parser.parse_args()
    
    if args.trend:
        show_trend_analysis(args.days)
    elif args.opportunities:
        show_improvement_opportunities(args.days)
    else:
        # 默认显示两者
        show_trend_analysis(args.days)
        show_improvement_opportunities(args.days)
