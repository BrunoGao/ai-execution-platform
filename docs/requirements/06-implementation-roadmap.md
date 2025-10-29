# AI执行平台实施路线图

## 🎯 项目概述

基于ChatGPT提供的前端UI设计蓝本，本路线图详细规划了从当前简化版本升级为企业级「Claude 执行 → 人工审阅 → 可追踪落地」平台的完整实施路径。

## 📋 项目范围

### 核心功能模块
1. **工作台 Dashboard** - KPI指标展示和流程监控
2. **需求库 Requirements** - 需求生命周期管理
3. **任务板 Tasks** - Kanban看板和任务管理
4. **AI执行流 Executions** - 核心执行引擎和六栏布局
5. **评审与门禁 Reviews** - 质量控制体系
6. **DevOps看板** - CI/CD集成展示
7. **Prompt资产库** - 模板管理和复用
8. **审计与报表** - 数据分析和追溯

### 技术栈升级
- **前端**: Vue 2 → Vue 3 + TypeScript + Element Plus + Tailwind CSS
- **状态管理**: 无 → Pinia + 持久化
- **后端**: 简化API → 企业级DDD架构
- **数据库**: SQLite → PostgreSQL + Redis
- **工具链**: 基础构建 → 企业级工程化

## 🗓️ 详细实施计划

### Phase 1: 基础架构重构 (Week 1-2)

#### Week 1: 项目基础搭建
**目标**: 建立现代化的前端工程体系

**Day 1-2: 项目初始化**
```bash
# 前端项目重构
cd apps/ai-execution-platform/frontend
# 1. 升级到Vue 3 + TypeScript
npm install vue@latest @vue/compiler-sfc typescript
# 2. 安装Element Plus + Tailwind
npm install element-plus @element-plus/icons-vue tailwindcss
# 3. 配置Vite构建工具
npm install @vitejs/plugin-vue vite-plugin-pwa
# 4. 安装状态管理
npm install pinia pinia-plugin-persistedstate
```

**Day 3-4: 核心组件架构**
```typescript
// 基础组件结构设计
src/
├── components/
│   ├── common/           # 基础组件
│   │   ├── AppLayout.vue
│   │   ├── Sidebar.vue
│   │   ├── Header.vue
│   │   └── Loading.vue
│   ├── charts/          # 图表组件
│   │   ├── KpiCards.vue
│   │   ├── FunnelChart.vue
│   │   └── TrendChart.vue
│   ├── forms/           # 表单组件
│   │   ├── ChecklistForm.vue
│   │   ├── PromptForm.vue
│   │   └── ReviewForm.vue
│   └── business/        # 业务组件
│       ├── ExecutionCard.vue
│       ├── TaskCard.vue
│       ├── QualityGateLights.vue
│       └── MonacoDiff.vue
```

**Day 5: 路由和权限系统**
```typescript
// 路由配置
import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '@/stores/user'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      component: AppLayout,
      children: [
        { path: '/dashboard', component: () => import('@/pages/dashboard/index.vue') },
        { path: '/requirements', component: () => import('@/pages/requirements/index.vue') },
        { path: '/tasks', component: () => import('@/pages/tasks/index.vue') },
        { path: '/executions', component: () => import('@/pages/executions/index.vue') },
        { path: '/reviews', component: () => import('@/pages/reviews/index.vue') },
        { path: '/devops', component: () => import('@/pages/devops/index.vue') },
        { path: '/prompts', component: () => import('@/pages/prompts/index.vue') },
        { path: '/audit', component: () => import('@/pages/audit/index.vue') }
      ]
    }
  ]
})

// 权限守卫
router.beforeEach((to, from, next) => {
  const userStore = useUserStore()
  if (to.meta.requiresAuth && !userStore.isAuthenticated) {
    next('/login')
  } else if (to.meta.roles && !to.meta.roles.includes(userStore.role)) {
    next('/403')
  } else {
    next()
  }
})
```

#### Week 2: 后端架构升级
**目标**: 建立企业级后端API架构

**Day 1-2: 数据库设计**
```sql
-- 核心表结构设计
-- 1. 执行记录表 (exec_execution)
-- 2. 质量检查清单表 (exec_review_checklist)
-- 3. Prompt模板表 (ai_prompt_template)
-- 4. 审计记录表 (sys_audit_log)
-- 5. 质量门禁配置表 (sys_quality_gate)

-- 执行记录表
CREATE TABLE exec_execution (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    task_id UUID REFERENCES dev_task(id),
    req_id UUID REFERENCES req_requirement(id),

    -- 模型配置
    model_name VARCHAR(50) NOT NULL,
    model_temperature DECIMAL(3,2) DEFAULT 0.7,
    model_max_tokens INTEGER DEFAULT 4000,

    -- Prompt配置
    prompt_template_id UUID REFERENCES ai_prompt_template(id),
    prompt_variables JSONB NOT NULL DEFAULT '{}',

    -- 输出产物
    output_data JSONB,
    output_artifacts JSONB DEFAULT '[]',

    -- 质量检查
    quality_checks JSONB DEFAULT '{}',
    quality_score DECIMAL(5,2),

    -- 状态流转
    status VARCHAR(32) DEFAULT 'created',
    state_history JSONB DEFAULT '[]',

    -- CI/CD集成
    ci_run_id VARCHAR(100),
    ci_status VARCHAR(32),
    ci_url TEXT,
    pr_url TEXT,

    -- 元数据
    created_by UUID NOT NULL,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    duration_seconds INTEGER,
    retry_count INTEGER DEFAULT 0
);

-- 索引优化
CREATE INDEX idx_exec_execution_status ON exec_execution(status);
CREATE INDEX idx_exec_execution_created_at ON exec_execution(created_at DESC);
CREATE INDEX idx_exec_execution_task_id ON exec_execution(task_id);
CREATE INDEX idx_exec_execution_model ON exec_execution(model_name);
```

