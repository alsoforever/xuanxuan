#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["rich"]
# ///
"""
旋旋 RAG 技能检索系统

功能：
- 向量数据库存储技能文档
- 语义搜索技能
- 智能推荐技能组合
- 知识图谱构建
"""

import json
import numpy as np
from pathlib import Path
from datetime import datetime
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

console = Console()

# RAG 数据目录
RAG_DIR = Path.home() / ".openclaw" / "data" / "gungun" / "rag"
RAG_DIR.mkdir(parents=True, exist_ok=True)

# 向量索引文件
SKILL_EMBEDDINGS_FILE = RAG_DIR / "skill_embeddings.json"
SKILL_INDEX_FILE = RAG_DIR / "skill_index.json"

class SimpleVectorizer:
    """简单向量化工具（TF-IDF 简化版）"""
    
    def __init__(self):
        self.vocabulary = {}
        self.idf = {}
        self.fitted = False
    
    def fit(self, documents: list):
        """拟合向量化工具"""
        # 构建词汇表
        all_words = set()
        doc_freq = {}
        
        for doc in documents:
            words = set(doc.lower().split())
            all_words.update(words)
            for word in words:
                doc_freq[word] = doc_freq.get(word, 0) + 1
        
        self.vocabulary = {word: idx for idx, word in enumerate(sorted(all_words))}
        
        # 计算 IDF
        n_docs = len(documents)
        for word, freq in doc_freq.items():
            self.idf[word] = np.log(n_docs / (freq + 1)) + 1
        
        self.fitted = True
    
    def transform(self, documents: list) -> np.ndarray:
        """转换为向量"""
        if not self.fitted:
            raise ValueError("请先调用 fit()")
        
        vectors = []
        for doc in documents:
            vector = np.zeros(len(self.vocabulary))
            words = doc.lower().split()
            
            for word in words:
                if word in self.vocabulary:
                    idx = self.vocabulary[word]
                    vector[idx] = self.idf.get(word, 1.0)
            
            # L2 归一化
            norm = np.linalg.norm(vector)
            if norm > 0:
                vector /= norm
            
            vectors.append(vector)
        
        return np.array(vectors)
    
    def fit_transform(self, documents: list) -> np.ndarray:
        """拟合并转换"""
        self.fit(documents)
        return self.transform(documents)

