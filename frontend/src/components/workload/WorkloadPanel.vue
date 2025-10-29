<template>
  <div class="workload-panel">
    <div class="panel-header">
      <h2>团队工作负载</h2>
      <div class="header-controls">
        <el-date-picker
          v-model="selectedWeek"
          type="week"
          format="YYYY年第WW周"
          placeholder="选择周"
          @change="handleWeekChange"
          style="margin-right: 12px;"
        />
        <el-button
          type="primary"
          @click="refreshData"
          :loading="loading"
          icon="Refresh"
        >
          刷新
        </el-button>
      </div>
    </div>

    <!-- 团队概览 -->
    <div class="team-overview">
      <el-row :gutter="20">
        <el-col :span="6">
          <el-card class="overview-card">
            <div class="overview-item">
              <div class="overview-value">{{ teamSummary.total_members }}</div>
              <div class="overview-label">团队成员</div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card class="overview-card">
            <div class="overview-item">
              <div class="overview-value">{{ teamSummary.active_members }}</div>
              <div class="overview-label">活跃成员</div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card class="overview-card">
            <div class="overview-item">
              <div class="overview-value">{{ teamSummary.average_utilization?.toFixed(1) || 0 }}%</div>
              <div class="overview-label">平均负载</div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card class="overview-card">
            <div class="overview-item">
              <div class="overview-value" :class="getBalanceClass(teamSummary.balance_score)">
                {{ teamSummary.balance_score?.toFixed(1) || 0 }}
              </div>
              <div class="overview-label">负载均衡度</div>
            </div>
          </el-card>
        </el-col>
      </el-row>
    </div>

    <!-- 负载分布图表 -->
    <div class="charts-section">
      <el-row :gutter="20">
        <el-col :span="16">
          <el-card>
            <template #header>
              <div class="card-header">
                <span>负载分布图</span>
                <el-radio-group v-model="chartType" size="small">
                  <el-radio-button label="bar">柱状图</el-radio-button>
                  <el-radio-button label="heatmap">热力图</el-radio-button>
                </el-radio-group>
              </div>
            </template>

            <v-chart
              class="chart"
              :option="chartOption"
              :loading="chartLoading"
            />
          </el-card>
        </el-col>

        <el-col :span="8">
          <el-card>
            <template #header>
              <span>负载分布统计</span>
            </template>

            <div class="utilization-stats">
              <div class="stat-item">
                <div class="stat-indicator overload"></div>
                <span class="stat-label">超载成员 (>80%)</span>
                <span class="stat-value">{{ overloadedCount }}</span>
              </div>
              <div class="stat-item">
                <div class="stat-indicator optimal"></div>
                <span class="stat-label">适中负载 (50-80%)</span>
                <span class="stat-value">{{ optimalCount }}</span>
              </div>
              <div class="stat-item">
                <div class="stat-indicator underload"></div>
                <span class="stat-label">轻负载 (<50%)</span>
                <span class="stat-value">{{ underloadCount }}</span>
              </div>
            </div>

            <!-- 负载建议 -->
            <div class="recommendations" v-if="recommendations.length > 0">
              <h4>负载均衡建议</h4>
              <div
                v-for="(rec, index) in recommendations.slice(0, 3)"
                :key="index"
                class="recommendation-item"
              >
                <el-icon><ArrowRight /></el-icon>
                <span>{{ rec.description }}</span>
                <el-button
                  type="text"
                  size="small"
                  @click="handleRecommendation(rec)"
                >
                  查看详情
                </el-button>
              </div>
            </div>
          </el-card>
        </el-col>
      </el-row>
    </div>

    <!-- 成员详情列表 -->
    <div class="members-section">
      <el-card>
        <template #header>
          <div class="card-header">
            <span>成员负载详情</span>
            <div class="header-actions">
              <el-input
                v-model="searchText"
                placeholder="搜索成员"
                size="small"
                style="width: 200px; margin-right: 12px;"
                clearable
              >
                <template #prefix>
                  <el-icon><Search /></el-icon>
                </template>
              </el-input>
              <el-select
                v-model="filterType"
                size="small"
                style="width: 120px;"
                @change="applyFilters"
              >
                <el-option label="全部" value="all" />
                <el-option label="超载" value="overload" />
                <el-option label="适中" value="optimal" />
                <el-option label="轻负载" value="underload" />
              </el-select>
            </div>
          </div>
        </template>

        <el-table
          :data="filteredMembers"
          v-loading="loading"
          style="width: 100%"
        >
          <el-table-column label="成员" min-width="150">
            <template #default="{ row }">
              <div class="member-cell">
                <el-avatar :size="32" :src="row.avatar">
                  {{ row.full_name?.charAt(0) }}
                </el-avatar>
                <div class="member-info">
                  <div class="member-name">{{ row.full_name }}</div>
                  <div class="member-username">@{{ row.username }}</div>
                </div>
              </div>
            </template>
          </el-table-column>

          <el-table-column label="容量" width="120">
            <template #default="{ row }">
              {{ row.capacity_hours }}h
            </template>
          </el-table-column>

          <el-table-column label="已分配" width="120">
            <template #default="{ row }">
              {{ row.assigned_hours }}h
            </template>
          </el-table-column>

          <el-table-column label="利用率" width="150">
            <template #default="{ row }">
              <div class="utilization-cell">
                <el-progress
                  :percentage="row.utilization"
                  :stroke-width="8"
                  :color="getUtilizationColor(row.utilization)"
                  :show-text="false"
                />
                <span class="utilization-text">{{ row.utilization.toFixed(1) }}%</span>
              </div>
            </template>
          </el-table-column>

          <el-table-column label="任务数量" width="100">
            <template #default="{ row }">
              <el-badge
                :value="row.task_count"
                :max="99"
                class="task-badge"
              >
                <span>{{ row.task_count }}</span>
              </el-badge>
            </template>
          </el-table-column>

          <el-table-column label="高优先级" width="100">
            <template #default="{ row }">
              <el-tag
                v-if="row.high_priority_tasks > 0"
                type="warning"
                size="small"
              >
                {{ row.high_priority_tasks }}
              </el-tag>
              <span v-else>-</span>
            </template>
          </el-table-column>

          <el-table-column label="逾期任务" width="100">
            <template #default="{ row }">
              <el-tag
                v-if="row.overdue_tasks > 0"
                type="danger"
                size="small"
              >
                {{ row.overdue_tasks }}
              </el-tag>
              <span v-else>-</span>
            </template>
          </el-table-column>

          <el-table-column label="操作" width="200" fixed="right">
            <template #default="{ row }">
              <el-button
                type="primary"
                size="small"
                @click="viewMemberDetail(row)"
              >
                详情
              </el-button>
              <el-button
                v-if="row.utilization > 80"
                type="warning"
                size="small"
                @click="handleWorkloadBalance(row)"
              >
                调整负载
              </el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-card>
    </div>

    <!-- 成员详情对话框 -->
    <member-detail-dialog
      v-model="memberDetailVisible"
      :user-id="selectedUserId"
      :week-start="selectedWeek"
    />

    <!-- 负载均衡对话框 -->
    <workload-balance-dialog
      v-model="balanceDialogVisible"
      :user="selectedUser"
      @balanced="handleBalanceSuccess"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted, watch } from 'vue'
