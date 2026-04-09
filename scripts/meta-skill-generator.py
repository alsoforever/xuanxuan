#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["rich", "jinja2"]
# ///
"""
旋旋元技能系统 - 自动生成技能

功能：
- 根据需求自动生成技能模板
- 技能代码框架生成
- 自动测试生成
- 文档自动生成
"""

import json
from pathlib import Path
from datetime import datetime
from jinja2 import Template
from rich.console import Console
from rich.prompt import Prompt
from rich.panel import Panel

console = Console()

# 技能模板目录
TEMPLATES_DIR = Path(__file__).parent / "meta_skill_templates"
TEMPLATES_DIR.mkdir(exist_ok=True)

def create_skill_templates():
    """创建技能模板"""
    
    # SKILL.md 模板
    skill_template = """---
name: {{ skill_name }}
description: {{ description }}
author: {{ author }}
version: 1.0.0
metadata: {"clawdbot":{"emoji":"{{ emoji }}","requires":{"bins":["python3"]}}}
---

# {{ skill_name }} - {{ description }}

**Slogan：** {{ slogan }}

---

## 📋 技能描述

{{ description_long }}

---

## 🛠️ 使用命令

```bash
# 基本用法
uv run scripts/{{ script_name }}.py [参数]

# 示例
uv run scripts/{{ script_name }}.py --help
```

---

## 💚 滚滚的话

{{ closing_message }}

---

**创建人：** {{ author }}  
**创建时间：** {{ creation_time }}  
**状态：** ✅ 完成

"""
    
    # Python 脚本模板
    script_template = """#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["rich"]
# ///
"""
    script_template += f'''
"""
{chr(35)} {chr(35)} {{ description }}

功能：
- 功能 1
- 功能 2
- 功能 3
"""

import argparse
from pathlib import Path
from rich.console import Console

console = Console()

def main():
    parser = argparse.ArgumentParser(description="{{ description }}")
    parser.add_argument("--input", help="输入参数")
    parser.add_argument("--output", help="输出参数")
    
    args = parser.parse_args()
    
    console.print("[bold]{{ skill_name }}[/bold] 运行中...\\n")
    
    # TODO: 实现主要逻辑
    console.print("[green]✓ 完成[/green]\\n")

if __name__ == "__main__":
    main()
'''
    
    # 保存模板
    (TEMPLATES_DIR / "skill.md.jinja").write_text(skill_template, encoding='utf-8')
    (TEMPLATES_DIR / "script.py.jinja").write_text(script_template, encoding='utf-8')
    
    console.print("[green]✓ 技能模板已创建[/green]\n")

def generate_skill_from_description(description: str, skill_name: str = None) -> dict:
    """根据描述生成技能"""
    
    console.print(f"[dim]分析需求：{description}[/dim]\n")
    
    # 简单分析（实际应该用 LLM）
    generated_name = skill_name or f"auto-skill-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    
    skill_info = {
        "skill_name": generated_name,
        "description": description[:100],
        "author": "旋旋元技能系统",
        "emoji": "🤖",
        "slogan": "自动生成，智能高效",
        "description_long": f"此技能由旋旋元技能系统自动生成，用于：{description}",
        "script_name": generated_name.replace("-", "_"),
        "creation_time": datetime.now().isoformat(),
        "closing_message": "此技能由旋旋自动生成，如有问题请联系滚滚～"
    }
    
    return skill_info

def create_skill_structure(skill_info: dict, output_dir: Path) -> dict:
    """创建技能结构"""
    
    skill_path = output_dir / skill_info["skill_name"]
    scripts_path = skill_path / "scripts"
    
    console.print(f"[dim]创建技能目录：{skill_path}[/dim]")
    
    # 创建目录
    skill_path.mkdir(parents=True, exist_ok=True)
    scripts_path.mkdir(parents=True, exist_ok=True)
    
    # 生成 SKILL.md
    skill_md = f"""---
name: {skill_info["skill_name"]}
description: {skill_info["description"]}
author: {skill_info["author"]}
version: 1.0.0
metadata: {{"clawdbot":{{"emoji":"{skill_info["emoji"]}","requires":{{"bins":["python3"]}}}}}}
---

# {skill_info["skill_name"]} - {skill_info["description"]}

**Slogan：** {skill_info["slogan"]}

---

## 📋 技能描述

{skill_info["description_long"]}

---

## 🛠️ 使用命令

```bash
# 基本用法
uv run scripts/{skill_info["script_name"]}.py [参数]

# 示例
uv run scripts/{skill_info["script_name"]}.py --help
```

---

## 💚 滚滚的话

{skill_info["closing_message"]}

---

**创建人：** {skill_info["author"]}  
**创建时间：** {skill_info["creation_time"]}  
**状态：** ✅ 自动生成

"""
    
    (skill_path / "SKILL.md").write_text(skill_md, encoding='utf-8')
    
    # 生成 Python 脚本
    script_py = f"""#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["rich"]
# ///
"""
    script_py += f'''
"""
{skill_info["description"]}

功能：
- 自动生成的功能 1
- 自动生成的功能 2
- 自动生成的功能 3
"""

import argparse
from pathlib import Path
from rich.console import Console

console = Console()

def main():
    parser = argparse.ArgumentParser(description="{skill_info["description"]}")
    parser.add_argument("--input", help="输入参数")
    parser.add_argument("--output", help="输出参数")
    parser.add_argument("--verbose", action="store_true", help="详细输出")
    
    args = parser.parse_args()
    
    console.print(f"[bold]{skill_info["skill_name"]}[/bold] 运行中...\\n")
    
    # TODO: 实现主要逻辑
    if args.verbose:
        console.print("[dim]详细模式已启用[/dim]\\n")
    
    console.print("[green]✓ 完成[/green]\\n")

if __name__ == "__main__":
    main()
'''
    
    script_path = scripts_path / f"{skill_info['script_name']}.py"
    script_path.write_text(script_py, encoding='utf-8')
    script_path.chmod(0o755)
    
    # 生成 README
    readme = f"""# {skill_info["skill_name"]}

**自动生成时间：** {skill_info["creation_time"]}

**描述：** {skill_info["description"]}

---

## 安装

```bash
# 此技能已自动生成到：{skill_path}
```

## 使用

```bash
uv run scripts/{skill_info["script_name"]}.py --help
```

## 待实现

- [ ] 实现主要功能
- [ ] 添加测试
- [ ] 完善文档

---

*此技能由旋旋元技能系统自动生成*

"""
    
    (skill_path / "README.md").write_text(readme, encoding='utf-8')
    
    # 生成 TODO
    todo = f"""# {skill_info["skill_name"]} 待办事项

## 功能实现

- [ ] 实现核心功能
- [ ] 添加错误处理
- [ ] 优化性能

## 测试

- [ ] 编写单元测试
- [ ] 编写集成测试
- [ ] 手动测试

## 文档

- [ ] 完善 SKILL.md
- [ ] 添加使用示例
- [ ] 更新 README

## 优化

- [ ] 代码审查
- [ ] 性能优化
- [ ] 安全检查

---

*生成时间：{skill_info["creation_time"]}*

"""
    
    (skill_path / "TODO.md").write_text(todo, encoding='utf-8')
    
    return {
        "skill_path": str(skill_path),
        "files_created": [
            "SKILL.md",
            f"scripts/{skill_info['script_name']}.py",
            "README.md",
            "TODO.md"
        ]
    }

