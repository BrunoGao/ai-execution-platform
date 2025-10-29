# 开发环境搭建指南

## 🎯 环境要求

### 系统要求
- **操作系统**: macOS 10.15+, Ubuntu 20.04+, Windows 10+
- **内存**: 最少16GB，推荐32GB
- **存储**: 至少100GB可用空间
- **网络**: 稳定的互联网连接

### 必需软件
```bash
# 开发工具
- Docker Desktop 4.20+
- Git 2.30+
- Visual Studio Code 1.80+

# 编程语言
- Python 3.11+
- Node.js 18.0+
- Go 1.20+ (可选)

# 数据库
- PostgreSQL 15+
- Redis 7.0+
- MinIO Latest

# 容器平台
- Kubernetes 1.25+ (可选)
- kubectl 1.25+
- Helm 3.10+
```

## 🛠️ 基础环境安装

### 1. Python环境安装
```bash
# macOS
# 使用Homebrew安装
brew install python@3.11
python3.11 -m pip install --upgrade pip

# Ubuntu
sudo apt update
sudo apt install python3.11 python3.11-pip python3.11-venv

# Windows
# 从官网下载Python 3.11安装包
# https://www.python.org/downloads/

# 验证安装
python3.11 --version
pip3.11 --version
```

### 2. Node.js环境安装
```bash
# macOS
brew install node@18

# Ubuntu
curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
sudo apt-get install -y nodejs

# Windows
# 从官网下载Node.js 18.x安装包
# https://nodejs.org/en/download/

# 验证安装
node --version
npm --version
```

### 3. Docker安装
```bash
# macOS
brew install --cask docker

# Ubuntu
sudo apt-get update
sudo apt-get install docker.io docker-compose-plugin
sudo usermod -aG docker $USER

# Windows
# 从官网下载Docker Desktop for Windows
# https://www.docker.com/products/docker-desktop/

# 验证安装
docker --version
docker-compose --version
```

### 4. Git安装
```bash
# macOS
brew install git

# Ubuntu
sudo apt-get install git

# Windows
# 从官网下载Git安装包
# https://git-scm.com/download/win

# 验证安装
git --version
```

## 🗄️ 项目结构创建

### 创建项目根目录
```bash
# 创建项目根目录
mkdir -p ai-execution-platform
cd ai-execution-platform

# 创建基础目录结构
mkdir -p {backend,frontend,infrastructure,docs,scripts,tests}
mkdir -p {backend/shared-components,backend/app,backend/tests}
mkdir -p {frontend/src,frontend/public,frontend/tests}
mkdir -p {infrastructure/docker,infrastructure/k8s,infrastructure/helm}
mkdir -p {docs/requirements,docs/design,docs/api}
```

### 初始化Git仓库
```bash
# 初始化Git仓库
git init

# 创建.gitignore文件
cat > .gitignore << 'EOF'
# Python
__pycache__/
*.py[cod]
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

# Node.js
node_modules/
npm-debug.log*
yarn-debug.log*
yarn-error.log*
.pnpm-debug.log*

# IDE
.vscode/
.idea/
*.swp
*.swo
*~

# OS
.DS_Store
.DS_Store?
._*
.Spotlight-V100
.Trashes
ehthumbs.db
Thumbs.db

# Environment variables
.env
.env.local
.env.development.local
.env.test.local
.env.production.local

# Logs
logs/
*.log
npm-debug.log*
yarn-debug.log*
yarn-error.log*

# Database
*.db
*.sqlite
*.sqlite3

# Docker
.dockerignore

# Kubernetes
*.yaml.local
*.yml.local
EOF

# 添加初始文件
git add .gitignore
git commit -m "Initial commit: Add .gitignore"
```

## 🔧 后端开发环境

### Python虚拟环境
```bash
# 创建后端虚拟环境
cd backend
python3.11 -m venv venv
source venv/bin/activate  # macOS/Linux
# venv\Scripts\activate  # Windows

# 升级pip
pip install --upgrade pip

# 安装开发工具
pip install black ruff mypy pytest pytest-cov pre-commit
```

