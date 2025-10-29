<template>
  <div
    class="task-card"
    :class="[
      `task-${task.priority.toLowerCase()}`,
      `task-state-${task.state}`
    ]"
    draggable="true"
    @click="$emit('click', task)"
  >
    <!-- 任务头部 -->
    <div class="task-header">
      <div class="task-info">
        <span class="task-code">{{ task.code }}</span>
        <el-tag
          :type="getPriorityType(task.priority)"
          size="small"
          class="task-priority"
        >
          {{ task.priority }}
        </el-tag>
      </div>
      <div class="task-actions">
        <el-dropdown @command="handleCommand">
          <el-button
            type="text"
            icon="MoreFilled"
            size="small"
            class="action-btn"
          />
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="edit" icon="Edit">
                编辑
              </el-dropdown-item>
              <el-dropdown-item command="assign" icon="User">
                分配
              </el-dropdown-item>
              <el-dropdown-item command="decompose" icon="Operation">
                分解
              </el-dropdown-item>
              <el-dropdown-item
                command="block"
                icon="Warning"
                v-if="task.state !== 'blocked'"
              >
                阻塞
              </el-dropdown-item>
              <el-dropdown-item
                command="unblock"
                icon="SuccessFilled"
                v-if="task.state === 'blocked'"
              >
                解除阻塞
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </div>

    <!-- 任务标题 -->
    <div class="task-title">
      {{ task.title }}
    </div>

    <!-- 任务描述 -->
    <div class="task-description" v-if="task.description_md">
      {{ getShortDescription(task.description_md) }}
    </div>

    <!-- 技能标签 -->
    <div class="task-skills" v-if="task.skills_required && task.skills_required.length > 0">
      <el-tag
        v-for="skill in getTopSkills(task.skills_required, 3)"
        :key="skill"
        size="small"
        type="info"
        class="skill-tag"
      >
        {{ formatSkill(skill) }}
      </el-tag>
    </div>

    <!-- 任务元信息 -->
    <div class="task-meta">
      <div class="meta-item" v-if="task.assignee_id">
        <el-avatar
          :size="24"
          :src="getUserAvatar(task.assignee_id)"
          class="assignee-avatar"
        >
          {{ getUserName(task.assignee_id)?.charAt(0) }}
        </el-avatar>
        <span class="assignee-name">{{ getUserName(task.assignee_id) }}</span>
      </div>

      <div class="meta-item" v-if="task.estimate_hours > 0">
        <el-icon><Clock /></el-icon>
        <span>{{ task.estimate_hours }}h</span>
      </div>

      <div class="meta-item" v-if="task.sprint_id">
        <el-icon><Trophy /></el-icon>
        <span>{{ getSprintName(task.sprint_id) }}</span>
      </div>
    </div>

    <!-- 进度条 -->
    <div class="task-progress" v-if="task.spend_hours > 0 && task.estimate_hours > 0">
      <el-progress
        :percentage="getProgressPercentage(task.spend_hours, task.estimate_hours)"
        :stroke-width="4"
        :show-text="false"
        :color="getProgressColor(task.spend_hours, task.estimate_hours)"
      />
      <span class="progress-text">
        {{ task.spend_hours }}h / {{ task.estimate_hours }}h
      </span>
    </div>

    <!-- 风险指示器 -->
    <div class="task-risk" v-if="hasRiskIndicator(task)">
      <el-tooltip :content="getRiskMessage(task)" placement="top">
        <el-icon class="risk-icon" :class="getRiskClass(task)">
          <Warning />
        </el-icon>
      </el-tooltip>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { ElTag, ElDropdown, ElDropdownMenu, ElDropdownItem, ElButton, ElAvatar, ElProgress, ElTooltip, ElIcon } from 'element-plus'
import { Clock, Trophy, Warning } from '@element-plus/icons-vue'
import type { Task } from '@/types'

interface Props {
  task: Task
  draggable?: boolean
}

interface Emits {
  (e: 'click', task: Task): void
  (e: 'assign', task: Task): void
  (e: 'edit', task: Task): void
  (e: 'decompose', task: Task): void
  (e: 'block', task: Task): void
  (e: 'unblock', task: Task): void
}

const props = withDefaults(defineProps<Props>(), {
  draggable: true
})

const emit = defineEmits<Emits>()

// 这里应该从store获取用户数据
const getUserById = (userId: number) => {
  // 模拟用户数据
  const users: Record<number, { name: string; avatar?: string }> = {
    1: { name: '张三', avatar: '' },
    2: { name: '李四', avatar: '' },
    3: { name: '王五', avatar: '' }
  }
  return users[userId]
}

const getSprintById = (sprintId: number) => {
  // 模拟迭代数据
  const sprints: Record<number, { name: string }> = {
    1: { name: 'Sprint 1' },
    2: { name: 'Sprint 2' }
  }
  return sprints[sprintId]
}

// 计算属性和方法
const getPriorityType = (priority: string) => {
  const types: Record<string, string> = {
    'P0': 'danger',
    'P1': 'warning',
    'P2': 'primary',
    'P3': 'info'
  }
  return types[priority] || 'info'
}

const getShortDescription = (description: string, maxLength: number = 80) => {
  if (description.length <= maxLength) return description
  return description.substring(0, maxLength) + '...'
}

const getTopSkills = (skills: string[], count: number = 3) => {
  return skills.slice(0, count)
}