**Day 3-4: API架构设计**
```python
# 领域驱动设计结构
app/
├── api/
│   ├── v1/
│   │   ├── endpoints/
│   │   │   ├── executions.py
│   │   │   ├── reviews.py
│   │   │   ├── prompts.py
│   │   │   └── audit.py
│   │   └── dependencies.py
├── core/
│   ├── security.py
│   ├── database.py
│   └── cache.py
├── domain/
│   ├── executions/
│   │   ├── models.py
│   │   ├── schemas.py
│   │   ├── services.py
│   │   └── repositories.py
│   ├── reviews/
│   └── prompts/
└── infrastructure/
    ├── external/
    └── monitoring/

# 执行领域模型
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum

class ExecutionStatus(str, Enum):
    CREATED = "created"
    RUNNING = "running"
    NEEDS_REVIEW = "needs_review"
    REVISIONS = "revisions"
    APPROVED = "approved"
    REJECTED = "rejected"
    MERGED = "merged"
    FAILED = "failed"

class Execution(BaseModel):
    id: str
    task_id: Optional[str] = None
    req_id: Optional[str] = None

    model: Dict[str, Any]
    prompt: Dict[str, Any]

    artifacts: List[Dict[str, Any]]
    checks: Dict[str, Any]

    status: ExecutionStatus
    state_history: List[Dict[str, Any]]

    ci: Optional[Dict[str, Any]] = None

    created_by: str
    created_at: datetime
    updated_at: datetime
    duration: Optional[int] = None
```

**Day 5: 核心服务实现**
```python
# 执行服务
class ExecutionService:
    def __init__(self,
                 execution_repo: ExecutionRepository,
                 claude_client: ClaudeClient,
                 quality_checker: QualityChecker):
        self.repo = execution_repo
        self.claude = claude_client
        self.quality_checker = quality_checker

    async def create_execution(self,
                             template_id: str,
                             variables: Dict[str, Any],
                             user_id: str) -> Execution:
        """创建新的AI执行"""

        # 1. 获取Prompt模板
        template = await self.prompt_repo.get_by_id(template_id)
        if not template:
            raise ValueError(f"Prompt模板不存在: {template_id}")

        # 2. 验证输入变量
        self._validate_variables(template.input_schema, variables)

        # 3. 创建执行记录
        execution = Execution(
            model={
                "name": template.model_name,
                "temperature": template.temperature,
                "max_tokens": template.max_tokens
            },
            prompt={
                "template_id": template_id,
                "variables": variables,
                "version": template.version
            },
            status=ExecutionStatus.CREATED,
            created_by=user_id
        )

        return await self.repo.create(execution)

    async def run_execution(self, execution_id: str) -> Execution:
        """执行AI任务"""

        execution = await self.repo.get_by_id(execution_id)
        if execution.status != ExecutionStatus.CREATED:
            raise ValueError(f"执行状态错误: {execution.status}")

        # 1. 更新状态为运行中
        execution.status = ExecutionStatus.RUNNING
        await self.repo.update(execution)

        try:
            # 2. 调用Claude API
            result = await self.claude.execute(
                prompt=execution.prompt,
                model_config=execution.model
            )

            # 3. 生成产物
            artifacts = self._generate_artifacts(result)

            # 4. 质量检查
            checks = await self.quality_checker.check(artifacts)

            # 5. 更新执行结果
            execution.artifacts = artifacts
            execution.checks = checks
            execution.status = ExecutionStatus.NEEDS_REVIEW if checks.schema_ok else ExecutionStatus.FAILED

            await self.repo.update(execution)
            return execution

        except Exception as e:
            execution.status = ExecutionStatus.FAILED
            await self.repo.update(execution)
            raise
```

### Phase 2: 核心功能实现 (Week 3-4)

#### Week 3: Dashboard和Executions模块

