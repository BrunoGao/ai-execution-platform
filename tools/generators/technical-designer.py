#!/usr/bin/env python3
"""
技术设计生成器
为工作项生成具体的技术设计契约

功能：
1. API设计生成 - 基于API标准生成接口规范
2. 数据模型设计 - 基于数据模型注册表生成表结构
3. 架构设计 - 微服务组件设计和交互关系
4. 安全设计 - 基于安全矩阵生成安全要求
5. 设计一致性验证 - 确保设计符合标准和约束
"""

import json
import yaml
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime
import re

@dataclass
class APISpecification:
    """API规范"""
    endpoints: List[Dict[str, Any]]
    schemas: Dict[str, Any]
    security_schemes: Dict[str, Any]
    global_security: List[str]

@dataclass
class DataModel:
    """数据模型"""
    tables: List[Dict[str, Any]]
    relationships: List[Dict[str, Any]]
    constraints: List[Dict[str, Any]]
    indexes: List[Dict[str, Any]]

@dataclass
class ArchitectureComponent:
    """架构组件"""
    name: str
    type: str  # service, database, cache, queue, etc.
    responsibilities: List[str]
    dependencies: List[str]
    interfaces: List[str]
    deployment_pattern: str

@dataclass
class TechnicalDesign:
    """技术设计契约"""
    design_contract_id: str
    work_item_id: str
    created_at: str
    api_specifications: APISpecification
    data_models: DataModel
    architecture_components: List[ArchitectureComponent]
    security_requirements: Dict[str, Any]
    performance_requirements: Dict[str, Any]
    integration_points: List[Dict[str, Any]]