### 依赖管理
```bash
# 创建requirements文件
cat > requirements.txt << 'EOF'
# Web框架
fastapi==0.104.1
uvicorn[standard]==0.24.0
pydantic==2.5.0
pydantic-settings==2.1.0

# 数据库
sqlalchemy==2.0.23
alembic==1.12.1
asyncpg==0.29.0
psycopg2-binary==2.9.7

# 缓存和消息队列
redis==5.0.1
celery[redis]==5.3.4
kombu==5.3.4

# 认证和安全
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
python-multipart==0.0.6

# HTTP客户端
httpx==0.25.2
aiofiles==23.2.1

# 监控和日志
prometheus-client==0.18.0
structlog==23.2.0
loguru==0.7.2

# 工具库
python-dotenv==1.0.0
jinja2==3.1.2
pydantic==2.5.0
pydantic[email]==2.5.0
EOF

cat > requirements-dev.txt << 'EOF'
# 开发工具
black==23.11.0
ruff==0.1.6
mypy==1.7.1
pre-commit==3.5.0

# 测试工具
pytest==7.4.3
pytest-asyncio==0.21.1
pytest-cov==4.1.0
pytest-mock==3.12.0
httpx-mock==0.23.2

# 文档生成
mkdocs==1.5.3
mkdocs-material==9.4.8
mkdocstrings==0.23.0

# 代码质量
flake8==6.1.0
isort==5.12.0
bandit==1.7.5
safety==2.3.5

# 类型检查
types-python==3.10.0.0
EOF

# 安装依赖
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

### 配置开发工具
```bash
# 创建pyproject.toml
cat > pyproject.toml << 'EOF
[build-system]
requires = ["setuptools>=61.0", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "ai-execution-platform"
version = "0.1.0"
description = "AI execution platform"
authors = [
    {name = "AI Platform Team", email = "team@ai-platform.com"},
]
requires-python = ">=3.11"

[tool.black]
line-length = 88
target-version = ['py311']
include = '\.pyi?$'
extend-exclude = '''
/(
  # directories
  \.eggs
  | \.git
  | \.hg
  | \.mypy_cache
  | \.tox
  | \.venv
  | build
  | dist
)/
'''

[tool.isort]
profile = "black"
multi_line_output = 3
line_length = 88
known_first_party = ["shared_components"]

[tool.mypy]
python_version = "3.11"
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = true

[tool.pytest.ini]
testpaths = ["tests"]
python_files = ["test_*.py", "*_test.py"]
python_classes = ["Test*"]
python_functions = ["test_*"]
addopts = "-v --tb=short"
EOF

# 创建Pre-commit配置
cat > .pre-commit-config.yaml << 'EOF
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.5.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-yaml
      - id: check-added-large-files
      - id: check-case-conflict
      - id: check-merge-conflict

  - repo: https://github.com/psf/black
    rev: 23.11.0
    hooks:
      - id: black
        language_version: python3.11

  - repo: https://github.com/charliermarsh/ruff-pre-commit
    rev: v0.1.6
    hooks:
      - id: ruff
        args: [--fix, --exit-non-zero-on-fix]

  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v0.3.3
    hooks:
      - id: mypy
        additional_dependencies: [types-python]

  - repo: https://github.com/pycqa/pydocstyle
    rev: 6.3.0
    hooks:
      - id: pydocstyle
        args: [--convention=google]

  - repo: local
    hooks:
      - id: pytest-check
        name: pytest-check
        entry: pytest
        language: system
        pass_filenames: false
        always_run: true
EOF

# 安装pre-commit钩子
pre-commit install
```

## 🎨 前端开发环境

### Vue.js项目初始化
```bash
# 进入前端目录
cd ../frontend

# 创建Vue 3项目
npm create vue@latest . -- --typescript --router --pinia --eslint --prettier

# 安装额外依赖
npm install element-plus @element-plus/icons-vue
npm install axios vue-router@4 pinia-plugin-persistedstate
npm install echarts vue-echarts
npm install @vueuse/core
npm install unplugin-vue-markdown unplugin-vue-highlight
```

### 前端配置
```bash
# 创建vite.config.ts
cat > vite.config.ts << 'EOF'
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import path from 'path'

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, 'src'),
    },
  },
  server: {
    port: 3000,
    host: '0.0.0.0',
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
  build: {
    outDir: 'dist',
    sourcemap: true,
  },
})
EOF

