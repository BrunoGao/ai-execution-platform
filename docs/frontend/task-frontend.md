# 需求管理前端组件规范

## 🎯 概述

基于REQ-EPIC-TASK-001需求创建和管理系统，设计Vue3 + TypeScript + Vite的前端组件架构，支持实时协作、版本管理、富文本编辑、文件上传等企业级功能。

## 🏗️ 技术架构

### 技术栈
```typescript
// 核心技术栈
const techStack = {
  framework: "Vue 3.4+",
  language: "TypeScript 5.0+",
  bundler: "Vite 5.0+",
  router: "Vue Router 4+",
  state: "Pinia 2+",
  ui: "Element Plus / Ant Design Vue",
  editor: "Quill.js + 自定义扩展",
  websocket: "Socket.IO Client",
  charts: "ECharts 5+",
  testing: "Vitest + Vue Test Utils",
  linting: "ESLint + Prettier",
  css: "SCSS + CSS Variables"
};
```

### 项目结构
```
src/
├── components/           # 通用组件
│   ├── Requirement/     # 需求相关组件
│   ├── Editor/          # 编辑器组件
│   ├── Comment/         # 评论组件
│   ├── Attachment/      # 附件组件
│   └── Common/          # 基础组件
├── views/               # 页面视图
│   ├── Requirements/    # 需求管理页面
│   ├── Dashboard/       # 仪表板页面
│   └── Settings/        # 设置页面
├── stores/              # Pinia状态管理
├── services/            # API服务
├── utils/               # 工具函数
├── types/               # TypeScript类型定义
└── assets/              # 静态资源
```

## 📋 核心组件设计

