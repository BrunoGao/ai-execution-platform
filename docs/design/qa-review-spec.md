# QA审核界面UI组件规范

## 🎯 概述

本文档定义了质量审核工作流系统的前端UI组件规范，基于Vue3 + TypeScript技术栈，实现三栏式审核界面、评分面板、评论系统等核心组件的详细设计。

## 🏗️ 整体布局架构

### 主界面布局
```mermaid
graph TB
    subgraph "🖥️ 审核界面布局"
        subgraph "顶部工具栏"
            TOOLBAR[工具栏]
            BREADCRUMB[面包屑导航]
            USER_INFO[用户信息]
        end

        subgraph "主体内容区"
            subgraph "三栏式布局"
                LEFT_PANEL[左栏：原始内容]
                CENTER_PANEL[中栏：当前输出]
                RIGHT_PANEL[右栏：差异对比]
            end

            subgraph "底部操作区"
                SCORE_PANEL[评分面板]
                COMMENT_PANEL[评论面板]
                ACTION_PANEL[操作面板]
            end
        end

        subgraph "侧边栏"
            SIDEBAR[侧边栏导航]
            QUEUE_LIST[待审核队列]
            FILTER_PANEL[筛选器]
        end
    end

    TOOLBAR --> LEFT_PANEL
    TOOLBAR --> CENTER_PANEL
    TOOLBAR --> RIGHT_PANEL

    LEFT_PANEL --> SCORE_PANEL
    CENTER_PANEL --> COMMENT_PANEL
    RIGHT_PANEL --> ACTION_PANEL

    SIDEBAR --> QUEUE_LIST
    QUEUE_LIST --> FILTER_PANEL
```

### 响应式断点
| 断点 | 布局模式 | 说明 |
|------|---------|------|
| **xs** | 移动端 | 单栏布局，支持左右切换 |
| **sm** | 平板竖屏 | 两栏布局，主栏+副栏 |
| **md** | 平板横屏 | 三栏布局，完整显示 |
| **lg+** | 桌面端 | 三栏布局，最大化利用空间 |

## 📋 三栏式审核组件

### 组件结构
```typescript
interface ThreePanelReviewProps {
  reviewId: string
  leftPanel: PanelContent
  centerPanel: PanelContent
  rightPanel: PanelContent
  syncScroll: boolean
  layoutMode: 'horizontal' | 'vertical'
}
```

### 左栏组件 (LeftPanel)
```typescript
interface LeftPanelProps {
  title: string
  content: string
  contentType: 'markdown' | 'json' | 'code' | 'text'
  readOnly: boolean
  highlightSyntax: boolean
  onSelection: (selection: SelectionRange) => void
}

// 组件实现
<template>
  <div class="qa-review-panel left-panel">
    <div class="panel-header">
      <h3 class="panel-title">{{ title }}</h3>
      <div class="panel-tools">
        <el-button type="text" @click="copyContent">
          <el-icon><CopyDocument /></el-icon>
        </el-button>
        <el-button type="text" @click="toggleFullscreen">
          <el-icon><FullScreen /></el-icon>
        </el-button>
      </div>
    </div>
    <div class="panel-content">
      <component
        :is="contentRenderer"
        :content="content"
        :content-type="contentType"
        :read-only="readOnly"
        :highlight-syntax="highlightSyntax"
        @selection="onSelection"
      />
    </div>
    <div class="panel-footer">
      <div class="content-info">
        <span class="content-type">{{ contentType }}</span>
        <span class="content-size">{{ contentLength }} 字符</span>
      </div>
    </div>
  </div>
</template>
```

