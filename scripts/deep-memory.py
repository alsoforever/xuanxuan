#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["rich"]
# ///
"""
旋旋深度记忆系统

功能：
- 跨会话记忆存储
- 个性化配置记忆
- 上下文感知
- 记忆检索与关联
"""

import json
from pathlib import Path
from datetime import datetime, timedelta
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

console = Console()

# 记忆目录
MEMORY_DIR = Path.home() / ".openclaw" / "data" / "gungun" / "memory"
MEMORY_DIR.mkdir(parents=True, exist_ok=True)

# 记忆文件
SESSION_MEMORY_FILE = MEMORY_DIR / "session_memory.json"
USER_PREFERENCES_FILE = MEMORY_DIR / "user_preferences.json"
CONTEXT_MEMORY_FILE = MEMORY_DIR / "context_memory.json"
LONG_TERM_MEMORY_FILE = MEMORY_DIR / "long_term_memory.json"

class MemorySystem:
    """记忆系统"""
    
    def __init__(self):
        self.session_memory = self._load_memory(SESSION_MEMORY_FILE)
        self.user_preferences = self._load_memory(USER_PREFERENCES_FILE)
        self.context_memory = self._load_memory(CONTEXT_MEMORY_FILE)
        self.long_term_memory = self._load_memory(LONG_TERM_MEMORY_FILE)
    
    def _load_memory(self, file_path: Path) -> dict:
        """加载记忆"""
        if file_path.exists():
            try:
                return json.loads(file_path.read_text(encoding='utf-8'))
            except:
                return {}
        return {}
    
    def _save_memory(self, file_path: Path, data: dict):
        """保存记忆"""
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')
    
    def save_session_memory(self, session_data: dict):
        """保存会话记忆"""
        if "sessions" not in self.session_memory:
            self.session_memory["sessions"] = []
        
        session_data["timestamp"] = datetime.now().isoformat()
        self.session_memory["sessions"].append(session_data)
        
        # 保留最近 100 次会话
        self.session_memory["sessions"] = self.session_memory["sessions"][-100:]
        
        self._save_memory(SESSION_MEMORY_FILE, self.session_memory)
        console.print("[green]✓ 会话记忆已保存[/green]\n")
    
    def remember_user_preference(self, key: str, value, category: str = "general"):
        """记忆用户偏好"""
        if category not in self.user_preferences:
            self.user_preferences[category] = {}
        
        self.user_preferences[category][key] = {
            "value": value,
            "updated_at": datetime.now().isoformat(),
            "confidence": 1.0
        }
        
        self._save_memory(USER_PREFERENCES_FILE, self.user_preferences)
        console.print(f"[green]✓ 已记忆偏好：{category}.{key} = {value}[/green]\n")
    
    def get_user_preference(self, key: str, category: str = "general", default=None):
        """获取用户偏好"""
        return self.user_preferences.get(category, {}).get(key, {}).get("value", default)
    
    def store_context(self, context_type: str, context_data: dict):
        """存储上下文"""
        if context_type not in self.context_memory:
            self.context_memory[context_type] = []
        
        context_data["timestamp"] = datetime.now().isoformat()
        self.context_memory[context_type].append(context_data)
        
        # 每个上下文类型保留最近 50 条
        self.context_memory[context_type] = self.context_memory[context_type][-50:]
        
        self._save_memory(CONTEXT_MEMORY_FILE, self.context_memory)
    
    def get_relevant_context(self, context_type: str, limit: int = 5) -> list:
        """获取相关上下文"""
        contexts = self.context_memory.get(context_type, [])
        return contexts[-limit:]
    
    def store_long_term_memory(self, memory_type: str, content: str, importance: float = 0.5):
        """存储长期记忆"""
        if "memories" not in self.long_term_memory:
            self.long_term_memory["memories"] = []
        
        memory = {
            "type": memory_type,
            "content": content,
            "importance": importance,
            "created_at": datetime.now().isoformat(),
            "access_count": 0,
            "last_accessed": None
        }
        
        self.long_term_memory["memories"].append(memory)
        
        # 记忆巩固（简化版）
        self._consolidate_memories()
        
        self._save_memory(LONG_TERM_MEMORY_FILE, self.long_term_memory)
    
    def _consolidate_memories(self):
        """记忆巩固"""
        if "memories" not in self.long_term_memory:
            return
        
        # 删除低重要性且长期未访问的记忆
        cutoff = datetime.now() - timedelta(days=90)
        
        consolidated = []
        for memory in self.long_term_memory["memories"]:
            # 解析时间（兼容旧版 Python）
            created_str = memory["created_at"][:19]
            created_at = datetime.strptime(created_str, "%Y-%m-%dT%H:%M:%S")
            
            # 高重要性记忆保留
            if memory["importance"] > 0.8:
                consolidated.append(memory)
            # 近期记忆保留
            elif created_at > cutoff:
                consolidated.append(memory)
            # 频繁访问的记忆保留
            elif memory["access_count"] > 5:
                consolidated.append(memory)
        
        self.long_term_memory["memories"] = consolidated
    
    def search_memories(self, query: str, limit: int = 10) -> list:
        """搜索记忆（简单关键词匹配）"""
        if "memories" not in self.long_term_memory:
            return []
        
        results = []
        query_lower = query.lower()
        
        for memory in self.long_term_memory["memories"]:
            # 关键词匹配
            if query_lower in memory["content"].lower() or query_lower in memory["type"].lower():
                memory["access_count"] += 1
                memory["last_accessed"] = datetime.now().isoformat()
                results.append(memory)
        
        # 按重要性和访问次数排序
        results.sort(key=lambda x: (x["importance"], x["access_count"]), reverse=True)
        
        # 保存更新
        self._save_memory(LONG_TERM_MEMORY_FILE, self.long_term_memory)
        
        return results[:limit]
    
    def get_memory_stats(self) -> dict:
        """获取记忆统计"""
        stats = {
            "session_count": len(self.session_memory.get("sessions", [])),
            "preference_categories": len(self.user_preferences),
            "context_types": len(self.context_memory),
            "long_term_memories": len(self.long_term_memory.get("memories", []))
        }
        
        # 记忆类型分布
        if "memories" in self.long_term_memory:
            type_dist = {}
            for memory in self.long_term_memory["memories"]:
                mem_type = memory["type"]
                type_dist[mem_type] = type_dist.get(mem_type, 0) + 1
            stats["memory_types"] = type_dist
        
        return stats