### 1. RequirementEditor 组件
```vue
<!-- components/Requirement/RequirementEditor.vue -->
<template>
  <div class="requirement-editor">
    <!-- 编辑器头部工具栏 -->
    <div class="editor-toolbar">
      <div class="toolbar-left">
        <el-input
          v-model="localData.title"
          placeholder="需求标题"
          class="title-input"
          maxlength="255"
          show-word-limit
          @input="handleTitleChange"
        />

        <el-select
          v-model="localData.priority"
          placeholder="优先级"
          class="priority-select"
          @change="handlePriorityChange"
        >
          <el-option
            v-for="priority in priorityOptions"
            :key="priority.value"
            :label="priority.label"
            :value="priority.value"
            :class="`priority-${priority.value.toLowerCase()}`"
          >
            <span :style="{ color: priority.color }">
              {{ priority.label }}
            </span>
          </el-option>
        </el-select>
      </div>

      <div class="toolbar-right">
        <el-button
          type="primary"
          :loading="saving"
          @click="handleSave"
          :disabled="!hasChanges"
        >
          {{ mode === 'create' ? '创建需求' : '保存更改' }}
        </el-button>

        <el-button @click="handlePreview">
          预览
        </el-button>

        <el-dropdown @command="handleMoreActions">
          <el-button>
            更多 <el-icon><arrow-down /></el-icon>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="save-draft">
                保存草稿
              </el-dropdown-item>
              <el-dropdown-item command="show-history">
                查看历史
              </el-dropdown-item>
              <el-dropdown-item command="export">
                导出
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </div>

    <!-- 元数据编辑区域 -->
    <div class="metadata-section">
      <el-row :gutter="16">
        <el-col :span="8">
          <el-form-item label="分配给">
            <UserPicker
              v-model="localData.assignee_id"
              :project-id="localData.project_id"
              placeholder="选择分配人"
              @change="handleAssigneeChange"
            />
          </el-form-item>
        </el-col>

        <el-col :span="8">
          <el-form-item label="标签">
            <TagPicker
              v-model="localData.tags"
              :project-id="localData.project_id"
              placeholder="选择标签"
              @change="handleTagsChange"
            />
          </el-form-item>
        </el-col>

        <el-col :span="8">
          <el-form-item label="故事点">
            <el-input-number
              v-model="localData.story_points"
              :min="0"
              :max="100"
              placeholder="故事点"
              @change="handleStoryPointsChange"
            />
          </el-form-item>
        </el-col>
      </el-row>

      <el-row :gutter="16">
        <el-col :span="12">
          <el-form-item label="开始日期">
            <el-date-picker
              v-model="localData.start_date"
              type="date"
              placeholder="选择开始日期"
              @change="handleStartDateChange"
            />
          </el-form-item>
        </el-col>

        <el-col :span="12">
          <el-form-item label="截止日期">
            <el-date-picker
              v-model="localData.due_date"
              type="date"
              placeholder="选择截止日期"
              @change="handleDueDateChange"
            />
          </el-form-item>
        </el-col>
      </el-row>
    </div>

    <!-- 富文本编辑器 -->
    <div class="editor-section">
      <QuillEditor
        ref="quillEditor"
        v-model="localData.content_md"
        :options="editorOptions"
        :toolbar="customToolbar"
        @text-change="handleContentChange"
        @ready="handleEditorReady"
        @mention="handleMention"
      />

      <!-- 字数统计 -->
      <div class="editor-footer">
        <span class="word-count">
          字数: {{ wordCount }} | 字符: {{ characterCount }}
        </span>

        <span v-if="lastAutoSave" class="auto-save-info">
          上次自动保存: {{ formatTime(lastAutoSave) }}
        </span>
      </div>
    </div>

    <!-- 附件上传区域 -->
    <div class="attachment-section">
      <AttachmentUpload
        :requirement-id="localData.id"
        :accept="allowedFileTypes"
        :max-size="maxFileSize"
        @upload-success="handleAttachmentUpload"
        @upload-error="handleUploadError"
      />

      <AttachmentList
        v-if="attachments.length > 0"
        :attachments="attachments"
        @remove="handleAttachmentRemove"
        @preview="handleAttachmentPreview"
      />
    </div>

    <!-- 版本冲突对话框 -->
    <VersionConflictDialog
      v-model="showConflictDialog"
      :local-data="localData"
      :server-data="serverData"
      @resolve="handleConflictResolve"
      @cancel="handleConflictCancel"
    />

    <!-- 自动保存提示 -->
    <div v-if="autoSaveStatus === 'saving'" class="auto-save-indicator">
      <el-icon class="is-loading"><loading /></el-icon>
      正在自动保存...
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted, onUnmounted } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { ElMessage, ElMessageBox } from 'element-plus';
import QuillEditor from '@/components/Editor/QuillEditor.vue';
import UserPicker from '@/components/Common/UserPicker.vue';
import TagPicker from '@/components/Common/TagPicker.vue';
import AttachmentUpload from './AttachmentUpload.vue';
import AttachmentList from './AttachmentList.vue';
import VersionConflictDialog from './VersionConflictDialog.vue';
import { useRequirementStore } from '@/stores/requirement';
import { useWebSocketStore } from '@/stores/websocket';
import type { Requirement, CreateRequirementData } from '@/types/requirement';

// Props & Emits
interface Props {
  requirementId?: number;
  initialData?: Partial<Requirement>;
  mode?: 'create' | 'edit';
}

const props = withDefaults(defineProps<Props>(), {
  mode: 'create'
});

const emit = defineEmits<{
  save: [data: Requirement];
  cancel: [];
  preview: [data: Requirement];
}>();

// Stores
const requirementStore = useRequirementStore();
const wsStore = useWebSocketStore();

// Reactive data
const route = useRoute();
const router = useRouter();
const quillEditor = ref();

const localData = ref<CreateRequirementData>({
  title: '',
  content_md: '',
  priority: 'P2',
  assignee_id: null,
  tags: [],
  story_points: null,
  start_date: null,
  due_date: null,
  ...props.initialData
});

const serverData = ref<Requirement | null>(null);
const saving = ref(false);
const hasChanges = ref(false);
const lastAutoSave = ref<Date | null>(null);
const autoSaveStatus = ref<'idle' | 'saving' | 'error'>('idle');
const showConflictDialog = ref(false);
const attachments = ref([]);

// Configuration
const priorityOptions = [
  { label: 'P0 - 紧急', value: 'P0', color: '#f56565' },
  { label: 'P1 - 高', value: 'P1', color: '#ed8936' },
  { label: 'P2 - 中', value: 'P2', color: '#4299e1' },
  { label: 'P3 - 低', value: 'P3', color: '#48bb78' },
  { label: 'P4 - 极低', value: 'P4', color: '#718096' }
];

const editorOptions = {
  theme: 'snow',
  placeholder: '请输入需求描述...',
  modules: {
    toolbar: customToolbar,
    mention: {
      allowedChars: /^[A-Za-z\sÅäöåß^_]*$/,
      mentionDenotationChars: ['@'],
      source: asyncMentionSource
    }
  }
};

const customToolbar = [
  [{ 'header': [1, 2, 3, false] }],
  ['bold', 'italic', 'underline', 'strike'],
  ['blockquote', 'code-block'],
  [{ 'list': 'ordered'}, { 'list': 'bullet' }],
  [{ 'indent': '-1'}, { 'indent': '+1' }],
  [{ 'color': [] }, { 'background': [] }],
  ['link', 'image', 'video'],
  ['clean'],
  ['mention'],
  ['table']
];

// Computed
const wordCount = computed(() => {
  return localData.value.content_md?.split(/\s+/).length || 0;
});

const characterCount = computed(() => {
  return localData.value.content_md?.length || 0;
});

// Watchers
watch(
  () => localData.value,
  () => {
    hasChanges.value = true;
    triggerAutoSave();
  },
  { deep: true }
);

// Auto save functionality
let autoSaveTimer: NodeJS.Timeout | null = null;

const triggerAutoSave = () => {
  if (autoSaveTimer) {
    clearTimeout(autoSaveTimer);
  }

  autoSaveTimer = setTimeout(() => {
    if (props.mode === 'edit' && hasChanges.value) {
      performAutoSave();
    }
  }, 3000); // 3秒后自动保存
};

const performAutoSave = async () => {
  if (autoSaveStatus.value === 'saving') return;

  try {
    autoSaveStatus.value = 'saving';

    await requirementStore.updateDraft(props.requirementId!, {
      title: localData.value.title,
      content_md: localData.value.content_md,
      metadata: { auto_save: true }
    });

    lastAutoSave.value = new Date();
    autoSaveStatus.value = 'idle';
    hasChanges.value = false;
  } catch (error) {
    autoSaveStatus.value = 'error';
    console.error('Auto save failed:', error);
  }
};

// Event handlers
const handleSave = async () => {
  if (!validateData()) return;

  saving.value = true;

  try {
    let result: Requirement;

    if (props.mode === 'create') {
      result = await requirementStore.createRequirement(localData.value);
    } else {
      result = await requirementStore.updateRequirement(
        props.requirementId!,
        localData.value
      );
    }

    emit('save', result);
    ElMessage.success(props.mode === 'create' ? '需求创建成功' : '需求更新成功');
  } catch (error: any) {
    if (error.status === 409) {
      // 版本冲突
      serverData.value = error.data.current;
      showConflictDialog.value = true;
    } else {
      ElMessage.error('保存失败: ' + error.message);
    }
  } finally {
    saving.value = false;
  }
};

const handleContentChange = () => {
  // 内容变更处理
};

const handleTitleChange = () => {
  // 标题变更处理
};

const handleMention = (mention: any) => {
  // @提及处理
  if (mention.denotationChar === '@') {
    // 处理用户提及
  }
};

const handleConflictResolve = (resolution: 'local' | 'server' | 'merge') => {
  // 处理版本冲突
  showConflictDialog.value = false;

  switch (resolution) {
    case 'local':
      // 强制使用本地数据
      handleSave();
      break;
    case 'server':
      // 使用服务器数据
      localData.value = { ...serverData.value! };
      hasChanges.value = false;
      break;
    case 'merge':
      // 智能合并
      performSmartMerge();
      break;
  }
};

// Validation
const validateData = (): boolean => {
  if (!localData.value.title?.trim()) {
    ElMessage.error('请输入需求标题');
    return false;
  }

  if (!localData.value.content_md?.trim()) {
    ElMessage.error('请输入需求描述');
    return false;
  }

  if (localData.value.content_md.length > 100000) {
    ElMessage.error('需求描述不能超过10万字');
    return false;
  }

  return true;
};

// Lifecycle
onMounted(async () => {
  if (props.mode === 'edit' && props.requirementId) {
    try {
      const requirement = await requirementStore.getRequirement(props.requirementId);
      localData.value = { ...requirement };
    } catch (error) {
      ElMessage.error('加载需求失败');
      router.back();
    }
  }

  // 连接WebSocket
  if (props.requirementId) {
    wsStore.joinRoom(`requirement:${props.requirementId}`);
  }
});

onUnmounted(() => {
  if (autoSaveTimer) {
    clearTimeout(autoSaveTimer);
  }

  if (props.requirementId) {
    wsStore.leaveRoom(`requirement:${props.requirementId}`);
  }
});
</script>

<style lang="scss" scoped>
.requirement-editor {
  .editor-toolbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 16px;
    border-bottom: 1px solid var(--el-border-color-light);
    background: var(--el-bg-color);

    .toolbar-left {
      display: flex;
      align-items: center;
      gap: 12px;

      .title-input {
        width: 300px;

        :deep(.el-input__inner) {
          font-size: 18px;
          font-weight: 600;
        }
      }

      .priority-select {
        width: 120px;
      }
    }

    .toolbar-right {
      display: flex;
      gap: 8px;
    }
  }

  .metadata-section {
    padding: 16px;
    background: var(--el-bg-color-page);
    border-bottom: 1px solid var(--el-border-color-light);

    .el-form-item {
      margin-bottom: 8px;
    }
  }

  .editor-section {
    padding: 16px;

    .quill-editor {
      min-height: 400px;

      :deep(.ql-editor) {
        font-size: 14px;
        line-height: 1.6;
      }
    }

    .editor-footer {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-top: 8px;
      padding: 8px 0;
      font-size: 12px;
      color: var(--el-text-color-secondary);
    }
  }

  .attachment-section {
    padding: 16px;
    border-top: 1px solid var(--el-border-color-light);
  }

  .auto-save-indicator {
    position: fixed;
    top: 20px;
    right: 20px;
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 8px 16px;
    background: var(--el-color-primary);
    color: white;
    border-radius: 4px;
    font-size: 12px;
    z-index: 1000;
  }
}

// 优先级颜色样式
.priority-p0 { color: #f56565 !important; }
.priority-p1 { color: #ed8936 !important; }
.priority-p2 { color: #4299e1 !important; }
.priority-p3 { color: #48bb78 !important; }
.priority-p4 { color: #718096 !important; }
</style>
```