### 中栏组件 (CenterPanel)
```typescript
interface CenterPanelProps {
  title: string
  content: string
  contentType: 'markdown' | 'json' | 'code' | 'text'
  annotations: Annotation[]
  editable: boolean
  onAnnotation: (annotation: Annotation) => void
  onSave: (content: string) => void
}

// 组件实现
<template>
  <div class="qa-review-panel center-panel">
    <div class="panel-header">
      <h3 class="panel-title">{{ title }}</h3>
      <div class="panel-tools">
        <el-button
          v-if="editable"
          type="primary"
          @click="editMode = !editMode"
        >
          {{ editMode ? '查看模式' : '编辑模式' }}
        </el-button>
        <el-button type="text" @click="showAnnotations = !showAnnotations">
          <el-icon><ChatDotRound /></el-icon>
          批注
        </el-button>
      </div>
    </div>
    <div class="panel-content">
      <div v-if="editMode" class="editor-wrapper">
        <component
          :is="contentEditor"
          v-model="editableContent"
          :content-type="contentType"
          :annotations="annotations"
          @annotation="onAnnotation"
          @save="onSave"
        />
      </div>
      <div v-else class="viewer-wrapper">
        <component
          :is="contentRenderer"
          :content="content"
          :content-type="contentType"
          :annotations="annotations"
        />
      </div>
    </div>
    <div class="panel-footer">
      <div class="content-info">
        <el-tag v-if="annotations.length > 0" type="warning">
          {{ annotations.length }} 个批注
        </el-tag>
        <span class="last-modified">
          最后修改: {{ lastModified }}
        </span>
      </div>
    </div>
  </div>
</template>
```

### 右栏组件 (RightPanel)
```typescript
interface RightPanelProps {
  title: string
  diffResult: DiffResult
  diffType: 'text' | 'semantic' | 'ast'
  showStats: boolean
  loading: boolean
}

// 差异显示组件
<template>
  <div class="qa-review-panel right-panel">
    <div class="panel-header">
      <h3 class="panel-title">{{ title }}</h3>
      <div class="panel-tools">
        <el-select v-model="diffType" size="small">
          <el-option label="文本差异" value="text" />
          <el-option label="语义差异" value="semantic" />
          <el-option label="结构差异" value="ast" />
        </el-select>
        <el-button type="text" @click="refreshDiff">
          <el-icon><Refresh /></el-icon>
        </el-button>
      </div>
    </div>

    <div v-if="showStats" class="diff-stats">
      <div class="stats-item added">
        <span class="stats-label">新增</span>
        <span class="stats-value">+{{ diffResult.additions }}</span>
      </div>
      <div class="stats-item deleted">
        <span class="stats-label">删除</span>
        <span class="stats-value">-{{ diffResult.deletions }}</span>
      </div>
      <div class="stats-item modified">
        <span class="stats-label">修改</span>
        <span class="stats-value">{{ diffResult.modifications }}</span>
      </div>
    </div>

    <div class="panel-content">
      <el-loading :loading="loading" element-loading-text="计算差异中...">
        <DiffViewer
          :old-content="oldContent"
          :new-content="newContent"
          :diff-type="diffType"
          :chunk-size="1000"
          @line-click="onLineClick"
          @selection="onSelection"
        />
      </el-loading>
    </div>
  </div>
</template>
```

## 📊 评分面板组件

### 评分面板结构
```typescript
interface ScorePanelProps {
  reviewId: string
  rubric: RubricConfig
  currentScores: DimensionScore[]
  editable: boolean
  onSave: (scores: DimensionScore[]) => void
  onCalculateOverall: (scores: DimensionScore[]) => number
}
```

### 评分面板实现
```vue
<template>
  <div class="qa-score-panel">
    <div class="panel-header">
      <h3>质量评分</h3>
      <div class="overall-score">
        <div class="score-circle" :class="getScoreClass(overallScore)">
          {{ overallScore }}
        </div>
      </div>
    </div>

    <div class="dimension-scores">
      <div
        v-for="dimension in dimensions"
        :key="dimension.key"
        class="dimension-score"
        :class="{ 'has-feedback': dimension.comments }"
      >
        <div class="dimension-header">
          <div class="dimension-info">
            <span class="dimension-name">{{ dimension.name }}</span>
            <span class="dimension-weight">(权重: {{ (dimension.weight * 100).toFixed(0) }}%)</span>
          </div>
          <div class="dimension-score">
            <el-slider
              v-model="dimension.score"
              :min="0"
              :max="100"
              :disabled="!editable"
              :show-input="editable"
              :format-tooltip="formatTooltip"
              @change="onScoreChange"
            />
          </div>
        </div>

        <div v-if="editable" class="dimension-feedback">
          <el-input
            v-model="dimension.comments"
            type="textarea"
            :rows="2"
            placeholder="请输入评分说明..."
            maxlength="500"
            show-word-limit
          />
        </div>
        <div v-else class="dimension-feedback readonly">
          <p>{{ dimension.comments }}</p>
        </div>

        <div class="dimension-blockers" v-if="dimension.blockers.length > 0">
          <el-alert
            v-for="(blocker, index) in dimension.blockers"
            :key="index"
            :title="blocker"
            :type="getBlockerType(blocker.severity)"
            :closable="false"
            show-icon
            class="blocker-alert"
          >
            {{ blocker.description }}
          </el-alert>
        </div>
      </div>
    </div>

    <div class="panel-actions" v-if="editable">
      <el-button type="primary" @click="saveScores">
        保存评分
      </el-button>
      <el-button @click="calculateOverallScore">
        计算总分
      </el-button>
      <el-button type="info" @click="showRubricDialog = true">
        评分标准
      </el-button>
    </div>
  </div>
</template>
```