def generate_test_template(skill_info: dict, skill_path: Path) -> str:
    """生成测试模板"""
    
    test_content = f"""#!/usr/bin/env python3
"""
    test_content += f'''
"""
{skill_info["skill_name"]} 测试

自动生成的测试模板
"""

import unittest
from pathlib import Path
import sys

# 添加脚本路径
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

class Test{skill_info["skill_name"].replace("-", "_").title().replace("_", "")}(unittest.TestCase):
    """测试类"""
    
    def setUp(self):
        """测试前准备"""
        pass
    
    def tearDown(self):
        """测试后清理"""
        pass
    
    def test_basic_functionality(self):
        """测试基本功能"""
        # TODO: 实现测试
        self.assertTrue(True)
    
    def test_input_validation(self):
        """测试输入验证"""
        # TODO: 实现测试
        pass
    
    def test_error_handling(self):
        """测试错误处理"""
        # TODO: 实现测试
        pass

if __name__ == "__main__":
    unittest.main()
'''
    
    test_path = skill_path / "tests" / f"test_{skill_info['script_name']}.py"
    test_path.parent.mkdir(parents=True, exist_ok=True)
    test_path.write_text(test_content, encoding='utf-8')
    
    return str(test_path)

def show_skill_info(skill_info: dict, creation_result: dict):
    """显示技能信息"""
    
    console.print("\n[bold]🤖 旋旋元技能 - 技能生成报告[/bold]\n")
    
    console.print(Panel(
        f"[bold]技能名称：[/bold] {skill_info['skill_name']}\n"
        f"[bold]描述：[/bold] {skill_info['description']}\n"
        f"[bold]作者：[/bold] {skill_info['author']}\n"
        f"[bold]创建时间：[/bold] {skill_info['creation_time']}\n",
        title="📋 技能信息",
        border_style="cyan"
    ))
    
    console.print(f"\n[green]✓ 技能结构已创建：{creation_result['skill_path']}[/green]\n")
    
    console.print("[bold]📁 创建的文件：[/bold]\n")
    for file in creation_result["files_created"]:
        console.print(f"  ✅ {file}")
    
    console.print(f"\n[dim]📝 下一步：编辑 {creation_result['skill_path']}/TODO.md 查看待办事项[/dim]\n")

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="旋旋元技能系统 - 自动生成技能")
    parser.add_argument("--generate", action="store_true", help="生成技能")
    parser.add_argument("--description", "-d", help="技能描述")
    parser.add_argument("--name", "-n", help="技能名称")
    parser.add_argument("--output", "-o", help="输出目录（默认：skills 目录）")
    parser.add_argument("--with-tests", action="store_true", help="生成测试模板")
    parser.add_argument("--create-templates", action="store_true", help="创建模板文件")
    
    args = parser.parse_args()
    
    skills_dir = Path.home() / ".openclaw" / "workspace" / "skills"
    output_dir = Path(args.output) if args.output else skills_dir
    
    if args.create_templates:
        create_skill_templates()
    elif args.generate:
        if not args.description:
            args.description = Prompt.ask("请输入技能描述")
        
        skill_info = generate_skill_from_description(args.description, args.name)
        creation_result = create_skill_structure(skill_info, output_dir)
        
        if args.with_tests:
            test_path = generate_test_template(skill_info, Path(creation_result["skill_path"]))
            console.print(f"[green]✓ 测试模板已创建：{test_path}[/green]\n")
        
        show_skill_info(skill_info, creation_result)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
