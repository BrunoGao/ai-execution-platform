<template>
  <el-drawer
    v-model="drawerVisible"
    title="任务分配"
    size="500px"
    @close="handleClose"
  >
    <div class="assignment-drawer" v-if="task">
      <!-- 任务信息 -->
      <div class="task-summary">
        <h3>{{ task.title }}</h3>
        <div class="task-details">
          <el-tag :type="getPriorityType(task.priority)" size="small">
            {{ task.priority }}
          </el-tag>
          <span class="task-hours">
            <el-icon><Clock /></el-icon>
            {{ task.estimate_hours }}h
          </span>
          <span class="task-skills-count">
            <el-icon><Trophy /></el-icon>
            {{ task.skills_required?.length || 0 }} 项技能
          </span>
        </div>

        <div class="required-skills" v-if="task.skills_required && task.skills_required.length > 0">
          <h4>所需技能</h4>
          <div class="skills-list">
            <el-tag
              v-for="skill in task.skills_required"
              :key="skill"
              size="small"
              type="warning"
              class="required-skill"
            >
              {{ formatSkill(skill) }}
            </el-tag>
          </div>
        </div>
      </div>

      <!-- 分配建议 -->
      <div class="assignment-suggestions" v-loading="loading">
        <h4>智能分配建议</h4>

        <div v-if="suggestions && suggestions.length > 0">
          <div
            v-for="(candidate, index) in suggestions"
            :key="candidate.user_id"
            class="candidate-card"
            :class="{ 'recommended': index === 0 }"
          >
            <div class="candidate-header">
              <div class="candidate-info">
                <el-avatar :size="40" :src="candidate.avatar">
                  {{ candidate.full_name?.charAt(0) }}
                </el-avatar>
                <div class="candidate-details">
                  <div class="candidate-name">
                    {{ candidate.full_name }}
                    <el-tag
                      v-if="index === 0"
                      type="success"
                      size="small"
                      class="recommend-tag"
                    >
                      推荐
                    </el-tag>
                  </div>
                  <div class="candidate-username">@{{ candidate.username }}</div>
                </div>
              </div>
              <div class="candidate-score">
                <div class="score-value">{{ (candidate.overall_score * 100).toFixed(1) }}%</div>
                <div class="score-label">匹配度</div>
              </div>
            </div>

            <!-- 评分分解 -->
            <div class="score-breakdown">
              <div class="score-item">
                <span class="score-name">技能匹配</span>
                <el-progress
                  :percentage="candidate.score_breakdown.skill_match * 100"
                  :stroke-width="6"
                  :show-text="false"
                  color="#67c23a"
                />
                <span class="score-value">{{ (candidate.score_breakdown.skill_match * 100).toFixed(1) }}%</span>
              </div>

              <div class="score-item">
                <span class="score-name">可用性</span>
                <el-progress
                  :percentage="candidate.score_breakdown.availability * 100"
                  :stroke-width="6"
                  :show-text="false"
                  color="#409eff"
                />
                <span class="score-value">{{ (candidate.score_breakdown.availability * 100).toFixed(1) }}%</span>
              </div>

              <div class="score-item">
                <span class="score-name">历史表现</span>
                <el-progress
                  :percentage="candidate.score_breakdown.velocity_fit * 100"
                  :stroke-width="6"
                  :show-text="false"
                  color="#e6a23c"
                />
                <span class="score-value">{{ (candidate.score_breakdown.velocity_fit * 100).toFixed(1) }}%</span>
              </div>

              <div class="score-item">
                <span class="score-name">专注领域</span>
                <el-progress
                  :percentage="candidate.score_breakdown.recent_focus * 100"
                  :stroke-width="6"
                  :show-text="false"
                  color="#909399"
                />
                <span class="score-value">{{ (candidate.score_breakdown.recent_focus * 100).toFixed(1) }}%</span>
              </div>
            </div>

            <!-- 候选人详细信息 -->
            <div class="candidate-details-section">
              <div class="detail-row">
                <span class="detail-label">当前负载</span>
                <span class="detail-value">
                  {{ candidate.current_workload }}h / {{ candidate.capacity_hours }}h
                  <el-tag
                    :type="getUtilizationType(candidate.availability_percentage)"
                    size="small"
                  >
                    {{ (100 - candidate.availability_percentage).toFixed(1) }}%
                  </el-tag>
                </span>
              </div>

              <div class="detail-row">
                <span class="detail-label">任务数量</span>
                <span class="detail-value">{{ candidate.task_count || 0 }} 个</span>
              </div>

              <div class="detail-row">
                <span class="detail-label">技能</span>
                <div class="candidate-skills">
                  <el-tag
                    v-for="skill in getTopSkills(candidate.skills, 5)"
                    :key="skill"
                    size="small"
                    type="info"
                  >
                    {{ formatSkill(skill) }}
                  </el-tag>
                </div>
              </div>
            </div>

            <!-- 分配理由 -->
            <div class="candidate-explanation">
              <el-icon><InfoFilled /></el-icon>
              <span>{{ candidate.explanation }}</span>
            </div>

            <!-- 操作按钮 -->
            <div class="candidate-actions">
              <el-button
                type="primary"
                @click="handleAssign(candidate)"
                :loading="assigning === candidate.user_id"
              >
                {{ index === 0 ? '采纳建议' : '分配给TA' }}
              </el-button>
              <el-button @click="viewUserProfile(candidate.user_id)">
                查看详情
              </el-button>
            </div>
          </div>
        </div>

        <div v-else-if="!loading" class="no-suggestions">
          <el-empty description="暂无合适的分配建议" :image-size="80">
            <template #description>
              <p>所有团队成员当前负载过高或技能不匹配</p>
              <el-button type="primary" @click="handleManualAssign">
                手动选择
              </el-button>
            </template>
          </el-empty>
        </div>
      </div>

      <!-- 手动分配区域 -->
      <div class="manual-assignment" v-if="showManualAssign">
        <h4>手动选择分配人</h4>
        <el-select
          v-model="selectedAssignee"
          placeholder="选择团队成员"
          filterable
          style="width: 100%"
        >
          <el-option
            v-for="member in teamMembers"
            :key="member.user_id"
            :label="member.full_name"
            :value="member.user_id"
          >
            <div class="member-option">
              <el-avatar :size="24" :src="member.avatar">
                {{ member.full_name?.charAt(0) }}
              </el-avatar>
              <div class="member-info">
                <div class="member-name">{{ member.full_name }}</div>
                <div class="member-workload">
                  负载: {{ member.current_workload }}h/{{ member.capacity_hours }}h
                </div>
              </div>
            </div>
          </el-option>
        </el-select>

        <div class="assignment-reason">
          <el-input
            v-model="assignmentReason"
            type="textarea"
            placeholder="分配原因（可选）"
            :rows="2"
            maxlength="200"
            show-word-limit
          />
        </div>

        <div class="manual-actions">
          <el-button @click="showManualAssign = false">取消</el-button>
          <el-button
            type="primary"
            @click="handleManualAssignConfirm"
            :disabled="!selectedAssignee"
            :loading="assigning"
          >
            确认分配
          </el-button>
        </div>
      </div>
    </div>
  </el-drawer>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { ElMessage } from 'element-plus'