### 评分计算逻辑
```typescript
class ScoreCalculator {
  static calculateOverall(scores: DimensionScore[]): number {
    let weightedSum = 0;
    let totalWeight = 0;

    for (const score of scores) {
      weightedSum += score.score * score.weight;
      totalWeight += score.weight;
    }

    return totalWeight > 0 ? Math.round(weightedSum / totalWeight) : 0;
  }

  static validateScores(scores: DimensionScore[]): ValidationResult {
    const errors: string[] = [];

    for (const score of scores) {
      if (score.score < 0 || score.score > 100) {
        errors.push(`${score.name}: 评分必须在0-100之间`);
      }
      if (score.weight < 0 || score.weight > 1) {
        errors.push(`${score.name}: 权重必须在0-1之间`);
      }
    }

    return {
      valid: errors.length === 0,
      errors
    };
  }
}
```

## 💬 评论系统组件

### 评论组件
```typescript
interface CommentComponentProps {
  reviewId: string
  reviewItemId?: string
  parentId?: string
  comment: Comment
  editable: boolean
  onReply: (parentId: string, comment: string) => void
  onUpdate: (comment: Comment) => void
  onDelete: (commentId: string) => void
}
```

### 评论实现
```vue
<template>
  <div class="qa-comment" :class="commentClasses">
    <div class="comment-header">
      <div class="comment-author">
        <el-avatar :size="32" :src="comment.authorAvatar">
          {{ comment.authorName.charAt(0) }}
        </el-avatar>
        <div class="author-info">
          <span class="author-name">{{ comment.authorName }}</span>
          <span class="comment-time">{{ formatTime(comment.createdAt) }}</span>
        </div>
      </div>

      <div class="comment-meta">
        <el-tag :type="getSeverityType(comment.severity)" size="small">
          {{ getSeverityLabel(comment.severity) }}
        </el-tag>
        <el-tag v-if="comment.commentType" size="small">
          {{ getCommentTypeLabel(comment.commentType) }}
        </el-tag>
      </div>

      <div class="comment-actions">
        <el-button
          v-if="editable"
          type="text"
          size="small"
          @click="editMode = !editMode"
        >
          编辑
        </el-button>
        <el-button
          type="text"
          size="small"
          @click="showReplyForm = !showReplyForm"
        >
          回复
        </el-button>
        <el-dropdown v-if="editable" trigger="click">
          <el-button type="text" size="small">
            <el-icon><MoreFilled /></el-icon>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item @click="resolveComment">
                <el-icon><Check /></el-icon>
                标记已解决
              </el-dropdown-item>
              <el-dropdown-item @click="dismissComment">
                <el-icon><Close /></el-icon>
                忽略
              </el-dropdown-item>
              <el-dropdown-item divided @click="deleteComment">
                <el-icon><Delete /></el-icon>
                删除
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </div>

    <div class="comment-content">
      <div v-if="editMode" class="edit-form">
        <el-input
          v-model="editContent"
          type="textarea"
          :rows="4"
          placeholder="输入评论内容..."
          maxlength="1000"
          show-word-limit
        />
        <div class="edit-actions">
          <el-button size="small" @click="cancelEdit">取消</el-button>
          <el-button type="primary" size="small" @click="saveEdit">保存</el-button>
        </div>
      </div>
      <div v-else class="comment-text">
        <div v-html="formatCommentBody(comment.body)"></div>
        <div v-if="comment.rangeRef" class="range-ref">
          <el-tag size="small" type="info">
            {{ formatRangeRef(comment.rangeRef) }}
          </el-tag>
        </div>
      </div>
    </div>

    <!-- 回复表单 -->
    <div v-if="showReplyForm" class="reply-form">
      <el-input
        v-model="replyContent"
        type="textarea"
        :rows="3"
        placeholder="输入回复内容..."
        maxlength="500"
        show-word-limit
      />
      <div class="reply-actions">
        <el-button size="small" @click="showReplyForm = false">取消</el-button>
        <el-button type="primary" size="small" @click="submitReply">回复</el-button>
      </div>
    </div>

    <!-- 子评论列表 -->
    <div v-if="replies.length > 0" class="comment-replies">
      <CommentComponent
        v-for="reply in replies"
        :key="reply.id"
        :comment="reply"
        :review-id="reviewId"
        :parent-id="comment.id"
        :editable="false"
        @reply="onReply"
      />
    </div>
  </div>
</template>
```