import { ElMessage } from 'element-plus'
import VChart from 'vue-echarts'
import type { EChartsOption } from 'echarts'
import {
  ElCard, ElRow, ElCol, ElDatePicker, ElButton, ElRadioGroup, ElRadioButton,
  ElInput, ElSelect, ElOption, ElTable, ElTableColumn, ElAvatar, ElBadge,
  ElTag, ElProgress, ElIcon
} from 'element-plus'
import { ArrowRight, Search } from '@element-plus/icons-vue'
import MemberDetailDialog from './MemberDetailDialog.vue'
import WorkloadBalanceDialog from './WorkloadBalanceDialog.vue'
import { useWorkloadStore } from '@/stores/workload'
import dayjs from 'dayjs'

const workloadStore = useWorkloadStore()

// 响应式数据
const loading = ref(false)
const chartLoading = ref(false)
const selectedWeek = ref(dayjs().startOf('week').toDate())
const chartType = ref('bar')
const searchText = ref('')
const filterType = ref('all')

// 对话框状态
const memberDetailVisible = ref(false)
const balanceDialogVisible = ref(false)
const selectedUserId = ref<number | null>(null)
const selectedUser = ref<any>(null)

// 数据
const teamSummary = ref<any>({})
const members = ref<any[]>([])
const recommendations = ref<any[]>([])

