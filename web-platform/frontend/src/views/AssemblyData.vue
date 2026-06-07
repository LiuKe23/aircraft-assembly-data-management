<template>
  <div>
    <div class="page-head">
      <div>
        <h2>装配数据展示</h2>
        <p>覆盖制孔设备、加工工艺、刀具、工装、工件孔特征等中心端采集数据，传感器过程量以时间波动图展示，结构化参数以表格展示。</p>
      </div>
      <div class="head-actions">
        <button class="btn primary" :disabled="loading" @click="refreshData">
          {{ loading ? '刷新中...' : '刷新数据' }}
        </button>
      </div>
    </div>

    <div class="cards four">
      <IndustrialCard title="采集项覆盖" :value="dashboard.summary?.catalog_items || 0" note="Excel data items" />
      <IndustrialCard title="过程采样" :value="dashboard.summary?.process_samples || 0" note="Sensor samples" />
      <IndustrialCard title="工艺参数" :value="dashboard.summary?.process_parameters || 0" note="Process params" />
      <IndustrialCard title="刀具/工装" :value="toolFixtureCount" note="Tools + fixtures" />
    </div>

    <IndustrialPanel title="采集数据覆盖清单">
      <el-table :data="dashboard.coverage || []" size="small" height="260">
        <el-table-column prop="category" label="数据类别" width="130" />
        <el-table-column prop="subgroup" label="数据分组" width="140" />
        <el-table-column prop="item_count" label="采集项数量" width="110" />
        <el-table-column prop="display_mode" label="展示方式" width="100" />
        <el-table-column prop="storage_table" label="存储表" width="210" />
        <el-table-column prop="items" label="覆盖数据项" min-width="420" show-overflow-tooltip />
      </el-table>
    </IndustrialPanel>

    <div class="chart-grid">
      <IndustrialPanel title="基坐标系与目标位置波动">
        <div ref="coordinateChart" class="sensor-chart"></div>
      </IndustrialPanel>
      <IndustrialPanel title="关节坐标波动">
        <div ref="jointChart" class="sensor-chart"></div>
      </IndustrialPanel>
      <IndustrialPanel title="主轴信息波动">
        <div ref="spindleChart" class="sensor-chart"></div>
      </IndustrialPanel>
      <IndustrialPanel title="压脚信息波动">
        <div ref="footChart" class="sensor-chart"></div>
      </IndustrialPanel>
    </div>

    <IndustrialPanel title="加工工艺参数">
      <el-table :data="dashboard.process_parameters || []" size="small">
        <el-table-column prop="param_id" label="参数ID" width="150" />
        <el-table-column prop="domain_id" label="任务域" width="140" />
        <el-table-column prop="process_id" label="工艺" width="130" />
        <el-table-column prop="tool_id" label="刀具" width="140" />
        <el-table-column prop="nominal_diameter" label="公称孔径" />
        <el-table-column prop="press_force" label="制孔压紧力" />
        <el-table-column prop="countersink_speed" label="锪窝转速" />
        <el-table-column prop="countersink_feed" label="锪窝进给" />
        <el-table-column prop="countersink_depth" label="锪窝深度" />
        <el-table-column prop="oil_enabled" label="喷油" />
        <el-table-column prop="oil_time" label="喷油时间" />
      </el-table>
    </IndustrialPanel>

    <IndustrialPanel title="分层工艺参数">
      <el-table :data="dashboard.layer_parameters || []" size="small">
        <el-table-column prop="param_id" label="参数ID" width="150" />
        <el-table-column prop="layer_no" label="层号" width="80" />
        <el-table-column prop="spindle_speed" label="主轴转速" />
        <el-table-column prop="spindle_feed" label="主轴进给" />
        <el-table-column prop="thickness" label="厚度" />
        <el-table-column prop="material_type" label="材料类型" />
        <el-table-column prop="drill_through_amount" label="钻透量" />
        <el-table-column prop="peck_return_speed" label="啄钻回退速度" />
        <el-table-column prop="peck_feed_amount" label="啄钻进刀量" />
        <el-table-column prop="peck_return_amount" label="啄钻回退量" />
      </el-table>
    </IndustrialPanel>

    <div class="table-grid">
      <IndustrialPanel title="刀具信息">
        <el-table :data="dashboard.tools || []" size="small" height="300">
          <el-table-column prop="tool_id" label="ID" width="130" />
          <el-table-column prop="tool_code" label="编号" width="130" />
          <el-table-column prop="diameter" label="直径" />
          <el-table-column prop="blade_length" label="刃长" />
          <el-table-column prop="tip_distance" label="刀尖距离" />
          <el-table-column prop="life_value" label="寿命" />
          <el-table-column prop="length_threshold_ti" label="钛阈值" />
          <el-table-column prop="length_threshold_composite" label="复材阈值" />
        </el-table>
      </IndustrialPanel>

      <IndustrialPanel title="工装信息">
        <el-table :data="dashboard.fixtures || []" size="small" height="300">
          <el-table-column prop="fixture_id" label="ID" width="80" />
          <el-table-column prop="coordinate" label="坐标" min-width="180" show-overflow-tooltip />
          <el-table-column prop="speed" label="速度" />
          <el-table-column prop="station_reference_points" label="建站基准点" />
          <el-table-column prop="locator_coordinates" label="定位器坐标" min-width="180" show-overflow-tooltip />
          <el-table-column prop="foot_pressure" label="压脚压力" />
          <el-table-column prop="vacuum_pressure" label="吸盘压力" />
        </el-table>
      </IndustrialPanel>
    </div>

    <IndustrialPanel title="工件孔特征">
      <el-table :data="dashboard.holes || []" size="small" height="360">
        <el-table-column prop="hole_id" label="孔ID" min-width="180" />
        <el-table-column prop="domain_id" label="任务域" />
        <el-table-column prop="process_id" label="工艺编号" />
        <el-table-column prop="diameter_mm" label="孔径" />
        <el-table-column prop="x" label="X" />
        <el-table-column prop="y" label="Y" />
        <el-table-column prop="z" label="Z" />
        <el-table-column prop="nx" label="法向X" />
        <el-table-column prop="ny" label="法向Y" />
        <el-table-column prop="nz" label="法向Z" />
        <el-table-column prop="offset_x" label="X偏" />
        <el-table-column prop="offset_y" label="Y偏" />
        <el-table-column prop="offset_z" label="Z偏" />
      </el-table>
    </IndustrialPanel>
  </div>