### 评论片段库组件
```typescript
interface CommentSnippetProps {
  category: string
  onSelect: (snippet: CommentSnippet) => void
}

// 评论片段库
<template>
  <div class="comment-snippets">
    <div class="snippet-header">
      <h4>评论片段库</h4>
      <el-select v-model="selectedCategory" placeholder="选择分类">
        <el-option
          v-for="category in categories"
          :key="category.key"
          :label="category.name"
          :value="category.key"
        />
      </el-select>
    </div>

    <div class="snippet-list">
      <div
        v-for="snippet in filteredSnippets"
        :key="snippet.id"
        class="snippet-item"
        @click="selectSnippet(snippet)"
      >
        <div class="snippet-header">
          <span class="snippet-title">{{ snippet.title }}</span>
          <el-tag :type="getSeverityType(snippet.severity)" size="small">
            {{ snippet.severity }}
          </el-tag>
        </div>
        <div class="snippet-content">
          <p>{{ snippet.content }}</p>
        </div>
        <div class="snippet-meta">
          <span class="snippet-category">{{ getCategoryName(snippet.category) }}</span>
          <span class="snippet-usage">使用 {{ snippet.usageCount }} 次</span>
        </div>
      </div>
    </div>
  </div>
</template>
```

## 🎮 快捷键支持

### 快捷键配置
```typescript
interface KeyboardShortcuts {
  // 评分快捷键
  '1': () => setScore(1);
  '2': () => setScore(2);
  '3': () => setScore(3);
  '4': () => setScore(4);
  '5': () => setScore(5);

  // 导航快捷键
  'n': () => navigateNextIssue();
  'p': () => navigatePreviousIssue();
  'j': () => jumpToNextSection();
  'k': () => jumpToPreviousSection();

  // 操作快捷键
  'Ctrl+S': () => saveChanges();
  'Ctrl+Enter': () => submitReview();
  'Ctrl+K': () => showCommentDialog();
  'Escape': () => cancelOperation();

  // 视图快捷键
  'F11': () => toggleFullscreen();
  'Ctrl+B': () |=> toggleSidebar();
  'Ctrl+L': () => toggleLeftPanel();
  'Ctrl+R': () => toggleRightPanel();
}
```

### 快捷键处理组件
```vue
<template>
  <div class="keyboard-shortcuts" tabindex="0">
    <div v-shortkey="shortcuts">
      <!-- 快捷键提示 -->
      <div class="shortcut-tooltip" v-if="showShortcutsHelp">
        <div class="shortcuts-help">
          <h4>快捷键说明</h4>
          <div class="shortcut-list">
            <div class="shortcut-item" v-for="shortcut in shortcutsList" :key="shortcut.key">
              <kbd>{{ shortcut.key }}</kbd>
              <span>{{ shortcut.description }}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
```

## 🚀 批量操作组件