import {
  ElDrawer, ElTag, ElAvatar, ElProgress, ElButton, ElEmpty,
  ElSelect, ElOption, ElInput, ElIcon
} from 'element-plus'
import { Clock, Trophy, InfoFilled } from '@element-plus/icons-vue'
import type { Task, AssignmentCandidate } from '@/types'
import { useTaskStore } from '@/stores/tasks'
import { useUserStore } from '@/stores/users'

interface Props {
  modelValue: boolean
  task: Task | null
}

interface Emits {
  (e: 'update:modelValue', value: boolean): void
  (e: 'assigned', task: Task): void
}

const props = defineProps<Props>()
const emit = defineEmits<Emits>()

const taskStore = useTaskStore()
const userStore = useUserStore()

// 响应式数据
const loading = ref(false)
const assigning = ref<number | null>(null)
const suggestions = ref<AssignmentCandidate[]>([])
const showManualAssign = ref(false)
const selectedAssignee = ref<number | null>(null)
const assignmentReason = ref('')
const teamMembers = ref<any[]>([])

// 计算属性
const drawerVisible = computed({
  get: () => props.modelValue,
  set: (value) => emit('update:modelValue', value)
})

// 监听任务变化
watch(() => props.task, (newTask) => {
  if (newTask && drawerVisible.value) {
    loadAssignmentSuggestions()
    loadTeamMembers()
  }
})

