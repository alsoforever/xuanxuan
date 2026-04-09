#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["rich"]
# ///
"""
旋旋预测性建议系统

功能：
- 基于使用模式预测需求
- 主动提醒技能优化
- 异常检测与预警
- 趋势预测
"""

import json
import numpy as np
from pathlib import Path
from datetime import datetime, timedelta
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

console = Console()

# 数据目录
DATA_DIR = Path.home() / ".openclaw" / "data" / "gungun"
USAGE_DIR = DATA_DIR / "skill-usage"
HEALTH_DIR = DATA_DIR / "health-scores"
PREDICTIONS_DIR = DATA_DIR / "predictions"
PREDICTIONS_DIR.mkdir(parents=True, exist_ok=True)

def load_usage_history(days: int = 30) -> list:
    """加载使用历史"""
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
    
    return records

def analyze_usage_patterns(records: list) -> dict:
    """分析使用模式"""
    patterns = {
        "by_skill": {},
        "by_hour": [0] * 24,
        "by_weekday": [0] * 7,
        "daily_trend": {},
        "failure_rate": {},
        "avg_duration": {}
    }
    
    for record in records:
        skill = record["skill"]
        timestamp = datetime.fromisoformat(record["timestamp"])
        
        # 按技能统计
        if skill not in patterns["by_skill"]:
            patterns["by_skill"][skill] = {
                "total": 0,
                "success": 0,
                "failures": 0,
                "durations": []
            }
        
        patterns["by_skill"][skill]["total"] += 1
        if record["success"]:
            patterns["by_skill"][skill]["success"] += 1
        else:
            patterns["by_skill"][skill]["failures"] += 1
        
        if record.get("duration_ms"):
            patterns["by_skill"][skill]["durations"].append(record["duration_ms"])
        
        # 按小时统计
        patterns["by_hour"][timestamp.hour] += 1
        
        # 按星期统计
        patterns["by_weekday"][timestamp.weekday()] += 1
        
        # 按天统计
        day_key = timestamp.strftime("%Y-%m-%d")
        patterns["daily_trend"][day_key] = patterns["daily_trend"].get(day_key, 0) + 1
    
    # 计算失败率和平均耗时
    for skill, data in patterns["by_skill"].items():
        if data["total"] > 0:
            patterns["failure_rate"][skill] = data["failures"] / data["total"] * 100
        
        if data["durations"]:
            patterns["avg_duration"][skill] = sum(data["durations"]) / len(data["durations"])
    
    return patterns

def predict_future_usage(patterns: dict, days_ahead: int = 7) -> dict:
    """预测未来使用"""
    predictions = {
        "high_usage_skills": [],
        "potential_failures": [],
        "performance_degradation": [],
        "optimization_opportunities": []
    }
    
    # 预测高使用技能
    for skill, data in patterns["by_skill"].items():
        if data["total"] > 10:  # 使用次数超过 10 次
            # 简单线性预测
            daily_avg = data["total"] / 30  # 假设 30 天数据
            predicted_usage = daily_avg * days_ahead
            
            if predicted_usage > 5:
                predictions["high_usage_skills"].append({
                    "skill": skill,
                    "predicted_usage": round(predicted_usage, 1),
                    "confidence": "high" if data["total"] > 50 else "medium"
                })
    
    # 预测潜在失败
    for skill, failure_rate in patterns["failure_rate"].items():
        if failure_rate > 10:  # 失败率超过 10%
            predictions["potential_failures"].append({
                "skill": skill,
                "failure_rate": round(failure_rate, 1),
                "risk": "high" if failure_rate > 20 else "medium"
            })
    
    # 预测性能下降
    for skill, avg_duration in patterns["avg_duration"].items():
        if avg_duration > 3000:  # 平均耗时超过 3 秒
            predictions["performance_degradation"].append({
                "skill": skill,
                "avg_duration_ms": round(avg_duration, 0),
                "severity": "high" if avg_duration > 5000 else "medium"
            })
    
    # 优化机会
    for skill, data in patterns["by_skill"].items():
        if data["total"] > 20 and data["failures"] == 0:
            # 高频且无失败，可能是核心技能
            predictions["optimization_opportunities"].append({
                "skill": skill,
                "reason": "高频核心技能，建议持续优化",
                "priority": "high"
            })
        elif data["total"] < 3 and data["failures"] > 0:
            # 低频但有失败，可能应该移除
            predictions["optimization_opportunities"].append({
                "skill": skill,
                "reason": "低频且有失败，建议评估是否保留",
                "priority": "low"
            })
    
    return predictions

