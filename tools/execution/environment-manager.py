#!/usr/bin/env python3
"""
执行环境管理器
为Claude执行准备和管理环境

功能：
1. 上下文打包 - 将所有允许Claude访问的信息打包
2. 工具链配置 - 配置代码生成、测试、验证工具
3. 执行参数设置 - 设置模型参数、超时和重试策略
4. 监控配置 - 设置执行过程的监控和日志
5. 环境清理 - 执行完成后的清理工作
"""

import json
import os
import shutil
import tempfile
import subprocess
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime
import hashlib

@dataclass
class ExecutionEnvironment:
    """执行环境"""
    environment_id: str
    workspace_path: str
    context_package: Dict[str, Any]
    toolchain_config: Dict[str, Any]
    execution_params: Dict[str, Any]
    monitoring_config: Dict[str, Any]
    created_at: str

@dataclass
class ContextPackage:
    """上下文包"""
    documents: Dict[str, str]
    schemas: Dict[str, Any]
    constraints: List[str]
    examples: List[Dict[str, Any]]

@dataclass
class ToolchainConfig:
    """工具链配置"""
    validators: List[Dict[str, Any]]
    formatters: List[Dict[str, Any]]
    testers: List[Dict[str, Any]]
    linters: List[Dict[str, Any]]

@dataclass
class ExecutionParams:
    """执行参数"""
    model_parameters: Dict[str, Any]
    timeout_settings: Dict[str, Any]
    retry_strategy: Dict[str, Any]
    resource_limits: Dict[str, Any]

