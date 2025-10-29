#!/usr/bin/env python3
"""
转换流程测试脚本
测试需求到可执行任务转换流程的各个组件

使用方法:
python test_transformation.py [--component component_name]
"""

import json
import sys
import tempfile
from pathlib import Path

# 添加工具路径
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))
sys.path.insert(0, str(current_dir / "tools"))
sys.path.insert(0, str(current_dir / "tools" / "enhancers"))
sys.path.insert(0, str(current_dir / "tools" / "generators"))
sys.path.insert(0, str(current_dir / "tools" / "validators"))
sys.path.insert(0, str(current_dir / "tools" / "execution"))

def create_test_requirement():
    """创建测试需求"""
    return {
        "epic_id": "REQ-EPIC-USER-001",
        "metadata": {
            "title": "企业级用户认证和权限管理系统",
            "priority": "P0",
            "complexity": "complex",
            "story_points": 13,
            "estimated_weeks": 2
        },
        "business_requirements": {
            "objectives": [
                "实现安全的用户认证系统",
                "提供细粒度的权限控制",
                "支持单点登录(SSO)"
            ],
            "acceptance_criteria": [
                "用户可以使用用户名和密码登录系统",
                "系统支持JWT令牌认证",
                "实现基于角色的访问控制(RBAC)",
                "提供密码强度验证",
                "支持多因子认证(MFA)",
                "系统记录用户操作审计日志"
            ],
            "success_metrics": [
                "登录成功率 > 99%",
                "API响应时间 < 200ms",
                "支持并发用户数 > 1000"
            ]
        },
        "technical_constraints": {
            "technology_stack": ["FastAPI", "PostgreSQL", "Redis", "JWT"],
            "framework": ["FastAPI"],
            "database": ["PostgreSQL 15+"],
            "cache": ["Redis 7.0+"],
            "security": ["JWT", "bcrypt", "OAuth2.0"],
            "performance_requirements": {
                "response_time_p95": "< 200ms",
                "concurrent_users": "> 1000",
                "availability": "> 99.9%"
            }
        },
        "dependencies": {
            "functional": [],
            "technical": [],
            "data": [],
            "external": []
        }
    }

def test_requirement_decomposer():
    """测试需求分解器"""
    print("🧪 测试需求分解器...")

    import importlib.util
    spec = importlib.util.spec_from_file_location("requirement_decomposer", Path(__file__).parent / "tools" / "enhancers" / "requirement-decomposer.py")
    requirement_decomposer_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(requirement_decomposer_module)
    RequirementDecomposer = requirement_decomposer_module.RequirementDecomposer

    decomposer = RequirementDecomposer()

    # 创建测试需求
    test_requirement = create_test_requirement()

    # 保存临时文件
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(test_requirement, f, indent=2, ensure_ascii=False)
        temp_file = f.name

    try:
        # 执行分解
        decomposition = decomposer.decompose_epic_to_work_items(test_requirement)

        # 验证结果
        assert decomposition.epic_id == "REQ-EPIC-USER-001"
        assert decomposition.total_work_items > 0
        assert decomposition.total_estimated_hours > 0
        assert len(decomposition.work_items) > 0

        # 检查工作项结构
        for work_item in decomposition.work_items:
            assert hasattr(work_item, 'work_item_id')
            assert hasattr(work_item, 'title')
            assert hasattr(work_item, 'type')
            assert hasattr(work_item, 'priority')
            assert hasattr(work_item, 'estimated_hours')
            assert len(work_item.acceptance_criteria) > 0

        print(f"   ✅ 需求分解测试通过")
        print(f"   📊 生成工作项: {decomposition.total_work_items} 个")
        print(f"   ⏱ 总工时: {decomposition.total_estimated_hours} 小时")

    finally:
        # 清理临时文件
        Path(temp_file).unlink(missing_ok=True)