const formatSkill = (skill: string) => {
  // 格式化技能显示，去掉级别
  if (skill.includes(':')) {
    return skill.split(':')[0]
  }
  return skill
}

const getUserName = (userId: number) => {
  return getUserById(userId)?.name || '未知用户'
}

const getUserAvatar = (userId: number) => {
  return getUserById(userId)?.avatar || ''
}

const getSprintName = (sprintId: number) => {
  return getSprintById(sprintId)?.name || `Sprint ${sprintId}`
}

const getProgressPercentage = (spendHours: number, estimateHours: number) => {
  if (estimateHours === 0) return 0
  return Math.min(Math.round((spendHours / estimateHours) * 100), 100)
}

const getProgressColor = (spendHours: number, estimateHours: number) => {
  const percentage = getProgressPercentage(spendHours, estimateHours)
  if (percentage >= 100) return '#f56c6c'
  if (percentage >= 80) return '#e6a23c'
  return '#67c23a'
}

const hasRiskIndicator = (task: Task) => {
  // 检查是否有风险
  const isOverdue = task.due_date && new Date(task.due_date) < new Date()
  const isOverBudget = task.spend_hours > task.estimate_hours && task.estimate_hours > 0
  const isBlocked = task.state === 'blocked'
  const isHighPriority = task.priority === 'P0' && task.state !== 'done'

  return isOverdue || isOverBudget || isBlocked || isHighPriority
}

const getRiskMessage = (task: Task) => {
  const messages: string[] = []

  if (task.due_date && new Date(task.due_date) < new Date()) {
    messages.push('任务已逾期')
  }

  if (task.spend_hours > task.estimate_hours && task.estimate_hours > 0) {
    messages.push('已超出预估工时')
  }

  if (task.state === 'blocked') {
    messages.push('任务被阻塞')
  }

  if (task.priority === 'P0' && task.state !== 'done') {
    messages.push('高优先级任务')
  }

  return messages.join('；') || '存在风险'
}

const getRiskClass = (task: Task) => {
  if (task.state === 'blocked') return 'risk-critical'
  if (task.priority === 'P0' && task.state !== 'done') return 'risk-high'
  if (task.due_date && new Date(task.due_date) < new Date()) return 'risk-high'
  if (task.spend_hours > task.estimate_hours && task.estimate_hours > 0) return 'risk-medium'
  return 'risk-low'
}

const handleCommand = (command: string) => {
  switch (command) {
    case 'edit':
      emit('edit', props.task)
      break
    case 'assign':
      emit('assign', props.task)
      break
    case 'decompose':
      emit('decompose', props.task)
      break
    case 'block':
      emit('block', props.task)
      break
    case 'unblock':
      emit('unblock', props.task)
      break
  }
}
</script>

<style scoped>
.task-card {
  background: white;
  border-radius: 8px;
  padding: 12px;
  margin-bottom: 12px;
  border: 1px solid #e4e7ed;
  cursor: pointer;
  transition: all 0.2s ease;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
  position: relative;
}

.task-card:hover {
  box-shadow: 0 4px 8px rgba(0, 0, 0, 0.15);
  transform: translateY(-2px);
}

/* 优先级颜色 */
.task-p0 {
  border-left: 4px solid #f56c6c;
}

.task-p1 {
  border-left: 4px solid #e6a23c;
}

.task-p2 {
  border-left: 4px solid #409eff;
}

.task-p3 {
  border-left: 4px solid #909399;
}

/* 状态颜色 */
.task-state-blocked {
  background: #fef0f0;
  border-color: #f56c6c;
}

.task-state-done {
  background: #f0f9ff;
  border-color: #67c23a;
}

.task-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.task-info {
  display: flex;
  align-items: center;
  gap: 8px;
}

.task-code {
  font-size: 12px;
  color: #909399;
  font-family: monospace;
}

.task-priority {
  font-weight: bold;
}

.task-actions {
  opacity: 0;
  transition: opacity 0.2s ease;
}

.task-card:hover .task-actions {
  opacity: 1;
}

.action-btn {
  padding: 2px;
  min-height: auto;
  color: #909399;
}

.action-btn:hover {
  color: #409eff;
}

.task-title {
  font-weight: 500;
  color: #303133;
  margin-bottom: 8px;
  line-height: 1.4;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.task-description {
  font-size: 12px;
  color: #606266;
  margin-bottom: 8px;
  line-height: 1.4;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.task-skills {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  margin-bottom: 8px;
}

.skill-tag {
  font-size: 11px;
  padding: 0 4px;
  height: 18px;
  line-height: 18px;
}

.task-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
  font-size: 12px;
  color: #909399;
}

.meta-item {
  display: flex;
  align-items: center;
  gap: 4px;
}

.assignee-avatar {
  margin-right: 4px;
}

.assignee-name {
  max-width: 60px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.task-progress {
  display: flex;
  align-items: center;
  gap: 8px;
}

.progress-text {
  font-size: 11px;
  color: #909399;
  white-space: nowrap;
}

.task-risk {
  position: absolute;
  top: 8px;
  right: 8px;
}

.risk-icon {
  font-size: 16px;
}

.risk-critical {
  color: #f56c6c;
  animation: pulse 1.5s infinite;
}

.risk-high {
  color: #e6a23c;
}

.risk-medium {
  color: #409eff;
}

.risk-low {
  color: #909399;
}

@keyframes pulse {
  0% {
    opacity: 1;
  }
  50% {
    opacity: 0.5;
  }
  100% {
    opacity: 1;
  }
}
</style>