# 创建tsconfig.json
cat > tsconfig.json << 'EOF
{
  "compilerOptions": {
    "target": "ES2020",
    "useDefineForClassFields": true,
    "lib": ["ES2020", "DOM", "DOM.Iterable"],
    "module": "ESNext",
    "skipLibCheck": true,
    "moduleResolution": "bundler",
    "allowImportingTsExtensions": true,
    "resolveJsonModule": true,
    "isolatedModules": true,
    "noEmit": true,
    "jsx": "preserve",
    "strict": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "noFallthroughCasesInSwitch": true,
    "baseUrl": ".",
    "paths": {
      "@/*": ["./src/*"]
    }
  },
  "include": ["src/**/*.ts", "src/**/*.d.ts", "src/**/*.tsx", "src/**/*.vue"],
  "references": [{ "path": "./tsconfig.node.json" }]
}
EOF

# 创建tsconfig.node.json
cat > tsconfig.node.json << 'EOF'
{
  "compilerOptions": {
    "composite": true,
    "module": "ESNext",
    "moduleResolution": "bundler",
    "allowSyntheticDefaultImports": true
  },
  "include": ["vite.config.ts"]
}
EOF
```

### ESLint配置
```bash
# 创建.eslintrc.cjs
cat > .eslintrc.cjs << 'EOF
module.exports = {
  root: true,
  env: {
    browser: true,
    es2021: true,
    node: true,
  },
  extends: [
    "plugin:vue/vue3-essential",
    "eslint:recommended",
    "@vue/typescript/recommended",
  ],
  parserOptions: {
    ecmaVersion: "latest",
    sourceType: "module",
  },
  rules: {
    "vue/multi-word-component-names": "off",
    "vue/component-definition-name-casing": ["error"],
    "vue/component-api-style": ["error", { Style: "script-setup" }],
    "vue/component-name-in-template-casing": ["error"],
    "vue/custom-event-name-casing": ["error"],
    "vue/define-macros-name-casing": ["error"],
    "vue/html-indent": ["error", 2],
    "vue/html-quotes": ["error", "double"],
    "vue/html-self-closing": ["error", "never"],
    "vue/max-attributes-per-line": ["error", { count: 1 }],
    "vue/multiline-html-element-content-newline": ["error"],
    "vue/no-multi-spaces": ["error"],
    "vue/no-reserved-component-names": ["error"],
    "vue/no-use-v-if-with-v-for": ["error"],
    "vue/require-default-prop": ["error"],
    "vue/require-explicit-emits": ["error"],
    "vue/require-prop-types": ["error"],
    "vue/require-toggle-inside-transition": ["error"],
    "vue/singleline-html-element-content-newline": ["error"],
    "vue/use-v-on-destructuring-dict": ["error"],
    "vue/valid-template-root": ["error"],
  },
}
EOF

# 创建.prettierrc.cjs
cat > .prettierrc.cjs << 'EOF
module.exports = {
  semi: false,
  singleQuote: true,
  tabWidth: 2,
  useTabs: false,
  printWidth: 88,
  trailingComma: "all",
  bracketSpacing: true,
  arrowParens: "always",
  bracketSameLine: false,
  endOfLine: "lf",
}
EOF
```

## 🐳️ 基础设施服务

### Docker配置
```bash
# 创建Docker Compose配置
cd ../infrastructure/docker
cat > docker-compose.yml << 'EOF'
version: '3.8'