class TechnicalDesigner:
    """技术设计生成器"""

    def __init__(self, standards_dir: str = "docs", data_models_path: str = "docs/data_models/index.yaml"):
        self.standards_dir = Path(standards_dir)
        self.api_standard_file = self.standards_dir / "api" / "API_STANDARD.md"
        self.data_models_file = Path(data_models_path)
        self.security_matrix_file = self.standards_dir / "security" / "security_matrix.yaml"

        # 加载标准和配置
        self.api_standards = self._load_api_standards()
        self.data_models_registry = self._load_data_models_registry()
        self.security_matrix = self._load_security_matrix()

        # API设计模板
        self.api_templates = {
            "crud": {
                "endpoints": [
                    {"method": "GET", "path": "/api/v1/{resource}s", "operation": "list"},
                    {"method": "POST", "path": "/api/v1/{resource}s", "operation": "create"},
                    {"method": "GET", "path": "/api/v1/{resource}s/{id}", "operation": "get"},
                    {"method": "PUT", "path": "/api/v1/{resource}s/{id}", "operation": "update"},
                    {"method": "DELETE", "path": "/api/v1/{resource}s/{id}", "operation": "delete"}
                ]
            },
            "auth": {
                "endpoints": [
                    {"method": "POST", "path": "/api/v1/auth/login", "operation": "login"},
                    {"method": "POST", "path": "/api/v1/auth/logout", "operation": "logout"},
                    {"method": "POST", "path": "/api/v1/auth/refresh", "operation": "refresh"},
                    {"method": "GET", "path": "/api/v1/auth/me", "operation": "profile"}
                ]
            }
        }

        # 数据类型映射
        self.type_mapping = {
            "string": "VARCHAR(255)",
            "text": "TEXT",
            "integer": "INTEGER",
            "bigint": "BIGINT",
            "decimal": "DECIMAL(10,2)",
            "boolean": "BOOLEAN",
            "datetime": "TIMESTAMPTZ",
            "date": "DATE",
            "time": "TIME",
            "json": "JSONB",
            "uuid": "UUID",
            "email": "VARCHAR(255)",
            "url": "VARCHAR(500)",
            "phone": "VARCHAR(20)"
        }

    def _load_api_standards(self) -> Dict[str, Any]:
        """加载API标准"""
        try:
            if self.api_standard_file.exists():
                with open(self.api_standard_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                # 简单解析，实际项目中可能需要更复杂的解析
                return {
                    "base_url": "/api/v1",
                    "response_format": {
                        "success": {"code": 200, "data": {}, "message": "success"},
                        "error": {"code": 400, "data": {}, "message": "error"}
                    },
                    "authentication": "Bearer Token",
                    "status_codes": {
                        "success": [200, 201, 204],
                        "client_error": [400, 401, 403, 404, 422],
                        "server_error": [500, 502, 503, 504]
                    }
                }
        except Exception as e:
            print(f"⚠️ 警告: 无法加载API标准文件: {e}")

        return {
            "base_url": "/api/v1",
            "authentication": "Bearer Token"
        }

    def _load_data_models_registry(self) -> Dict[str, Any]:
        """加载数据模型注册表"""
        try:
            if self.data_models_file.exists():
                with open(self.data_models_file, 'r', encoding='utf-8') as f:
                    return yaml.safe_load(f)
        except Exception as e:
            print(f"⚠️ 警告: 无法加载数据模型注册表: {e}")

        return {}

    def _load_security_matrix(self) -> Dict[str, Any]:
        """加载安全矩阵"""
        try:
            if self.security_matrix_file.exists():
                with open(self.security_matrix_file, 'r', encoding='utf-8') as f:
                    return yaml.safe_load(f)
        except Exception as e:
            print(f"⚠️ 警告: 无法加载安全矩阵: {e}")

        return {}

    def generate_api_spec(self, work_item: Dict[str, Any], standards: Dict[str, Any] = None) -> APISpecification:
        """生成API规范"""
        print(f"🔧 生成API规范: {work_item['title']}")

        work_item_type = work_item.get("type", "")
        work_item_title = work_item.get("title", "")

        # 确定API类型
        api_type = self._classify_api_type(work_item_title, work_item_type)

        # 生成端点
        endpoints = self._generate_endpoints(work_item, api_type)

        # 生成数据模式
        schemas = self._generate_schemas(work_item, api_type)

        # 生成安全方案
        security_schemes = self._generate_security_schemes(work_item)

        # 生成全局安全要求
        global_security = self._generate_global_security(work_item)

        return APISpecification(
            endpoints=endpoints,
            schemas=schemas,
            security_schemes=security_schemes,
            global_security=global_security
        )

    def _classify_api_type(self, title: str, work_item_type: str) -> str:
        """分类API类型"""
        title_lower = title.lower()

        if any(word in title_lower for word in ["认证", "登录", "注册", "权限", "auth"]):
            return "auth"
        elif any(word in title_lower for word in ["用户", "user", "管理"]):
            return "user_management"
        elif any(word in title_lower for word in ["crud", "增删改查", "管理"]):
            return "crud"
        else:
            return "custom"

    def _generate_endpoints(self, work_item: Dict[str, Any], api_type: str) -> List[Dict[str, Any]]:
        """生成API端点"""
        endpoints = []

        if api_type == "crud":
            resource_name = self._extract_resource_name(work_item["title"])
            template = self.api_templates["crud"]

            for endpoint_template in template["endpoints"]:
                endpoint = {
                    "method": endpoint_template["method"],
                    "path": endpoint_template["path"].format(resource=resource_name),
                    "operation_id": f"{endpoint_template['operation']}_{resource_name}",
                    "summary": f"{endpoint_template['operation'].title()} {resource_name}",
                    "description": f"{endpoint_template['operation']} {resource_name} resource",
                    "tags": [resource_name],
                    "parameters": self._generate_parameters(endpoint_template["method"], endpoint_template["operation"]),
                    "request_body": self._generate_request_body(endpoint_template["method"], resource_name),
                    "responses": self._generate_responses(endpoint_template["method"], resource_name),
                    "security": [{"bearerAuth": []}]
                }
                endpoints.append(endpoint)

        elif api_type == "auth":
            template = self.api_templates["auth"]

            for endpoint_template in template["endpoints"]:
                endpoint = {
                    "method": endpoint_template["method"],
                    "path": endpoint_template["path"],
                    "operation_id": endpoint_template["operation"],
                    "summary": f"{endpoint_template['operation'].title()}",
                    "description": f"Authentication {endpoint_template['operation']}",
                    "tags": ["authentication"],
                    "parameters": self._generate_auth_parameters(endpoint_template["operation"]),
                    "request_body": self._generate_auth_request_body(endpoint_template["operation"]),
                    "responses": self._generate_auth_responses(endpoint_template["operation"]),
                    "security": [] if endpoint_template["operation"] in ["login"] else [{"bearerAuth": []}]
                }
                endpoints.append(endpoint)

        else:
            # 自定义API端点
            endpoints = self._generate_custom_endpoints(work_item)

        return endpoints

    def _extract_resource_name(self, title: str) -> str:
        """从标题中提取资源名称"""
        # 简单的资源名提取逻辑
        if "用户" in title:
            return "user"
        elif "任务" in title:
            return "task"
        elif "项目" in title:
            return "project"
        elif "角色" in title:
            return "role"
        else:
            # 提取关键词
            words = re.findall(r'[\u4e00-\u9fff]+|[a-zA-Z]+', title)
            return words[0].lower() if words else "resource"

    def _generate_parameters(self, method: str, operation: str) -> List[Dict[str, Any]]:
        """生成参数"""
        parameters = []

        # 路径参数
        if operation in ["get", "update", "delete"]:
            parameters.append({
                "name": "id",
                "in": "path",
                "required": True,
                "schema": {"type": "integer"},
                "description": "Resource ID"
            })

        # 查询参数
        if method == "GET" and operation == "list":
            parameters.extend([
                {
                    "name": "page",
                    "in": "query",
                    "required": False,
                    "schema": {"type": "integer", "default": 1},
                    "description": "Page number"
                },
                {
                    "name": "size",
                    "in": "query",
                    "required": False,
                    "schema": {"type": "integer", "default": 20},
                    "description": "Page size"
                },
                {
                    "name": "sort",
                    "in": "query",
                    "required": False,
                    "schema": {"type": "string"},
                    "description": "Sort field"
                }
            ])

        return parameters

    def _generate_request_body(self, method: str, resource_name: str) -> Optional[Dict[str, Any]]:
        """生成请求体"""
        if method in ["POST", "PUT"]:
            return {
                "required": True,
                "content": {
                    "application/json": {
                        "schema": {"$ref": f"#/components/schemas/{resource_name.title()}Input"}
                    }
                }
            }
        elif method == "PATCH":
            return {
                "required": True,
                "content": {
                    "application/json": {
                        "schema": {"$ref": f"#/components/schemas/{resource_name.title()}Update"}
                    }
                }
            }

        return None

    def _generate_responses(self, method: str, resource_name: str) -> Dict[str, Any]:
        """生成响应"""
        responses = {}

        if method == "GET" and resource_name.endswith("s"):
            # 列表响应
            responses["200"] = {
                "description": f"List of {resource_name}",
                "content": {
                    "application/json": {
                        "schema": {
                            "type": "object",
                            "properties": {
                                "code": {"type": "integer", "example": 200},
                                "message": {"type": "string", "example": "success"},
                                "data": {
                                    "type": "object",
                                    "properties": {
                                        "items": {
                                            "type": "array",
                                            "items": {"$ref": f"#/components/schemas/{resource_name.title()}"}
                                        },
                                        "total": {"type": "integer"},
                                        "page": {"type": "integer"},
                                        "size": {"type": "integer"}
                                    }
                                }
                            }
                        }
                    }
                }
            }
        elif method in ["GET", "POST", "PUT", "PATCH"]:
            # 单个资源响应
            responses["200"] = {
                "description": f"{resource_name} details",
                "content": {
                    "application/json": {
                        "schema": {
                            "type": "object",
                            "properties": {
                                "code": {"type": "integer", "example": 200},
                                "message": {"type": "string", "example": "success"},
                                "data": {"$ref": f"#/components/schemas/{resource_name.title()}"}
                            }
                        }
                    }
                }
            }

            if method == "POST":
                responses["201"] = responses["200"]

        elif method == "DELETE":
            responses["204"] = {
                "description": f"{resource_name} deleted successfully"
            }

        # 错误响应
        responses.update({
            "400": {
                "description": "Bad Request",
                "content": {
                    "application/json": {
                        "schema": {"$ref": "#/components/schemas/Error"}
                    }
                }
            },
            "401": {
                "description": "Unauthorized",
                "content": {
                    "application/json": {
                        "schema": {"$ref": "#/components/schemas/Error"}
                    }
                }
            },
            "404": {
                "description": "Not Found",
                "content": {
                    "application/json": {
                        "schema": {"$ref": "#/components/schemas/Error"}
                    }
                }
            },
            "500": {
                "description": "Internal Server Error",
                "content": {
                    "application/json": {
                        "schema": {"$ref": "#/components/schemas/Error"}
                    }
                }
            }
        })

        return responses

    def _generate_schemas(self, work_item: Dict[str, Any], api_type: str) -> Dict[str, Any]:
        """生成数据模式"""
        schemas = {}

        # 通用错误模式
        schemas["Error"] = {
            "type": "object",
            "properties": {
                "code": {"type": "integer"},
                "message": {"type": "string"},
                "data": {"type": "object"}
            },
            "required": ["code", "message"]
        }

        if api_type == "auth":
            schemas.update({
                "LoginInput": {
                    "type": "object",
                    "properties": {
                        "username": {"type": "string", "example": "user@example.com"},
                        "password": {"type": "string", "example": "password123"}
                    },
                    "required": ["username", "password"]
                },
                "LoginResponse": {
                    "type": "object",
                    "properties": {
                        "access_token": {"type": "string"},
                        "token_type": {"type": "string", "example": "bearer"},
                        "expires_in": {"type": "integer"},
                        "user": {"$ref": "#/components/schemas/User"}
                    }
                },
                "User": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "integer"},
                        "username": {"type": "string"},
                        "email": {"type": "string"},
                        "full_name": {"type": "string"},
                        "created_at": {"type": "string", "format": "date-time"}
                    }
                }
            })
        else:
            # 通用资源模式
            resource_name = self._extract_resource_name(work_item["title"])
            resource_schema = self._generate_resource_schema(resource_name, work_item)
            schemas.update(resource_schema)

        return schemas

    def _generate_resource_schema(self, resource_name: str, work_item: Dict[str, Any]) -> Dict[str, Any]:
        """生成资源模式"""
        schemas = {}

        # 基础字段
        base_fields = {
            "id": {"type": "integer"},
            "created_at": {"type": "string", "format": "date-time"},
            "updated_at": {"type": "string", "format": "date-time"}
        }

        # 根据工作项类型添加特定字段
        specific_fields = {}
        if "user" in resource_name:
            specific_fields = {
                "username": {"type": "string"},
                "email": {"type": "string"},
                "full_name": {"type": "string"},
                "is_active": {"type": "boolean"}
            }
        elif "task" in resource_name:
            specific_fields = {
                "title": {"type": "string"},
                "description": {"type": "string"},
                "status": {"type": "string"},
                "priority": {"type": "string"},
                "assignee_id": {"type": "integer"}
            }

        # 合并字段
        all_fields = {**base_fields, **specific_fields}

        # 生成输出模式
        schemas[resource_name.title()] = {
            "type": "object",
            "properties": all_fields,
            "required": ["id"] + list(specific_fields.keys())
        }

        # 生成输入模式（创建）
        input_fields = {k: v for k, v in specific_fields.items() if k not in ["id", "created_at", "updated_at"]}
        schemas[f"{resource_name.title()}Input"] = {
            "type": "object",
            "properties": input_fields,
            "required": list(input_fields.keys())
        }

        # 生成更新模式
        schemas[f"{resource_name.title()}Update"] = {
            "type": "object",
            "properties": input_fields,
            "required": []  # 更新时所有字段都是可选的
        }

        return schemas

    def _generate_security_schemes(self, work_item: Dict[str, Any]) -> Dict[str, Any]:
        """生成安全方案"""
        security_schemes = {}

        # JWT Bearer认证
        security_schemes["bearerAuth"] = {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT"
        }

        return security_schemes

    def _generate_global_security(self, work_item: Dict[str, Any]) -> List[str]:
        """生成全局安全要求"""
        # 大多数API都需要认证
        return ["bearerAuth"]

    def _generate_auth_parameters(self, operation: str) -> List[Dict[str, Any]]:
        """生成认证API参数"""
        if operation == "login":
            return []
        return []

    def _generate_auth_request_body(self, operation: str) -> Optional[Dict[str, Any]]:
        """生成认证API请求体"""
        if operation == "login":
            return {
                "required": True,
                "content": {
                    "application/json": {
                        "schema": {"$ref": "#/components/schemas/LoginInput"}
                    }
                }
            }
        elif operation == "refresh":
            return {
                "required": True,
                "content": {
                    "application/json": {
                        "schema": {
                            "type": "object",
                            "properties": {
                                "refresh_token": {"type": "string"}
                            },
                            "required": ["refresh_token"]
                        }
                    }
                }
            }

        return None

    def _generate_auth_responses(self, operation: str) -> Dict[str, Any]:
        """生成认证API响应"""
        responses = {}

        if operation == "login":
            responses["200"] = {
                "description": "Login successful",
                "content": {
                    "application/json": {
                        "schema": {"$ref": "#/components/schemas/LoginResponse"}
                    }
                }
            }
        elif operation == "logout":
            responses["200"] = {
                "description": "Logout successful",
                "content": {
                    "application/json": {
                        "schema": {
                            "type": "object",
                            "properties": {
                                "code": {"type": "integer", "example": 200},
                                "message": {"type": "string", "example": "logout success"}
                            }
                        }
                    }
                }
            }
        elif operation == "refresh":
            responses["200"] = {
                "description": "Token refreshed successfully",
                "content": {
                    "application/json": {
                        "schema": {
                            "type": "object",
                            "properties": {
                                "access_token": {"type": "string"},
                                "expires_in": {"type": "integer"}
                            }
                        }
                    }
                }
            }
        elif operation == "profile":
            responses["200"] = {
                "description": "User profile",
                "content": {
                    "application/json": {
                        "schema": {"$ref": "#/components/schemas/User"}
                    }
                }
            }

        # 错误响应
        responses.update({
            "400": {"description": "Bad Request"},
            "401": {"description": "Unauthorized"},
            "500": {"description": "Internal Server Error"}
        })

        return responses

    def _generate_custom_endpoints(self, work_item: Dict[str, Any]) -> List[Dict[str, Any]]:
        """生成自定义端点"""
        # 基于工作项的验收标准生成端点
        acceptance_criteria = work_item.get("acceptance_criteria", [])
        endpoints = []

        for criterion in acceptance_criteria:
            if "API" in criterion or "接口" in criterion:
                # 简单的端点生成逻辑
                endpoint = {
                    "method": "POST",
                    "path": "/api/v1/custom",
                    "operation_id": "custom_operation",
                    "summary": "Custom API endpoint",
                    "description": criterion,
                    "tags": ["custom"],
                    "request_body": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {"type": "object"}
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "Success",
                            "content": {
                                "application/json": {
                                    "schema": {"type": "object"}
                                }
                            }
                        }
                    }
                }
                endpoints.append(endpoint)
                break  # 只生成一个自定义端点作为示例

        return endpoints

    def generate_data_models(self, work_item: Dict[str, Any], model_registry: Dict[str, Any] = None) -> DataModel:
        """生成数据模型"""
        print(f"🗄️ 生成数据模型: {work_item['title']}")

        work_item_type = work_item.get("type", "")

        # 生成表结构
        tables = self._generate_tables(work_item, work_item_type)

        # 生成关系
        relationships = self._generate_relationships(work_item, tables)

        # 生成约束
        constraints = self._generate_constraints(work_item, tables)

        # 生成索引
        indexes = self._generate_indexes(work_item, tables)

        return DataModel(
            tables=tables,
            relationships=relationships,
            constraints=constraints,
            indexes=indexes
        )

    def _generate_tables(self, work_item: Dict[str, Any], work_item_type: str) -> List[Dict[str, Any]]:
        """生成表结构"""
        tables = []

        resource_name = self._extract_resource_name(work_item["title"])

        # 主表
        main_table = {
            "name": f"{resource_name}s",  # 使用复数形式
            "description": f"{work_item['title']}主表",
            "columns": self._generate_table_columns(resource_name, work_item),
            "primary_key": "id",
            "table_type": "main"
        }
        tables.append(main_table)

        # 根据工作项类型生成相关表
        if work_item_type == "backend" and "user" in resource_name:
            # 用户相关表
            role_table = {
                "name": "user_roles",
                "description": "用户角色关联表",
                "columns": [
                    {"name": "id", "type": "BIGSERIAL", "primary_key": True, "not_null": True},
                    {"name": "user_id", "type": "BIGINT", "not_null": True},
                    {"name": "role_id", "type": "BIGINT", "not_null": True},
                    {"name": "created_at", "type": "TIMESTAMPTZ", "not_null": True, "default": "NOW()"}
                ],
                "primary_key": "id",
                "table_type": "association"
            }
            tables.append(role_table)

        return tables

    def _generate_table_columns(self, resource_name: str, work_item: Dict[str, Any]) -> List[Dict[str, Any]]:
        """生成表列"""
        columns = []

        # 标准字段
        standard_columns = [
            {"name": "id", "type": "BIGSERIAL", "primary_key": True, "not_null": True},
            {"name": "tenant_id", "type": "BIGINT", "not_null": True, "default": 0},
            {"name": "created_at", "type": "TIMESTAMPTZ", "not_null": True, "default": "NOW()"},
            {"name": "updated_at", "type": "TIMESTAMPTZ"},
            {"name": "created_by", "type": "BIGINT"},
            {"name": "updated_by", "type": "BIGINT"},
            {"name": "is_deleted", "type": "BOOLEAN", "default": False}
        ]
        columns.extend(standard_columns)

        # 业务字段
        business_columns = self._generate_business_columns(resource_name, work_item)
        columns.extend(business_columns)

        return columns

    def _generate_business_columns(self, resource_name: str, work_item: Dict[str, Any]) -> List[Dict[str, Any]]:
        """生成业务列"""
        columns = []

        if "user" in resource_name:
            columns.extend([
                {"name": "username", "type": "VARCHAR(64)", "unique": True, "not_null": True},
                {"name": "email", "type": "VARCHAR(255)", "unique": True, "not_null": True},
                {"name": "password_hash", "type": "VARCHAR(255)", "not_null": True},
                {"name": "full_name", "type": "VARCHAR(255)"},
                {"name": "phone", "type": "VARCHAR(20)"},
                {"name": "is_active", "type": "BOOLEAN", "default": True},
                {"name": "last_login_at", "type": "TIMESTAMPTZ"}
            ])
        elif "task" in resource_name:
            columns.extend([
                {"name": "title", "type": "VARCHAR(255)", "not_null": True},
                {"name": "description", "type": "TEXT"},
                {"name": "status", "type": "VARCHAR(32)", "default": "todo"},
                {"name": "priority", "type": "VARCHAR(8)", "default": "P2"},
                {"name": "assignee_id", "type": "BIGINT"},
                {"name": "creator_id", "type": "BIGINT", "not_null": True},
                {"name": "due_date", "type": "TIMESTAMPTZ"},
                {"name": "completed_at", "type": "TIMESTAMPTZ"}
            ])
        else:
            # 通用业务字段
            columns.extend([
                {"name": "name", "type": "VARCHAR(255)", "not_null": True},
                {"name": "description", "type": "TEXT"},
                {"name": "status", "type": "VARCHAR(32)", "default": "active"},
                {"name": "metadata", "type": "JSONB", "default": "{}"}
            ])

        return columns

    def _generate_relationships(self, work_item: Dict[str, Any], tables: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """生成关系"""
        relationships = []

        for table in tables:
            if table["table_type"] == "association":
                # 关联表的关系
                if "user_roles" in table["name"]:
                    relationships.append({
                        "from_table": "sys_user",
                        "to_table": "user_roles",
                        "type": "one_to_many",
                        "foreign_key": "user_id",
                        "on_delete": "CASCADE"
                    })
                    relationships.append({
                        "from_table": "sys_role",
                        "to_table": "user_roles",
                        "type": "one_to_many",
                        "foreign_key": "role_id",
                        "on_delete": "CASCADE"
                    })

        return relationships

    def _generate_constraints(self, work_item: Dict[str, Any], tables: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """生成约束"""
        constraints = []

        for table in tables:
            if table["table_type"] == "main":
                # 主键约束
                constraints.append({
                    "table": table["name"],
                    "type": "primary_key",
                    "columns": ["id"],
                    "name": f"pk_{table['name']}"
                })

                # 唯一约束
                unique_columns = [col["name"] for col in table["columns"] if col.get("unique")]
                for col in unique_columns:
                    constraints.append({
                        "table": table["name"],
                        "type": "unique",
                        "columns": [col],
                        "name": f"uk_{table['name']}_{col}"
                    })

                # 检查约束
                if "status" in [col["name"] for col in table["columns"]]:
                    constraints.append({
                        "table": table["name"],
                        "type": "check",
                        "expression": "status IN ('active', 'inactive', 'deleted')",
                        "name": f"chk_{table['name']}_status"
                    })

        return constraints

    def _generate_indexes(self, work_item: Dict[str, Any], tables: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """生成索引"""
        indexes = []

        for table in tables:
            if table["table_type"] == "main":
                # 外键索引
                for col in table["columns"]:
                    if col["name"].endswith("_id") and col["name"] != "id":
                        indexes.append({
                            "table": table["name"],
                            "columns": [col["name"]],
                            "type": "btree",
                            "name": f"idx_{table['name']}_{col['name']}"
                        })

                # 查询索引
                common_query_fields = ["status", "created_at", "tenant_id"]
                for field in common_query_fields:
                    if field in [col["name"] for col in table["columns"]]:
                        indexes.append({
                            "table": table["name"],
                            "columns": [field],
                            "type": "btree",
                            "name": f"idx_{table['name']}_{field}"
                        })

        return indexes

    def generate_architecture_diagram(self, work_item: Dict[str, Any]) -> List[ArchitectureComponent]:
        """生成架构组件"""
        print(f"🏗️ 生成架构组件: {work_item['title']}")

        components = []
        work_item_type = work_item.get("type", "")

        # API服务组件
        api_component = ArchitectureComponent(
            name=f"{work_item['work_item_id']}-api-service",
            type="service",
            responsibilities=[
                f"实现{work_item['title']}的API接口",
                "请求处理和响应",
                "数据验证和转换",
                "错误处理和日志记录"
            ],
            dependencies=["database"],
            interfaces=["REST API"],
            deployment_pattern="container"
        )
        components.append(api_component)

        # 数据库组件
        db_component = ArchitectureComponent(
            name=f"{work_item['work_item_id']}-database",
            type="database",
            responsibilities=[
                "数据持久化存储",
                "数据完整性保证",
                "查询优化",
                "备份和恢复"
            ],
            dependencies=[],
            interfaces=["SQL", "Connection Pool"],
            deployment_pattern="managed"
        )
        components.append(db_component)

        # 缓存组件（如果需要）
        if "user" in work_item["title"].lower() or "session" in work_item["title"].lower():
            cache_component = ArchitectureComponent(
                name=f"{work_item['work_item_id']}-cache",
                type="cache",
                responsibilities=[
                    "会话数据缓存",
                    "热点数据缓存",
                    "性能优化",
                    "分布式缓存支持"
                ],
                dependencies=[],
                interfaces=["Redis"],
                deployment_pattern="cluster"
            )
            components.append(cache_component)

        return components

    def apply_security_patterns(self, design: TechnicalDesign, security_matrix: Dict[str, Any] = None) -> Dict[str, Any]:
        """应用安全模式"""
        print(f"🔒 应用安全模式")

        security_requirements = {
            "authentication": "JWT Bearer Token",
            "authorization": "RBAC (Role-Based Access Control)",
            "data_protection": {
                "encryption_at_rest": "AES-256",
                "encryption_in_transit": "TLS 1.3",
                "sensitive_fields": self._identify_sensitive_fields(design)
            },
            "audit_logging": {
                "enabled": True,
                "log_operations": ["create", "update", "delete"],
                "log_fields": ["user_id", "action", "resource", "timestamp"]
            },
            "input_validation": {
                "required": True,
                "sanitization": True,
                "max_length": True
            },
            "rate_limiting": {
                "enabled": True,
                "requests_per_minute": 100,
                "burst_size": 200
            }
        }

        return security_requirements

    def _identify_sensitive_fields(self, design: TechnicalDesign) -> List[str]:
        """识别敏感字段"""
        sensitive_fields = []

        for table in design.data_models.tables:
            for column in table["columns"]:
                column_name = column["name"].lower()
                if any(keyword in column_name for keyword in ["password", "token", "secret", "key", "phone"]):
                    sensitive_fields.append(f"{table['name']}.{column['name']}")

        return sensitive_fields

    def validate_design_consistency(self, design: TechnicalDesign) -> List[str]:
        """验证设计一致性"""
        issues = []

        # 验证API和数据模型的一致性
        api_resources = set()
        for endpoint in design.api_specifications.endpoints:
            resource = endpoint["path"].split("/")[-1].rstrip("s")
            api_resources.add(resource)

        db_resources = set()
        for table in design.data_models.tables:
            if table["table_type"] == "main":
                resource = table["name"].rstrip("s")
                db_resources.add(resource)

        # 检查资源一致性
        missing_in_db = api_resources - db_resources
        missing_in_api = db_resources - api_resources

        if missing_in_db:
            issues.append(f"API中引用的资源在数据库中不存在: {missing_in_db}")

        if missing_in_api:
            issues.append(f"数据库中的表没有对应的API: {missing_in_api}")

        # 验证架构组件的依赖关系
        component_names = {comp.name for comp in design.architecture_components}
        for comp in design.architecture_components:
            for dep in comp.dependencies:
                if dep not in component_names and dep not in ["database", "cache", "queue"]:
                    issues.append(f"组件 {comp.name} 依赖的 {dep} 不存在")

        return issues

    def generate_design_contract(self, work_item: Dict[str, Any]) -> TechnicalDesign:
        """生成完整的技术设计契约"""
        print(f"🔧 生成技术设计契约: {work_item['title']}")

        # 生成各个部分
        api_specs = self.generate_api_spec(work_item)
        data_models = self.generate_data_models(work_item)
        arch_components = self.generate_architecture_diagram(work_item)

        # 创建设计契约
        design = TechnicalDesign(
            design_contract_id=f"DC-{work_item['work_item_id']}",
            work_item_id=work_item["work_item_id"],
            created_at=datetime.now().isoformat(),
            api_specifications=api_specs,
            data_models=data_models,
            architecture_components=arch_components,
            security_requirements={},
            performance_requirements=self._generate_performance_requirements(work_item),
            integration_points=self._generate_integration_points(work_item)
        )

        # 应用安全模式
        design.security_requirements = self.apply_security_patterns(design, self.security_matrix)

        # 验证设计一致性
        issues = self.validate_design_consistency(design)
        if issues:
            print(f"⚠️ 设计一致性问题: {issues}")

        return design

    def _generate_performance_requirements(self, work_item: Dict[str, Any]) -> Dict[str, Any]:
        """生成性能要求"""
        return {
            "response_time": {
                "p50": "< 100ms",
                "p95": "< 200ms",
                "p99": "< 500ms"
            },
            "throughput": {
                "requests_per_second": 100,
                "concurrent_users": 1000
            },
            "availability": {
                "uptime": "99.9%",
                "max_downtime_per_month": "43.2 minutes"
            },
            "resource_limits": {
                "memory_usage": "< 512MB",
                "cpu_usage": "< 70%",
                "disk_io": "< 100 IOPS"
            }
        }

    def _generate_integration_points(self, work_item: Dict[str, Any]) -> List[Dict[str, Any]]:
        """生成集成点"""
        integrations = []

        # 数据库集成
        integrations.append({
            "type": "database",
            "name": "PostgreSQL",
            "protocol": "postgresql",
            "description": "主数据库连接",
            "authentication": "Connection string with credentials"
        })

        # 缓存集成（如果需要）
        if "user" in work_item["title"].lower():
            integrations.append({
                "type": "cache",
                "name": "Redis",
                "protocol": "redis",
                "description": "会话和缓存数据存储",
                "authentication": "Redis password"
            })

        # 日志集成
        integrations.append({
            "type": "logging",
            "name": "ELK Stack",
            "protocol": "http",
            "description": "日志收集和分析",
            "authentication": "API token"
        })

        return integrations

    def save_design_contract(self, design: TechnicalDesign, output_path: str):
        """保存设计契约"""
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        # 转换为可序列化的格式
        result = {
            "design_contract_id": design.design_contract_id,
            "work_item_id": design.work_item_id,
            "created_at": design.created_at,
            "api_specifications": {
                "endpoints": design.api_specifications.endpoints,
                "schemas": design.api_specifications.schemas,
                "security_schemes": design.api_specifications.security_schemes,
                "global_security": design.api_specifications.global_security
            },
            "data_models": {
                "tables": design.data_models.tables,
                "relationships": design.data_models.relationships,
                "constraints": design.data_models.constraints,
                "indexes": design.data_models.indexes
            },
            "architecture_components": [
                {
                    "name": comp.name,
                    "type": comp.type,
                    "responsibilities": comp.responsibilities,
                    "dependencies": comp.dependencies,
                    "interfaces": comp.interfaces,
                    "deployment_pattern": comp.deployment_pattern
                }
                for comp in design.architecture_components
            ],
            "security_requirements": design.security_requirements,
            "performance_requirements": design.performance_requirements,
            "integration_points": design.integration_points
        }

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)

        print(f"📄 技术设计契约已保存到: {output_file}")


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description='技术设计生成器')
    parser.add_argument('--work-item', '-w', required=True, help='工作项JSON文件路径')
    parser.add_argument('--output', '-o', help='输出设计契约文件路径')
    parser.add_argument('--standards-dir', default='docs', help='技术标准目录')

    args = parser.parse_args()

    # 创建设计器
    designer = TechnicalDesigner(args.standards_dir)

    # 读取工作项
    work_item_path = Path(args.work_item)
    if not work_item_path.exists():
        print(f"❌ 错误: 工作项文件不存在: {work_item_path}")
        return 1

    with open(work_item_path, 'r', encoding='utf-8') as f:
        work_item = json.load(f)

    # 生成设计契约
    design = designer.generate_design_contract(work_item)

    # 保存结果
    if args.output:
        output_path = args.output
    else:
        work_item_id = work_item.get("work_item_id", "unknown")
        epic_id = work_item_id.split("-")[0] if "-" in work_item_id else "unknown"
        output_path = f"development/design/{epic_id}/{work_item_id}-design-contract.json"

    designer.save_design_contract(design, output_path)

    print(f"✅ 技术设计契约生成完成!")
    print(f"📊 设计统计:")
    print(f"   API端点: {len(design.api_specifications.endpoints)}")
    print(f"   数据表: {len(design.data_models.tables)}")
    print(f"   架构组件: {len(design.architecture_components)}")
    print(f"   集成点: {len(design.integration_points)}")

    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())