### 2. RequirementList 组件
```vue
<!-- components/Requirement/RequirementList.vue -->
<template>
  <div class="requirement-list">
    <!-- 搜索和过滤栏 -->
    <div class="filter-bar">
      <el-row :gutter="16">
        <el-col :span="6">
          <el-input
            v-model="searchQuery"
            placeholder="搜索需求..."
            clearable
            @input="handleSearch"
          >
            <template #prefix>
              <el-icon><search /></el-icon>
            </template>
          </el-input>
        </el-col>

        <el-col :span="4">
          <el-select
            v-model="filters.state"
            placeholder="状态"
            clearable
            @change="handleFilterChange"
          >
            <el-option
              v-for="state in stateOptions"
              :key="state.value"
              :label="state.label"
              :value="state.value"
            >
              <el-tag :type="state.type" size="small">
                {{ state.label }}
              </el-tag>
            </el-option>
          </el-select>
        </el-col>

        <el-col :span="4">
          <el-select
            v-model="filters.priority"
            placeholder="优先级"
            clearable
            @change="handleFilterChange"
          >
            <el-option
              v-for="priority in priorityOptions"
              :key="priority.value"
              :label="priority.label"
              :value="priority.value"
            />
          </el-select>
        </el-col>

        <el-col :span="4">
          <UserPicker
            v-model="filters.assignee_id"
            placeholder="分配人"
            clearable
            @change="handleFilterChange"
          />
        </el-col>

        <el-col :span="6">
          <div class="filter-actions">
            <el-button @click="handleResetFilter">
              重置
            </el-button>

            <el-button type="primary" @click="handleCreateRequirement">
              创建需求
            </el-button>

            <el-dropdown @command="handleBatchAction">
              <el-button :disabled="selectedItems.length === 0">
                批量操作 <el-icon><arrow-down /></el-icon>
              </el-button>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item command="assign">
                    批量分配
                  </el-dropdown-item>
                  <el-dropdown-item command="tag">
                    批量标签
                  </el-dropdown-item>
                  <el-dropdown-item command="export">
                    批量导出
                  </el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </div>
        </el-col>
      </el-row>
    </div>

    <!-- 视图切换 -->
    <div class="view-switcher">
      <el-radio-group v-model="viewMode" @change="handleViewModeChange">
        <el-radio-button label="table">
          <el-icon><grid /></el-icon>
          表格
        </el-radio-button>
        <el-radio-button label="kanban">
          <el-icon><menu /></el-icon>
          看板
        </el-radio-button>
        <el-radio-button label="timeline">
          <el-icon><date /></el-icon>
          时间线
        </el-radio-button>
      </el-radio-group>

      <div class="view-options">
        <el-tooltip content="刷新">
          <el-button @click="handleRefresh" :icon="Refresh" circle />
        </el-tooltip>

        <el-tooltip content="导出">
          <el-button @click="handleExport" :icon="Download" circle />
        </el-tooltip>
      </div>
    </div>

    <!-- 表格视图 -->
    <div v-if="viewMode === 'table'" class="table-view">
      <el-table
        :data="requirements"
        :loading="loading"
        @selection-change="handleSelectionChange"
        @sort-change="handleSortChange"
        stripe
        border
      >
        <el-table-column type="selection" width="50" />

        <el-table-column prop="code" label="编号" width="120" sortable />

        <el-table-column prop="title" label="标题" min-width="200">
          <template #default="{ row }">
            <div class="requirement-title">
              <router-link
                :to="`/requirements/${row.id}`"
                class="title-link"
                @click="handleTitleClick(row)"
              >
                {{ row.title }}
              </router-link>

              <div class="requirement-meta">
                <el-tag
                  v-for="tag in row.tags.slice(0, 3)"
                  :key="tag"
                  size="small"
                  class="tag-item"
                >
                  {{ tag }}
                </el-tag>

                <span v-if="row.tags.length > 3" class="more-tags">
                  +{{ row.tags.length - 3 }}
                </span>
              </div>
            </div>
          </template>
        </el-table-column>

        <el-table-column prop="state" label="状态" width="120" sortable>
          <template #default="{ row }">
            <StateBadge :state="row.state" />
          </template>
        </el-table-column>

        <el-table-column prop="priority" label="优先级" width="100" sortable>
          <template #default="{ row }">
            <PriorityBadge :priority="row.priority" />
          </template>
        </el-table-column>

        <el-table-column prop="assignee" label="分配人" width="120">
          <template #default="{ row }">
            <UserAvatar
              v-if="row.assignee"
              :user="row.assignee"
              :size="24"
              show-name
            />
            <span v-else class="unassigned">未分配</span>
          </template>
        </el-table-column>

        <el-table-column prop="story_points" label="故事点" width="80" sortable>
          <template #default="{ row }">
            <span v-if="row.story_points">{{ row.story_points }}</span>
            <span v-else class="no-value">-</span>
          </template>
        </el-table-column>

        <el-table-column prop="due_date" label="截止日期" width="120" sortable>
          <template #default="{ row }">
            <span v-if="row.due_date" :class="getDueDateClass(row.due_date)">
              {{ formatDate(row.due_date) }}
            </span>
            <span v-else class="no-value">-</span>
          </template>
        </el-table-column>

        <el-table-column prop="updated_at" label="更新时间" width="150" sortable>
          <template #default="{ row }">
            {{ formatDateTime(row.updated_at) }}
          </template>
        </el-table-column>

        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <el-dropdown @command="(cmd) => handleRowAction(cmd, row)">
              <el-button type="primary" :icon="More" circle size="small" />
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item command="edit">
                    编辑
                  </el-dropdown-item>
                  <el-dropdown-item command="transition">
                    状态转移
                  </el-dropdown-item>
                  <el-dropdown-item command="assign">
                    分配
                  </el-dropdown-item>
                  <el-dropdown-item command="watch">
                    关注
                  </el-dropdown-item>
                  <el-dropdown-item command="export" divided>
                    导出
                  </el-dropdown-item>
                  <el-dropdown-item command="delete" class="danger">
                    删除
                  </el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination-wrapper">
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.size"
          :total="pagination.total"
          :page-sizes="[10, 20, 50, 100]"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handlePageSizeChange"
          @current-change="handlePageChange"
        />
      </div>
    </div>

    <!-- 看板视图 -->
    <div v-if="viewMode === 'kanban'" class="kanban-view">
      <KanbanBoard
        :requirements="requirements"
        :states="kanbanStates"
        :loading="loading"
        @card-move="handleCardMove"
        @card-click="handleCardClick"
        @state-change="handleStateChange"
      />
    </div>

    <!-- 时间线视图 -->
    <div v-if="viewMode === 'timeline'" class="timeline-view">
      <RequirementTimeline
        :requirements="requirements"
        :loading="loading"
        @item-click="handleItemClick"
      />
    </div>

    <!-- 批量操作对话框 -->
    <BatchActionDialog
      v-model="showBatchDialog"
      :action="batchAction"
      :selected-items="selectedItems"
      @confirm="handleBatchConfirm"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue';
import { useRouter } from 'vue-router';
import { ElMessage, ElMessageBox } from 'element-plus';
import { Search, Grid, Menu, Date, Refresh, Download, More, ArrowDown } from '@element-plus/icons-vue';
import StateBadge from '@/components/Common/StateBadge.vue';
import PriorityBadge from '@/components/Common/PriorityBadge.vue';
import UserAvatar from '@/components/Common/UserAvatar.vue';
import UserPicker from '@/components/Common/UserPicker.vue';
import KanbanBoard from './KanbanBoard.vue';
import RequirementTimeline from './RequirementTimeline.vue';
import BatchActionDialog from './BatchActionDialog.vue';
import { useRequirementStore } from '@/stores/requirement';
import type { Requirement, FilterParams } from '@/types/requirement';

// Data
const router = useRouter();
const requirementStore = useRequirementStore();

const viewMode = ref<'table' | 'kanban' | 'timeline'>('table');
const loading = ref(false);
const requirements = ref<Requirement[]>([]);
const selectedItems = ref<Requirement[]>([]);
const searchQuery = ref('');
const showBatchDialog = ref(false);
const batchAction = ref('');

const filters = ref<FilterParams>({
  state: '',
  priority: '',
  assignee_id: null,
  tags: []
});

const pagination = ref({
  page: 1,
  size: 20,
  total: 0
});

// Options
const stateOptions = [
  { label: '草稿', value: 'draft', type: 'info' },
  { label: '评审中', value: 'review', type: 'warning' },
  { label: '进行中', value: 'in_progress', type: 'primary' },
  { label: '验收中', value: 'in_acceptance', type: 'warning' },
  { label: '已完成', value: 'done', type: 'success' },
  { label: '已关闭', value: 'closed', type: 'danger' }
];

const priorityOptions = [
  { label: 'P0 - 紧急', value: 'P0' },
  { label: 'P1 - 高', value: 'P1' },
  { label: 'P2 - 中', value: 'P2' },
  { label: 'P3 - 低', value: 'P3' },
  { label: 'P4 - 极低', value: 'P4' }
];

const kanbanStates = computed(() => [
  { key: 'draft', title: '草稿', color: '#909399' },
  { key: 'review', title: '评审中', color: '#E6A23C' },
  { key: 'in_progress', title: '进行中', color: '#409EFF' },
  { key: 'in_acceptance', title: '验收中', color: '#67C23A' },
  { key: 'done', title: '已完成', color: '#F56C6C' },
  { key: 'closed', title: '已关闭', color: '#909399' }
]);

// Methods
const loadRequirements = async () => {
  loading.value = true;
  try {
    const params = {
      ...filters.value,
      q: searchQuery.value,
      page: pagination.value.page,
      size: pagination.value.size
    };

    const response = await requirementStore.getRequirements(params);
    requirements.value = response.data;
    pagination.value.total = response.pagination.total;
  } catch (error) {
    ElMessage.error('加载需求列表失败');
  } finally {
    loading.value = false;
  }
};

const handleSearch = debounce(() => {
  pagination.value.page = 1;
  loadRequirements();
}, 300);

const handleFilterChange = () => {
  pagination.value.page = 1;
  loadRequirements();
};

const handleSortChange = ({ prop, order }: any) => {
  // 处理排序
  loadRequirements();
};

const handleSelectionChange = (selection: Requirement[]) => {
  selectedItems.value = selection;
};

const handleRowAction = async (command: string, row: Requirement) => {
  switch (command) {
    case 'edit':
      router.push(`/requirements/${row.id}/edit`);
      break;
    case 'transition':
      // 打开状态转移对话框
      break;
    case 'assign':
      // 打开分配对话框
      break;
    case 'watch':
      await toggleWatch(row);
      break;
    case 'export':
      await exportRequirement(row);
      break;
    case 'delete':
      await deleteRequirement(row);
      break;
  }
};

const handleBatchAction = (action: string) => {
  batchAction.value = action;
  showBatchDialog.value = true;
};

const handleBatchConfirm = async (data: any) => {
  // 执行批量操作
  showBatchDialog.value = false;
  await loadRequirements();
};

const handleCreateRequirement = () => {
  router.push('/requirements/create');
};

const handleTitleClick = (row: Requirement) => {
  // 记录点击统计
  requirementStore.incrementViewCount(row.id);
};

// Utility functions
const formatDate = (date: string) => {
  return new Date(date).toLocaleDateString();
};

const formatDateTime = (date: string) => {
  return new Date(date).toLocaleString();
};

const getDueDateClass = (dueDate: string) => {
  const now = new Date();
  const due = new Date(dueDate);
  const diffDays = Math.ceil((due.getTime() - now.getTime()) / (1000 * 60 * 60 * 24));

  if (diffDays < 0) return 'overdue';
  if (diffDays <= 3) return 'due-soon';
  return '';
};

const debounce = (fn: Function, delay: number) => {
  let timer: NodeJS.Timeout;
  return (...args: any[]) => {
    clearTimeout(timer);
    timer = setTimeout(() => fn(...args), delay);
  };
};

// Lifecycle
onMounted(() => {
  loadRequirements();
});
</script>

<style lang="scss" scoped>
.requirement-list {
  .filter-bar {
    padding: 16px;
    background: var(--el-bg-color);
    border-bottom: 1px solid var(--el-border-color-light);

    .filter-actions {
      display: flex;
      gap: 8px;
      justify-content: flex-end;
    }
  }

  .view-switcher {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 16px;
    background: var(--el-bg-color-page);
    border-bottom: 1px solid var(--el-border-color-light);

    .view-options {
      display: flex;
      gap: 8px;
    }
  }

  .table-view {
    .requirement-title {
      .title-link {
        color: var(--el-text-color-primary);
        text-decoration: none;
        font-weight: 500;

        &:hover {
          color: var(--el-color-primary);
        }
      }

      .requirement-meta {
        margin-top: 4px;
        display: flex;
        align-items: center;
        gap: 4px;

        .tag-item {
          font-size: 10px;
        }

        .more-tags {
          font-size: 10px;
          color: var(--el-text-color-secondary);
        }
      }
    }

    .unassigned {
      color: var(--el-text-color-placeholder);
      font-style: italic;
    }

    .no-value {
      color: var(--el-text-color-placeholder);
    }

    .overdue {
      color: var(--el-color-danger);
      font-weight: 600;
    }

    .due-soon {
      color: var(--el-color-warning);
      font-weight: 600;
    }

    .pagination-wrapper {
      padding: 16px;
      display: flex;
      justify-content: center;
    }
  }

  .kanban-view {
    padding: 16px;
    height: calc(100vh - 200px);
  }

  .timeline-view {
    padding: 16px;
  }
}

.danger {
  color: var(--el-color-danger);
}
</style>
```