**Day 1-2: Dashboard工作台**
```vue
<template>
  <div class="dashboard">
    <!-- KPI指标卡片 -->
    <div class="kpi-section">
      <el-row :gutter="20">
        <el-col :span="6" v-for="kpi in kpiData" :key="kpi.key">
          <KpiCard
            :title="kpi.title"
            :value="kpi.value"
            :trend="kpi.trend"
            :icon="kpi.icon"
            :color="kpi.color"
          />
        </el-col>
      </el-row>
    </div>

    <!-- 主要内容区 -->
    <el-row :gutter="20" class="main-content">
      <!-- 执行流转漏斗 -->
      <el-col :span="12">
        <el-card title="执行流转分析">
          <ExecutionFunnelChart :data="funnelData" />
        </el-card>
      </el-col>

      <!-- 异常告警 -->
      <el-col :span="12">
        <el-card title="异常告警">
          <AlertsList :alerts="alerts" />
        </el-card>
      </el-col>
    </el-row>

    <!-- 最近执行列表 -->
    <el-card title="最近执行记录" class="recent-executions">
      <RecentExecutionsTable
        :executions="recentExecutions"
        @view-detail="handleViewExecution"
      />
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useExecutionStore } from '@/stores/execution'

const executionStore = useExecutionStore()

const kpiData = ref([])
const funnelData = ref([])
const alerts = ref([])
const recentExecutions = ref([])

onMounted(async () => {
  await loadDashboardData()
})

const loadDashboardData = async () => {
  // 加载KPI数据
  kpiData.value = await executionStore.getKpiData()

  // 加载漏斗数据
  funnelData.value = await executionStore.getFunnelData()

  // 加载告警数据
  alerts.value = await executionStore.getAlerts()

  // 加载最近执行
  recentExecutions.value = await executionStore.getRecentExecutions(10)
}
</script>
```

**Day 3-5: Executions执行流**
```vue
<template>
  <div class="executions-layout">
    <!-- 执行列表 -->
    <div class="executions-list">
      <el-card>
        <template #header>
          <div class="list-header">
            <h3>AI执行流</h3>
            <div class="list-actions">
              <el-button type="primary" @click="showCreateDialog">
                <el-icon><Plus /></el-icon>
                新建执行
              </el-button>
              <el-button @click="refreshList">
                <el-icon><Refresh /></el-icon>
                刷新
              </el-button>
            </div>
          </div>
        </template>

        <!-- 筛选器 -->
        <div class="filters">
          <el-form :model="filters" inline>
            <el-form-item label="状态">
              <el-select v-model="filters.status" placeholder="选择状态">
                <el-option label="全部" value="" />
                <el-option label="运行中" value="running" />
                <el-option label="待审核" value="needs_review" />
                <el-option label="已通过" value="approved" />
                <el-option label="已拒绝" value="rejected" />
              </el-select>
            </el-form-item>

            <el-form-item label="模型">
              <el-select v-model="filters.model" placeholder="选择模型">
                <el-option label="全部" value="" />
                <el-option label="Claude-3-Sonnet" value="claude-3-sonnet" />
                <el-option label="Claude-3-Opus" value="claude-3-opus" />
              </el-select>
            </el-form-item>

            <el-form-item>
              <el-button type="primary" @click="searchExecutions">
                搜索
              </el-button>
              <el-button @click="resetFilters">
                重置
              </el-button>
            </el-form-item>
          </el-form>
        </div>

        <!-- 执行列表 -->
        <el-table :data="executions" v-loading="loading">
          <el-table-column prop="id" label="执行ID" width="120" />
          <el-table-column prop="model.name" label="模型" width="150" />
          <el-table-column prop="status" label="状态" width="100">
            <template #default="{ row }">
              <el-tag :type="getStatusType(row.status)">
                {{ getStatusText(row.status) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="quality_score" label="质量分数" width="100" />
          <el-table-column prop="duration" label="耗时" width="80">
            <template #default="{ row }">
              {{ formatDuration(row.duration) }}
            </template>
          </el-table-column>
          <el-table-column prop="created_by" label="创建人" width="100" />
          <el-table-column prop="created_at" label="创建时间" width="180">
            <template #default="{ row }">
              {{ formatDateTime(row.created_at) }}
            </template>
          </el-table-column>
          <el-table-column label="操作" width="200">
            <template #default="{ row }">
              <el-button-group size="small">
                <el-button @click="viewExecution(row.id)">
                  详情
                </el-button>
                <el-button
                  v-if="canReview(row)"
                  type="primary"
                  @click="reviewExecution(row.id)"
                >
                  评审
                </el-button>
                <el-button
                  v-if="canRetry(row)"
                  @click="retryExecution(row.id)"
                >
                  重试
                </el-button>
              </el-button-group>
            </template>
          </el-table-column>
        </el-table>

        <!-- 分页 -->
        <div class="pagination">
          <el-pagination
            v-model:current-page="pagination.page"
            v-model:page-size="pagination.size"
            :total="pagination.total"
            :page-sizes="[10, 20, 50, 100]"
            layout="total, sizes, prev, pager, next, jumper"
            @size-change="handleSizeChange"
            @current-change="handleCurrentChange"
          />
        </div>
      </el-card>
    </div>

    <!-- 执行详情对话框 -->
    <el-dialog
      v-model="showDetailDialog"
      title="执行详情"
      width="90%"
      :fullscreen="isFullscreen"
    >
      <ExecutionDetail
        v-if="selectedExecution"
        :execution="selectedExecution"
        @close="showDetailDialog = false"
        @review="handleReview"
      />
    </el-dialog>

    <!-- 创建执行对话框 -->
    <el-dialog
      v-model="showCreateDialog"
      title="新建AI执行"
      width="60%"
    >
      <CreateExecutionForm
        @success="handleCreateSuccess"
        @cancel="showCreateDialog = false"
      />
    </el-dialog>
  </div>
</template>
```

