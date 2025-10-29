#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LJWX-Stock AI执行平台 | 增强版Execution Contract Generator
从需求文档生成Claude可执行任务契约，支持智能任务分解和上下文感知

优化特性：
- 智能需求解析和任务分类
- 上下文感知的契约生成
- 多格式需求文件支持
- 质量门禁自动配置
- 完整的验证和校验机制
"""

import argparse
import hashlib
import json
import os
import re
import sys
import asyncio
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field

# 尝试导入可选依赖
try:
    import yaml
    HAS_YAML = True
except ImportError:
    HAS_YAML = False
    yaml = None

try:
    import frontmatter
    HAS_FRONTMATTER = True
except ImportError:
    HAS_FRONTMATTER = False
    frontmatter = None

# -------------------------------
# 配置常量（可根据项目结构调整）
# -------------------------------
REPO_ROOT = Path(__file__).resolve().parents[1]
REQ_DIR = REPO_ROOT / "requirements" / "structured"
OUT_DIR = REPO_ROOT / "development" / "tasks"
ARCH_DIR = REPO_ROOT / "docs" / "architecture"
PROCESS_CONTRACT = REPO_ROOT / "docs" / "process" / "development-standards.md"

# 默认设计上下文文件
DEFAULT_DESIGN_CONTEXT = [
    "docs/architecture/system_optimization_summary.md",
    "docs/architecture/系统架构设计.md",
    "docs/architecture/技术选型方案.md",
    "docs/architecture/implementation_roadmap.md",
    "docs/requirements/04-technical-specifications.md",
    "docs/requirements/07-api-specification.md",
    "docs/requirements/06-implementation-roadmap.md"
]

# 质量门禁配置
QUALITY_GATE_PRESETS = {
    "strict": ["lint", "typecheck", "unit_test", "integration_test", "security_scan", "build"],
    "standard": ["lint", "typecheck", "unit_test", "security_scan"],
    "minimal": ["lint", "typecheck", "unit_test"]
}

# 默认审阅人
DEFAULT_REVIEWERS = ["bruno.gao"]

# 任务类型映射
TASK_TYPE_MAPPING = {
    "login": "auth",
    "authentication": "auth",
    "权限": "auth",
    "rbac": "auth",
    "用户管理": "auth",
    "接口": "api",
    "api": "api",
    "数据": "data",
    "数据库": "data",
    "模型": "data",
    "前端": "frontend",
    "界面": "frontend",
    "ui": "frontend",
    "页面": "frontend",
    "测试": "testing",
    "文档": "documentation",
    "部署": "infrastructure",
    "监控": "infrastructure"
}

@dataclass
class TaskConfig:
    """任务配置"""
    reviewers: List[str] = field(default_factory=lambda: DEFAULT_REVIEWERS.copy())
    quality_gates: List[str] = field(default_factory=lambda: QUALITY_GATE_PRESETS["standard"].copy())
    design_context: List[str] = field(default_factory=lambda: DEFAULT_DESIGN_CONTEXT.copy())
    assignee: Optional[str] = None
    priority_override: Optional[str] = None

class RequirementClassifier:
    """需求分类器"""

    def __init__(self):
        self.patterns = {
            "auth": {
                "keywords": ["登录", "认证", "权限", "rbac", "鉴权", "用户管理"],
                "phases": ["development"],
                "types": ["backend", "frontend"],
                "deliverables": {
                    "backend": [
                        "src/auth/services/auth_service.py",
                        "src/auth/models/user.py",
                        "src/auth/api/auth.py",
                        "tests/auth/test_auth_service.py"
                    ],
                    "frontend": [
                        "src/views/Login.vue",
                        "src/components/auth/",
                        "src/stores/auth.ts",
                        "tests/auth/Login.spec.ts"
                    ]
                }
            },
            "api": {
                "keywords": ["接口", "api", "服务", "service"],
                "phases": ["development"],
                "types": ["backend"],
                "deliverables": {
                    "backend": [
                        "src/api/{module}.py",
                        "src/services/{module}_service.py",
                        "src/models/{module}.py",
                        "tests/api/test_{module}.py"
                    ]
                }
            },
            "data": {
                "keywords": ["数据", "数据库", "模型", "存储", "表"],
                "phases": ["development"],
                "types": ["backend", "database"],
                "deliverables": {
                    "backend": [
                        "src/models/{entity}.py",
                        "migrations/{version}_create_{table}.sql",
                        "tests/models/test_{entity}.py"
                    ]
                }
            },
            "frontend": {
                "keywords": ["前端", "界面", "页面", "组件", "ui"],
                "phases": ["development"],
                "types": ["frontend"],
                "deliverables": {
                    "frontend": [
                        "src/views/{feature}.vue",
                        "src/components/{feature}/",
                        "src/stores/{feature}.ts",
                        "tests/{feature}.spec.ts"
                    ]
                }
            },
            "testing": {
                "keywords": ["测试", "qa", "验证"],
                "phases": ["testing"],
                "types": ["testing"],
                "deliverables": {
                    "testing": [
                        "tests/integration/test_{feature}.py",
                        "tests/e2e/{feature}.spec.ts",
                        "tests/performance/{feature}_benchmark.py"
                    ]
                }
            },
            "documentation": {
                "keywords": ["文档", "说明", "手册"],
                "phases": ["review"],
                "types": ["documentation"],
                "deliverables": {
                    "documentation": [
                        "docs/api/{feature}.md",
                        "docs/user-guide/{feature}.md",
                        "README.md"
                    ]
                }
            }
        }

    def classify_requirement(self, req: Dict[str, Any]) -> List[Dict[str, Any]]:
        """分类需求并生成任务"""
        text = (req.get("title", "") + " " + req.get("description", "")).lower()
        rid = req.get("id", "unknown")
        title = req.get("title", "Untitled")
        priority = req.get("priority", "P2")

        # 查找匹配的任务类型
        matched_tasks = []
        for task_type, config in self.patterns.items():
            if any(keyword in text for keyword in config["keywords"]):
                # 生成对应类型的任务
                for task_type_name in config["types"]:
                    task = self._create_task(
                        rid, title, priority, task_type_name, config, req
                    )
                    matched_tasks.append(task)

        # 如果没有匹配的类型，生成通用任务
        if not matched_tasks:
            task = self._create_generic_task(rid, title, priority, req)
            matched_tasks.append(task)

        return matched_tasks

    def _create_task(self, rid: str, title: str, priority: str,
                     task_type: str, config: Dict[str, Any],
                     req: Dict[str, Any]) -> Dict[str, Any]:
        """创建特定类型的任务"""
        type_code = {
            "backend": "BE",
            "frontend": "FE",
            "database": "DB",
            "testing": "TEST",
            "documentation": "DOC",
            "infrastructure": "OPS"
        }.get(task_type, "TASK")

        task_id = f"T-{type_code}-{rid.upper().replace('-', '_')}"

        deliverables = []
        for d_type, d_list in config["deliverables"].items():
            for deliverable in d_list:
                # 替换占位符
                path = deliverable.replace("{module}", rid.lower())
                path = path.replace("{feature}", rid.lower())
                path = path.replace("{entity}", rid.lower())
                path = path.replace("{table}", f"{rid.lower()}_table")
                path = path.replace("{version}", "001")
                deliverables.append({
                    "path": path,
                    "type": d_type,
                    "description": f"{task_type.title()} {deliverable}"
                })

        return {
            "task_id": task_id,
            "requirement_id": rid,
            "title": f"[{task_type.upper()}] {title}",
            "phase": config["phases"][0] if config["phases"] else "development",
            "type": task_type,
            "priority": priority,
            "deliverables": deliverables
        }

    def _create_generic_task(self, rid: str, title: str, priority: str,
                           req: Dict[str, Any]) -> Dict[str, Any]:
        """创建通用任务"""
        task_id = f"T-TASK-{rid.upper().replace('-', '_')}"

        # 根据需求描述猜测任务类型
        text = (req.get("title", "") + " " + req.get("description", "")).lower()
        task_type = "backend"  # 默认

        if any(word in text for word in ["前端", "界面", "页面"]):
            task_type = "frontend"
        elif any(word in text for word in ["数据", "数据库"]):
            task_type = "database"
        elif any(word in text for word in ["测试", "验证"]):
            task_type = "testing"
        elif any(word in text for word in ["文档", "说明"]):
            task_type = "documentation"

        type_code = {
            "backend": "BE",
            "frontend": "FE",
            "database": "DB",
            "testing": "TEST",
            "documentation": "DOC",
            "infrastructure": "OPS"
        }.get(task_type, "TASK")

        deliverables = self._get_generic_deliverables(task_type, rid)

        return {
            "task_id": task_id,
            "requirement_id": rid,
            "title": f"[{task_type.upper()}] {title}",
            "phase": "development",
            "type": task_type,
            "priority": priority,
            "deliverables": deliverables
        }

    def _get_generic_deliverables(self, task_type: str, rid: str) -> List[Dict[str, str]]:
        """获取通用交付物"""
        templates = {
            "backend": [
                {"path": f"src/api/{rid.lower()}.py", "type": "code", "description": f"{rid} API接口"},
                {"path": f"src/services/{rid.lower()}_service.py", "type": "code", "description": f"{rid} 业务逻辑"},
                {"path": f"tests/api/test_{rid.lower()}.py", "type": "test", "description": f"{rid} API测试"}
            ],
            "frontend": [
                {"path": f"src/views/{rid.title()}.vue", "type": "code", "description": f"{rid} 页面组件"},
                {"path": f"src/components/{rid.lower()}/", "type": "code", "description": f"{rid} 子组件"},
                {"path": f"tests/{rid.lower()}.spec.ts", "type": "test", "description": f"{rid} 组件测试"}
            ],
            "database": [
                {"path": f"src/models/{rid.lower()}.py", "type": "code", "description": f"{rid} 数据模型"},
                {"path": f"migrations/001_create_{rid.lower()}_table.sql", "type": "code", "description": f"{rid} 表结构"},
                {"path": f"tests/models/test_{rid.lower()}.py", "type": "test", "description": f"{rid} 模型测试"}
            ],
            "testing": [
                {"path": f"tests/integration/test_{rid.lower()}.py", "type": "test", "description": f"{rid} 集成测试"},
                {"path": f"tests/e2e/{rid.lower()}.spec.ts", "type": "test", "description": f"{rid} 端到端测试"}
            ],
            "documentation": [
                {"path": f"docs/{rid.lower()}.md", "type": "doc", "description": f"{rid} 功能文档"},
                {"path": f"docs/api/{rid.lower()}.md", "type": "doc", "description": f"{rid} API文档"}
            ]
        }

        return templates.get(task_type, templates["backend"])

class ContractGenerator:
    """执行契约生成器"""

    def __init__(self, config: Optional[TaskConfig] = None):
        self.config = config or TaskConfig()
        self.classifier = RequirementClassifier()

    def find_requirements(self, directory: Path) -> List[Path]:
        """查找需求文件"""
        files = []
        if directory.exists():
            for ext in ("*.md", "*.markdown", "*.yaml", "*.yml"):
                files.extend(list(directory.glob(ext)))
        return sorted(files)

    def parse_requirement(self, file_path: Path) -> Dict[str, Any]:
        """解析需求文件"""
        content = file_path.read_text(encoding="utf-8")
        data: Dict[str, Any] = {}

        # 优先使用 FrontMatter
        if HAS_FRONTMATTER and file_path.suffix.lower() in (".md", ".markdown"):
            try:
                post = frontmatter.loads(content)
                data = post.metadata
                data["description"] = post.content
            except Exception:
                # FrontMatter解析失败，使用正则表达式
                data = self._parse_markdown_content(content)
        elif file_path.suffix.lower() in (".yaml", ".yml") and HAS_YAML:
            try:
                data = yaml.safe_load(content) or {}
            except Exception as e:
                print(f"[WARN] YAML解析失败 {file_path}: {e}")
                data = {}
        else:
            # 使用简单解析
            data = self._parse_markdown_content(content)

        # 最低字段保证
        data.setdefault("id", file_path.stem)
        data.setdefault("title", data.get("id", file_path.stem))
        data.setdefault("priority", "P2")
        data.setdefault("description", "")

        return data

    def _parse_markdown_content(self, content: str) -> Dict[str, Any]:
        """解析Markdown内容"""
        data = {}
        lines = content.splitlines()

        # 提取ID
        for line in lines:
            if line.startswith("id:"):
                data["id"] = line.split(":", 1)[1].strip()
                break
        else:
            # 从文件名提取ID
            data["id"] = lines[0].strip("# ").strip() if lines else "unknown"

        # 提取标题
        for line in lines:
            if line.startswith("# "):
                data["title"] = line.lstrip("# ").strip()
                break
        else:
            data["title"] = data["id"]

        # 提取优先级
        for line in lines:
            if line.startswith("priority:"):
                data["priority"] = line.split(":", 1)[1].strip()
                break

        # 提取描述（取前20行作为描述）
        description_lines = []
        for line in lines:
            line = line.strip()
            if line and not line.startswith("#") and not line.startswith("---"):
                if line.startswith("id:") or line.startswith("priority:") or line.startswith("title:"):
                    continue
                description_lines.append(line)
                if len(description_lines) >= 20:
                    break

        data["description"] = "\n".join(description_lines)
        return data

    def generate_tasks(self, req: Dict[str, Any]) -> List[Dict[str, Any]]:
        """生成任务列表"""
        return self.classifier.classify_requirement(req)

    def enrich_contract(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """丰富契约内容"""
        contract = dict(task)

        # 添加配置信息
        contract["assignee"] = self.config.assignee
        if self.config.priority_override:
            contract["priority"] = self.config.priority_override

        # 添加流程契约
        contract["process_contract"] = str(PROCESS_CONTRACT.relative_to(REPO_ROOT)) if PROCESS_CONTRACT.exists() else ""

        # 添加设计上下文
        contract["design_context"] = [
            p for p in self.config.design_context
            if (REPO_ROOT / p).exists()
        ]

        # 添加质量门禁
        contract["quality_gates"] = self.config.quality_gates

        # 添加审阅人
        contract["reviewers"] = self.config.reviewers

        # 添加禁止操作
        contract["forbidden"] = [
            "修改 requirements 原始文件",
            "擅自更改架构契约/安全契约",
            "跨阶段开发非本任务 deliverables",
            "引入未经批准的第三方库",
            "提交未通过质量门禁的产物",
            "硬编码敏感信息（密钥、密码等）"
        ]

        # 添加输出Schema
        contract["output_schema"] = {
            "files": [{
                "path": "string",
                "content": "string",
                "type": "string"
            }],
            "self_check": {
                "lint_ok": "boolean",
                "typecheck_ok": "boolean",
                "tests_coverage": "number",
                "security_scan_passed": "boolean",
                "notes": "string"
            },
            "next_phase": "string"
        }

        # 添加创建时间和哈希
        raw = json.dumps(contract, ensure_ascii=False, sort_keys=True).encode("utf-8")
        contract["hash"] = hashlib.sha256(raw).hexdigest()
        contract["created_at"] = datetime.utcnow().isoformat() + "Z"

        return contract

    def validate_contract(self, contract: Dict[str, Any]) -> Optional[str]:
        """验证契约格式"""
        required_fields = [
            "task_id", "requirement_id", "title", "phase", "type",
            "priority", "deliverables", "process_contract",
            "design_context", "quality_gates", "reviewers",
            "forbidden", "output_schema"
        ]

        missing = [field for field in required_fields if field not in contract]
        if missing:
            return f"缺少必备字段: {missing}"

        if not isinstance(contract.get("deliverables"), list) or not contract["deliverables"]:
            return "deliverables 不能为空"

        # 验证交付物格式
        for i, deliverable in enumerate(contract["deliverables"]):
            if isinstance(deliverable, dict):
                required_deliverable_fields = ["path", "type", "description"]
                missing_deliverable = [f for f in required_deliverable_fields if f not in deliverable]
                if missing_deliverable:
                    return f"deliverables[{i}] 缺少字段: {missing_deliverable}"
            elif isinstance(deliverable, str):
                # 转换为字典格式
                contract["deliverables"][i] = {
                    "path": deliverable,
                    "type": "unknown",
                    "description": deliverable
                }

        return None

    def write_contract(self, contract: Dict[str, Any]) -> Path:
        """写入契约文件"""
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        file_path = OUT_DIR / f"{contract['task_id']}.json"

        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(contract, f, ensure_ascii=False, indent=2)

        return file_path

    async def generate_all_contracts(self,
                                      req_dir: Optional[Path] = None,
                                      config: Optional[TaskConfig] = None) -> List[Path]:
        """生成所有契约"""
        if config:
            self.config = config

        req_dir = req_dir or REQ_DIR
        req_files = self.find_requirements(req_dir)

        if not req_files:
            print(f"[WARN] 未找到需求文件：{req_dir}")
            return []

        generated_files = []

        for req_file in req_files:
            print(f"处理需求文件: {req_file}")

            try:
                # 解析需求
                req = self.parse_requirement(req_file)

                # 生成任务
                tasks = self.generate_tasks(req)

                for task in tasks:
                    # 丰富契约
                    contract = self.enrich_contract(task)

                    # 验证契约
                    error = self.validate_contract(contract)
                    if error:
                        print(f"[ERROR] {task['task_id']} 验证失败: {error}")
                        continue

                    # 写入文件
                    output_file = self.write_contract(contract)
                    generated_files.append(output_file)
                    print(f"[OK] 生成契约: {output_file}")

            except Exception as e:
                print(f"[ERROR] 处理 {req_file} 失败: {str(e)}")

        return generated_files

def create_schema_file():
    """创建契约Schema文件"""
    schema = {
        "$schema": "http://json-schema.org/draft-07/schema#",
        "title": "Claude Execution Contract Schema",
        "description": "LJWX-Stock AI执行平台 - Claude执行契约标准",
        "version": "2.0.0",
        "type": "object",
        "required": [
            "task_id", "requirement_id", "title", "phase", "type", "priority",
            "deliverables", "process_contract", "design_context", "quality_gates",
            "reviewers", "forbidden", "output_schema"
        ],
        "properties": {
            "task_id": {
                "type": "string",
                "pattern": "^T-[A-Z]{2,4}-[A-Z0-9_]+$",
                "description": "任务唯一标识符"
            },
            "requirement_id": {
                "type": "string",
                "description": "关联的需求ID"
            },
            "title": {
                "type": "string",
                "description": "任务标题"
            },
            "phase": {
                "type": "string",
                "enum": ["design", "development", "testing", "review"],
                "description": "执行阶段"
            },
            "type": {
                "type": "string",
                "enum": ["backend", "frontend", "database", "testing", "documentation", "infrastructure"],
                "description": "任务类型"
            },
            "priority": {
                "type": "string",
                "enum": ["P0", "P1", "P2", "P3"],
                "description": "任务优先级"
            },
            "assignee": {
                "type": "string",
                "description": "任务分配人"
            },
            "deliverables": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": ["path", "type", "description"],
                    "properties": {
                        "path": {"type": "string"},
                        "type": {"type": "string"},
                        "description": {"type": "string"}
                    }
                },
                "description": "必须交付的文件列表"
            },
            "process_contract": {
                "type": "string",
                "description": "流程标准文档路径"
            },
            "design_context": {
                "type": "array",
                "items": {"type": "string"},
                "description": "设计上下文文件列表"
            },
            "quality_gates": {
                "type": "array",
                "items": {"type": "string"},
                "description": "质量门禁列表"
            },
            "reviewers": {
                "type": "array",
                "items": {"type": "string"},
                "description": "审阅人列表"
            },
            "forbidden": {
                "type": "array",
                "items": {"type": "string"},
                "description": "禁止操作列表"
            },
            "output_schema": {
                "type": "object",
                "description": "输出格式约束"
            },
            "hash": {
                "type": "string",
                "description": "契约内容哈希"
            },
            "created_at": {
                "type": "string",
                "format": "date-time",
                "description": "创建时间"
            }
        }
    }

    schema_file = REPO_ROOT / "contracts_schema" / "execution_contract_schema.json"
    schema_file.parent.mkdir(parents=True, exist_ok=True)

    with open(schema_file, "w", encoding="utf-8") as f:
        json.dump(schema, f, indent=2, ensure_ascii=False)

    return schema_file

async def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="LJWX-Stock AI执行平台 - 增强版Execution Contract Generator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  # 生成所有契约
  python utils/generate_execution_contract.py

  # 指定单个需求文件
  python utils/generate_execution_contract.py --req requirements/structured/REQ-2025-0101.md

  # 指定审阅人和质量门禁
  python utils/generate_execution_contract.py --reviewers bruno.gao alice --quality strict

  # 指定任务分配人
  python utils/generate_execution_contract.py --assignee john.doe
        """
    )

    parser.add_argument("--req", help="指定单个需求文件（可选）")
    parser.add_argument("--reviewers", nargs="*", default=DEFAULT_REVIEWERS,
                       help=f"指定审阅人（默认: {' '.join(DEFAULT_REVIEWERS)}）")
    parser.add_argument("--quality", choices=list(QUALITY_GATE_PRESETS.keys()),
                       default="standard", help="质量门禁级别（默认: standard）")
    parser.add_argument("--assignee", help="指定任务分配人")
    parser.add_argument("--priority", help="覆盖任务优先级")
    parser.add_argument("--create-schema", action="store_true", help="创建契约Schema文件")
    parser.add_argument("--no-default-context", action="store_true",
                       help="不附带默认design_context")

    args = parser.parse_args()

    # 创建Schema文件
    if args.create_schema:
        schema_file = create_schema_file()
        print(f"[OK] Schema文件已创建: {schema_file}")
        return

    # 创建任务配置
    config = TaskConfig(
        reviewers=args.reviewers,
        quality_gates=QUALITY_GATE_PRESETS[args.quality],
        assignee=args.assignee,
        priority_override=args.priority
    )

    if args.no_default_context:
        config.design_context = []

    # 创建生成器
    generator = ContractGenerator(config)

    # 处理需求文件
    if args.req:
        req_file = Path(args.req)
        if not req_file.exists():
            print(f"[ERROR] 需求文件不存在: {req_file}")
            return 1

        req_files = [req_file]
    else:
        req_files = generator.find_requirements(REQ_DIR)

    if not req_files:
        print(f"[WARN] 未找到需求文件：{REQ_DIR}")
        print("请确保需求文件存在于 requirements/structured/ 目录中")
        return 0

    print(f"找到 {len(req_files)} 个需求文件")

    # 生成契约
    generated_files = await generator.generate_all_contracts()

    if generated_files:
        print(f"\n🎉 成功生成 {len(generated_files)} 个任务契约:")
        for file_path in generated_files:
            print(f"   📄 {file_path}")

        print(f"\n📊 生成统计:")
        req_count = len(req_files)
        task_count = len(generated_files)
        avg_tasks_per_req = task_count / req_count if req_count > 0 else 0

        print(f"   需求文件: {req_count}")
        print(f"   生成任务: {task_count}")
        print(f"   平均每需求: {avg_tasks_per_req:.1f} 个任务")

        # 按类型统计
        type_stats = {}
        for file_path in generated_files:
            with open(file_path, 'r') as f:
                contract = json.load(f)
                task_type = contract.get('type', 'unknown')
                type_stats[task_type] = type_stats.get(task_type, 0) + 1

        print(f"   任务类型分布:")
        for task_type, count in sorted(type_stats.items()):
            print(f"     {task_type}: {count}")
    else:
        print("❌ 未生成任何契约，请检查错误信息")
        return 1

    return 0

if __name__ == "__main__":
    exit(asyncio.run(main()))