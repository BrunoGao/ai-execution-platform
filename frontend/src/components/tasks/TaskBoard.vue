<template>
  <div class="task-board">
    <div class="board-header">
      <h2>任务看板</h2>
      <div class="board-controls">
        <el-select
          v-model="selectedProject"
          placeholder="选择项目"
          @change="handleProjectChange"
          style="width: 200px; margin-right: 12px;"
        >
          <el-option
            v-for="project in projects"
            :key="project.id"
            :label="project.name"
            :value="project.id"
          />
        </el-select>

        <el-select
          v-model="selectedSprint"
          placeholder="选择迭代"
          @change="handleSprintChange"
          style="width: 200px; margin-right: 12px;"
          :disabled="!selectedProject"
        >
          <el-option
            v-for="sprint in sprints"
            :key="sprint.id"
            :label="sprint.name"
            :value="sprint.id"
          />
        </el-select>

        <el-button
          type="primary"
          @click="refreshTasks"
          :loading="loading"
          icon="Refresh"
        >
          刷新
        </el-button>
      </div>
    </div>

    <!-- 工作负载热力图 -->
    <div class="workload-heatmap">
      <h3>团队工作负载热力图</h3>
      <v-chart
        class="heatmap-chart"
        :option="heatmapOption"
        :loading="heatmapLoading"
      />
    </div>

    <!-- 看板列 -->
    <div class="board-columns">
      <div
        v-for="column in columns"
        :key="column.state"
        class="board-column"
        :class="`column-${column.state}`"
      >
        <div class="column-header">
          <h3>{{ column.title }}</h3>
          <el-badge
            :value="getTaskCountByState(column.state)"
            :type="column.badgeType"
            class="task-count"
          />
          <el-button
            v-if="column.state === 'todo'"
            type="primary"
            size="small"
            @click="showDecomposeDialog"
            icon="Plus"
            circle
          />
        </div>

        <div
          class="column-content"
          @drop="handleDrop($event, column.state)"
          @dragover.prevent
          @dragenter.prevent
        >
          <transition-group name="task-card">
            <task-card
              v-for="task in getTasksByState(column.state)"
              :key="task.id"
              :task="task"
              :draggable="true"
              @dragstart="handleDragStart($event, task)"
              @click="handleTaskClick(task)"
              @assign="handleTaskAssign(task)"
              @edit="handleTaskEdit(task)"
            />
          </transition-group>

          <div
            v-if="getTasksByState(column.state).length === 0"
            class="empty-state"
          >
            <el-empty description="暂无任务" :image-size="60" />
          </div>
        </div>
      </div>
    </div>

    <!-- 任务分配抽屉 -->
    <task-assignment-drawer
      v-model="assignmentDrawerVisible"
      :task="selectedTask"
      @assigned="handleAssignmentSuccess"
    />

    <!-- 任务编辑对话框 -->
    <task-edit-dialog
      v-model="editDialogVisible"
      :task="selectedTask"
      @updated="handleTaskUpdated"
    />

    <!-- 需求分解对话框 -->
    <requirement-decompose-dialog
      v-model="decomposeDialogVisible"
      @decomposed="handleRequirementDecomposed"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted, watch } from 'vue'
import { ElMessage } from 'element-plus'
import VChart from 'vue-echarts'
import type { EChartsOption } from 'echarts'
import TaskCard from './TaskCard.vue'
import TaskAssignmentDrawer from './TaskAssignmentDrawer.vue'
import TaskEditDialog from './TaskEditDialog.vue'
import RequirementDecomposeDialog from './RequirementDecomposeDialog.vue'
import { useTaskStore } from '@/stores/tasks'
import { useWorkloadStore } from '@/stores/workload'
import type { Task, Project, Sprint } from '@/types'

const taskStore = useTaskStore()
const workloadStore = useWorkloadStore()

// 响应式数据
const loading = ref(false)
const heatmapLoading = ref(false)
const selectedProject = ref<number | null>(null)
const selectedSprint = ref<number | null>(null)
const selectedTask = ref<Task | null>(null)

// 对话框状态
const assignmentDrawerVisible = ref(false)
const editDialogVisible = ref(false)
const decomposeDialogVisible = ref(false)

