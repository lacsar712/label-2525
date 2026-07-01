<template>
  <div class="dashboard-container">
    <el-row :gutter="20">
      <el-col :xs="24" :sm="12" :md="6" class="mb-20">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-content">
            <div class="stat-icon bg-blue">
              <el-icon><Goods /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-title">商品总数</div>
              <div class="stat-value">{{ stats.overview.product_count }}</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :md="6" class="mb-20">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-content">
            <div class="stat-icon bg-green">
              <el-icon><Box /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-title">库存总量</div>
              <div class="stat-value">{{ stats.overview.total_inventory }}</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :md="6" class="mb-20">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-content">
            <div class="stat-icon bg-orange">
              <el-icon><Download /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-title">今日入库单</div>
              <div class="stat-value">{{ stats.overview.today_inbound }}</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :md="6" class="mb-20">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-content">
            <div class="stat-icon bg-purple">
              <el-icon><Upload /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-title">今日出库单</div>
              <div class="stat-value">{{ stats.overview.today_outbound }}</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>
    
    <el-row :gutter="20">
      <el-col :xs="24" :lg="16" class="mb-20">
        <el-card shadow="hover" header="近期出入库趋势" class="chart-card">
          <div ref="chartRef" style="height: 350px;"></div>
        </el-card>
      </el-col>
      <el-col :xs="24" :lg="8" class="mb-20">
        <el-card shadow="hover" header="库存预警" class="warning-card">
          <div class="warning-list">
            <div class="warning-item" v-if="stats.warnings.low_stock > 0">
              <div class="warning-icon low">
                <el-icon><Warning /></el-icon>
              </div>
              <div class="warning-info">
                <h4>低库存预警</h4>
                <p>有 {{ stats.warnings.low_stock }} 种商品库存不足</p>
              </div>
              <el-button type="primary" link @click="$router.push('/inventory?warning=low')">查看</el-button>
            </div>
             <div class="warning-item" v-if="stats.warnings.high_stock > 0">
              <div class="warning-icon high">
                <el-icon><Warning /></el-icon>
              </div>
              <div class="warning-info">
                <h4>高库存预警</h4>
                <p>有 {{ stats.warnings.high_stock }} 种商品库存积压</p>
              </div>
              <el-button type="primary" link @click="$router.push('/inventory?warning=high')">查看</el-button>
            </div>
            
            <div v-if="stats.warnings.low_stock === 0 && stats.warnings.high_stock === 0" class="empty-warning">
              <el-empty description="暂无库存预警" :image-size="100" />
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount, reactive, nextTick } from 'vue'
import request from '@/utils/request'
import * as echarts from 'echarts'

const chartRef = ref(null)
let chartInstance = null
let resizeHandler = null
const stats = reactive({
  overview: {
    product_count: 0,
    total_inventory: 0,
    today_inbound: 0,
    today_outbound: 0
  },
  warnings: {
    low_stock: 0,
    high_stock: 0
  },
  trend: {
    dates: [],
    inbound: [],
    outbound: []
  }
})

const fetchStats = async () => {
  try {
    const res = await request.get('/dashboard/stats')
    const data = res.data
    stats.overview = data.overview
    stats.warnings = data.warnings
    stats.trend = data.trend
    
    initChart()
  } catch (error) {
    console.error(error)
  }
}

const initChart = () => {
  if (!chartRef.value) return
  
  if (chartInstance) {
    chartInstance.dispose()
  }
  const chart = echarts.init(chartRef.value)
  chartInstance = chart
  const option = {
    tooltip: {
      trigger: 'axis'
    },
    legend: {
      data: ['入库单', '出库单']
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      containLabel: true
    },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: stats.trend.dates
    },
    yAxis: {
      type: 'value'
    },
    series: [
      {
        name: '入库单',
        type: 'line',
        smooth: true,
        data: stats.trend.inbound,
        itemStyle: { color: '#67C23A' },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(103, 194, 58, 0.3)' },
            { offset: 1, color: 'rgba(103, 194, 58, 0.1)' }
          ])
        }
      },
      {
        name: '出库单',
        type: 'line',
        smooth: true,
        data: stats.trend.outbound,
        itemStyle: { color: '#409EFF' },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(64, 158, 255, 0.3)' },
            { offset: 1, color: 'rgba(64, 158, 255, 0.1)' }
          ])
        }
      }
    ]
  }
  chart.setOption(option)
  
  resizeHandler = () => {
    chart.resize()
  }
  window.addEventListener('resize', resizeHandler)
}

onMounted(() => {
  fetchStats()
})

onBeforeUnmount(() => {
  if (resizeHandler) {
    window.removeEventListener('resize', resizeHandler)
    resizeHandler = null
  }
  if (chartInstance) {
    chartInstance.dispose()
    chartInstance = null
  }
})
</script>

<style scoped lang="scss">
.stat-card {
  .stat-content {
    display: flex;
    align-items: center;
    
    .stat-icon {
      width: 60px;
      height: 60px;
      border-radius: 50%;
      display: flex;
      justify-content: center;
      align-items: center;
      margin-right: 20px;
      color: #fff;
      font-size: 24px;
      
      &.bg-blue { background-color: #409EFF; }
      &.bg-green { background-color: #67C23A; }
      &.bg-orange { background-color: #E6A23C; }
      &.bg-purple { background-color: #909399; }
    }
    
    .stat-info {
      .stat-title {
        color: #909399;
        font-size: 14px;
        margin-bottom: 5px;
      }
      .stat-value {
        font-size: 24px;
        font-weight: bold;
        color: #303133;
      }
    }
  }
}

.warning-list {
  .warning-item {
    display: flex;
    align-items: center;
    padding: 15px 0;
    border-bottom: 1px solid #f0f2f5;
    
    &:last-child {
      border-bottom: none;
    }
    
    .warning-icon {
      margin-right: 15px;
      font-size: 20px;
      
      &.low { color: #F56C6C; }
      &.high { color: #E6A23C; }
    }
    
    .warning-info {
      flex: 1;
      
      h4 {
        margin: 0 0 5px;
        font-size: 14px;
      }
      
      p {
        margin: 0;
        font-size: 12px;
        color: #909399;
      }
    }
  }
}
</style>