#### Week 4: Reviews评审系统

**Day 1-3: 评审面板实现**
```vue
<template>
  <div class="review-panel">
    <!-- 评审队列 -->
    <div class="review-queue">
      <el-card title="待评审队列">
        <el-table
          :data="pendingReviews"
          @row-click="selectReview"
          highlight-current-row
        >
          <el-table-column prop="id" label="执行ID" width="120" />
          <el-table-column prop="taskTitle" label="任务标题" />
          <el-table-column prop="priority" label="优先级" width="80">
            <template #default="{ row }">
              <el-tag :type="getPriorityType(row.priority)" size="small">
                {{ row.priority }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="waitingTime" label="等待时长" width="100">
            <template #default="{ row }">
              <span :class="{ 'overdue': row.waitingTime > 3600 }">
                {{ formatDuration(row.waitingTime) }}
              </span>
            </template>
          </el-table-column>
          <el-table-column prop="assignee" label="执行人" width="100" />
        </el-table>
      </el-card>
    </div>

    <!-- 评审区域 -->
    <div class="review-area" v-if="selectedExecution">
      <!-- 执行概要 -->
      <el-card title="执行概要" class="execution-summary">
        <ExecutionSummary :execution="selectedExecution" />
      </el-card>

      <!-- 质检清单 -->
      <el-card title="质量检查清单" class="checklist-section">
        <ChecklistForm
          :items="reviewChecklist"
          :readonly="false"
          @change="handleChecklistChange"
        />
      </el-card>

      <!-- 评分表 -->
      <el-card title="质量评分" class="scoring-section">
        <el-form :model="reviewScores" label-width="120px">
          <el-form-item label="结构合规性">
            <el-rate v-model="reviewScores.structure" show-text />
          </el-form-item>
          <el-form-item label="代码质量">
            <el-rate v-model="reviewScores.quality" show-text />
          </el-form-item>
          <el-form-item label="安全性">
            <el-rate v-model="reviewScores.security" show-text />
          </el-form-item>
          <el-form-item label="可维护性">
            <el-rate v-model="reviewScores.maintainability" show-text />
          </el-form-item>
        </el-form>
      </el-card>

      <!-- 评审意见 -->
      <el-card title="评审意见" class="review-comments">
        <el-input
          v-model="reviewComments"
          type="textarea"
          :rows="4"
          placeholder="请详细说明评审意见，包括改进建议..."
          show-word-limit
          :maxlength="1000"
        />
      </el-card>

      <!-- 操作按钮 -->
      <div class="review-actions">
        <el-button
          type="success"
          @click="approveReview"
          :disabled="!canApprove"
          :loading="submitting"
        >
          通过审核
        </el-button>
        <el-button
          type="warning"
          @click="requestRevision"
          :disabled="!canRequestRevision"
          :loading="submitting"
        >
          需要修订
        </el-button>
        <el-button
          type="danger"
          @click="rejectReview"
          :disabled="!canReject"
          :loading="submitting"
        >
          拒绝
        </el-button>
      </div>
    </div>

    <!-- 质量门禁状态 -->
    <div class="quality-gates">
      <el-card title="质量门禁">
        <QualityGateLights :gates="qualityGates" />
      </el-card>

      <!-- CI状态 -->
      <el-card title="CI/CD状态" class="ci-status">
        <CIStatusPanel :ci="ciStatus" />
      </el-card>

      <!-- 相关链接 -->
      <el-card title="相关链接" class="related-links">
        <div class="link-list">
          <el-link
            v-if="selectedExecution.pr_url"
            :href="selectedExecution.pr_url"
            target="_blank"
            type="primary"
          >
            <el-icon><Link /></el-icon>
            Pull Request
          </el-link>
          <el-link
            v-if="selectedExecution.ci_url"
            :href="selectedExecution.ci_url"
            target="_blank"
            type="primary"
          >
            <el-icon><Monitor /></el-icon>
            CI Pipeline
          </el-link>
        </div>
      </el-card>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useReviewStore } from '@/stores/review'
import { useExecutionStore } from '@/stores/execution'

const reviewStore = useReviewStore()
const executionStore = useExecutionStore()

const pendingReviews = ref([])
const selectedExecution = ref(null)
const reviewChecklist = ref([])
const qualityGates = ref([])
const ciStatus = ref(null)

const reviewScores = ref({
  structure: 0,
  quality: 0,
  security: 0,
  maintainability: 0
})

const reviewComments = ref('')
const submitting = ref(false)

// 计算属性
const canApprove = computed(() => {
  return selectedExecution.value &&
         isChecklistComplete.value &&
         reviewScores.value.structure > 0 &&
         reviewComments.value.length >= 10
})

const canRequestRevision = computed(() => {
  return selectedExecution.value &&
         reviewComments.value.length >= 10
})

const canReject = computed(() => {
  return selectedExecution.value &&
         reviewComments.value.length >= 10
})

const isChecklistComplete = computed(() => {
  return reviewChecklist.value
    .filter(item => item.required)
    .every(item => item.value && item.comment)
})

// 方法
const selectReview = (review) => {
  selectedExecution.value = review.execution
  loadReviewData(review.execution.id)
}

const loadReviewData = async (executionId) => {
  // 加载质检清单
  reviewChecklist.value = await reviewStore.getChecklist(executionId)

  // 加载质量门禁
  qualityGates.value = await reviewStore.getQualityGates(executionId)

  // 加载CI状态
  ciStatus.value = await reviewStore.getCIStatus(executionId)
}

const approveReview = async () => {
  try {
    await ElMessageBox.confirm(
      '确定要通过这个执行吗？通过后将创建PR并触发CI流程。',
      '确认通过',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    submitting.value = true

    await reviewStore.submitReview({
      executionId: selectedExecution.value.id,
      decision: 'approved',
      scores: reviewScores.value,
      checklist: reviewChecklist.value,
      comments: reviewComments.value
    })

    ElMessage.success('审核通过成功')
    refreshData()

  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('审核通过失败')
    }
  } finally {
    submitting.value = false
  }
}

onMounted(() => {
  loadPendingReviews()
})

const loadPendingReviews = async () => {
  pendingReviews.value = await reviewStore.getPendingReviews()
}

const refreshData = () => {
  loadPendingReviews()
  selectedExecution.value = null
  reviewScores.value = { structure: 0, quality: 0, security: 0, maintainability: 0 }
  reviewComments.value = ''
}
</script>
```