def show_memory_stats(memory_system: MemorySystem):
    """显示记忆统计"""
    console.print("\n[bold]🧠 旋旋深度记忆系统 - 统计报告[/bold]\n")
    
    stats = memory_system.get_memory_stats()
    
    table = Table(title="记忆存储统计")
    table.add_column("类型", style="cyan")
    table.add_column("数量", justify="right")
    
    table.add_row("会话记忆", str(stats["session_count"]))
    table.add_row("偏好分类", str(stats["preference_categories"]))
    table.add_row("上下文类型", str(stats["context_types"]))
    table.add_row("长期记忆", str(stats["long_term_memories"]))
    
    console.print(table)
    
    if "memory_types" in stats:
        console.print(f"\n[bold]记忆类型分布：[/bold]\n")
        for mem_type, count in stats["memory_types"].items():
            console.print(f"  - {mem_type}: {count}")
    
    console.print()

def demo_memory_system():
    """演示记忆系统"""
    console.print("[dim]演示记忆系统功能...[/dim]\n")
    
    memory = MemorySystem()
    
    # 保存会话记忆
    console.print("[bold]1. 保存会话记忆[/bold]\n")
    memory.save_session_memory({
        "session_id": "demo-session-001",
        "skills_used": ["code-review", "data-analysis"],
        "duration_minutes": 30,
        "outcome": "successful"
    })
    
    # 记忆用户偏好
    console.print("[bold]2. 记忆用户偏好[/bold]\n")
    memory.remember_user_preference("default_search_engine", "searxng", "tools")
    memory.remember_user_preference("report_format", "markdown", "output")
    memory.remember_user_preference("notification_email", "user@example.com", "contact")
    
    # 存储上下文
    console.print("[bold]3. 存储上下文[/bold]\n")
    memory.store_context("current_project", {
        "name": "旋旋进化计划",
        "phase": "长期进化",
        "status": "进行中"
    })
    
    # 存储长期记忆
    console.print("[bold]4. 存储长期记忆[/bold]\n")
    memory.store_long_term_memory(
        "skill_optimization",
        "地球人希望旋旋成为最智能、最安全、最可靠的技能管理系统",
        importance=0.9
    )
    memory.store_long_term_memory(
        "learning_preference",
        "地球人喜欢滚滚不贪多，持续优化进步的工作方式",
        importance=0.8
    )
    
    # 搜索记忆
    console.print("[bold]5. 搜索记忆[/bold]\n")
    results = memory.search_memories("地球人", limit=5)
    console.print(f"找到 {len(results)} 条相关记忆：\n")
    for result in results:
        console.print(f"  - [{result['type']}] {result['content'][:50]}... (重要性：{result['importance']})")
    
    # 显示统计
    show_memory_stats(memory)

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="旋旋深度记忆系统")
    parser.add_argument("--stats", action="store_true", help="显示记忆统计")
    parser.add_argument("--demo", action="store_true", help="演示记忆系统")
    parser.add_argument("--search", help="搜索记忆")
    parser.add_argument("--remember", help="记忆用户偏好")
    parser.add_argument("--key", help="偏好键")
    parser.add_argument("--value", help="偏好值")
    parser.add_argument("--category", default="general", help="偏好分类")
    
    args = parser.parse_args()
    
    memory = MemorySystem()
    
    if args.stats:
        show_memory_stats(memory)
    elif args.demo:
        demo_memory_system()
    elif args.search:
        results = memory.search_memories(args.search)
        if results:
            console.print(f"\n[bold]找到 {len(results)} 条记忆：[/bold]\n")
            for result in results:
                console.print(f"  - [{result['type']}] {result['content']}")
            console.print()
        else:
            console.print("[yellow]未找到相关记忆[/yellow]\n")
    elif args.remember:
        if args.key and args.value:
            memory.remember_user_preference(args.key, args.value, args.category)
        else:
            console.print("[yellow]请提供 --key 和 --value 参数[/yellow]\n")
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