services:
  # PostgreSQL数据库
  postgres:
    image: postgres:15
    container_name: ai-postgres
    environment:
      POSTGRES_DB: ai_execution_platform
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: password
      POSTGRES_INITDB_ARGS: "--encoding=UTF-8"
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./init-db:/docker-entrypoint-initdb.d
    networks:
      - ai-platform
    restart: unless-stopped

  # Redis缓存
  redis:
    image: redis:7-alpine
    container_name: ai-redis
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    networks:
      - ai-platform
    restart: unless-stopped
    command: redis-server --appendonly yes

  # MinIO对象存储
  minio:
    image: minio/minio:latest
    container_name: ai-minio
    ports:
      - "9000:9000"
      - "9001:9001"
    environment:
      MINIO_ROOT_USER: minioadmin
      MINIO_ROOT_PASSWORD: minioadmin
    volumes:
      - minio_data:/data
    networks:
      - ai-platform
    restart: unless-stopped
    command: server /data --console-address ":9001"

  # 后端API服务
  api:
    build:
      context: ../../backend
      dockerfile: Dockerfile
    container_name: ai-api
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://postgres:password@postgres:5432/ai_execution_platform
      - REDIS_URL=redis://redis:6379/0
      - MINIO_ENDPOINT=http://minio:9000
      - MINIO_ACCESS_KEY=minioadmin
      - MINIO_SECRET_KEY=minioadmin
    volumes:
      - ../../backend:/app
    depends_on:
      - postgres
      - redis
      - minio
    networks:
      - ai-platform
    restart: unless-stopped

  # 前端Web服务
  frontend:
    build:
      context: ../../frontend
      dockerfile: Dockerfile
    container_name: ai-frontend
    ports:
      - "3000:3000"
    volumes:
      - ../../frontend:/app
      - /app/node_modules
    depends_on:
      - api
    networks:
      -  ai-platform
    restart: unless-stopped

  # Prometheus监控
  prometheus:
    image: prom/prometheus:latest
    container_name: ai-prometheus
    ports:
      - "9090:9090"
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml
      - prometheus_data:/prometheus
    networks:
      - ai-platform
    restart: unless-stopped
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
      - '--storage.tsdb.path=/prometheus'

  # Grafana可视化
  grafana:
    image: grafana/grafana:latest
    container_name: ai-grafana
    ports:
      - "3001:3000"
    environment:
      - GF_SECURITY_ADMIN_USER=admin
      - GF_SECURITY_ADMIN_PASSWORD=admin
      - GF_USERS_ALLOW_SIGN_UP=false
    volumes:
      - grafana_data:/var/lib/grafana
      - ./grafana/provisioning:/etc/grafana/provisioning
    networks:
      -ai-platform
    restart: unless-stopped

volumes:
  postgres_data:
  driver: local
  redis_data:
    driver: local
  minio_data:
    driver: local
  prometheus_data:
    driver: local
  grafana_data:
    driver: local

networks:
  ai-platform:
    driver: bridge
EOF

# 创建初始化脚本目录
mkdir -p init-db

# 创建数据库初始化脚本
cat > init-db/01_create_extensions.sql << 'EOF
-- 创建必要的扩展
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";
CREATE EXTENSION IF NOT EXISTS "btree_gin";
CREATE EXTENSION IF NOT EXISTS "hstore";
CREATE EXTENSION IF NOT EXISTS "citext";
EOF
```

### Kubernetes配置
```bash
# 创建Kubernetes配置
cd ../infrastructure/k8s

# 创建命名空间
cat > namespace.yaml << 'EOF'
apiVersion: v1
kind: Namespace
metadata:
  name: ai-platform
  labels:
    name: ai-platform
    app: ai-execution-platform
EOF

# 创建ConfigMap
cat > postgres-configmap.yaml << 'EOF
apiVersion: v1
kind: ConfigMap
metadata:
  name: postgres-config
  namespace: ai-platform
data:
  postgres.conf: |
    # PostgreSQL配置
    listen_addresses = '*'
    port = 5432
    max_connections = 200
    shared_buffers = 256MB
    effective_cache_size = 1GB
    work_mem = 4MB
    maintenance_work_mem = 64MB
    checkpoint_completion_target = 0.9
    wal_buffers = 16
    default_statistics_target = 0.1
    random_page_cost = 1.1
    effective_io_concurrency = 200
  pg_hba.conf: |
    # PostgreSQL客户端认证配置
    local   all             all                                     peer
    host    all             all                                     md5
    hostssl all             all                                     md5