### 3. 实时协作 WebSocket Store
```typescript
// stores/websocket.ts
import { defineStore } from 'pinia';
import { io, Socket } from 'socket.io-client';
import { ElNotification } from 'element-plus';

interface WebSocketState {
  socket: Socket | null;
  connected: boolean;
  rooms: Set<string>;
  error: string | null;
}

export const useWebSocketStore = defineStore('websocket', {
  state: (): WebSocketState => ({
    socket: null,
    connected: false,
    rooms: new Set(),
    error: null
  }),

  actions: {
    connect() {
      if (this.socket?.connected) return;

      this.socket = io('/requirement', {
        auth: {
          token: localStorage.getItem('auth_token')
        }
      });

      this.socket.on('connect', () => {
        this.connected = true;
        this.error = null;
        console.log('WebSocket connected');
      });

      this.socket.on('disconnect', () => {
        this.connected = false;
        console.log('WebSocket disconnected');
      });

      this.socket.on('error', (error) => {
        this.error = error.message;
        console.error('WebSocket error:', error);
      });

      // 需求相关事件
      this.socket.on('requirement:updated', (data) => {
        this.handleRequirementUpdate(data);
      });

      this.socket.on('requirement:state_changed', (data) => {
        this.handleStateChange(data);
      });

      this.socket.on('requirement:comment_added', (data) => {
        this.handleCommentAdded(data);
      });

      this.socket.on('requirement:attachment_added', (data) => {
        this.handleAttachmentAdded(data);
      });

      this.socket.on('requirement:version_conflict', (data) => {
        this.handleVersionConflict(data);
      });

      this.socket.on('user:mentioned', (data) => {
        this.handleUserMentioned(data);
      });
    },

    disconnect() {
      if (this.socket) {
        this.socket.disconnect();
        this.socket = null;
      }
      this.connected = false;
      this.rooms.clear();
    },

    joinRoom(room: string) {
      if (this.socket?.connected) {
        this.socket.emit('join_room', room);
        this.rooms.add(room);
      }
    },

    leaveRoom(room: string) {
      if (this.socket?.connected) {
        this.socket.emit('leave_room', room);
        this.rooms.delete(room);
      }
    },

    // 事件处理器
    handleRequirementUpdate(data: any) {
      // 处理需求更新
      ElNotification({
        title: '需求已更新',
        message: data.title,
        type: 'info',
        duration: 3000
      });
    },

    handleStateChange(data: any) {
      // 处理状态变更
      ElNotification({
        title: '状态变更',
        message: `${data.title} 状态变更为 ${data.new_state}`,
        type: 'warning',
        duration: 3000
      });
    },

    handleCommentAdded(data: any) {
      // 处理新增评论
      if (data.mentions.includes(this.getCurrentUserId())) {
        ElNotification({
          title: '新评论',
          message: `${data.author_name} 在 "${data.requirement_title}" 中提到了你`,
          type: 'info',
          duration: 5000
        });
      }
    },

    handleAttachmentAdded(data: any) {
      // 处理新增附件
      ElNotification({
        title: '新附件',
        message: `${data.author_name} 上传了附件到 "${data.requirement_title}"`,
        type: 'info',
        duration: 3000
      });
    },

    handleVersionConflict(data: any) {
      // 处理版本冲突
      ElNotification({
        title: '版本冲突',
        message: '你的编辑版本与服务端版本冲突，请处理冲突后重试',
        type: 'error',
        duration: 0
      });
    },

    handleUserMentioned(data: any) {
      // 处理用户提及
      ElNotification({
        title: '新提及',
        message: `${data.mentioner_name} 在评论中提到了你`,
        type: 'info',
        duration: 5000
      });
    },

    getCurrentUserId(): number {
      // 获取当前用户ID
      return parseInt(localStorage.getItem('user_id') || '0');
    }
  }
});
```