### Phase 3: 扩展功能 (Week 5-6)

#### Week 5: Tasks和Requirements模块

**Tasks Kanban看板实现**
```vue
<template>
  <div class="kanban-board">
    <!-- 看板头部 -->
    <div class="kanban-header">
      <h2>任务看板</h2>
      <div class="header-actions">
        <el-button type="primary" @click="showCreateTaskDialog">
          <el-icon><Plus /></el-icon>
          新建任务
        </el-button>
        <el-button @click="refreshBoard">
          <el-icon><Refresh /></el-icon>
          刷新
        </el-button>
      </div>
    </div>

    <!-- 看板列 -->
    <div class="kanban-columns">
      <div
        v-for="column in columns"
        :key="column.status"
        class="kanban-column"
        :class="`column-${column.status}`"
      >
        <div class="column-header">
          <h3>{{ column.title }}</h3>
          <el-badge :value="column.tasks.length" class="task-count" />
        </div>

        <div
          class="column-content"
          @drop="handleDrop($event, column.status)"
          @dragover.prevent
          @dragenter.prevent
        >
          <div
            v-for="task in column.tasks"
            :key="task.id"
            class="task-card"
            :class="[
              `priority-${task.priority}`,
              { 'overdue': isOverdue(task) }
            ]"
            draggable="true"
            @dragstart="handleDragStart($event, task)"
            @click="showTaskDetail(task)"
          >
            <!-- 任务头部 -->
            <div class="task-header">
              <span class="task-id">{{ task.id }}</span>
              <el-tag :type="getPriorityType(task.priority)" size="small">
                {{ task.priority }}
              </el-tag>
            </div>

            <!-- 任务标题 -->
            <h4 class="task-title">{{ task.title }}</h4>

            <!-- 关联需求 -->
            <div class="linked-requirement" v-if="task.requirement">
              <el-link
                :href="`/requirements/${task.requirement.id}`"
                type="primary"
                size="small"
              >
                {{ task.requirement.title }}
              </el-link>
            </div>

            <!-- 执行人 -->
            <div class="assignee" v-if="task.assigneeId">
              <el-avatar :size="24" :src="getUserAvatar(task.assigneeId)" />
              <span>{{ getUserName(task.assigneeId) }}</span>
            </div>

            <!-- 质量门禁指示灯 -->
            <QualityGateLights
              :gates="task.qualityGate"
              size="small"
              class="quality-gates"
            />

            <!-- 执行流关联 -->
            <div class="execution-links" v-if="task.executions.length">
              <el-tooltip content="关联执行流">
                <el-button size="small" text>
                  <el-icon><Operation /></el-icon>
                  {{ task.executions.length }}
                </el-button>
              </el-tooltip>
            </div>

            <!-- 时间信息 -->
            <div class="task-time">
              <el-icon><Clock /></el-icon>
              <span>{{ formatDuration(task.duration) }}</span>
              <span v-if="task.dueDate" class="due-date">
                截止: {{ formatDate(task.dueDate) }}
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 任务详情抽屉 -->
    <el-drawer
      v-model="showTaskDrawer"
      :title="selectedTask?.title"
      direction="rtl"
      size="60%"
    >
      <TaskDetail
        v-if="selectedTask"
        :task="selectedTask"
        @update="handleTaskUpdate"
        @close="showTaskDrawer = false"
      />
    </el-drawer>

    <!-- 创建任务对话框 -->
    <el-dialog
      v-model="showCreateDialog"
      title="新建任务"
      width="50%"
    >
      <CreateTaskForm
        @success="handleCreateSuccess"
        @cancel="showCreateDialog = false"
      />
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { useTaskStore } from '@/stores/task'
import { useUserStore } from '@/stores/user'

const taskStore = useTaskStore()
const userStore = useUserStore()

const columns = ref([
  { status: 'todo', title: '待办', tasks: [] },
  { status: 'doing', title: '进行中', tasks: [] },
  { status: 'review', title: '待审核', tasks: [] },
  { status: 'blocked', title: '被阻塞', tasks: [] },
  { status: 'done', title: '已完成', tasks: [] }
])

const showTaskDrawer = ref(false)
const selectedTask = ref(null)
const showCreateDialog = ref(false)
const draggedTask = ref(null)

onMounted(() => {
  loadTasks()
})

const loadTasks = async () => {
  const tasks = await taskStore.getTasks()

  // 按状态分组任务
  columns.value.forEach(column => {
    column.tasks = tasks.filter(task => task.status === column.status)
  })
}

const handleDragStart = (event, task) => {
  draggedTask.value = task
  event.dataTransfer.effectAllowed = 'move'
}

const handleDrop = async (event, newStatus) => {
  event.preventDefault()

  if (!draggedTask.value) return

  const oldStatus = draggedTask.value.status
  if (oldStatus === newStatus) return

  try {
    await taskStore.updateTaskStatus(draggedTask.value.id, newStatus)

    // 更新本地状态
    const oldColumn = columns.value.find(col => col.status === oldStatus)
    const newColumn = columns.value.find(col => col.status === newStatus)

    if (oldColumn && newColumn) {
      const taskIndex = oldColumn.tasks.findIndex(t => t.id === draggedTask.value.id)
      if (taskIndex > -1) {
        oldColumn.tasks.splice(taskIndex, 1)
        newColumn.tasks.push(draggedTask.value)
      }
    }

  } catch (error) {
    console.error('更新任务状态失败:', error)
  }

  draggedTask.value = null
}

const isOverdue = (task) => {
  return task.dueDate && new Date(task.dueDate) < new Date()
}
</script>
```