// 看板列定义
const columns = reactive([
  {
    state: 'todo',
    title: '待办',
    badgeType: 'info'
  },
  {
    state: 'doing',
    title: '进行中',
    badgeType: 'warning'
  },
  {
    state: 'review',
    title: '审查中',
    badgeType: 'primary'
  },
  {
    state: 'done',
    title: '已完成',
    badgeType: 'success'
  },
  {
    state: 'blocked',
    title: '阻塞',
    badgeType: 'danger'
  }
])

// 项目和迭代数据
const projects = ref<Project[]>([])
const sprints = ref<Sprint[]>([])

// 拖拽相关
const draggedTask = ref<Task | null>(null)

// 计算属性
const tasksByState = computed(() => {
  const groups: Record<string, Task[]> = {}
  taskStore.tasks.forEach(task => {
    if (!groups[task.state]) {
      groups[task.state] = []
    }
    groups[task.state].push(task)
  })
  return groups
})

// 热力图配置
const heatmapOption = ref<EChartsOption>({
  tooltip: {
    position: 'top',
    formatter: (params: any) => {
      const data = params.data
      return `${data[1]}: ${data[0]}<br/>利用率: ${data[2]}%`
    }
  },
  grid: {
    height: '50%',
    top: '10%'
  },
  xAxis: {
    type: 'category',
    data: [],
    splitArea: {
      show: true
    }
  },
  yAxis: {
    type: 'category',
    data: [],
    splitArea: {
      show: true
    }
  },
  visualMap: {
    min: 0,
    max: 100,
    calculable: true,
    orient: 'horizontal',
    left: 'center',
    bottom: '15%',
    inRange: {
      color: ['#313695', '#4575b4', '#74add1', '#abd9e9', '#e0f3f8', '#ffffbf', '#fee090', '#fdae61', '#f46d43', '#d73027', '#a50026']
    }
  },
  series: [{
    name: '工作负载',
    type: 'heatmap',
    data: [],
    label: {
      show: true
    },
    emphasis: {
      itemStyle: {
        shadowBlur: 10,
        shadowColor: 'rgba(0, 0, 0, 0.5)'
      }
    }
  }]
})

// 方法
const getTasksByState = (state: string): Task[] => {
  return tasksByState.value[state] || []
}

const getTaskCountByState = (state: string): number => {
  return getTasksByState(state).length
}

const handleProjectChange = async () => {
  selectedSprint.value = null
  if (selectedProject.value) {
    await loadSprints()
    await refreshTasks()
  }
}

const handleSprintChange = async () => {
  await refreshTasks()
}

const refreshTasks = async () => {
  loading.value = true
  try {
    await taskStore.fetchTasks({
      project_id: selectedProject.value || undefined,
      sprint_id: selectedSprint.value || undefined
    })
    await loadWorkloadData()
  } catch (error) {
    ElMessage.error('加载任务失败')
    console.error('加载任务失败:', error)
  } finally {
    loading.value = false
  }
}

const loadProjects = async () => {
  try {
    // 这里应该调用API获取项目列表
    projects.value = [
      { id: 1, name: 'AI执行平台' },
      { id: 2, name: '质量管理系统' }
    ]
  } catch (error) {
    console.error('加载项目失败:', error)
  }
}

const loadSprints = async () => {
  if (!selectedProject.value) return

  try {
    // 这里应该调用API获取迭代列表
    sprints.value = [
      { id: 1, name: 'Sprint 1', project_id: selectedProject.value },
      { id: 2, name: 'Sprint 2', project_id: selectedProject.value }
    ]
  } catch (error) {
    console.error('加载迭代失败:', error)
  }
}

const loadWorkloadData = async () => {
  heatmapLoading.value = true
  try {
    await workloadStore.fetchWorkloadOverview()
    updateHeatmapChart()
  } catch (error) {
    console.error('加载工作负载数据失败:', error)
  } finally {
    heatmapLoading.value = false
  }
}

const updateHeatmapChart = () => {
  const overview = workloadStore.overview
  if (!overview || overview.length === 0) return

  const users = overview.map(item => item.full_name)
  const weeks = ['本周', '下周', '下下周'] // 简化处理
  const data: number[][] = []

  overview.forEach((user, userIndex) => {
    weeks.forEach((week, weekIndex) => {
      data.push([
        weekIndex,
        userIndex,
        Math.round(user.utilization * (weekIndex === 0 ? 1 : 0.9)) // 简化预测
      ])
    })
  })

  heatmapOption.value = {
    ...heatmapOption.value,
    xAxis: {
      ...heatmapOption.value.xAxis,
      data: weeks
    },
    yAxis: {
      ...heatmapOption.value.yAxis,
      data: users
    },
    series: [{
      ...heatmapOption.value.series![0],
      data
    }]
  }
}