### 4. 响应式设计规范
```scss
// styles/responsive.scss

// 断点定义
$breakpoints: (
  xs: 0,
  sm: 576px,
  md: 768px,
  lg: 992px,
  xl: 1200px,
  xxl: 1400px
);

// 响应式混合器
@mixin respond-to($breakpoint) {
  @if map-has-key($breakpoints, $breakpoint) {
    @media (min-width: map-get($breakpoints, $breakpoint)) {
      @content;
    }
  }
}

// 编辑器响应式
.requirement-editor {
  @include respond-to(xs) {
    .editor-toolbar {
      flex-direction: column;
      gap: 12px;

      .toolbar-left,
      .toolbar-right {
        width: 100%;
        justify-content: center;
      }

      .title-input {
        width: 100%;
      }
    }

    .metadata-section {
      .el-col {
        margin-bottom: 12px;
      }
    }
  }

  @include respond-to(md) {
    .editor-toolbar {
      .title-input {
        width: 400px;
      }
    }
  }
}

// 列表响应式
.requirement-list {
  @include respond-to(xs) {
    .filter-bar {
      .el-col {
        margin-bottom: 12px;
      }
    }

    .table-view {
      .el-table {
        font-size: 12px;

        .requirement-title {
          .title-link {
            font-size: 14px;
          }
        }
      }
    }
  }

  @include respond-to(sm) {
    .table-view {
      .el-table {
        .hidden-sm-and-down {
          display: none;
        }
      }
    }
  }
}

// 看板响应式
.kanban-board {
  @include respond-to(xs) {
    .kanban-columns {
      overflow-x: auto;
      flex-wrap: nowrap;

      .kanban-column {
        min-width: 300px;
        margin-right: 8px;
      }
    }
  }

  @include respond-to(lg) {
    .kanban-columns {
      .kanban-column {
        min-width: 350px;
      }
    }
  }
}
```