watch(drawerVisible, (visible) => {
  if (visible && props.task) {
    loadAssignmentSuggestions()
    loadTeamMembers()
  } else {
    resetState()
  }
})

// 方法
const loadAssignmentSuggestions = async () => {
  if (!props.task) return

  loading.value = true
  try {
    const response = await taskStore.getAssignmentSuggestions(props.task.id)
    suggestions.value = response.candidates || []
  } catch (error) {
    console.error('获取分配建议失败:', error)
    ElMessage.error('获取分配建议失败')
  } finally {
    loading.value = false
  }
}

const loadTeamMembers = async () => {
  try {
    // 这里应该调用API获取团队成员列表
    teamMembers.value = [
      {
        user_id: 1,
        username: 'zhangsan',
        full_name: '张三',
        avatar: '',
        current_workload: 32,
        capacity_hours: 40
      },
      {
        user_id: 2,
        username: 'lisi',
        full_name: '李四',
        avatar: '',
        current_workload: 28,
        capacity_hours: 40
      }
    ]
  } catch (error) {
    console.error('加载团队成员失败:', error)
  }
}

const handleAssign = async (candidate: AssignmentCandidate) => {
  if (!props.task) return

  assigning.value = candidate.user_id
  try {
    await taskStore.assignTask(props.task.id, {
      selected_user_id: candidate.user_id,
      reason: `采纳智能分配建议：${candidate.explanation}`,
      decided_type: 'auto'
    })

    ElMessage.success(`任务已分配给 ${candidate.full_name}`)
    emit('assigned', props.task)
    drawerVisible.value = false
  } catch (error) {
    console.error('任务分配失败:', error)
    ElMessage.error('任务分配失败')
  } finally {
    assigning.value = null
  }
}

const handleManualAssign = () => {
  showManualAssign.value = true
}

const handleManualAssignConfirm = async () => {
  if (!props.task || !selectedAssignee.value) return

  assigning.value = selectedAssignee.value
  try {
    await taskStore.assignTask(props.task.id, {
      selected_user_id: selectedAssignee.value,
      reason: assignmentReason.value || '手动分配',
      decided_type: 'manual'
    })

    const assignee = teamMembers.value.find(m => m.user_id === selectedAssignee.value)
    ElMessage.success(`任务已分配给 ${assignee?.full_name}`)
    emit('assigned', props.task)
    drawerVisible.value = false
  } catch (error) {
    console.error('任务分配失败:', error)
    ElMessage.error('任务分配失败')
  } finally {
    assigning.value = null
  }
}

const viewUserProfile = (userId: number) => {
  // 跳转到用户详情页
  console.log('查看用户详情:', userId)
}

const handleClose = () => {
  resetState()
}

const resetState = () => {
  suggestions.value = []
  showManualAssign.value = false
  selectedAssignee.value = null
  assignmentReason.value = ''
  assigning.value = null
}

// 工具方法
const getPriorityType = (priority: string) => {
  const types: Record<string, string> = {
    'P0': 'danger',
    'P1': 'warning',
    'P2': 'primary',
    'P3': 'info'
  }
  return types[priority] || 'info'
}