EOF

# 创建Redis ConfigMap
cat > redis-configmap.yaml << 'EOF
apiVersion: v1
kind: ConfigMap
metadata:
  name: redis-config
  namespace: ai-platform
data:
  redis.conf: |
    # Redis配置
    port 6379
    bind 0.0.0.0
    protected-mode no
    appendonly yes
    maxmemory 2gb
    maxmemory-policy allkeys-lru
    save 900 1
    save 300 10
    save 60 10000
EOF
```

## 🔧 开发工具配置

### VS Code扩展安装
```bash
# 推荐的VS Code扩展
code --install-extension
ms-python.python
Vue.volar
bradlc.vscode-tailwindcss
esbenp.prettier-vscode
ms-vscode.vscode-typescript
Vue.vscode-typescript-volar
esbenp.vscode-eslint
ms-vscode.vscode-prettier
ms-vscode-remote-containers
ms-vscode-docker
ms-vscode-kubernetes
RedHat.vscode-yaml
ms-python.black-formatter
GitHub.copilot
ms-vscode-python-docstring-generator
EOF
```

### VS Code工作区配置
```bash
# 创建.vscode目录
mkdir -p .vscode

# 创建工作区配置
cat > .vscode/settings.json << 'EOF
{
  "python.defaultInterpreterPath": "./backend/venv/bin/python",
  "python.formatting.provider": "black",
  "editor.formatOnSave": true,
  "editor.codeActionsOnSave": {
    "source.fixAll": "explicit"
  },
  "files.associations": {
    "*.sql": "sql",
    "*.yml": "yaml",
    "*.yaml.dist": "yaml"
  },
  "search.exclude": {
    "**/node_modules": true,
    "**/dist": true,
    "**/venv": true,
    "**/__pycache__": true,
    "**/.pytest_cache": true,
    "**/.mypy_cache": true
  },
  "python.linting.enabled": true,
  "python.linting.ruffEnabled": true,
  "python.linting.mypyEnabled": true
}
EOF

# 创建任务配置
cat > .vscode/tasks.json << 'EOF
{
  "version": "2.0.0",
  "tasks": {
    "start:api": {
      "type": "shell",
      "command": "cd backend && source venv/bin/activate && uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"
    },
    "start:frontend": {
      "type": "shell",
      "command": "cd frontend && npm run dev"
    },
    "start:all": {
      "type": "shell",
      "command": "docker-compose up -d"
    },
    "stop:all": {
      "type": "shell",
      "command": "docker-compose down"
    },
    "migrate:db": {
      "type": "shell",
      "command": "cd backend && source venv/bin/activate && alembic upgrade head"
    },
    "seed:db": {
      "type": "shell",
      "command": "cd backend && source venv/bin/activate && python scripts/seed_data.py"
    }
  }
}
EOF
```

## 📋 IDE配置文件

### PyCharm配置
```bash
# 创建.idea目录
mkdir -p .idea

# 创建项目配置
cat > .idea/ai-execution-platform.iml << 'EOF
<?xml version="1.0" encoding="UTF-8"?>
<project version="4">
  <component name="ProjectModuleManager">
    <module fileurl="file://$PROJECT_DIR$" />
    <module fileurl="file://$PROJECT_DIR$/backend" />
    <module fileurl="file://$PROJECT_DIR$/frontend" />
  </component>
</project>
EOF
```

### 数据库工具配置
```bash
# 创建DBeaver配置
cat > .dbeaver-connections.json << 'EOF
{
  "local": {
    "driver": "postgresql",
    "host": "localhost",
    "port": 5432,
    "database": "ai_execution_platform",
    "username": "postgres",
    "password": "password",
    "ssl": false
  }
}
EOF
```

## 🧪 测试环境配置

### 测试数据库
```bash
# 创建测试配置
cat > backend/tests/conftest.py << 'EOF
import pytest
import asyncio
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

# 测试数据库配置
TEST_DATABASE_URL = "postgresql://postgres:password@localhost:5432/ai_execution_platform_test"