## 🎨 UI组件库规范

### 设计系统
```typescript
// types/design-system.ts
export interface DesignSystem {
  colors: {
    primary: '#409EFF';
    success: '#67C23A';
    warning: '#E6A23C';
    danger: '#F56C6C';
    info: '#909399';
  };

  typography: {
    fontFamily: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    fontSize: {
      xs: '12px';
      sm: '14px';
      base: '16px';
      lg: '18px';
      xl: '20px';
      '2xl': '24px';
      '3xl': '30px';
    };
    fontWeight: {
      normal: 400;
      medium: 500;
      semibold: 600;
      bold: 700;
    };
    lineHeight: {
      tight: 1.25;
      normal: 1.5;
      relaxed: 1.75;
    };
  };

  spacing: {
    xs: '4px';
    sm: '8px';
    md: '16px';
    lg: '24px';
    xl: '32px';
    '2xl': '48px';
  };

  borderRadius: {
    sm: '4px';
    md: '8px';
    lg: '12px';
    xl: '16px';
  };

  shadows: {
    sm: '0 1px 2px 0 rgba(0, 0, 0, 0.05)';
    md: '0 4px 6px -1px rgba(0, 0, 0, 0.1)';
    lg: '0 10px 15px -3px rgba(0, 0, 0, 0.1)';
    xl: '0 20px 25px -5px rgba(0, 0, 0, 0.1)';
  };
}
```

