#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["rich"]
# ///
"""
滚滚技能健康度评分系统

根据使用数据计算每个技能的健康度评分（0-10 分）。
"""

import json
from pathlib import Path
from datetime import datetime, timedelta
from rich.console import Console
from rich.table import Table
from rich import print as rprint

console = Console()

# 数据目录
DATA_DIR = Path.home() / ".openclaw" / "data" / "gungun"
USAGE_DIR = DATA_DIR / "skill-usage"
HEALTH_DIR = DATA_DIR / "health-scores"

def get_all_skills():
    """获取所有技能列表"""
    skills_dir = Path.home() / ".openclaw" / "workspace" / "skills"
    if not skills_dir.exists():
        return []
    
    skills = []
    for item in skills_dir.iterdir():
        if item.is_dir() and not item.name.startswith(".") and item.name not in ["archive", "优化记录"]:
            skills.append(item.name)
    
    return sorted(skills)

def calculate_health_score(skill_name: str, days: int = 30):
    """
    计算技能健康度评分
    
    5 个维度，每个 0-10 分：
    - 使用频率（30%）：过去 7 天使用次数
    - 成功率（25%）：成功调用 / 总调用
    - 满意度（20%）：平均评分（如有）
    - 性能（15%）：平均响应时间
    - 维护（10%）：最后更新时间
    
    Returns:
        dict: 评分详情
    """
    # 直接实现获取数据的逻辑，避免导入问题
    import sys
    from pathlib import Path
    
    USAGE_DIR = Path.home() / ".openclaw" / "data" / "gungun" / "skill-usage"
    
    def get_usage_data_local(skill_name: str = None, days: int = 30):
        records = []
        from datetime import timedelta
        cutoff_date = datetime.now() - timedelta(days=days)
        
        for file in USAGE_DIR.glob("*.jsonl"):
            for line in file.read_text(encoding="utf-8").splitlines():
                try:
                    record = json.loads(line)
                    record_time = datetime.fromisoformat(record["timestamp"])
                    
                    if record_time >= cutoff_date:
                        if skill_name is None or record["skill"] == skill_name:
                            records.append(record)
                except:
                    continue
        
        return records
    
    get_usage_data = get_usage_data_local
    
    records = get_usage_data(skill_name, days)
    
    # 1. 使用频率（0-10 分）- 不再惩罚低频使用
    # 修改逻辑：低频不再扣分，只作为参考信息
    week_records = get_usage_data(skill_name, 7)
    usage_count = len(week_records)
    
    # 新逻辑：只要有使用就给满分，低频不扣分
    if usage_count == 0:
        usage_score = 7  # 无使用给中等偏上分（可能是备用技能）
    elif usage_count <= 2:
        usage_score = 8  # 低频但有用
    elif usage_count <= 5:
        usage_score = 9
    else:
        usage_score = 10  # 高频使用
    
    # 重要：使用频率不再作为负面指标
    # 低频技能可能是：备用技能、季节性技能、关键但少用的技能
    
    # 2. 成功率（0-10 分）
    if not records:
        success_score = 5  # 无数据给平均分
    else:
        success_rate = len([r for r in records if r["success"]]) / len(records) * 100
        # 优化：成功率低于 80% 时扣分更严厉
        if success_rate < 80:
            success_score = success_rate * 0.8  # 惩罚低成功率
        else:
            success_score = success_rate / 10
    
    # 3. 满意度（0-10 分）
    satisfaction_scores = [r["user_satisfaction"] for r in records if r.get("user_satisfaction")]
    if satisfaction_scores:
        # 优化：满意度权重提高，低分惩罚更重
        avg_satisfaction = sum(satisfaction_scores) / len(satisfaction_scores)
        if avg_satisfaction < 3:
            satisfaction_score = avg_satisfaction * 1.5  # 低分惩罚
        else:
            satisfaction_score = avg_satisfaction * 2  # 1-5 转换为 0-10
    else:
        satisfaction_score = 6  # 无评分给中等分（降低默认分）
    
    # 4. 性能（0-10 分）
    # 优化：调整阈值，更严格
    # 平均响应时间：<300ms=10 分，300-800ms=8 分，800-1500ms=6 分，1500-3000ms=4 分，>3000ms=2 分
    durations = [r["duration_ms"] for r in records if r.get("duration_ms")]
    if durations:
        avg_duration = sum(durations) / len(durations)
        if avg_duration < 300:
            performance_score = 10
        elif avg_duration < 800:
            performance_score = 8
        elif avg_duration < 1500:
            performance_score = 6
        elif avg_duration < 3000:
            performance_score = 4
        else:
            performance_score = 2
    else:
        performance_score = 6  # 无数据给中等分（降低默认分）
    
    # 5. 维护（0-10 分）
    # 最后更新时间：<30 天=10 分，30-60 天=8 分，60-90 天=6 分，>90 天=4 分
    skills_dir = Path.home() / ".openclaw" / "workspace" / "skills"
    skill_path = skills_dir / skill_name
    
    if skill_path.exists():
        last_modified = datetime.fromtimestamp(skill_path.stat().st_mtime)
        days_since_update = (datetime.now() - last_modified).days
        
        if days_since_update < 30:
            maintenance_score = 10
        elif days_since_update < 60:
            maintenance_score = 8
        elif days_since_update < 90:
            maintenance_score = 6
        else:
            maintenance_score = 4
    else:
        maintenance_score = 5
    
    # 🆕 6. 安全（0-10 分）- 新增安全维度
    # 基于技能类型和使用场景评估安全风险
    security_score = 8  # 默认中等偏上
    
    # 高风险技能类型扣分
    high_risk_keywords = ['shell', 'exec', 'eval', 'sudo', 'root', 'password', 'secret', 'key', 'token']
    skill_name_lower = skill_name.lower()
    
    if any(keyword in skill_name_lower for keyword in high_risk_keywords):
        security_score = 5  # 高风险技能默认 5 分
    
    # 检查技能是否有安全文档
    skill_doc = skill_path / "SKILL.md"
    if skill_doc.exists():
        content = skill_doc.read_text(encoding='utf-8').lower()
        if 'security' in content or 'safe' in content or 'privacy' in content:
            security_score += 2  # 有安全说明加分
    
    security_score = min(10, max(0, security_score))
    
    # 计算总分（加权平均）- 更新权重
    # 使用频率 25% + 成功率 25% + 满意度 20% + 性能 15% + 维护 10% + 安全 5%
    total_score = (
        usage_score * 0.25 +
        success_score * 0.25 +
        satisfaction_score * 0.20 +
        performance_score * 0.15 +
        maintenance_score * 0.10 +
        security_score * 0.05
    )
    
    return {
        "skill": skill_name,
        "timestamp": datetime.now().isoformat(),
        "scores": {
            "usage": round(usage_score, 1),
            "success": round(success_score, 1),
            "satisfaction": round(satisfaction_score, 1),
            "performance": round(performance_score, 1),
            "maintenance": round(maintenance_score, 1),
            "security": round(security_score, 1),  # 🆕 新增安全评分
        },
        "total": round(total_score, 1),
        "stats": {
            "usage_count_7d": usage_count,
            "total_records": len(records),
            "success_rate": round(success_rate if records else 0, 1),
            "avg_duration_ms": round(sum(durations) / len(durations), 0) if durations else 0,
            "days_since_update": days_since_update if skill_path.exists() else -1,
        }
    }