### 批量审核组件
```typescript
interface BatchReviewProps {
  selectedReviews: string[]
  availableTemplates: ReviewTemplate[]
  onBatchAction: (action: BatchAction, data: any) => void
}

// 批量审核实现
<template>
  <div class="batch-review-panel">
    <div class="batch-header">
      <h3>批量审核 ({{ selectedReviews.length }} 个任务)</h3>
      <el-button @click="clearSelection">清空选择</el-button>
    </div>

    <div class="batch-actions">
      <div class="action-group">
        <label>评分模板:</label>
        <el-select v-model="selectedTemplate" placeholder="选择评分模板">
          <el-option
            v-for="template in availableTemplates"
            :key="template.id"
            :label="template.name"
            :value="template.id"
          />
        </el-select>
        <el-button @click="applyTemplate">应用模板</el-button>
      </div>

      <div class="action-group">
        <label>快捷操作:</label>
        <el-button
          type="success"
          @click="batchAction('approve')"
          :disabled="selectedReviews.length === 0"
        >
          批量通过
        </el-button>
        <el-button
          type="danger"
          @click="batchAction('reject')"
          :disabled="selectedReviews.length === 0"
        >
          批量拒绝
        </el-button>
        <el-button
          type="warning"
          @click="batchAction('request_changes')"
          :disabled="selectedReviews.length === 0"
        >
          批量要求修改
        </el-button>
      </div>

      <div class="action-group">
        <label>分配审核员:</label>
        <el-select v-model="assignedTo" placeholder="选择审核员">
          <el-option
            v-for="reviewer in availableReviewers"
            :key="reviewer.id"
            :label="reviewer.name"
            :value="reviewer.id"
          />
        </el-select>
        <el-button @click="batchAction('assign')">批量分配</el-button>
      </div>
    </div>

    <div class="batch-preview">
      <h4>预览操作</h4>
      <div class="preview-items">
        <div
          v-for="review in selectedReviews.slice(0, 5)"
          :key="review.id"
          class="preview-item"
        >
          <div class="preview-title">{{ review.title }}</div>
          <div class="preview-meta">
            <span class="preview-id">{{ review.id }}</span>
            <span class="preview-state">{{ review.state }}</span>
          </div>
        </div>
        <div v-if="selectedReviews.length > 5" class="preview-more">
          还有 {{ selectedReviews.length - 5 }} 个任务
        </div>
      </div>
    </div>
  </div>
</template>
```

## 📊 队列管理组件

### 审核队列组件
```typescript
interface ReviewQueueProps {
  reviews: Review[]
  loading: boolean
  filters: QueueFilter
  onFilter: (filters: QueueFilter) => void
  onSelect: (reviewId: string) => void
  onBatchSelect: (reviewIds: string[]) => void
}

// 审核队列实现
<template>
  <div class="review-queue">
    <div class="queue-header">
      <h3>待审核队列</h3>
      <div class="queue-stats">
        <el-tag type="primary">共 {{ totalCount }} 个</el-tag>
        <el-tag type="warning">超时 {{ overdueCount }} 个</el-tag>
      </div>
    </div>

    <div class="queue-filters">
      <el-form :model="filters" inline size="small">
        <el-form-item label="状态">
          <el-select v-model="filters.state" placeholder="选择状态" multiple>
            <el-option
              v-for="state in stateOptions"
              :key="state.value"
              :label="state.label"
              :value="state.value"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="优先级">
          <el-select v-model="filters.priority" placeholder="选择优先级" multiple>
            <el-option
              v-for="priority in priorityOptions"
              :key="priority.value"
              :label="priority.label"
              :value="priority.value"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="项目">
          <el-select v-model="filters.project" placeholder="选择项目" clearable>
            <el-option
              v-for="project in projectOptions"
              :key="project.value"
              :label="project.label"
              :value="project.value"
            />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button @click="applyFilters">应用筛选</el-button>
          <el-button @click="resetFilters">重置</el-button>
        </el-form-item>
      </el-form>
    </div>

    <div class="queue-list">
      <el-table
        :data="filteredReviews"
        v-loading="loading"
        @selection-change="handleSelectionChange"
        @row-click="handleRowClick"
        stripe
        height="calc(100vh - 400px)"
      >
        <el-table-column type="selection" width="55" />

        <el-table-column label="标题" min-width="200">
          <template #default="{ row }">
            <div class="review-title">
              <span class="title-text">{{ row.title }}</span>
              <div class="review-tags">
                <el-tag v-for="tag in row.tags" :key="tag" size="small">
                  {{ tag }}
                </el-tag>
              </div>
            </div>
          </template>
        </el-table-column>

        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStateType(row.state)" size="small">
              {{ getStateLabel(row.state) }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column label="优先级" width="80">
          <template #default="{ row }">
            <el-tag :type="getPriorityType(row.priority)" size="small">
              {{ row.priority }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column label="审核员" width="120">
          <template #default="{ row }">
            <span v-if="row.assigned_to">{{ row.assignedToName }}</span>
            <span v-else class="unassigned">未分配</span>
          </template>
        </el-table-column>

        <el-table-column label="SLA" width="120">
          <template #default="{ row }">
            <div :class="getSLAClass(row.slaDeadlineAt)">
              {{ formatSLA(row.slaDeadlineAt) }}
            </div>
          </template>
        </el-table-column>

        <el-table-column label="创建时间" width="120">
          <template #default="{ row }">
            {{ formatTime(row.createdAt) }}
          </template>
        </el-table-column>

        <el-table-column label="操作" width="100" fixed="right">
          <template #default="{ row }">
            <el-button
              type="primary"
              size="small"
              @click="selectReview(row.id)"
            >
              审核
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>
  </div>
</template>
```