class RAGSkillRetriever:
    """RAG 技能检索器"""
    
    def __init__(self):
        self.vectorizer = SimpleVectorizer()
        self.skill_embeddings = None
        self.skill_index = self._load_index()
        self._load_embeddings()
    
    def _load_index(self) -> dict:
        """加载索引"""
        if SKILL_INDEX_FILE.exists():
            return json.loads(SKILL_INDEX_FILE.read_text(encoding='utf-8'))
        return {"skills": []}
    
    def _save_index(self):
        """保存索引"""
        SKILL_INDEX_FILE.write_text(json.dumps(self.skill_index, indent=2, ensure_ascii=False), encoding='utf-8')
    
    def _load_embeddings(self):
        """加载嵌入"""
        if SKILL_EMBEDDINGS_FILE.exists():
            data = json.loads(SKILL_EMBEDDINGS_FILE.read_text(encoding='utf-8"))
            if data["vocabulary"]:
                self.vectorizer.vocabulary = data["vocabulary"]
                self.vectorizer.idf = data["idf"]
                self.vectorizer.fitted = True
                self.skill_embeddings = np.array(data["embeddings"])
    
    def _save_embeddings(self):
        """保存嵌入"""
        data = {
            "vocabulary": self.vectorizer.vocabulary,
            "idf": self.vectorizer.idf,
            "embeddings": self.skill_embeddings.tolist() if self.skill_embeddings is not None else []
        }
        SKILL_EMBEDDINGS_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')
    
    def index_skill(self, skill_path: Path):
        """索引技能"""
        console.print(f"[dim]索引技能：{skill_path.name}[/dim]")
        
        # 读取 SKILL.md
        skill_doc = skill_path / "SKILL.md"
        if not skill_doc.exists():
            return
        
        content = skill_doc.read_text(encoding='utf-8")
        
        # 提取元数据
        skill_info = {
            "name": skill_path.name,
            "path": str(skill_path),
            "content": content[:5000],  # 限制长度
            "indexed_at": datetime.now().isoformat()
        }
        
        # 添加到索引
        self.skill_index["skills"].append(skill_info)
        self._save_index()
        
        # 重新计算嵌入
        self._rebuild_embeddings()
    
    def index_all_skills(self):
        """索引所有技能"""
        skills_dir = Path.home() / ".openclaw" / "workspace" / "skills"
        
        if not skills_dir.exists():
            console.print("[yellow]技能目录不存在[/yellow]\n")
            return
        
        console.print("[bold]📚 索引所有技能...[/bold]\n")
        
        for skill_path in skills_dir.iterdir():
            if skill_path.is_dir() and not skill_path.name.startswith('.'):
                if skill_path.name not in ['archive', '优化记录', 'skill-tracker']:
                    self.index_skill(skill_path)
        
        console.print(f"[green]✓ 已索引 {len(self.skill_index['skills'])} 个技能[/green]\n")
    
    def _rebuild_embeddings(self):
        """重新构建嵌入"""
        if not self.skill_index["skills"]:
            return
        
        documents = [skill["content"] for skill in self.skill_index["skills"]]
        self.skill_embeddings = self.vectorizer.fit_transform(documents)
        self._save_embeddings()
    
    def search(self, query: str, top_k: int = 10) -> list:
        """搜索技能"""
        if self.skill_embeddings is None or len(self.skill_index["skills"]) == 0:
            console.print("[yellow]请先索引技能（--index-all）[/yellow]\n")
            return []
        
        # 向量化查询
        query_vector = self.vectorizer.transform([query])[0]
        
        # 计算余弦相似度
        similarities = np.dot(self.skill_embeddings, query_vector)
        
        # 获取 top-k
        top_indices = np.argsort(similarities)[::-1][:top_k]
        
        results = []
        for idx in top_indices:
            if similarities[idx] > 0.1:  # 相似度阈值
                results.append({
                    **self.skill_index["skills"][idx],
                    "similarity": float(similarities[idx])
                })
        
        return results
    
    def recommend_skill_combination(self, task_description: str) -> list:
        """推荐技能组合"""
        console.print(f"[dim]分析任务：{task_description}[/dim]\n")
        
        # 搜索相关技能
        related_skills = self.search(task_description, top_k=10)
        
        if not related_skills:
            return []
        
        # 智能组合（简化版）
        combination = []
        
        # 总是包含搜索技能
        if any("search" in skill["name"].lower() for skill in related_skills):
            combination.append(related_skills[0])
        
        # 添加分析类技能
        analysis_keywords = ["analysis", "analytics", "review", "audit"]
        for skill in related_skills:
            if any(kw in skill["name"].lower() for kw in analysis_keywords):
                combination.append(skill)
                break
        
        # 添加报告类技能
        report_keywords = ["report", "generate", "export"]
        for skill in related_skills:
            if any(kw in skill["name"].lower() for kw in report_keywords):
                combination.append(skill)
                break
        
        return combination[:5]
    
    def build_knowledge_graph(self) -> dict:
        """构建知识图谱（简化版）"""
        console.print("[dim]构建技能知识图谱...[/dim]\n")
        
        graph = {
            "nodes": [],
            "edges": []
        }
        
        # 添加节点
        for skill in self.skill_index["skills"]:
            graph["nodes"].append({
                "id": skill["name"],
                "type": "skill",
                "path": skill["path"]
            })
        
        # 添加边（基于名称相似度）
        for i, skill1 in enumerate(self.skill_index["skills"]):
            for j, skill2 in enumerate(self.skill_index["skills"]):
                if i >= j:
                    continue
                
                # 简单相似度：名称共同词
                words1 = set(skill1["name"].lower().replace("-", " ").split())
                words2 = set(skill2["name"].lower().replace("-", " ").split())
                similarity = len(words1 & words2) / max(len(words1 | words2), 1)
                
                if similarity > 0.3:
                    graph["edges"].append({
                        "source": skill1["name"],
                        "target": skill2["name"],
                        "type": "similar",
                        "weight": similarity
                    })
        
        return graph
    
    def show_search_results(self, query: str, results: list):
        """显示搜索结果"""
        console.print(f"\n[bold]🔍 搜索结果：{query}[/bold]\n")
        
        if not results:
            console.print("[yellow]未找到相关技能[/yellow]\n")
            return
        
        table = Table(title=f"找到 {len(results)} 个相关技能")
        table.add_column("排名", justify="right")
        table.add_column("技能", style="cyan")
        table.add_column("相似度", justify="right")
        table.add_column("路径")
        
        for i, result in enumerate(results, 1):
            similarity_pct = result["similarity"] * 100
            table.add_row(
                str(i),
                result["name"],
                f"{similarity_pct:.1f}%",
                result["path"][:50] + "..."
            )
        
        console.print(table)
        console.print()

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="旋旋 RAG 技能检索系统")
    parser.add_argument("--index", action="store_true", help="索引所有技能")
    parser.add_argument("--index-skill", help="索引指定技能")
    parser.add_argument("--search", help="搜索技能")
    parser.add_argument("--top-k", type=int, default=10, help="返回结果数")
    parser.add_argument("--recommend", help="推荐技能组合")
    parser.add_argument("--graph", action="store_true", help="构建知识图谱")
    parser.add_argument("--stats", action="store_true", help="显示统计")
    
    args = parser.parse_args()
    
    retriever = RAGSkillRetriever()
    
    if args.index:
        retriever.index_all_skills()
    elif args.index_skill:
        skill_path = Path.home() / ".openclaw" / "workspace" / "skills" / args.index_skill
        if skill_path.exists():
            retriever.index_skill(skill_path)
        else:
            console.print(f"[yellow]技能 {args.index_skill} 不存在[/yellow]\n")
    elif args.search:
        results = retriever.search(args.search, args.top_k)
        retriever.show_search_results(args.search, results)
    elif args.recommend:
        combination = retriever.recommend_skill_combination(args.recommend)
        if combination:
            console.print(f"\n[bold]💡 推荐技能组合：{args.recommend}[/bold]\n")
            for i, skill in enumerate(combination, 1):
                console.print(f"{i}. {skill['name']} (相似度：{skill['similarity']*100:.1f}%)")
            console.print()
        else:
            console.print("[yellow]未找到相关技能[/yellow]\n")
    elif args.graph:
        graph = retriever.build_knowledge_graph()
        console.print(f"[green]✓ 知识图谱已构建[/green]")
        console.print(f"  节点数：{len(graph['nodes'])}")
        console.print(f"  边数：{len(graph['edges'])}\n")
        
        # 保存图谱
        graph_file = RAG_DIR / "skill_graph.json"
        graph_file.write_text(json.dumps(graph, indent=2, ensure_ascii=False), encoding='utf-8")
        console.print(f"[dim]图谱已保存：{graph_file}[/dim]\n")
    elif args.stats:
        console.print(f"\n[bold]📊 RAG 技能检索统计[/bold]\n")
        console.print(f"已索引技能：{len(retriever.skill_index['skills'])}")
        console.print(f"向量维度：{len(retriever.vectorizer.vocabulary) if retriever.vectorizer.vocabulary else 0}")
        console.print()
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