#### Week 6: DevOps和Prompt资产库

**DevOps集成面板**
```vue
<template>
  <div class="devops-dashboard">
    <!-- PR/MR状态 -->
    <el-row :gutter="20">
      <el-col :span="16">
        <el-card title="Pull Requests">
          <PRTable
            :pullRequests="pullRequests"
            :loading="loadingPRs"
            @view="viewPRDetails"
            @merge="mergePR"
          />
        </el-card>
      </el-col>

      <el-col :span="8">
        <el-card title="Runner状态">
          <RunnerStatus :runners="runnerStatus" />
        </el-card>
      </el-col>
    </el-row>

    <!-- CI/CD状态 -->
    <el-row :gutter="20" class="ci-section">
      <el-col :span="12">
        <el-card title="CI Pipeline状态">
          <CIPipelineTable :pipelines="ciPipelines" />
        </el-card>
      </el-col>

      <el-col :span="12">
        <el-card title="镜像仓库">
          <HarborArtifacts :artifacts="harborArtifacts" />
        </el-card>
      </el-col>
    </el-row>

    <!-- 发布轨迹 -->
    <el-card title="发布轨迹" class="release-section">
      <ReleaseTimeline :releases="releaseHistory" />
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useDevOpsStore } from '@/stores/devops'

const devOpsStore = useDevOpsStore()

const pullRequests = ref([])
const runnerStatus = ref([])
const ciPipelines = ref([])
const harborArtifacts = ref([])
const releaseHistory = ref([])
const loadingPRs = ref(false)

onMounted(() => {
  loadDevOpsData()
})

const loadDevOpsData = async () => {
  loadingPRs.value = true
  try {
    // 并行加载数据
    const [prs, runners, pipelines, artifacts, releases] = await Promise.all([
      devOpsStore.getPullRequests(),
      devOpsStore.getRunnerStatus(),
      devOpsStore.getCIPipelines(),
      devOpsStore.getHarborArtifacts(),
      devOpsStore.getReleaseHistory()
    ])

    pullRequests.value = prs
    runnerStatus.value = runners
    ciPipelines.value = pipelines
    harborArtifacts.value = artifacts
    releaseHistory.value = releases
  } finally {
    loadingPRs.value = false
  }
}

const viewPRDetails = (pr) => {
  window.open(pr.url, '_blank')
}

const mergePR = async (pr) => {
  try {
    await devOpsStore.mergePR(pr.id)
    loadDevOpsData()
  } catch (error) {
    console.error('合并PR失败:', error)
  }
}
</script>
```