</template>

<script setup lang="ts">
import * as echarts from 'echarts'
import { ElMessage } from 'element-plus'
import { computed, nextTick, onMounted, onUnmounted, ref } from 'vue'
import { getAssemblyDashboard, refreshAssemblySamples } from '../api/assembly'
import IndustrialCard from '../components/IndustrialCard.vue'
import IndustrialPanel from '../components/IndustrialPanel.vue'

const dashboard = ref<any>({ summary: {}, series: {}, coverage: [] })
const coordinateChart = ref<HTMLDivElement>()
const jointChart = ref<HTMLDivElement>()
const spindleChart = ref<HTMLDivElement>()
const footChart = ref<HTMLDivElement>()
const loading = ref(false)
let charts: echarts.ECharts[] = []

const toolFixtureCount = computed(() => (dashboard.value.tools?.length || 0) + (dashboard.value.fixtures?.length || 0))

async function loadDashboard() {
  if (loading.value) return
  loading.value = true
  try {
    dashboard.value = await getAssemblyDashboard()
    await nextTick()
    renderCharts()
  } catch (error: any) {
    ElMessage.error(error?.message || '装配数据加载失败')
  } finally {
    loading.value = false
  }
}

async function refreshData() {
  if (loading.value) return
  loading.value = true
  try {
    const response = await refreshAssemblySamples()
    dashboard.value = response.dashboard || await getAssemblyDashboard()
    await nextTick()
    renderCharts()
    ElMessage.success(response.message || '装配数据已刷新')
  } catch (error: any) {
    ElMessage.error(error?.message || '装配数据刷新失败')
  } finally {
    loading.value = false
  }
}

function chartOption(title: string, time: string[], series: any[]) {
  return {
    backgroundColor: 'transparent',
    tooltip: { trigger: 'axis' },
    legend: {
      top: 28,
      left: 8,
      right: 8,
      type: 'scroll',
      itemWidth: 14,
      itemHeight: 8,
      itemGap: 12,
      textStyle: { color: '#b8d7ff', fontSize: 11 }
    },
    grid: { top: 92, left: 48, right: 24, bottom: 42 },
    xAxis: { type: 'category', data: time, axisLabel: { color: '#91b6e8', hideOverlap: true }, axisLine: { lineStyle: { color: '#245c9a' } } },
    yAxis: { type: 'value', scale: true, axisLabel: { color: '#91b6e8' }, splitLine: { lineStyle: { color: 'rgba(78, 156, 255, .16)' } } },
    series: (series || []).map((item: any) => ({
      name: item.name,
      type: 'line',
      smooth: true,
      showSymbol: false,
      data: item.data,
      lineStyle: { width: 2 },
      emphasis: { focus: 'series' }
    })),
    title: { text: title, left: 8, top: 4, textStyle: { color: '#d9ecff', fontSize: 13 } }
  }
}

function renderCharts() {
  charts.forEach((chart) => chart.dispose())
  charts = []
  const time = dashboard.value.series?.time || []
  const configs: Array<[HTMLDivElement | undefined, string, any[]]> = [
    [coordinateChart.value, 'X / Y / Z', dashboard.value.series?.coordinate],
    [jointChart.value, 'Rail / A1-A6', dashboard.value.series?.joint],
    [spindleChart.value, 'Speed / Feed / Current / Torque / Power', dashboard.value.series?.spindle],
    [footChart.value, 'Pressure / Extend / Channels', dashboard.value.series?.foot]
  ]
  configs.forEach(([el, title, data]) => {
    if (!el) return
    const chart = echarts.init(el)
    chart.setOption(chartOption(title, time, data || []))
    charts.push(chart)
  })
}

function resizeCharts() {
  charts.forEach((chart) => chart.resize())
}

onMounted(async () => {
  await loadDashboard()
  window.addEventListener('resize', resizeCharts)
})

onUnmounted(() => {
  window.removeEventListener('resize', resizeCharts)
  charts.forEach((chart) => chart.dispose())
})
</script>