def detect_anomalies(records: list) -> list:
    """检测异常"""
    anomalies = []
    
    # 按技能分组
    by_skill = {}
    for record in records:
        skill = record["skill"]
        if skill not in by_skill:
            by_skill[skill] = []
        by_skill[skill].append(record)
    
    for skill, skill_records in by_skill.items():
        if len(skill_records) < 5:
            continue
        
        # 计算统计量
        durations = [r.get("duration_ms", 0) for r in skill_records if r.get("duration_ms")]
        if not durations:
            continue
        
        mean = np.mean(durations)
        std = np.std(durations)
        
        # 检测异常值（超过 2 个标准差）
        for record in skill_records:
            duration = record.get("duration_ms", 0)
            if duration and abs(duration - mean) > 2 * std:
                anomalies.append({
                    "type": "duration_anomaly",
                    "skill": skill,
                    "value": duration,
                    "expected": round(mean, 0),
                    "deviation": round(abs(duration - mean) / std, 1),
                    "timestamp": record["timestamp"]
                })
        
        # 检测失败率突增
        recent_records = skill_records[-10:]  # 最近 10 次
        recent_failure_rate = len([r for r in recent_records if not r["success"]]) / len(recent_records) * 100
        
        overall_failure_rate = len([r for r in skill_records if not r["success"]]) / len(skill_records) * 100
        
        if recent_failure_rate > overall_failure_rate * 2 and recent_failure_rate > 20:
            anomalies.append({
                "type": "failure_rate_spike",
                "skill": skill,
                "recent_rate": round(recent_failure_rate, 1),
                "overall_rate": round(overall_failure_rate, 1),
                "timestamp": datetime.now().isoformat()
            })
    
    return anomalies

def generate_recommendations(patterns: dict, predictions: dict, anomalies: list) -> list:
    """生成建议"""
    recommendations = []
    
    # 基于预测的建议
    for pred in predictions["potential_failures"]:
        recommendations.append({
            "type": "preventive",
            "priority": "high" if pred["risk"] == "high" else "medium",
            "skill": pred["skill"],
            "action": f"检查 {pred['skill']} 的失败原因，失败率 {pred['failure_rate']}%",
            "reason": "预测到潜在失败风险"
        })
    
    for pred in predictions["performance_degradation"]:
        recommendations.append({
            "type": "optimization",
            "priority": "high" if pred["severity"] == "high" else "medium",
            "skill": pred["skill"],
            "action": f"优化 {pred['skill']} 性能，当前平均耗时 {pred['avg_duration_ms']}ms",
            "reason": "性能下降预警"
        })
    
    # 基于异常的建议
    for anomaly in anomalies[:5]:  # 最多 5 个
        if anomaly["type"] == "duration_anomaly":
            recommendations.append({
                "type": "investigation",
                "priority": "medium",
                "skill": anomaly["skill"],
                "action": f"调查 {anomaly['skill']} 异常耗时（{anomaly['value']}ms vs 预期 {anomaly['expected']}ms）",
                "reason": f"检测到异常（偏差 {anomaly['deviation']}σ）"
            })
        elif anomaly["type"] == "failure_rate_spike":
            recommendations.append({
                "type": "urgent",
                "priority": "high",
                "skill": anomaly["skill"],
                "action": f"紧急检查 {anomaly['skill']}，失败率从 {anomaly['overall_rate']}% 飙升到 {anomaly['recent_rate']}%",
                "reason": "失败率异常突增"
            })
    
    # 基于使用模式的建议
    for skill, data in patterns["by_skill"].items():
        if data["total"] > 50 and not any(r["skill"] == skill for r in recommendations):
            recommendations.append({
                "type": "maintenance",
                "priority": "low",
                "skill": skill,
                "action": f"{skill} 使用频繁（{data['total']} 次），建议定期维护",
                "reason": "高频使用技能"
            })
    
    # 按优先级排序
    priority_order = {"urgent": 0, "preventive": 1, "optimization": 2, "investigation": 3, "maintenance": 4}
    recommendations.sort(key=lambda x: (priority_order.get(x["type"], 5), x["priority"]))
    
    return recommendations

def save_predictions(predictions: dict, recommendations: list):
    """保存预测结果"""
    timestamp = datetime.now().strftime("%Y%m%d")
    output_file = PREDICTIONS_DIR / f"predictions_{timestamp}.json"
    
    output_data = {
        "prediction_time": datetime.now().isoformat(),
        "predictions": predictions,
        "recommendations": recommendations
    }
    
    output_file.write_text(json.dumps(output_data, indent=2, ensure_ascii=False), encoding='utf-8')
    
    return str(output_file)