@pytest.fixture(scope="session")
async def test_db():
    """创建测试数据库连接"""
    engine = create_async_engine(TEST_DATABASE_URL, poolclass=NullPool)

    # 创建测试表结构
    async with engine.begin() as conn:
        await conn.execute("CREATE EXTENSION IF NOT EXISTS \"uuid-ossp\";")
        # 执行迁移脚本
        pass

    yield engine

    await engine.dispose()
```

### 测试Docker配置
```bash
# 创建测试Docker Compose
cd ../infrastructure/docker
cat > docker-compose.test.yml << 'EOF'
version: '3.8'

services:
  postgres-test:
    image: postgres:15
    environment:
      POSTGRES_DB: ai_execution_platform_test
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: password
    ports:
      - "5433:5432"
    volumes:
      - postgres_test_data:/var/lib/postgresql/data
    networks:
      - test-network
    restart: unless-stopped

  redis-test:
    image: redis:7-alpine
    ports:
      - "6380:6379"
    volumes:
      - redis_test_data:/data
    networks:
      - test-network
    restart: unless-stopped

volumes:
  postgres_test_data:
  redis_test_data:

networks:
  test-network:
    driver: bridge
EOF
```

## 🚀 快速启动脚本

### 启动所有服务
```bash
# 创建启动脚本
cd scripts
cat > start-all.sh << 'EOF
#!/bin/bash

echo "🚀 启动AI执行平台开发环境..."

# 检查Docker是否运行
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker未运行，请先启动Docker"
    exit 1
fi

# 启动基础设施服务
echo "📦 启动基础设施服务..."
cd ../infrastructure/docker
docker-compose up -d postgres redis minio

# 等待服务启动
echo "⏳ 等待数据库启动..."
sleep 10

# 运行数据库迁移
echo "🗄️ 运行数据库迁移..."
cd ../../backend
source venv/bin/activate
alembic upgrade head

# 启动后端服务
echo "🔧 启动后端服务..."
source venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!

# 等待后端服务启动
echo "⏳ 等待后端服务启动..."
sleep 5

# 启动前端服务
echo "🎨 启动前端服务..."
cd ../../frontend
npm run dev &
FRONTEND_PID=$!

echo "✅ 开发环境启动完成！"
echo ""
echo "📊 服务地址:"
echo "   前端: http://localhost:3000"
echo "   后端: http://localhost:8000"
echo "   API文档: http://localhost:8000/docs"
echo "   MinIO: http://localhost:9001"
echo "   Grafana: http://localhost:3001"
echo ""
echo "🛑 测试环境:"
echo "   运行: ./scripts/test-all.sh"
echo "   数据库: docker-compose -f ../infrastructure/docker/docker-compose.test.yml up"
echo ""
echo "🛑 停止服务:"
echo "   运行: ./scripts/stop-all.sh"

# 保存进程ID
echo $BACKEND_PID > ../.backend.pid
echo $FRONTEND_PID > ../.frontend.pid
EOF

chmod +x start-all.sh

# 创建停止脚本
cat > stop-all.sh << 'EOF
#!/bin/bash

echo "🛑 停止AI执行平台开发环境..."

# 停止前端服务
if [ -f ../.frontend.pid ]; then
    FRONTEND_PID=$(cat ../.frontend.pid)
    if kill -0 $FRONTEND_PID 2>/dev/null; then
        echo "🎨 停止前端服务"
    else
        echo "⚠️ 前端服务未运行"
    fi
    rm -f ../.frontend.pid
fi

# 停止后端服务
if [ -f ../.backend.pid ]; then
    BACKEND_PID=$(cat ../backend.pid)
    if kill -0 $BACKEND_PID 2>/dev/null; then
        echo "🔧 停止后端服务"
    else
        echo "⚠️ 后端服务未运行"
    fi
    rm -f ../.backend.pid
fi

# 停止基础设施服务
echo "📦 停止基础设施服务..."
cd ../infrastructure/docker
docker-compose down

echo "✅ 开发环境已停止！"
EOF

chmod +x stop-all.sh