const getUtilizationType = (availability: number) => {
  const utilization = 100 - availability
  if (utilization > 90) return 'danger'
  if (utilization > 70) return 'warning'
  return 'success'
}

const formatSkill = (skill: string) => {
  if (skill.includes(':')) {
    return skill.split(':')[0]
  }
  return skill
}

const getTopSkills = (skills: string[], count: number = 5) => {
  return skills.slice(0, count)
}
</script>

<style scoped>
.assignment-drawer {
  padding: 0 20px 20px;
}

.task-summary {
  margin-bottom: 24px;
  padding-bottom: 16px;
  border-bottom: 1px solid #e4e7ed;
}

.task-summary h3 {
  margin: 0 0 12px 0;
  color: #303133;
  font-size: 16px;
  line-height: 1.4;
}

.task-details {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
}

.task-hours, .task-skills-count {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: #606266;
}

.required-skills h4 {
  margin: 0 0 8px 0;
  font-size: 14px;
  color: #606266;
}

.skills-list {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.required-skill {
  font-size: 11px;
}

.assignment-suggestions {
  margin-bottom: 24px;
}

.assignment-suggestions h4 {
  margin: 0 0 16px 0;
  color: #303133;
  font-size: 14px;
}

.candidate-card {
  border: 1px solid #e4e7ed;
  border-radius: 8px;
  padding: 16px;
  margin-bottom: 12px;
  transition: all 0.2s ease;
}

.candidate-card:hover {
  border-color: #409eff;
  box-shadow: 0 2px 8px rgba(64, 158, 255, 0.2);
}

.candidate-card.recommended {
  border-color: #67c23a;
  background: #f0f9ff;
}

.candidate-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.candidate-info {
  display: flex;
  align-items: center;
  gap: 12px;
}

.candidate-details {
  flex: 1;
}

.candidate-name {
  font-weight: 500;
  color: #303133;
  display: flex;
  align-items: center;
  gap: 8px;
}

.candidate-username {
  font-size: 12px;
  color: #909399;
}

.candidate-score {
  text-align: center;
}

.score-value {
  font-size: 18px;
  font-weight: bold;
  color: #409eff;
}

.score-label {
  font-size: 12px;
  color: #909399;
}

.recommend-tag {
  font-size: 11px;
  padding: 0 6px;
}

.score-breakdown {
  margin-bottom: 16px;
}

.score-item {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.score-name {
  width: 60px;
  font-size: 12px;
  color: #606266;
}

.score-item .el-progress {
  flex: 1;
}

.score-item .score-value {
  width: 40px;
  text-align: right;
  font-size: 11px;
  color: #909399;
}

.candidate-details-section {
  margin-bottom: 16px;
}

.detail-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
  font-size: 12px;
}

.detail-label {
  color: #606266;
  min-width: 60px;
}

.detail-value {
  color: #303133;
  display: flex;
  align-items: center;
  gap: 8px;
}

.candidate-skills {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.candidate-explanation {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  margin-bottom: 16px;
  padding: 8px;
  background: #f5f7fa;
  border-radius: 4px;
  font-size: 12px;
  color: #606266;
  line-height: 1.4;
}

.candidate-explanation .el-icon {
  margin-top: 2px;
  color: #409eff;
  flex-shrink: 0;
}

.candidate-actions {
  display: flex;
  gap: 8px;
}

.no-suggestions {
  text-align: center;
  padding: 40px 0;
}

.manual-assignment {
  border-top: 1px solid #e4e7ed;
  padding-top: 16px;
}

.manual-assignment h4 {
  margin: 0 0 12px 0;
  color: #303133;
  font-size: 14px;
}

.member-option {
  display: flex;
  align-items: center;
  gap: 8px;
}

.member-info {
  flex: 1;
}

.member-name {
  font-size: 14px;
  color: #303133;
}

.member-workload {
  font-size: 12px;
  color: #909399;
}

.assignment-reason {
  margin: 16px 0;
}

.manual-actions {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}
</style>