### Phase 4: 高级功能和优化 (Week 7-8)

#### Week 7: 数据分析和审计

**审计报表实现**
```vue
<template>
  <div class="audit-dashboard">
    <!-- 审计概览 -->
    <div class="audit-overview">
      <el-row :gutter="20">
        <el-col :span="6" v-for="metric in auditMetrics" :key="metric.key">
          <MetricCard
            :title="metric.title"
            :value="metric.value"
            :trend="metric.trend"
            :description="metric.description"
          />
        </el-col>
      </el-row>
    </div>

    <!-- 审计追踪 -->
    <el-row :gutter="20">
      <el-col :span="16">
        <el-card title="操作审计追踪">
          <AuditTrailTable :trails="auditTrails" />
        </el-card>
      </el-col>

      <el-col :span="8">
        <el-card title="问题聚类分析">
          <FailureClusters :clusters="failureClusters" />
        </el-card>
      </el-col>
    </el-row>

    <!-- KPI看板 -->
    <el-card title="关键绩效指标" class="kpi-section">
      <KPIBoard :metrics="kpiMetrics" />
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useAuditStore } from '@/stores/audit'

const auditStore = useAuditStore()

const auditMetrics = ref([])
const auditTrails = ref([])
const failureClusters = ref([])
const kpiMetrics = ref([])

onMounted(async () => {
  await loadAuditData()
})

const loadAuditData = async () => {
  // 加载审计数据
  auditMetrics.value = await auditStore.getAuditMetrics()
  auditTrails.value = await auditStore.getAuditTrails()
  failureClusters.value = await auditStore.getFailureClusters()
  kpiMetrics.value = await auditStore.getKPIMetrics()
}
</script>
```

## 🎯 质量保障措施

### 代码质量标准
```typescript
// ESLint配置 (.eslintrc.js)
module.exports = {
  extends: [
    '@vue/typescript/recommended',
    '@vue/prettier',
    '@vue/prettier/@typescript-eslint'
  ],
  rules: {
    // 强制使用TypeScript
    '@typescript-eslint/no-explicit-any': 'error',
    '@typescript-eslint/explicit-function-return-type': 'warn',

    // Vue 3 Composition API规范
    'vue/component-name-in-template-casing': 'error',
    'vue/define-macros-order': 'error',

    // 代码质量
    'no-console': 'warn',
    'no-debugger': 'error',
    'prefer-const': 'error',

    // 安全性
    'no-eval': 'error',
    'no-implied-eval': 'error',
    'no-new-func': 'error'
  }
}

// Prettier配置 (.prettierrc)
module.exports = {
  semi: true,
  singleQuote: true,
  tabWidth: 2,
  trailingComma: 'es5',
  printWidth: 100,
  bracketSpacing: true,
  arrowParens: 'avoid'
}
```

### 测试策略
```typescript
// 单元测试示例
import { describe, it, expect, beforeEach } from 'vitest'
import { mount } from '@vue/test-utils'
import { createPinia } from 'pinia'
import ExecutionCard from '@/components/business/ExecutionCard.vue'

describe('ExecutionCard', () => {
  let wrapper: any

  beforeEach(() => {
    const pinia = createPinia()
    wrapper = mount(ExecutionCard, {
      global: {
        plugins: [pinia]
      },
      props: {
        execution: {
          id: 'test-001',
          model: { name: 'claude-3-sonnet' },
          status: 'completed',
          qualityScore: 9.5,
          createdAt: '2025-10-28T00:00:00Z'
        }
      }
    })
  })

  it('renders execution information correctly', () => {
    expect(wrapper.text()).toContain('test-001')
    expect(wrapper.text()).toContain('claude-3-sonnet')
    expect(wrapper.text()).toContain('9.5')
  })

  it('emits view-detail event when clicked', async () => {
    await wrapper.find('.execution-card').trigger('click')
    expect(wrapper.emitted('view-detail')).toBeTruthy()
    expect(wrapper.emitted('view-detail')[0]).toEqual(['test-001'])
  })
})

// E2E测试示例
import { test, expect } from '@playwright/test'

test('execution workflow', async ({ page }) => {
  // 1. 登录
  await page.goto('/login')
  await page.fill('[data-testid="username"]', 'testuser')
  await page.fill('[data-testid="password"]', 'password')
  await page.click('[data-testid="login-button"]')

  // 2. 创建执行
  await page.goto('/executions')
  await page.click('[data-testid="create-execution"]')
  await page.selectOption('[data-testid="prompt-template"]', 'template-001')
  await page.fill('[data-testid="variable-input"]', 'test value')
  await page.click('[data-testid="submit-button"]')

  // 3. 验证执行创建
  await expect(page.locator('[data-testid="execution-list"]')).toContainText('template-001')

  // 4. 查看执行详情
  await page.click('[data-testid="execution-detail"]')
  await expect(page.locator('[data-testid="execution-status"]')).toContainText('running')
})
```