def get_health_level(score: float):
    """获取健康等级"""
    if score >= 8:
        return "🟢", "健康"
    elif score >= 6:
        return "🟡", "观察"
    elif score >= 4:
        return "🟠", "警告"
    else:
        return "🔴", "危险"

def save_health_report(report: dict):
    """保存健康度报告"""
    HEALTH_DIR.mkdir(parents=True, exist_ok=True)
    
    today = datetime.now().strftime("%Y-%m-%d")
    report_file = HEALTH_DIR / f"{today}.json"
    
    # 如果已有报告，追加
    if report_file.exists():
        data = json.loads(report_file.read_text(encoding="utf-8"))
        data["skills"].append(report)
    else:
        data = {"date": today, "skills": [report]}
    
    report_file.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

def show_health_summary(days: int = 30):
    """显示健康度摘要"""
    skills = get_all_skills()
    
    if not skills:
        console.print("[yellow]未找到技能[/yellow]")
        return
    
    console.print(f"\n[bold]技能健康度总览（基于过去 {days} 天数据）[/bold]\n")
    
    table = Table(title="技能健康度评分")
    table.add_column("技能", style="cyan")
    table.add_column("总分", justify="right")
    table.add_column("等级")
    table.add_column("使用频率", justify="right")
    table.add_column("成功率", justify="right")
    table.add_column("性能", justify="right")
    
    all_scores = []
    
    for skill in skills[:20]:  # 只显示前 20 个
        score_data = calculate_health_score(skill, days)
        all_scores.append(score_data)
        
        emoji, level = get_health_level(score_data["total"])
        
        table.add_row(
            skill,
            f"{score_data['total']:.1f}",
            f"{emoji} {level}",
            f"{score_data['scores']['usage']:.1f}",
            f"{score_data['scores']['success']:.1f}",
            f"{score_data['scores']['performance']:.1f}",
        )
        
        # 保存报告
        save_health_report(score_data)
    
    console.print(table)
    
    # 统计
    healthy = len([s for s in all_scores if s["total"] >= 8])
    warning = len([s for s in all_scores if 4 <= s["total"] < 6])
    danger = len([s for s in all_scores if s["total"] < 4])
    
    console.print(f"\n[bold]统计：[/bold]")
    console.print(f"健康：{healthy} 个 🟢")
    console.print(f"警告：{warning} 个 🟠")
    console.print(f"危险：{danger} 个 🔴")

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="滚滚技能健康度评分系统")
    parser.add_argument("--score", help="计算指定技能的健康度")
    parser.add_argument("--summary", action="store_true", help="显示健康度摘要")
    parser.add_argument("--days", type=int, default=30, help="统计天数（默认 30 天）")
    
    args = parser.parse_args()
    
    if args.score:
        score_data = calculate_health_score(args.score, args.days)
        emoji, level = get_health_level(score_data["total"])
        
        console.print(f"\n[bold]{args.score}[/bold] 健康度：{emoji} {score_data['total']:.1f} 分 ({level})\n")
        console.print(f"使用频率：{score_data['scores']['usage']:.1f}/10")
        console.print(f"成功率：{score_data['scores']['success']:.1f}/10")
        console.print(f"满意度：{score_data['scores']['satisfaction']:.1f}/10")
        console.print(f"性能：{score_data['scores']['performance']:.1f}/10")
        console.print(f"维护：{score_data['scores']['maintenance']:.1f}/10\n")
    elif args.summary:
        show_health_summary(args.days)
    else:
        parser.print_help()