def show_predictions(patterns: dict, predictions: dict, anomalies: list, recommendations: list):
    """显示预测结果"""
    console.print("\n[bold]🔮 旋旋预测性建议报告[/bold]\n")
    
    # 使用模式摘要
    console.print(f"[dim]分析数据：{sum(d['total'] for d in patterns['by_skill'].values())} 次技能调用[/dim]\n")
    
    # 预测高使用技能
    if predictions["high_usage_skills"]:
        console.print("[bold]📈 预测高使用技能（未来 7 天）[/bold]\n")
        table = Table()
        table.add_column("技能", style="cyan")
        table.add_column("预测使用次数", justify="right")
        table.add_column("置信度")
        
        for pred in sorted(predictions["high_usage_skills"], key=lambda x: x["predicted_usage"], reverse=True)[:5]:
            table.add_row(
                pred["skill"],
                str(pred["predicted_usage"]),
                pred["confidence"]
            )
        
        console.print(table)
        console.print()
    
    # 潜在失败预警
    if predictions["potential_failures"]:
        console.print("[bold]⚠️ 潜在失败预警[/bold]\n")
        for pred in predictions["potential_failures"]:
            emoji = "🔴" if pred["risk"] == "high" else "🟠"
            console.print(f"{emoji} {pred['skill']}: 失败率 {pred['failure_rate']}%")
        console.print()
    
    # 性能下降预警
    if predictions["performance_degradation"]:
        console.print("[bold]🐌 性能下降预警[/bold]\n")
        for pred in predictions["performance_degradation"]:
            emoji = "🔴" if pred["severity"] == "high" else "🟠"
            console.print(f"{emoji} {pred['skill']}: 平均耗时 {pred['avg_duration_ms']}ms")
        console.print()
    
    # 异常检测
    if anomalies:
        console.print(f"[bold]🚨 检测到 {len(anomalies)} 个异常[/bold]\n")
        for anomaly in anomalies[:3]:
            if anomaly["type"] == "duration_anomaly":
                console.print(f"⚠️ {anomaly['skill']}: 异常耗时 {anomaly['value']}ms（预期 {anomaly['expected']}ms）")
            elif anomaly["type"] == "failure_rate_spike":
                console.print(f"🔴 {anomaly['skill']}: 失败率突增 {anomaly['overall_rate']}% → {anomaly['recent_rate']}%")
        console.print()
    
    # 建议列表
    if recommendations:
        console.print("[bold]💡 建议行动[/bold]\n")
        
        for i, rec in enumerate(recommendations[:10], 1):
            priority_emoji = {"high": "🔴", "medium": "🟠", "low": "🟢"}.get(rec["priority"], "⚪")
            type_emoji = {
                "urgent": "🚨",
                "preventive": "🛡️",
                "optimization": "⚡",
                "investigation": "🔍",
                "maintenance": "🔧"
            }.get(rec["type"], "📌")
            
            console.print(f"{i}. {type_emoji} {priority_emoji} {rec['action']}")
            console.print(f"   [dim]原因：{rec['reason']}[/dim]\n")
    
    # 保存结果
    output_file = save_predictions(predictions, recommendations)
    console.print(f"[dim]📁 报告已保存：{output_file}[/dim]\n")

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="旋旋预测性建议系统")
    parser.add_argument("--predict", action="store_true", help="生成预测")
    parser.add_argument("--days", type=int, default=30, help="分析天数（默认 30 天）")
    parser.add_argument("--ahead", type=int, default=7, help="预测天数（默认 7 天）")
    
    args = parser.parse_args()
    
    if args.predict:
        console.print("[dim]加载使用历史...[/dim]")
        records = load_usage_history(args.days)
        
        if not records:
            console.print("[yellow]暂无使用数据，无法生成预测[/yellow]\n")
            return
        
        console.print(f"[dim]分析使用模式...[/dim]")
        patterns = analyze_usage_patterns(records)
        
        console.print(f"[dim]生成预测...[/dim]")
        predictions = predict_future_usage(patterns, args.ahead)
        
        console.print(f"[dim]检测异常...[/dim]")
        anomalies = detect_anomalies(records)
        
        console.print(f"[dim]生成建议...[/dim]")
        recommendations = generate_recommendations(patterns, predictions, anomalies)
        
        show_predictions(patterns, predictions, anomalies, recommendations)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