### 组件规范
```vue
<!-- components/Common/BaseButton.vue -->
<template>
  <button
    :class="buttonClasses"
    :disabled="disabled || loading"
    @click="handleClick"
  >
    <el-icon v-if="loading" class="loading-icon">
      <loading />
    </el-icon>

    <el-icon v-else-if="icon" class="button-icon">
      <component :is="icon" />
    </el-icon>

    <span v-if="$slots.default" class="button-text">
      <slot />
    </span>
  </button>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { Loading } from '@element-plus/icons-vue';

interface Props {
  variant?: 'primary' | 'secondary' | 'outline' | 'ghost';
  size?: 'sm' | 'md' | 'lg';
  disabled?: boolean;
  loading?: boolean;
  icon?: any;
  fullWidth?: boolean;
}

const props = withDefaults(defineProps<Props>(), {
  variant: 'primary',
  size: 'md',
  disabled: false,
  loading: false,
  fullWidth: false
});

const emit = defineEmits<{
  click: [event: MouseEvent];
}>();

const buttonClasses = computed(() => [
  'base-button',
  `base-button--${props.variant}`,
  `base-button--${props.size}`,
  {
    'base-button--disabled': props.disabled,
    'base-button--loading': props.loading,
    'base-button--full-width': props.fullWidth
  }
]);

const handleClick = (event: MouseEvent) => {
  if (!props.disabled && !props.loading) {
    emit('click', event);
  }
};
</script>

<style lang="scss" scoped>
.base-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 8px 16px;
  border: none;
  border-radius: var(--border-radius-md);
  font-family: var(--font-family);
  font-weight: var(--font-weight-medium);
  font-size: var(--font-size-base);
  line-height: var(--line-height-normal);
  text-decoration: none;
  cursor: pointer;
  transition: all 0.2s ease-in-out;

  &:focus {
    outline: 2px solid var(--color-primary);
    outline-offset: 2px;
  }

  &--primary {
    background-color: var(--color-primary);
    color: white;

    &:hover:not(:disabled) {
      background-color: color-mix(in srgb, var(--color-primary) 85%, black);
    }
  }

  &--secondary {
    background-color: var(--color-secondary);
    color: white;

    &:hover:not(:disabled) {
      background-color: color-mix(in srgb, var(--color-secondary) 85%, black);
    }
  }

  &--outline {
    background-color: transparent;
    color: var(--color-primary);
    border: 1px solid var(--color-primary);

    &:hover:not(:disabled) {
      background-color: var(--color-primary);
      color: white;
    }
  }

  &--ghost {
    background-color: transparent;
    color: var(--color-text-primary);

    &:hover:not(:disabled) {
      background-color: var(--color-gray-100);
    }
  }

  &--sm {
    padding: 6px 12px;
    font-size: var(--font-size-sm);
  }

  &--lg {
    padding: 12px 24px;
    font-size: var(--font-size-lg);
  }

  &--disabled {
    opacity: 0.6;
    cursor: not-allowed;
  }

  &--loading {
    cursor: wait;
  }

  &--full-width {
    width: 100%;
  }

  .loading-icon {
    animation: spin 1s linear infinite;
  }
}

@keyframes spin {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}
</style>
```

## 📱 性能优化策略

### 1. 组件懒加载
```typescript
// router/index.ts
import { createRouter, createWebHistory } from 'vue-router';

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/requirements',
      component: () => import('@/views/Requirements/RequirementList.vue'),
      children: [
        {
          path: 'create',
          component: () => import('@/views/Requirements/RequirementCreate.vue')
        },
        {
          path: ':id',
          component: () => import('@/views/Requirements/RequirementDetail.vue')
        },
        {
          path: ':id/edit',
          component: () => import('@/views/Requirements/RequirementEdit.vue')
        }
      ]
    }
  ]
});
```

