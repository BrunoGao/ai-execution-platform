# AI执行引擎完整依赖图谱

## 🎯 系统概览

AI执行引擎由三个核心Epic需求组成，形成完整的"执行→验证→反馈"闭环：

```mermaid
graph TB
    subgraph "AI执行引擎核心组件"
        AI001[REQ-EPIC-AI-001<br/>Prompt契约管理]
        AI002[REQ-EPIC-AI-002<br/>任务执行调度器]
        AI003[REQ-EPIC-AI-003<br/>执行结果验证器]
    end

    subgraph "支撑系统"
        INFRA[REQ-EPIC-INFRA-001<br/>后端API架构]
        USER[REQ-EPIC-USER-001<br/>用户权限管理]
        SECURITY[REQ-EPIC-SECURITY-001<br/>安全合规系统]
    end

    subgraph "下游系统"
        QA[REQ-EPIC-QA-001<br/>质量审核工作流]
        AI004[REQ-EPIC-AI-004<br/>执行过程追踪器]
        TASK[REQ-EPIC-TASK-001<br/>需求任务管理]
    end

    %% 核心执行流程
    AI001 -->|提供Prompt模板| AI002
    AI002 -->|执行AI任务| AI003
    AI003 -->|验证结果反馈| AI001

    %% 基础设施支撑
    INFRA --> AI001
    INFRA --> AI002
    INFRA --> AI003
    USER --> AI001
    USER --> AI002
    USER --> AI003
    SECURITY --> AI001
    SECURITY --> AI002
    SECURITY --> AI003

    %% 下游集成
    AI003 --> QA
    AI002 --> AI004
    AI001 --> TASK
```

## 🔄 任务执行状态机

```mermaid
stateDiagram-v2
    [*] --> Prompt_Created: 创建Prompt契约
    Prompt_Created --> Task_Submitted: 提交执行任务
    Task_Submitted --> Task_Queueing: 进入任务队列
    Task_Queueing --> Task_Running: 开始执行
    Task_Running --> Task_Completed: 执行完成
    Task_Running --> Task_Failed: 执行失败
    Task_Failed --> Task_Retrying: 重试执行
    Task_Retrying --> Task_Running: 重试成功
    Task_Retrying --> Task_Failed: 重试失败
    Task_Completed --> Validation_Started: 开始验证
    Validation_Started --> Validation_Passed: 验证通过
    Validation_Started --> Validation_Failed: 验证失败
    Validation_Failed --> Manual_Review: 人工审核
    Manual_Review --> Validation_Passed: 审核通过
    Validation_Passed --> [*]: 流程完成
    Task_Failed --> [*]: 流程终止(最大重试)
```

## 📊 数据流架构

```mermaid
flowchart TD
    subgraph "数据输入层"
        USER_INPUT[用户输入]
        PROMPT_TEMPLATE[Prompt模板]
        TASK_PARAMS[任务参数]
    end

    subgraph "REQ-EPIC-AI-001: Prompt契约管理"
        TEMPLATE_MGR[模板管理器]
        VERSION_CTRL[版本控制]
        PARAM_VALIDATOR[参数验证器]
    end

    subgraph "REQ-EPIC-AI-002: 任务执行调度器"
        TASK_QUEUE[任务队列]
        SCHEDULER[调度器]
        CLAude_API[Claude API调用]
        EXECUTOR[执行器]
    end

    subgraph "REQ-EPIC-AI-003: 执行结果验证器"
        VALIDATOR[验证器]
        SCORER[评分器]
        REPORT_GEN[报告生成器]
    end

    subgraph "数据存储层"
        POSTGRES[(PostgreSQL)]
        REDIS[(Redis)]
        MINIO[(MinIO)]
    end

    subgraph "输出层"
        VALIDATION_REPORT[验证报告]
        QUALITY_SCORE[质量评分]
        EXECUTION_LOG[执行日志]
    end

    %% 数据流连接
    USER_INPUT --> TEMPLATE_MGR
    PROMPT_TEMPLATE --> TEMPLATE_MGR
    TASK_PARAMS --> PARAM_VALIDATOR

    TEMPLATE_MGR --> TASK_QUEUE
    VERSION_CTRL --> POSTGRES
    PARAM_VALIDATOR --> REDIS

    TASK_QUEUE --> SCHEDULER
    SCHEDULER --> CLAude_API
    CLAude_API --> EXECUTOR
    EXECUTOR --> VALIDATOR

    VALIDATOR --> SCORER
    SCORER --> REPORT_GEN
    VALIDATOR --> POSTGRES
    SCORER --> REDIS
    REPORT_GEN --> MINIO

    REPORT_GEN --> VALIDATION_REPORT
    SCORER --> QUALITY_SCORE
    EXECUTOR --> EXECUTION_LOG
```

## 🚀 部署架构图