// 计算属性
const filteredMembers = computed(() => {
  let filtered = members.value

  // 搜索过滤
  if (searchText.value) {
    const search = searchText.value.toLowerCase()
    filtered = filtered.filter(member =>
      member.full_name.toLowerCase().includes(search) ||
      member.username.toLowerCase().includes(search)
    )
  }

  // 类型过滤
  if (filterType.value !== 'all') {
    filtered = filtered.filter(member => {
      const utilization = member.utilization
      switch (filterType.value) {
        case 'overload':
          return utilization > 80
        case 'optimal':
          return utilization >= 50 && utilization <= 80
        case 'underload':
          return utilization < 50
        default:
          return true
      }
    })
  }

  return filtered.sort((a, b) => b.utilization - a.utilization)
})

const overloadedCount = computed(() => {
  return members.value.filter(m => m.utilization > 80).length
})

const optimalCount = computed(() => {
  return members.value.filter(m => m.utilization >= 50 && m.utilization <= 80).length
})

const underloadCount = computed(() => {
  return members.value.filter(m => m.utilization < 50).length
})

// 图表配置
const chartOption = ref<EChartsOption>({
  tooltip: {
    trigger: 'axis',
    axisPointer: {
      type: 'shadow'
    }
  },
  legend: {
    data: ['已分配工时', '容量工时']
  },
  grid: {
    left: '3%',
    right: '4%',
    bottom: '3%',
    containLabel: true
  },
  xAxis: {
    type: 'category',
    data: []
  },
  yAxis: {
    type: 'value',
    name: '工时 (h)'
  },
  series: []
})

// 监听图表类型变化
watch(chartType, () => {
  updateChart()
})

// 监听成员数据变化
watch(members, () => {
  updateChart()
}, { deep: true })

// 方法
const refreshData = async () => {
  loading.value = true
  try {
    await Promise.all([
      loadWorkloadOverview(),
      loadTeamSummary(),
      loadRecommendations()
    ])
  } catch (error) {
    ElMessage.error('加载数据失败')
    console.error('加载数据失败:', error)
  } finally {
    loading.value = false
  }
}

const loadWorkloadOverview = async () => {
  try {
    const overview = await workloadStore.fetchWorkloadOverview(
      dayjs(selectedWeek.value).format('YYYY-MM-DD')
    )
    members.value = overview || []
  } catch (error) {
    console.error('加载工作负载概览失败:', error)
  }
}

const loadTeamSummary = async () => {
  try {
    const summary = await workloadStore.fetchTeamSummary(
      dayjs(selectedWeek.value).format('YYYY-MM-DD')
    )
    teamSummary.value = summary || {}
  } catch (error) {
    console.error('加载团队汇总失败:', error)
  }
}

const loadRecommendations = async () => {
  try {
    const recs = await workloadStore.fetchWorkloadRecommendations()
    recommendations.value = recs?.recommendations || []
  } catch (error) {
    console.error('加载负载建议失败:', error)
  }
}

const handleWeekChange = () => {
  refreshData()
}

const updateChart = () => {
  if (!members.value || members.value.length === 0) return

  if (chartType.value === 'bar') {
    updateBarChart()
  } else {
    updateHeatmapChart()
  }
}

const updateBarChart = () => {
  const names = members.value.map(m => m.full_name)
  const assignedHours = members.value.map(m => m.assigned_hours)
  const capacityHours = members.value.map(m => m.capacity_hours)

  chartOption.value = {
    tooltip: {
      trigger: 'axis',
      axisPointer: {
        type: 'shadow'
      }
    },
    legend: {
      data: ['已分配工时', '容量工时']
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      containLabel: true
    },
    xAxis: {
      type: 'category',
      data: names,
      axisLabel: {
        rotate: 45
      }
    },
    yAxis: {
      type: 'value',
      name: '工时 (h)'
    },
    series: [
      {
        name: '已分配工时',
        type: 'bar',
        data: assignedHours,
        itemStyle: {
          color: '#409eff'
        }
      },
      {
        name: '容量工时',
        type: 'bar',
        data: capacityHours,
        itemStyle: {
          color: '#67c23a'
        }
      }
    ]
  }
}