# 创建测试脚本
cat > test-all.sh << 'EOF
#!/bin/bash

echo "🧪 运行所有测试..."

# 运行后端测试
echo "🐍 运行后端测试..."
cd ../../backend
source venv/bin/activate
pytest tests/ -v --cov=shared_components

# 运行前端测试
echo "🎨 运行前端测试..."
cd ../../frontend
npm run test

echo "✅ 所有测试完成！"
EOF

chmod +x test-all.sh
```

## 📚 验证环境

### 验证服务启动
```bash
# 验证服务状态
echo "🔍 验证服务状态..."

# 验证数据库连接
docker exec ai-postgres psql -U postgres -d ai_execution_platform -c "SELECT version();"

# 验证Redis连接
docker exec ai-redis redis-cli ping

# 验证MinIO连接
curl -I http://localhost:9000/minio/health/live

# 验证后端服务
curl -I http://localhost:8000/health

# 验证前端服务
curl -I http://localhost:3000/
```

### 创建健康检查脚本
```bash
# 创建健康检查脚本
cat > health-check.sh << 'EOF
#!/bin/bash

echo "🏥 健康检查..."

# 检查服务状态
services=("postgres:5432" "redis:6379" "minio:9000" "api:8000" "frontend:3000")

all_healthy=true

for service in "${services[@]}; do
    service_name=$(echo $service | cut -d: -f1)
    service_port=$(echo $service | cut -d: -f2)

    echo -n "检查 $service_name..."

    if curl -f -s http://localhost:$service_port >/dev/null 2>&1; then
        echo "✅ $service_name is healthy"
    else
        echo "❌ $service_name is unhealthy"
        all_healthy=false
    fi
done

if [ "$all_healthy" = true ]; then
    echo ""
    echo "🎉 所有服务运行正常！"
    exit 0
else
    echo ""
    echo "⚠️ 存在服务异常，请检查配置"
    exit 1
fi
EOF

chmod +x health-check.sh
```

## 📚 文档和指南

### 创建README文件
```bash
# 创建项目README
cat > ../README.md << 'EOF
# AI执行平台

## 项目概述
AI执行平台是一个企业级的人工智能执行和自动化平台，提供任务管理、工作流自动化、AI模型管理、第三方集成等功能。

## 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                    AI执行平台架构                           │
├─────────────────────────────────────────────────────────────┤
│  前端层 (Vue3 + TypeScript)                              │
│  ├─ 需求管理界面 (TASK-001)                              │
│  ├─ 任务分解界面 (TASK-002)                              │
│  ├─ 工作流设计器 (WORKFLOW-001)                        │
│  └─ 监控面板 (MONITOR-001)                            │
├─────────────────────────────────────────────────────────────┤
│  API网关层 (FastAPI + OAuth2)                              │
├─────────────────────────────────────────────────────────────┤
│  应用服务层                                              │
│  ├─ 用户认证服务 (USER-001)                                │
│  ├─ 任务管理服务 (TASK-001, TASK-002)                       │
│  ├─ 工作流服务 (WORKFLOW-001)                              │
│  ├─ AI服务 (AI-001)                                     │
│  ├─ 集成服务 (INTEGRATION-001)                              │
│  └─ 监控服务 (MONITOR-001)                                │
├─────────────────────────────────────────────────────────────┤
│  基础设施层                                              │
│  ├─ 数据库服务 (PostgreSQL)                                 │
│  ├─ 缓存服务 (Redis)                                         │
│  ├─ 消息队列 (Celery)                                       │
│  └─ 对象存储 (MinIO)                                       │
└─────────────────────────────────────────────────────────────┘
```

## 技术栈

### 后端
- **框架**: FastAPI 0.104+
- **数据库**: PostgreSQL 15+
- **缓存**: Redis 7.0+
- **任务队列**: Celery 5.3+
- **对象存储**: MinIO

### 前端
- **框架**: Vue 3.3+
- **语言**: TypeScript 5.0+
- **UI库**: Element Plus
- **状态管理**: Pinia 2.1+
- **图表**: ECharts 5.4+

### 监控
- **指标收集**: Prometheus
- **可视化**: Grafana
- **日志**: ELK Stack
- **追踪**: Jaeger

## 快速开始

### 1. 启动开发环境
```bash
# 克隆项目
git clone <repository-url>
cd ai-execution-platform