```mermaid
graph TB
    subgraph "负载均衡层"
        LB[Nginx Load Balancer]
    end

    subgraph "API网关层"
        GATEWAY[API Gateway]
    end

    subgraph "REQ-EPIC-AI-001: Prompt契约管理"
        FE1[Vue3前端]
        API1[FastAPI服务]
        DB1[(PostgreSQL)]
    end

    subgraph "REQ-EPIC-AI-002: 任务执行调度器"
        REDIS_CLUSTER[Redis集群]
        CELERY_WORKERS[Celery Workers]
        API2[FastAPI服务]
        MONITOR[Prometheus]
    end

    subgraph "REQ-EPIC-AI-003: 执行结果验证器"
        API3[FastAPI服务]
        ML_MODELS[ML模型服务]
        CACHE[Redis缓存]
        DB2[(PostgreSQL)]
    end

    subgraph "监控和日志"
        GRAFANA[Grafana]
        ELK[ELK Stack]
    end

    %% 连接关系
    LB --> GATEWAY
    GATEWAY --> FE1
    GATEWAY --> API1
    GATEWAY --> API2
    GATEWAY --> API3

    API1 --> DB1
    API2 --> REDIS_CLUSTER
    API2 --> CELERY_WORKERS
    API3 --> ML_MODELS
    API3 --> CACHE
    API3 --> DB2

    CELERY_WORKERS --> REDIS_CLUSTER
    MONITOR --> GRAFANA
    API1 --> ELK
    API2 --> ELK
    API3 --> ELK
```

## 📈 性能指标关联图

```mermaid
graph LR
    subgraph "REQ-EPIC-AI-001指标"
        P1[模板渲染 < 200ms]
        P2[并发编辑 > 1000]
        P3[渲染成功率 > 99.9%]
    end

    subgraph "REQ-EPIC-AI-002指标"
        S1[调度延迟 < 1s]
        S2[并发任务 > 1000]
        S3[任务成功率 > 98%]
    end

    subgraph "REQ-EPIC-AI-003指标"
        V1[验证延迟 < 100ms]
        V2[验证准确率 > 99%]
        V3[评分计算 < 20ms]
    end

    subgraph "整体系统指标"
        SYS1[端到端延迟 < 30s]
        SYS2[整体成功率 > 95%]
        SYS3[系统可用性 > 99.9%]
    end

    %% 指标关联
    P1 --> SYS1
    S1 --> SYS1
    V1 --> SYS1

    P3 --> S2
    S3 --> V2
    V2 --> SYS2

    P2 --> SYS3
    S2 --> SYS3
    V2 --> SYS3
```

## 🔗 服务依赖矩阵

| 服务 | AI-001 | AI-002 | AI-003 | INFRA | USER | SECURITY |
|------|--------|--------|--------|-------|------|----------|
| **AI-001** | - | 依赖API | - | 依赖 | 依赖 | 依赖 |
| **AI-002** | 依赖模板 | - | 依赖API | 依赖 | 依赖 | 依赖 |
| **AI-003** | - | 依赖结果 | - | 依赖 | 依赖 | 依赖 |
| **INFRA** | 支撑 | 支撑 | 支撑 | - | - | - |
| **USER** | 支撑 | 支撑 | 支撑 | - | - | - |
| **SECURITY**| 支撑 | 支撑 | 支撑 | - | - | - |

## ⚡ 关键路径分析

### 核心执行路径
1. **Prompt创建** (AI-001) → **任务提交** (AI-002) → **任务执行** (AI-002) → **结果验证** (AI-003) → **反馈优化** (AI-001)

### 关键时间节点
- **Prompt创建**: < 200ms
- **任务调度**: < 1s
- **任务执行**: < 30s
- **结果验证**: < 100ms
- **端到端延迟**: < 31.3s

### 瓶颈识别
1. **任务执行时间** (最大占比 95%)
2. **任务调度延迟** (次要瓶颈 3%)
3. **验证处理时间** (最小影响 2%)

## 🎯 开发优先级建议

### Phase 1: 基础能力建设 (Week 1-4)
1. **REQ-EPIC-AI-001**: Prompt契约管理核心功能
2. **REQ-EPIC-AI-002**: 基础任务调度能力
3. **基础设施**: API网关、数据库、缓存

### Phase 2: 执行引擎完善 (Week 5-8)
1. **REQ-EPIC-AI-002**: 完整调度和监控
2. **REQ-EPIC-AI-003**: 基础验证能力
3. **集成测试**: 端到端流程验证

### Phase 3: 质量保证体系 (Week 9-12)
1. **REQ-EPIC-AI-003**: 完整验证和评分
2. **质量闭环**: 反馈优化机制
3. **性能调优**: 系统性能优化

## 🔧 技术债务管理

### 已识别技术债务
1. **语义分析模型**: 需要定期更新和优化
2. **缓存策略**: 需要智能化缓存失效机制
3. **监控覆盖**: 需要完善业务指标监控

### 风险缓解措施
1. **模型版本管理**: 建立模型版本控制和回滚机制
2. **性能监控**: 建立实时性能监控和告警
3. **容量规划**: 建立容量规划和扩容策略

这个依赖图谱为整个AI执行引擎的开发、部署和运维提供了完整的架构指导。