## 🎨 主题和样式

### CSS变量定义
```scss
// QA审核系统主题变量
:root {
  // 主色调
  --qa-primary-color: #409eff;
  --qa-success-color: #67c23a;
  --qa-warning-color: #e6a23c;
  --danger-color: #f56c6c;

  // 评分颜色
  --score-excellent: #67c23a;
  --score-good: #85ce61;
  --score-average: #f5a623;
  --score-poor: #ff4d4f;
  --score-failed: #d32f2f;

  // 面板颜色
  --panel-bg: #ffffff;
  --panel-border: #e4e7ed;
  --panel-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);

  // 文字颜色
  --text-primary: #303133;
  --text-regular: #606266;
  --text-secondary: #909399;
  --text-placeholder: #c0c4cc;

  // 尺寸
  --panel-header-height: 48px;
  --panel-footer-height: 36px;
  --sidebar-width: 300px;

  // Z-index层级
  --z-dropdown: 1000;
  --z-modal: 1050;
  --z-toast: 1100;
}
```

### 组件样式示例
```scss
// 三栏布局样式
.qa-review-container {
  display: grid;
  grid-template-columns: 1fr 1fr 1fr;
  gap: 16px;
  height: 100vh;

  @media (max-width: 1200px) {
    grid-template-columns: 1fr 1fr;
  }

  @media (max-width: 768px) {
    grid-template-columns: 1fr;
  }
}

// 审核面板样式
.qa-review-panel {
  display: flex;
  flex-direction: column;
  background: var(--panel-bg);
  border: 1px solid var(--panel-border);
  border-radius: 8px;
  box-shadow: var(--panel-shadow);
  height: 100%;

  .panel-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 12px 16px;
    border-bottom: 1px solid var(--panel-border);
    min-height: var(--panel-header-height);
    background: #f8f9fa;

    .panel-title {
      font-size: 16px;
      font-weight: 600;
      margin: 0;
      color: var(--text-primary);
    }
  }

  .panel-content {
    flex: 1;
    padding: 16px;
    overflow-y: auto;

    // 自定义滚动条
    &::-webkit-scrollbar {
      width: 8px;
    }

    &::-webkit-scrollbar-track {
      background: #f1f1f1;
    }

    &::-webkit-scrollbar-thumb {
      background: #c1c1c1;
      border-radius: 4px;

      &:hover {
        background: #a8a8a8;
      }
    }
  }

  .panel-footer {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 8px 16px;
    border-top: 1px solid var(--panel-border);
    min-height: var(--panel-footer-height);
    background: #f8f9fa;
    font-size: 12px;
    color: var(--text-secondary);
  }
}

// 评分面板样式
.qa-score-panel {
  .overall-score {
    .score-circle {
      width: 60px;
      height: 60px;
      border-radius: 50%;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 18px;
      font-weight: bold;
      color: white;

      &.excellent { background: var(--score-excellent); }
      &.good { background: var(--score-good); }
      &.average { background: var(--score-average); }
      &.poor { background: var(--score-poor); }
      &.failed { background: var(--score-failed); }
    }
  }

  .dimension-score {
    margin-bottom: 20px;
    padding: 16px;
    border: 1px solid #e4e7ed;
    border-radius: 6px;

    &:hover {
      border-color: var(--qa-primary-color);
    }

    .has-feedback {
      border-left: 4px solid var(--qa-warning-color);
    }

    .blocker-alert {
      margin-top: 8px;

      &.high {
        border-left: 4px solid var(--danger-color);
      }
    }
  }
}
```

这个UI组件规范为QA审核系统提供了完整的界面设计指南，包括三栏式审核界面、评分面板、评论系统、批量操作、队列管理以及响应式设计，确保用户能够高效地完成AI产出的质量审核工作。