// 拖拽处理
const handleDragStart = (event: DragEvent, task: Task) => {
  draggedTask.value = task
  if (event.dataTransfer) {
    event.dataTransfer.effectAllowed = 'move'
    event.dataTransfer.setData('text/plain', task.id.toString())
  }
}

const handleDrop = async (event: DragEvent, targetState: string) => {
  event.preventDefault()

  if (!draggedTask.value) return

  const task = draggedTask.value
  if (task.state === targetState) return

  try {
    await taskStore.transitionTask(task.id, {
      from_state: task.state,
      to_state: targetState,
      reason: '看板拖拽'
    })

    ElMessage.success(`任务已移动到 ${columns.find(c => c.state === targetState)?.title}`)
    await refreshTasks()
  } catch (error) {
    ElMessage.error('状态转移失败')
    console.error('状态转移失败:', error)
  } finally {
    draggedTask.value = null
  }
}

// 事件处理
const handleTaskClick = (task: Task) => {
  selectedTask.value = task
  editDialogVisible.value = true
}

const handleTaskAssign = (task: Task) => {
  selectedTask.value = task
  assignmentDrawerVisible.value = true
}

const handleTaskEdit = (task: Task) => {
  selectedTask.value = task
  editDialogVisible.value = true
}

const handleAssignmentSuccess = async () => {
  assignmentDrawerVisible.value = false
  await refreshTasks()
  ElMessage.success('任务分配成功')
}

const handleTaskUpdated = async () => {
  editDialogVisible.value = false
  await refreshTasks()
  ElMessage.success('任务更新成功')
}

const handleRequirementDecomposed = async () => {
  decomposeDialogVisible.value = false
  await refreshTasks()
  ElMessage.success('需求分解成功')
}

const showDecomposeDialog = () => {
  selectedTask.value = null
  decomposeDialogVisible.value = true
}

// 生命周期
onMounted(async () => {
  await loadProjects()
  if (projects.value.length > 0) {
    selectedProject.value = projects.value[0].id
    await handleProjectChange()
  }
})
</script>

<style scoped>
.task-board {
  padding: 20px;
  height: 100vh;
  display: flex;
  flex-direction: column;
}

.board-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.board-header h2 {
  margin: 0;
  color: #303133;
}

.board-controls {
  display: flex;
  align-items: center;
}

.workload-heatmap {
  margin-bottom: 20px;
  background: white;
  padding: 16px;
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
}

.workload-heatmap h3 {
  margin: 0 0 16px 0;
  color: #303133;
}

.heatmap-chart {
  height: 200px;
}

.board-columns {
  display: flex;
  gap: 16px;
  flex: 1;
  overflow-x: auto;
}

.board-column {
  flex: 1;
  min-width: 300px;
  background: #f5f7fa;
  border-radius: 8px;
  display: flex;
  flex-direction: column;
}

.column-header {
  padding: 16px;
  border-bottom: 1px solid #e4e7ed;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.column-header h3 {
  margin: 0;
  color: #303133;
}

.task-count {
  margin-left: 8px;
}

.column-content {
  flex: 1;
  padding: 16px;
  overflow-y: auto;
  min-height: 400px;
}

.empty-state {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 200px;
}

/* 状态列颜色 */
.column-todo {
  border-left: 4px solid #909399;
}

.column-doing {
  border-left: 4px solid #e6a23c;
}

.column-review {
  border-left: 4px solid #409eff;
}

.column-done {
  border-left: 4px solid #67c23a;
}

.column-blocked {
  border-left: 4px solid #f56c6c;
}

/* 动画 */
.task-card-move,
.task-card-enter-active,
.task-card-leave-active {
  transition: all 0.3s ease;
}

.task-card-enter-from,
.task-card-leave-to {
  opacity: 0;
  transform: translateX(30px);
}

.task-card-leave-active {
  position: absolute;
}
</style>