def test_technical_designer():
    """测试技术设计生成器"""
    print("🧪 测试技术设计生成器...")

    import importlib.util
    spec = importlib.util.spec_from_file_location("technical_designer", Path(__file__).parent / "tools" / "generators" / "technical-designer.py")
    technical_designer_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(technical_designer_module)
    TechnicalDesigner = technical_designer_module.TechnicalDesigner

    designer = TechnicalDesigner()

    # 创建测试工作项
    test_work_item = {
        "work_item_id": "WI-USER-001-API",
        "title": "用户认证API开发",
        "type": "backend",
        "priority": "P0",
        "estimated_hours": 16,
        "complexity": "medium",
        "acceptance_criteria": [
            "实现用户认证API接口",
            "API响应格式符合规范",
            "错误处理完整",
            "API文档完整"
        ],
        "technical_requirements": {
            "framework": "FastAPI",
            "documentation": "OpenAPI/Swagger",
            "testing": "pytest",
            "validation": "Pydantic"
        },
        "dependencies": [],
        "deliverables": [
            "src/api/auth.py",
            "src/services/user_service.py",
            "src/models/user.py"
        ],
        "business_value": "实现用户认证功能"
    }

    try:
        # 生成技术设计
        design = designer.generate_design_contract(test_work_item)

        # 验证结果
        assert design.design_contract_id == "DC-WI-USER-001-API"
        assert design.work_item_id == "WI-USER-001-API"
        assert len(design.api_specifications.endpoints) > 0
        assert len(design.data_models.tables) > 0
        assert len(design.architecture_components) > 0

        print(f"   ✅ 技术设计测试通过")
        print(f"   🔌 API端点: {len(design.api_specifications.endpoints)} 个")
        print(f"   🗄️ 数据表: {len(design.data_models.tables)} 个")
        print(f"   🏗️ 架构组件: {len(design.architecture_components)} 个")

    except Exception as e:
        print(f"   ❌ 技术设计测试失败: {e}")
        raise

def test_contract_generator():
    """测试执行契约生成器"""
    print("🧪 测试执行契约生成器...")

    import importlib.util
    spec = importlib.util.spec_from_file_location("enhanced_contract_generator", Path(__file__).parent / "tools" / "generators" / "enhanced-contract-generator.py")
    enhanced_contract_generator_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(enhanced_contract_generator_module)
    EnhancedContractGenerator = enhanced_contract_generator_module.EnhancedContractGenerator

    generator = EnhancedContractGenerator()

    # 创建测试工作项
    test_work_item = {
        "work_item_id": "WI-USER-001-API",
        "title": "用户认证API开发",
        "type": "backend",
        "priority": "P0",
        "estimated_hours": 16,
        "complexity": "medium"
    }

    # 创建测试设计契约
    test_design = {
        "design_contract_id": "DC-WI-USER-001-API",
        "work_item_id": "WI-USER-001-API",
        "file_path": "test_design.json"
    }

    try:
        # 生成执行契约
        contract = generator.generate_execution_contract(test_work_item, test_design)

        # 验证结果
        assert contract.execution_contract_id == "EC-WI-USER-001-API"
        assert contract.design_contract_id == "DC-WI-USER-001-API"
        assert contract.work_item_id == "WI-USER-001-API"
        assert len(contract.execution_context.allowed_inputs) > 0
        assert len(contract.execution_context.forbidden_patterns) > 0
        assert contract.prompt_template.role_definition
        assert contract.prompt_template.task_description
        assert len(contract.prompt_template.technical_constraints) > 0
        assert len(contract.prompt_template.deliverables) > 0

        print(f"   ✅ 执行契约生成测试通过")
        print(f"   📦 允许输入: {len(contract.execution_context.allowed_inputs)} 个")
        print(f"   🚫 禁止模式: {len(contract.execution_context.forbidden_patterns)} 个")
        print(f"   📋 技术约束: {len(contract.prompt_template.technical_constraints)} 个")
        print(f"   📦 交付物: {len(contract.prompt_template.deliverables)} 个")

    except Exception as e:
        print(f"   ❌ 执行契约生成测试失败: {e}")
        raise

def test_automated_validator():
    """测试自动化验证引擎"""
    print("🧪 测试自动化验证引擎...")

    import importlib.util
    spec = importlib.util.spec_from_file_location("automated_validator", Path(__file__).parent / "tools" / "validators" / "automated-validator.py")
    automated_validator_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(automated_validator_module)
    AutomatedValidator = automated_validator_module.AutomatedValidator

    # 创建测试输出
    test_output = {
        "code_files": {
            "src/api/auth.py": '''
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

class LoginRequest(BaseModel):
    username: str
    password: str

@app.post("/login")
async def login(request: LoginRequest):
    # 实现登录逻辑
    return {"message": "Login successful"}
'''
        },
        "test_files": {
            "tests/test_auth.py": '''
import pytest
from fastapi.testclient import TestClient

def test_login_success():
    # 测试登录成功
    assert True
'''
        }
    }

    # 创建测试契约
    test_contract = {
        "execution_contract_id": "EC-WI-USER-001-API",
        "output_schema": {
            "code_files": {"type": "object"},
            "test_files": {"type": "object"}
        }
    }

    with AutomatedValidator() as validator:
        try:
            # 执行验证
            report = validator.validate_execution_output(test_output, test_contract)

            # 验证结果
            assert report.validation_id
            assert report.overall_status in ["PASSED", "WARNING", "FAILED"]
            assert 0 <= report.overall_score <= 100
            assert len(report.validation_results) > 0

            print(f"   ✅ 自动化验证测试通过")
            print(f"   📊 总体状态: {report.overall_status}")
            print(f"   📈 总体评分: {report.overall_score}/100")
            print(f"   🔍 验证器数量: {len(report.validation_results)}")

        except Exception as e:
            print(f"   ❌ 自动化验证测试失败: {e}")
            raise