const updateHeatmapChart = () => {
  const names = members.value.map(m => m.full_name)
  const data = members.value.map((m, index) => [
    index,
    0,
    m.utilization
  ])

  chartOption.value = {
    tooltip: {
      position: 'top',
      formatter: (params: any) => {
        const data = params.data
        return `${names[data[0]]}<br/>利用率: ${data[2].toFixed(1)}%`
      }
    },
    grid: {
      height: '50%',
      top: '10%'
    },
    xAxis: {
      type: 'category',
      data: names,
      splitArea: {
        show: true
      },
      axisLabel: {
        rotate: 45
      }
    },
    yAxis: {
      type: 'category',
      data: ['负载率'],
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
      name: '负载率',
      type: 'heatmap',
      data: data,
      label: {
        show: true,
        formatter: (params: any) => params.data[2].toFixed(1) + '%'
      },
      emphasis: {
        itemStyle: {
          shadowBlur: 10,
          shadowColor: 'rgba(0, 0, 0, 0.5)'
        }
      }
    }]
  }
}

const applyFilters = () => {
  // 过滤逻辑已在计算属性中处理
}

const getUtilizationColor = (utilization: number) => {
  if (utilization > 80) return '#f56c6c'
  if (utilization > 60) return '#e6a23c'
  return '#67c23a'
}

const getBalanceClass = (score: number) => {
  if (score >= 80) return 'excellent'
  if (score >= 60) return 'good'
  if (score >= 40) return 'fair'
  return 'poor'
}

const viewMemberDetail = (member: any) => {
  selectedUserId.value = member.user_id
  memberDetailVisible.value = true
}

const handleWorkloadBalance = (member: any) => {
  selectedUser.value = member
  balanceDialogVisible.value = true
}

const handleRecommendation = (recommendation: any) => {
  // 处理建议
  console.log('处理建议:', recommendation)
}

const handleBalanceSuccess = () => {
  balanceDialogVisible.value = false
  refreshData()
  ElMessage.success('负载调整成功')
}

// 生命周期
onMounted(() => {
  refreshData()
})
</script>

<style scoped>
.workload-panel {
  padding: 20px;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.panel-header h2 {
  margin: 0;
  color: #303133;
}

.header-controls {
  display: flex;
  align-items: center;
}

.team-overview {
  margin-bottom: 24px;
}

.overview-card {
  text-align: center;
}

.overview-item {
  padding: 16px;
}

.overview-value {
  font-size: 24px;
  font-weight: bold;
  color: #409eff;
  margin-bottom: 4px;
}

.overview-value.excellent {
  color: #67c23a;
}

.overview-value.good {
  color: #409eff;
}

.overview-value.fair {
  color: #e6a23c;
}

.overview-value.poor {
  color: #f56c6c;
}

.overview-label {
  font-size: 14px;
  color: #909399;
}

.charts-section {
  margin-bottom: 24px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.chart {
  height: 400px;
}

.utilization-stats {
  margin-bottom: 20px;
}

.stat-item {
  display: flex;
  align-items: center;
  margin-bottom: 12px;
}

.stat-indicator {
  width: 12px;
  height: 12px;
  border-radius: 2px;
  margin-right: 8px;
}

.stat-indicator.overload {
  background: #f56c6c;
}

.stat-indicator.optimal {
  background: #67c23a;
}

.stat-indicator.underload {
  background: #409eff;
}

.stat-label {
  flex: 1;
  font-size: 14px;
  color: #606266;
}

.stat-value {
  font-weight: bold;
  color: #303133;
}

.recommendations h4 {
  margin: 16px 0 12px 0;
  font-size: 14px;
  color: #303133;
}

.recommendation-item {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
  padding: 8px;
  background: #f5f7fa;
  border-radius: 4px;
  font-size: 12px;
  color: #606266;
}

.members-section .header-actions {
  display: flex;
  align-items: center;
}

.member-cell {
  display: flex;
  align-items: center;
  gap: 12px;
}

.member-info {
  flex: 1;
}

.member-name {
  font-weight: 500;
  color: #303133;
}

.member-username {
  font-size: 12px;
  color: #909399;
}

.utilization-cell {
  display: flex;
  align-items: center;
  gap: 8px;
}

.utilization-text {
  font-size: 12px;
  color: #606266;
  min-width: 40px;
}

.task-badge {
  display: inline-block;
}
</style>