### 2. 虚拟滚动
```vue
<!-- components/Common/VirtualList.vue -->
<template>
  <div class="virtual-list" :style="{ height: containerHeight + 'px' }">
    <div class="virtual-list-phantom" :style="{ height: totalHeight + 'px' }"></div>
    <div
      class="virtual-list-content"
      :style="{ transform: `translateY(${offsetY}px)` }"
    >
      <div
        v-for="item in visibleItems"
        :key="item.id"
        class="virtual-list-item"
        :style="{ height: itemHeight + 'px' }"
      >
        <slot :item="item" :index="item.index" />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue';

interface Props {
  items: any[];
  itemHeight: number;
  containerHeight: number;
  overscan?: number;
}

const props = withDefaults(defineProps<Props>(), {
  overscan: 5
});

const scrollTop = ref(0);
const containerRef = ref<HTMLElement>();

const totalHeight = computed(() => props.items.length * props.itemHeight);

const startIndex = computed(() => {
  return Math.max(0, Math.floor(scrollTop.value / props.itemHeight) - props.overscan);
});

const endIndex = computed(() => {
  return Math.min(
    props.items.length - 1,
    startIndex.value + Math.ceil(props.containerHeight / props.itemHeight) + props.overscan * 2
  );
});

const visibleItems = computed(() => {
  return props.items.slice(startIndex.value, endIndex.value + 1).map((item, index) => ({
    ...item,
    index: startIndex.value + index
  }));
});

const offsetY = computed(() => startIndex.value * props.itemHeight);

const handleScroll = () => {
  if (containerRef.value) {
    scrollTop.value = containerRef.value.scrollTop;
  }
};

onMounted(() => {
  if (containerRef.value) {
    containerRef.value.addEventListener('scroll', handleScroll);
  }
});

onUnmounted(() => {
  if (containerRef.value) {
    containerRef.value.removeEventListener('scroll', handleScroll);
  }
});
</script>
```

## 🧪 测试策略

### 单元测试
```typescript
// tests/components/RequirementEditor.test.ts
import { mount } from '@vue/test-utils';
import { describe, it, expect, vi } from 'vitest';
import RequirementEditor from '@/components/Requirement/RequirementEditor.vue';
import { useRequirementStore } from '@/stores/requirement';

vi.mock('@/stores/requirement');

describe('RequirementEditor', () => {
  it('should render title input', () => {
    const wrapper = mount(RequirementEditor, {
      props: {
        mode: 'create',
        initialData: {
          title: 'Test Requirement'
        }
      }
    });

    const titleInput = wrapper.find('input[placeholder*="需求标题"]');
    expect(titleInput.exists()).toBe(true);
    expect(titleInput.element.value).toBe('Test Requirement');
  });

  it('should validate required fields', async () => {
    const wrapper = mount(RequirementEditor, {
      props: { mode: 'create' }
    });

    const saveButton = wrapper.find('button[type="primary"]');
    await saveButton.trigger('click');

    // 验证错误提示
    expect(wrapper.text()).toContain('请输入需求标题');
    expect(wrapper.text()).toContain('请输入需求描述');
  });

  it('should auto-save content', async () => {
    vi.useFakeTimers();

    const mockSave = vi.fn();
    (useRequirementStore as any).mockReturnValue({
      updateDraft: mockSave
    });

    const wrapper = mount(RequirementEditor, {
      props: { mode: 'edit', requirementId: 1 }
    });

    const titleInput = wrapper.find('input[placeholder*="需求标题"]');
    await titleInput.setValue('Updated Title');

    vi.advanceTimersByTime(3000);

    expect(mockSave).toHaveBeenCalledWith(
      1,
      expect.objectContaining({
        title: 'Updated Title',
        metadata: { auto_save: true }
      })
    );

    vi.useRealTimers();
  });
});
```

### E2E测试
```typescript
// tests/e2e/requirement-management.spec.ts
import { test, expect } from '@playwright/test';

test.describe('Requirement Management', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/requirements');
  });

  test('should create a new requirement', async ({ page }) => {
    // 点击创建按钮
    await page.click('button:has-text("创建需求")');

    // 填写表单
    await page.fill('input[placeholder*="需求标题"]', 'Test Requirement Title');
    await page.fill('.ql-editor', 'This is test requirement content');

    // 选择优先级
    await page.click('.el-select:has-text("优先级")');
    await page.click('.el-dropdown-menu__item:has-text("P2 - 中")');

    // 保存
    await page.click('button:has-text("创建需求")');

    // 验证创建成功
    await expect(page.locator('text=需求创建成功')).toBeVisible();
    await expect(page).toHaveURL(/\/requirements\/\d+/);
  });

  test('should search and filter requirements', async ({ page }) => {
    // 搜索
    await page.fill('input[placeholder*="搜索需求"]', 'Test');
    await page.waitForTimeout(500);

    // 验证搜索结果
    const rows = page.locator('.el-table__row');
    await expect(rows.first()).toContainText('Test');

    // 过滤状态
    await page.click('.el-select:has-text("状态")');
    await page.click('.el-dropdown-menu__item:has-text("进行中")');

    // 验证过滤结果
    const filteredRows = page.locator('.el-table__row');
    await expect(filteredRows.first()).toContainText('进行中');
  });

  test('should handle real-time collaboration', async ({ page }) => {
    // 打开需求详情
    await page.click('.el-table__row:first-child .title-link');

    // 模拟WebSocket更新
    await page.evaluate(() => {
      window.socketIoMock.emit('requirement:updated', {
        id: 1,
        title: 'Updated Title'
      });
    });

    // 验证实时更新通知
    await expect(page.locator('text=需求已更新')).toBeVisible();
  });
});
```

这个前端组件规范为需求管理系统提供了完整的UI组件架构，支持现代化的交互体验、实时协作、响应式设计和全面的测试覆盖。