class EnvironmentManager:
    """执行环境管理器"""

    def __init__(self, workspace_root: str = "execution/ready"):
        self.workspace_root = Path(workspace_root)
        self.current_env = None
        self.temp_dirs = []

        # 环境配置
        self.default_params = {
            "model_parameters": {
                "temperature": 0.1,
                "max_tokens": 4000,
                "top_p": 0.95,
                "frequency_penalty": 0.0,
                "presence_penalty": 0.0
            },
            "timeout_settings": {
                "execution_timeout": 7200,  # 2小时
                "response_timeout": 300,   # 5分钟
                "heartbeat_interval": 30   # 30秒
            },
            "retry_strategy": {
                "max_retries": 3,
                "retry_delay": 60,  # 60秒
                "backoff_factor": 2
            },
            "resource_limits": {
                "max_memory": "2GB",
                "max_cpu_cores": 4,
                "max_disk_space": "1GB"
            }
        }

    def prepare_execution_context(self, execution_contract: Dict[str, Any]) -> ExecutionEnvironment:
        """准备执行上下文"""
        print(f"🔧 准备执行上下文: {execution_contract.get('execution_contract_id', 'unknown')}")

        # 生成环境ID
        environment_id = f"env-{datetime.now().strftime('%Y%m%d%H%M%S')}-{hashlib.md5(str(execution_contract).encode()).hexdigest()[:8]}"

        # 创建工作空间
        workspace_path = self.workspace_root / environment_id
        workspace_path.mkdir(parents=True, exist_ok=True)

        # 创建子目录
        subdirs = [
            "context", "tools", "config", "workspace",
            "src", "tests", "docs", "reports"
        ]
        for subdir in subdirs:
            (workspace_path / subdir).mkdir(exist_ok=True)

        # 准备上下文包
        context_package = self._prepare_context_package(execution_contract, workspace_path)

        # 配置工具链
        toolchain_config = self._configure_toolchain(execution_contract, workspace_path)

        # 设置执行参数
        execution_params = self._setup_execution_params(execution_contract)

        # 配置监控
        monitoring_config = self._setup_monitoring(execution_contract, workspace_path)

        # 创建环境对象
        environment = ExecutionEnvironment(
            environment_id=environment_id,
            workspace_path=str(workspace_path),
            context_package=context_package.__dict__,
            toolchain_config=toolchain_config.__dict__,
            execution_params=execution_params.__dict__,
            monitoring_config=monitoring_config,
            created_at=datetime.now().isoformat()
        )

        # 保存环境配置
        self._save_environment_config(environment, workspace_path)

        self.current_env = environment
        return environment

    def _prepare_context_package(self, execution_contract: Dict[str, Any], workspace_path: Path) -> ContextPackage:
        """准备上下文包"""
        print(f"📦 准备上下文包...")

        documents = {}
        schemas = {}
        constraints = []
        examples = []

        # 处理执行上下文
        exec_context = execution_contract.get("execution_context", {})

        # 加载允许的输入文件
        allowed_inputs = exec_context.get("allowed_inputs", [])
        for input_file in allowed_inputs:
            if Path(input_file).exists():
                try:
                    with open(input_file, 'r', encoding='utf-8') as f:
                        content = f.read()
                    file_name = Path(input_file).name
                    documents[file_name] = content
                except Exception as e:
                    print(f"⚠️ 警告: 无法读取文件 {input_file}: {e}")

        # 处理参考文档
        ref_docs = exec_context.get("reference_documents", {})
        for doc_name, content in ref_docs.items():
            documents[doc_name] = content

        # 保存文档到上下文目录
        context_dir = workspace_path / "context"
        for doc_name, content in documents.items():
            file_path = context_dir / doc_name
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)

        # 处理输出模式
        output_schema = execution_contract.get("output_schema", {})
        schemas = {
            "code_files": output_schema.get("code_files", {}),
            "test_files": output_schema.get("test_files", {}),
            "documentation": output_schema.get("documentation", {})
        }

        # 处理禁止模式
        forbidden_patterns = exec_context.get("forbidden_patterns", [])
        constraints.extend(forbidden_patterns)

        # 处理示例
        prompt_template = execution_contract.get("prompt_template", {})
        examples = prompt_template.get("examples", [])

        return ContextPackage(
            documents=documents,
            schemas=schemas,
            constraints=constraints,
            examples=examples
        )

    def _configure_toolchain(self, execution_contract: Dict[str, Any], workspace_path: Path) -> ToolchainConfig:
        """配置工具链"""
        print(f"🛠️ 配置工具链...")

        # 验证器配置
        validators = [
            {
                "name": "schema_validator",
                "type": "builtin",
                "config": {
                    "strict_mode": True,
                    "allow_extra_fields": False
                }
            },
            {
                "name": "code_quality_validator",
                "type": "builtin",
                "config": {
                    "lint_check": True,
                    "format_check": True,
                    "complexity_check": True
                }
            },
            {
                "name": "security_validator",
                "type": "builtin",
                "config": {
                    "secret_scan": True,
                    "injection_scan": True
                }
            }
        ]

        # 格式化工具配置
        formatters = [
            {
                "name": "python_formatter",
                "type": "external",
                "command": "black",
                "args": ["--line-length", "88"],
                "file_patterns": ["*.py"]
            },
            {
                "name": "javascript_formatter",
                "type": "external",
                "command": "prettier",
                "args": ["--write"],
                "file_patterns": ["*.js", "*.ts", "*.vue", "*.json"]
            }
        ]

        # 测试工具配置
        testers = [
            {
                "name": "python_tester",
                "type": "external",
                "command": "pytest",
                "args": ["-v", "--tb=short"],
                "file_patterns": ["test_*.py", "*_test.py"]
            },
            {
                "name": "javascript_tester",
                "type": "external",
                "command": "npm",
                "args": ["test"],
                "file_patterns": ["*.test.js", "*.spec.js"]
            }
        ]

        # Linter工具配置
        linters = [
            {
                "name": "python_linter",
                "type": "external",
                "command": "ruff",
                "args": ["check"],
                "file_patterns": ["*.py"]
            },
            {
                "name": "typescript_linter",
                "type": "external",
                "command": "eslint",
                "args": ["."],
                "file_patterns": ["*.ts", "*.vue"]
            }
        ]

        # 创建工具配置文件
        tools_dir = workspace_path / "tools"
        tool_config = {
            "validators": validators,
            "formatters": formatters,
            "testers": testers,
            "linters": linters
        }

        with open(tools_dir / "toolchain.json", 'w', encoding='utf-8') as f:
            json.dump(tool_config, f, indent=2)

        return ToolchainConfig(
            validators=validators,
            formatters=formatters,
            testers=testers,
            linters=linters
        )

    def _setup_execution_params(self, execution_contract: Dict[str, Any]) -> ExecutionParams:
        """设置执行参数"""
        print(f"⚙️ 设置执行参数...")

        # 合并默认参数和契约特定参数
        execution_limits = execution_contract.get("execution_limits", {})

        # 模型参数
        model_parameters = self.default_params["model_parameters"].copy()
        if "model_parameters" in execution_limits:
            model_parameters.update(execution_limits["model_parameters"])

        # 超时设置
        timeout_settings = self.default_params["timeout_settings"].copy()
        if "timeout_settings" in execution_limits:
            timeout_settings.update(execution_limits["timeout_settings"])

        # 重试策略
        retry_strategy = self.default_params["retry_strategy"].copy()
        if "retry_strategy" in execution_limits:
            retry_strategy.update(execution_limits["retry_strategy"])

        # 资源限制
        resource_limits = self.default_params["resource_limits"].copy()
        if "resource_limits" in execution_limits:
            resource_limits.update(execution_limits["resource_limits"])

        return ExecutionParams(
            model_parameters=model_parameters,
            timeout_settings=timeout_settings,
            retry_strategy=retry_strategy,
            resource_limits=resource_limits
        )

    def _setup_monitoring(self, execution_contract: Dict[str, Any], workspace_path: Path) -> Dict[str, Any]:
        """设置监控"""
        print(f"📊 设置监控...")

        monitoring_config = {
            "logging": {
                "level": "INFO",
                "format": "structured",
                "file_path": str(workspace_path / "logs" / "execution.log"),
                "max_file_size": "10MB",
                "backup_count": 5
            },
            "metrics": {
                "enabled": True,
                "collect_interval": 30,  # 30秒
                "metrics": [
                    "memory_usage",
                    "cpu_usage",
                    "disk_usage",
                    "file_count",
                    "code_lines"
                ]
            },
            "alerts": {
                "enabled": True,
                "thresholds": {
                    "memory_usage_percent": 80,
                    "cpu_usage_percent": 70,
                    "disk_usage_percent": 90,
                    "execution_timeout": 7200
                }
            },
            "tracing": {
                "enabled": True,
                "include_prompt": True,
                "include_response": True,
                "include_metadata": True
            }
        }

        # 创建日志目录
        logs_dir = workspace_path / "logs"
        logs_dir.mkdir(exist_ok=True)

        # 创建监控配置文件
        config_dir = workspace_path / "config"
        with open(config_dir / "monitoring.json", 'w', encoding='utf-8') as f:
            json.dump(monitoring_config, f, indent=2)

        return monitoring_config

    def _save_environment_config(self, environment: ExecutionEnvironment, workspace_path: Path):
        """保存环境配置"""
        config = {
            "environment_id": environment.environment_id,
            "workspace_path": environment.workspace_path,
            "created_at": environment.created_at,
            "context_package": environment.context_package,
            "toolchain_config": environment.toolchain_config,
            "execution_params": environment.execution_params,
            "monitoring_config": environment.monitoring_config
        }

        with open(workspace_path / "environment.json", 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)

    def setup_monitoring(self, work_item: Dict[str, Any]) -> Dict[str, Any]:
        """设置监控"""
        if not self.current_env:
            raise ValueError("没有活动环境，请先准备执行上下文")

        print(f"📊 设置监控: {work_item.get('title', 'unknown')}")

        monitoring_config = self.current_env.monitoring_config

        # 根据工作项类型调整监控
        work_item_type = work_item.get("type", "")
        complexity = work_item.get("complexity", "medium")

        if work_item_type in ["backend", "frontend"]:
            monitoring_config["metrics"]["metrics"].extend([
                "api_response_time",
                "error_rate",
                "request_count"
            ])

        if complexity == "complex":
            monitoring_config["alerts"]["thresholds"]["memory_usage_percent"] = 70
            monitoring_config["alerts"]["thresholds"]["cpu_usage_percent"] = 60

        # 创建监控脚本
        self._create_monitoring_scripts(self.current_env.workspace_path, monitoring_config)

        return monitoring_config

    def _create_monitoring_scripts(self, workspace_path: Path, config: Dict[str, Any]):
        """创建监控脚本"""
        scripts_dir = workspace_path / "scripts"
        scripts_dir.mkdir(exist_ok=True)

        # 监控脚本
        monitor_script = '''#!/bin/bash
# 监控脚本

echo "开始监控..."

while true; do
    # 检查内存使用
    MEMORY_USAGE=$(ps -o pid,ppid,cmd,%mem,%cpu --sort=-%mem -C python | head -2 | tail -1 | awk '{print $4}' | sed 's/%//')
    MEMORY_USAGE_INT=${MEMORY_USAGE%.*}

    if [ "$MEMORY_USAGE_INT" -gt 80 ]; then
        echo "警告: 内存使用率过高: $MEMORY_USAGE%"
        # 发送告警
    fi

    # 检查文件数量
    FILE_COUNT=$(find . -name "*.py" -o -name "*.js" -o -name "*.ts" | wc -l)
    echo "文件数量: $FILE_COUNT"

    sleep 30
done
'''

        with open(scripts_dir / "monitor.sh", 'w', encoding='utf-8') as f:
            f.write(monitor_script)

        # 设置执行权限
        os.chmod(scripts_dir / "monitor.sh", 0o755)

    def cleanup_environment(self, execution_id: str = None):
        """清理环境"""
        if execution_id:
            workspace_path = self.workspace_root / execution_id
            if workspace_path.exists():
                print(f"🧹 清理环境: {execution_id}")
                shutil.rmtree(workspace_path)
        elif self.current_env:
            print(f"🧹 清理当前环境: {self.current_env.environment_id}")
            shutil.rmtree(self.current_env.workspace_path)
            self.current_env = None

    def get_active_environment(self) -> Optional[ExecutionEnvironment]:
        """获取活动环境"""
        return self.current_env

    def list_environments(self) -> List[Dict[str, Any]]:
        """列出所有环境"""
        environments = []

        if self.workspace_root.exists():
            for env_dir in self.workspace_root.iterdir():
                if env_dir.is_dir():
                    env_file = env_dir / "environment.json"
                    if env_file.exists():
                        try:
                            with open(env_file, 'r', encoding='utf-8') as f:
                                env_data = json.load(f)
                            environments.append(env_data)
                        except Exception as e:
                            print(f"⚠️ 警告: 无法读取环境配置 {env_file}: {e}")

        return environments

    def create_workspace_files(self, workspace_path: Path, execution_contract: Dict[str, Any]):
        """创建工作空间文件"""
        print(f"📁 创建工作空间文件...")

        # 创建项目结构
        src_dir = workspace_path / "workspace" / "src"
        tests_dir = workspace_path / "workspace" / "tests"
        docs_dir = workspace_path / "workspace" / "docs"

        # 创建Python包结构
        (src_dir / "__init__.py").touch()
        (src_dir / "api").mkdir(exist_ok=True)
        (src_dir / "services").mkdir(exist_ok=True)
        (src_dir / "models").mkdir(exist_ok=True)
        (src_dir / "utils").mkdir(exist_ok=True)

        # 创建测试结构
        (tests_dir / "__init__.py").touch()
        (tests_dir / "unit").mkdir(exist_ok=True)
        (tests_dir / "integration").mkdir(exist_ok=True)

        # 创建配置文件
        self._create_config_files(workspace_path, execution_contract)

        # 创建示例文件
        self._create_example_files(workspace_path, execution_contract)

    def _create_config_files(self, workspace_path: Path, execution_contract: Dict[str, Any]):
        """创建配置文件"""
        config_dir = workspace_path / "workspace" / "config"

        # Python配置
        pyproject_content = {
            "tool": {
                "black": {
                    "line-length": 88,
                    "target-version": ['py311']
                },
                "ruff": {
                    "line-length": 88,
                    "select": ["E", "F", "W", "C90", "I", "N", "UP", "B"],
                    "ignore": ["E501"]
                },
                "pytest": {
                    "testpaths": ["tests"],
                    "python_files": ["test_*.py", "*_test.py"],
                    "addopts": "-v --tb=short"
                }
            }
        }

        with open(config_dir / "pyproject.toml", 'w', encoding='utf-8') as f:
            import tomli_w
            tomli_w.dump(pyproject_content, f)

        # 环境配置
        env_content = '''# 环境变量配置
DATABASE_URL=postgresql://user:password@localhost:5432/dbname
REDIS_URL=redis://localhost:6379/0
SECRET_KEY=your-secret-key-here
DEBUG=true
LOG_LEVEL=INFO
'''

        with open(config_dir / ".env.example", 'w', encoding='utf-8') as f:
            f.write(env_content)

        # Git忽略文件
        gitignore_content = '''# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg
MANIFEST

# Virtual environments
venv/
env/
ENV/

# IDE
.vscode/
.idea/
*.swp
*.swo
*~

# OS
.DS_Store
Thumbs.db

# Logs
*.log
logs/

# Coverage
.coverage
htmlcov/
.pytest_cache/

# Environment
.env
.env.local
.env.*.local
'''

        with open(config_dir / ".gitignore", 'w', encoding='utf-8') as f:
            f.write(gitignore_content)

    def _create_example_files(self, workspace_path: Path, execution_contract: Dict[str, Any]):
        """创建示例文件"""
        src_dir = workspace_path / "workspace" / "src"

        # 创建示例API文件
        api_example = '''# 示例API模块
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional

app = FastAPI(title="Example API")

# 数据模型
class ExampleItem(BaseModel):
    id: int
    name: str
    description: Optional[str] = None

# 示例数据存储
items_db = []

@app.get("/items/", response_model=List[ExampleItem])
async def list_items():
    return items_db

@app.post("/items/", response_model=ExampleItem)
async def create_item(item: ExampleItem):
    items_db.append(item)
    return item

@app.get("/items/{item_id}", response_model=ExampleItem)
async def get_item(item_id: int):
    if item_id < len(items_db):
        return items_db[item_id]
    raise HTTPException(status_code=404, detail="Item not found")
'''

        with open(src_dir / "api" / "example.py", 'w', encoding='utf-8') as f:
            f.write(api_example)

        # 创建示例模型文件
        model_example = '''# 示例数据模型
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()

class ExampleModel(Base):
    __tablename__ = "examples"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<ExampleModel(id={self.id}, name={self.name})>"
'''

        with open(src_dir / "models" / "example.py", 'w', encoding='utf-8') as f:
            f.write(model_example)

    def __enter__(self):
        """上下文管理器入口"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        if self.current_env:
            # 清理临时文件
            for temp_dir in self.temp_dirs:
                if os.path.exists(temp_dir):
                    shutil.rmtree(temp_dir)


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description='执行环境管理器')
    parser.add_argument('--contract', '-c', required=True, help='执行契约JSON文件路径')
    parser.add_argument('--action', '-a', choices=['prepare', 'cleanup', 'list'], default='prepare',
                       help='执行动作: prepare(准备环境), cleanup(清理环境), list(列出环境)')
    parser.add_argument('--env-id', help='环境ID (用于cleanup和list动作)')
    parser.add_argument('--workspace-root', default='execution/ready', help='工作空间根目录')

    args = parser.parse_args()

    manager = EnvironmentManager(args.workspace_root)

    if args.action == 'prepare':
        # 准备环境
        with open(args.contract, 'r', encoding='utf-8') as f:
            execution_contract = json.load(f)

        environment = manager.prepare_execution_context(execution_contract)
        print(f"✅ 环境准备完成: {environment.environment_id}")
        print(f"📁 工作空间: {environment.workspace_path}")

    elif args.action == 'cleanup':
        # 清理环境
        if args.env_id:
            manager.cleanup_environment(args.env_id)
        else:
            manager.cleanup_environment()
        print("✅ 环境清理完成")

    elif args.action == 'list':
        # 列出环境
        environments = manager.list_environments()
        print(f"📋 找到 {len(environments)} 个环境:")
        for env in environments:
            status = "活动中" if manager.current_env and manager.current_env.environment_id == env["environment_id"] else "非活动"
            print(f"   {env['environment_id']} - {env['created_at']} - {status}")

    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())