def test_environment_manager():
    """测试环境管理器"""
    print("🧪 测试环境管理器...")

    import importlib.util
    spec = importlib.util.spec_from_file_location("environment_manager", Path(__file__).parent / "tools" / "execution" / "environment-manager.py")
    environment_manager_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(environment_manager_module)
    EnvironmentManager = environment_manager_module.EnvironmentManager

    # 创建测试契约
    test_contract = {
        "execution_contract_id": "EC-WI-USER-001-API",
        "execution_context": {
            "allowed_inputs": ["docs/api/API_STANDARD.md"],
            "forbidden_patterns": ["hardcoded_secrets"],
            "context_limits": {
                "max_input_tokens": 8000,
                "max_output_tokens": 4000
            },
            "reference_documents": {}
        }
    }

    try:
        with EnvironmentManager() as env_manager:
            # 准备执行上下文
            environment = env_manager.prepare_execution_context(test_contract)

            # 验证结果
            assert environment.environment_id
            assert environment.workspace_path
            assert environment.created_at
            assert environment.context_package
            assert environment.toolchain_config
            assert environment.execution_params
            assert environment.monitoring_config

            print(f"   ✅ 环境管理器测试通过")
            print(f"   🆔 环境ID: {environment.environment_id}")
            print(f"   📁 工作空间: {environment.workspace_path}")

    except Exception as e:
        print(f"   ❌ 环境管理器测试失败: {e}")
        raise

def test_execution_engine():
    """测试执行引擎"""
    print("🧪 测试执行引擎...")

    # 这里只测试引擎的初始化
    # 完整的端到端测试需要大量时间和资源

    import importlib.util
    spec = importlib.util.spec_from_file_location("execution_engine", Path(__file__).parent / "tools" / "execution" / "engine.py")
    execution_engine_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(execution_engine_module)
    ExecutionEngine = execution_engine_module.ExecutionEngine

    try:
        engine = ExecutionEngine()
        assert engine.workspace_root.exists()
        assert engine.phases
        assert len(engine.phases) == 5

        print(f"   ✅ 执行引擎测试通过")
        print(f"   📁 工作空间: {engine.workspace_root}")
        print(f"🔄 执行阶段: {len(engine.phases)} 个")

    except Exception as e:
        print(f"   ❌ 执行引擎测试失败: {e}")
        raise

def run_all_tests():
    """运行所有测试"""
    print("🚀 开始运行转换流程测试...")
    print("=" * 50)

    tests = [
        ("需求分解器", test_requirement_decomposer),
        ("技术设计器", test_technical_designer),
        ("契约生成器", test_contract_generator),
        ("自动化验证器", test_automated_validator),
        ("环境管理器", test_environment_manager),
        ("执行引擎", test_execution_engine)
    ]

    passed = 0
    failed = 0

    for test_name, test_func in tests:
        try:
            test_func()
            passed += 1
        except Exception as e:
            print(f"❌ {test_name} 测试失败: {e}")
            failed += 1
        print("-" * 50)

    print(f"📊 测试结果统计:")
    print(f"   ✅ 通过: {passed}")
    print(f"   ❌ 失败: {failed}")
    print(f"   📈 成功率: {passed/(passed+failed)*100:.1f}%")

    if failed > 0:
        print(f"\n❌ 有 {failed} 个测试失败")
        return 1
    else:
        print(f"\n✅ 所有测试通过!")
        return 0

def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description='转换流程测试脚本')
    parser.add_argument('--component', '-c', help='测试特定组件 (可选)')
    parser.add_argument('--list', '-l', action='store_true', help='列出所有可用测试')

    args = parser.parse_args()

    if args.list:
        print("📋 可用测试:")
        print("   - requirement_decomposer: 需求分解器")
        print("   - technical_designer: 技术设计生成器")
        print("   - contract_generator: 执行契约生成器")
        print("   - automated_validator: 自动化验证引擎")
        print("   - environment_manager: 环境管理器")
        print("   - execution_engine: 执行引擎")
        print("   - all: 运行所有测试")
        return 0

    if args.component:
        test_functions = {
            "requirement_decomposer": test_requirement_decomposer,
            "technical_designer": test_technical_designer,
            "contract_generator": test_contract_generator,
            "automated_validator": test_automated_validator,
            "environment_manager": test_environment_manager,
            "execution_engine": test_execution_engine,
            "all": run_all_tests
        }

        if args.component in test_functions:
            test_functions[args.component]()
            return 0
        else:
            print(f"❌ 未知组件: {args.component}")
            print("使用 --list 查看可用测试")
            return 1
    else:
        return run_all_tests()


if __name__ == "__main__":
    sys.exit(main())