### 性能优化
```typescript
// 虚拟滚动组件
import { ref, computed, onMounted, onUnmounted } from 'vue'

export function useVirtualList(items, itemHeight, containerHeight) {
  const scrollTop = ref(0)
  const containerRef = ref(null)

  const visibleItems = computed(() => {
    const startIndex = Math.floor(scrollTop.value / itemHeight)
    const endIndex = Math.min(
      startIndex + Math.ceil(containerHeight / itemHeight) + 1,
      items.value.length
    )

    return items.value.slice(startIndex, endIndex).map((item, index) => ({
      ...item,
      index: startIndex + index
    }))
  })

  const totalHeight = computed(() => items.value.length * itemHeight)

  const handleScroll = () => {
    if (containerRef.value) {
      scrollTop.value = containerRef.value.scrollTop
    }
  }

  onMounted(() => {
    if (containerRef.value) {
      containerRef.value.addEventListener('scroll', handleScroll)
    }
  })

  onUnmounted(() => {
    if (containerRef.value) {
      containerRef.value.removeEventListener('scroll', handleScroll)
    }
  })

  return {
    containerRef,
    visibleItems,
    totalHeight
  }
}

// 数据缓存策略
import { defineStore } from 'pinia'
import { ref } from 'vue'

export const useCacheStore = defineStore('cache', () => {
  const cache = ref(new Map())
  const cacheTimeout = 5 * 60 * 1000 // 5分钟

  const set = (key: string, data: any) => {
    cache.value.set(key, {
      data,
      timestamp: Date.now()
    })
  }

  const get = (key: string) => {
    const item = cache.value.get(key)
    if (!item) return null

    if (Date.now() - item.timestamp > cacheTimeout) {
      cache.value.delete(key)
      return null
    }

    return item.data
  }

  const clear = () => {
    cache.value.clear()
  }

  return { set, get, clear }
})
```

## 📊 风险评估和应对

### 技术风险
| 风险项 | 概率 | 影响 | 应对措施 |
|--------|------|------|----------|
| Vue 2到Vue 3迁移复杂度 | 中 | 高 | 分阶段迁移，保持向后兼容 |
| TypeScript学习曲线 | 中 | 中 | 团队培训，代码规范强制执行 |
| 性能优化挑战 | 低 | 中 | 性能监控，渐进式优化 |
| 第三方集成复杂度 | 中 | 中 | 抽象接口设计，降级方案 |

### 进度风险
| 风险项 | 概率 | 影响 | 应对措施 |
|--------|------|------|----------|
| 需求变更频繁 | 高 | 中 | 敏捷开发，版本控制 |
| 技术债务积累 | 中 | 高 | 代码审查，重构计划 |
| 团队资源不足 | 中 | 高 | 优先级排序，MVP思维 |
| 外部依赖延迟 | 低 | 中 | 备选方案，并行开发 |

### 质量风险
| 风险项 | 概率 | 影响 | 应对措施 |
|--------|------|------|----------|
| 用户体验不佳 | 中 | 高 | 用户测试，迭代优化 |
| 数据安全问题 | 低 | 高 | 安全扫描，权限控制 |
| 系统稳定性 | 中 | 高 | 监控告警，容错设计 |
| 可维护性差 | 中 | 中 | 代码规范，文档完善 |

## ✅ 成功标准

### 功能验收标准
1. **核心流程完整性**: Claude执行→人工审核→代码落地的完整闭环
2. **防越轨机制**: 强制Schema校验、Diff审阅、Checklist完成验证
3. **可追溯性**: 全链路审计追踪，从执行到代码的完整记录
4. **资产复用性**: Prompt模板和质检标准的有效沉淀和复用

### 性能验收标准
- **响应时间**: 页面加载 < 2秒，API响应 < 500ms (95%分位)
- **并发能力**: 支持100+并发用户
- **数据处理**: 支持10万+执行记录的高效查询
- **资源占用**: 内存使用 < 512MB，CPU使用 < 50%

### 质量验收标准
- **代码质量**: TypeScript覆盖率 > 90%，ESLint 100%通过
- **测试覆盖**: 单元测试覆盖率 > 80%，E2E测试覆盖核心流程
- **安全性**: 通过安全扫描，无高危漏洞
- **可用性**: 系统可用性 > 99.5%

## 🚀 预期收益

### 效率提升
- **开发效率**: Prompt模板复用，减少重复工作60%
- **审核效率**: 结构化检查清单，提升审核效率40%
- **问题定位**: 全链路追踪，提升问题定位效率70%

### 质量改善
- **代码质量**: 强制质量门禁，显著提升代码质量
- **安全水平**: 自动化安全扫描，降低安全风险
- **标准化程度**: 统一开发规范，提升团队协作效率

### 管理价值
- **可视化监控**: 实时掌握项目进度和质量状况
- **数据驱动**: 基于执行数据的持续优化决策
- **知识管理**: Prompt模板和最佳实践的资产化管理

---

本实施路线图提供了详细的技术实现路径和质量保障措施，确保项目能够按时、按质、按预算完成，实现企业级AI执行管理平台的建设目标。