# 启动所有服务
./scripts/start-all.sh

# 访问应用
# 前端: http://localhost:3000
# 后端: http://localhost:8000
# API文档: http://localhost:8000/docs
```

### 2. 开发指南
- [开发环境搭建](docs/technical-standards/development-environment-setup.md)
- [技术栈标准](docs/technical-standards/tech-stack-standardization.md)
- [共享组件库](docs/technical-standards/shared-component-library.md)
- [数据库设计标准](docs/technical-standards/database-design-standards.md)

### 3. API文档
- [API文档](http://localhost:8000/docs)
- [OpenAPI规范](docs/api/openapi.yaml)

### 4. 部署指南
- [Docker部署](docs/deployment/docker-deployment.md)
- [Kubernetes部署](docs/deployment/k8s-deployment.md)
- [生产环境配置](docs/deployment/production-config.md)

## 项目结构

```
ai-execution-platform/
├── backend/                    # 后端服务
│   ├── shared-components/        # 共享组件库
│   ├── app/                   # 应用代码
│   ├── tests/                 # 测试代码
│   ├── requirements.txt         # Python依赖
│   └── venv/                  # Python虚拟环境
│
├── frontend/                   # 前端应用
│   ├── src/                   # 源代码
│   ├── public/                # 静态资源
│   ├── tests/                 # 测试代码
│   ├── package.json            # Node.js依赖
│   └── dist/                  # 构建输出
│
├── infrastructure/              # 基础设施
│   ├── docker/                # Docker配置
│   ├── k8s/                   # Kubernetes配置
│   └── helm/                   # Helm Charts
│
├── docs/                     # 文档
│   ├── requirements/          # 需求文档
│   ├── design/              # 设计文档
│   ├── api/                 # API文档
│   └── deployment/           # 部署文档
│
└── scripts/                   # 脚本
│   ├── start-all.sh         # 启动脚本
│   ├── stop-all.sh          # 停止脚本
│   ├── test-all.sh           # 测试脚本
│   └── health-check.sh       # 健康检查
│
└── tests/                     # 集成测试
│   ├── e2e/                # 端到端测试
│   ├── performance/        # 性能测试
│   └── security/            # 安全测试
```

## 开发规范

### 代码规范
- 遵循 [PEP 8](https://peps.python.org/pep-0008/)
- 使用 [Black](https://black.readthedocs.io/) 进行代码格式化
- 使用 [TypeScript](https://www.typescriptlang.org/) 类型检查
- 使用 [ESLint](https://eslint.org/) 进行代码检查

### Git规范
- 使用 [Conventional Commits](https://www.conventionalcommits.org/)
- 提交信息格式：type(scope): description
- 分支命名：feature/bugfix/hotfix/docs/chore

### 测试规范
- 单元测试覆盖率 > 85%
- 集成测试覆盖核心流程
- 端到端测试覆盖关键用户场景
- 性能测试验证系统性能

## 支持

如有问题或建议，请通过以下方式联系：

- 提交Issue: [GitHub Issues](https://github.com/your-org/ai-execution-platform/issues)
- 邮件邮件: team@ai-platform.com
- 技术讨论: [Slack](https://your-org.slack.com)

## 许可证

本项目采用 [MIT许可证](LICENSE)。
EOF

chmod +x ../README.md
```

## 📝 文档更新
TodoWrite
<arg_key>todos</arg_key>
<arg_value>[{"content": "Create technical stack standardization specification", "status": "completed", "activeForm": "Creating technical stack standards"}, {"content": "Design shared component library architecture", "status": "completed", "activeForm": "Designing shared component architecture"}, {"content": "Create database design standards and templates", "status": "completed", "activeForm": "Creating database design standards"}, {"content": "Design development environment setup guide", "status": "completed", "activeForm": "Creating development environment setup guide"}]