<template>
  <div>
    <div class="page-head">
      <div>
        <h2>图谱查询与追溯分析</h2>
        <p>基于 Neo4j 实现跨产品批次、任务域、孔、任务、设备和文件资源的数据关联查询。</p>
      </div>
      <div class="head-actions">
        <button class="btn primary" @click="loadGraph">查询图谱</button>
        <button class="btn" @click="resetFilters">重置筛选</button>
      </div>
    </div>

    <IndustrialPanel title="筛选显示">
      <div class="filter-grid">
        <div class="filter-item wide">
          <label>查询对象</label>
          <el-select v-model="query.nodeId" filterable placeholder="选择产品批次 / 任务域 / 任务 / 设备 / 文件">
            <el-option
              v-for="item in graphOptions"
              :key="item.node_id"
              :label="`${item.label} / ${item.node_id}`"
              :value="item.node_id"
            />
          </el-select>
        </div>
        <div class="filter-item">
          <label>查询深度</label>
          <el-select v-model="query.depth">
            <el-option :value="1" label="1跳" />
            <el-option :value="2" label="2跳" />
            <el-option :value="3" label="3跳" />
          </el-select>
        </div>
        <div class="filter-item">
          <label>查询上限</label>
          <el-input-number v-model="query.limit" :min="20" :max="200" :step="20" />
        </div>
        <div class="filter-item wide">
          <label>显示类</label>
          <el-select v-model="selectedLabels" multiple collapse-tags collapse-tags-tooltip filterable placeholder="选择要显示的本体类">
            <el-option v-for="item in labelOptions" :key="item" :label="item" :value="item" />
          </el-select>
        </div>
        <div class="filter-item wide">
          <label>显示关系</label>
          <el-select v-model="selectedRelations" multiple collapse-tags collapse-tags-tooltip filterable placeholder="选择要显示的关系类型">
            <el-option v-for="item in relationOptions" :key="item" :label="item" :value="item" />
          </el-select>
        </div>
        <div class="filter-actions">
          <button class="btn primary" @click="loadGraph">按筛选显示</button>
        </div>
      </div>
    </IndustrialPanel>

    <div class="graph-analysis-layout">
      <IndustrialPanel title="Neo4j 图谱查询结果">
        <div class="graph-meta">
          <span>节点：{{ graph.nodes?.length || 0 }}</span>
          <span>关系：{{ graph.edges?.length || 0 }}</span>
          <span>当前对象：{{ query.nodeId }}</span>
        </div>
        <GraphViewer :nodes="graph.nodes" :edges="graph.edges" @node-click="selectNode" />
      </IndustrialPanel>

      <IndustrialPanel title="节点详情">
        <table class="detail-table">
          <tbody>
            <tr><th>节点ID</th><td>{{ selectedNode?.id || selectedProps.node_id || '-' }}</td></tr>
            <tr><th>名称</th><td>{{ selectedNode?.label || selectedProps.label || '-' }}</td></tr>
            <tr><th>类型</th><td>{{ selectedNode?.class || selectedNodeLabels.join(', ') || '-' }}</td></tr>
            <tr v-for="item in detailRows" :key="item.key">
              <th>{{ item.label }}</th>
              <td>{{ item.value }}</td>
            </tr>
          </tbody>
        </table>
        <div class="relation-list">
          <div class="relation-title">一跳关系</div>
          <div v-for="item in nodeRelations" :key="`${item.relation}-${item.source}-${item.target}-${item.other_node}`" class="relation-row">
            <span>{{ item.source }}</span>
            <b>{{ item.relation }}</b>
            <span>{{ item.target }}</span>
          </div>
        </div>
      </IndustrialPanel>
    </div>

    <IndustrialPanel title="任务域追溯示例">
      <div class="query-row">
        <el-select v-model="taskId" filterable @change="loadTrace">
          <el-option v-for="item in tasks" :key="item.task_id" :label="`${item.label || item.task_id} / ${item.task_id}`" :value="item.task_id" />
        </el-select>
        <button class="btn" @click="loadTrace">查询追溯</button>
      </div>
      <div class="cards four">
        <IndustrialCard title="任务进度" :value="`${trace.context?.progress || 0}%`" note="Task progress" />
        <IndustrialCard title="任务状态" :value="trace.context?.task_status || '-'" note="Task status" />
        <IndustrialCard title="设备状态" :value="trace.context?.equipment_status || '-'" note="Equipment status" />
        <IndustrialCard title="孔数量" :value="trace.context?.hole_count || trace.holes?.length || 0" note="Hole features" />
      </div>
      <el-table :data="traceRows" size="small" style="margin-bottom: 14px">
        <el-table-column prop="relation" label="关系链" />
        <el-table-column prop="source" label="source" />
        <el-table-column prop="target" label="target" />
      </el-table>

      <el-table :data="trace.holes || []" size="small">
        <el-table-column prop="hole_id" label="孔ID" />
        <el-table-column prop="label" label="名称" />
        <el-table-column prop="diameter_mm" label="孔径" />
        <el-table-column prop="x" label="X" />
        <el-table-column prop="y" label="Y" />
        <el-table-column prop="z" label="Z" />
        <el-table-column label="图片对象">
          <template #default="{ row }">
            <button
              v-if="row.image_id"
              class="btn tiny"
              @click="openImage(row)"
            >
              查看图片
            </button>
            <span v-else>-</span>
          </template>
        </el-table-column>
      </el-table>
    </IndustrialPanel>

    <el-dialog v-model="imageDialog" title="孔位图片预览" width="760px" class="industrial-dialog">
      <div class="image-preview-meta">
        <span>{{ imagePreview.hole_id }}</span>
        <span>{{ imagePreview.image_object_key }}</span>
      </div>
      <img v-if="imagePreview.url" class="trace-image-preview" :src="imagePreview.url" alt="孔位图片" />
      <template #footer>
        <button class="btn" @click="imageDialog = false">关闭</button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import GraphViewer from '../components/GraphViewer.vue'
import IndustrialCard from '../components/IndustrialCard.vue'
import IndustrialPanel from '../components/IndustrialPanel.vue'
import { getGraphLabels, getGraphOptions, getGraphRelations, getNodeDetail, queryGraph } from '../api/graph'
import { getTaskTrace, getTraceTasks, traceImageUrl } from '../api/trace'

const query = ref({ nodeId: '', depth: 2, limit: 80 })
const graph = ref<any>({ nodes: [], edges: [] })
const graphOptions = ref<any[]>([])
const labelOptions = ref<string[]>([])
const relationOptions = ref<string[]>([])
const selectedLabels = ref<string[]>([])
const selectedRelations = ref<string[]>([])
const selectedNode = ref<any>()
const selectedProps = ref<any>({})
const selectedNodeLabels = ref<string[]>([])
const nodeRelations = ref<any[]>([])
const tasks = ref<any[]>([])
const taskId = ref('')
const trace = ref<any>({ context: {}, holes: [] })
const imageDialog = ref(false)
const imagePreview = ref<any>({})

const traceRows = computed(() => {
  const c = trace.value.context || {}
  return [
    { relation: 'Task operatesOn Product', source: c.task_id, target: c.product_id },
    { relation: 'TaskDomain belongsTo Task', source: c.task_domain_id, target: c.task_id },
    { relation: 'TaskDomain allocatedTo Equipment', source: c.task_domain_id, target: c.equipment_id },
    { relation: 'TaskDomain requiresProcess Process', source: c.task_domain_id, target: c.process_id },
    { relation: 'TaskDomain contains HoleFeature', source: c.task_domain_id, target: '孔特征列表' },
    { relation: 'TaskDomain hasAttachment ProcessDocument', source: c.task_domain_id, target: c.doc_id },
    { relation: 'Product hasModel DigitalModel', source: c.product_id, target: c.model_id }
  ]
})

const detailRows = computed(() => {
  const p = selectedProps.value || {}
  const className = selectedNode.value?.class || selectedNodeLabels.value.find((item) => item !== 'DemoEntity')
  const groups: Record<string, Array<[string, string]>> = {
    Product: [
      ['product_batch', '产品批次'],
      ['fixture_id', '工装号'],
      ['material_profile', '材料/装配属性'],
      ['generated_at', '生成时间']
    ],
    Task: [
      ['progress', '任务进度'],
      ['status', '任务状态'],
      ['updated_at', '更新时间']
    ],
    TaskDomain: [
      ['domain_code', '任务域编码'],
      ['hole_count', '孔数量']
    ],
    ProcessPrameter: [
      ['drill_mode', '制孔模式'],
      ['diameter_mm', '孔径'],
      ['spindle_speed', '主轴转速'],
      ['feed_speed', '进给速度'],
      ['foot_pressure', '压脚压力'],
      ['fasten_type', '紧固件类型'],
      ['rivet_thickness', '铆钉厚度'],
      ['oil_injection', '油雾量']
    ],
    Equipment: [
      ['status', '设备状态'],
      ['capability', '设备能力'],
      ['updated_at', '更新时间']
    ],
    HoleFeature: [
      ['source_hole_id', '来源孔号'],
      ['diameter_mm', '孔径'],
      ['x', 'X'],
      ['y', 'Y'],
      ['z', 'Z']
    ],
    ProcessDocument: [
      ['bucket', '存储桶'],
      ['object_key', '文件路径'],
      ['content_type', '文件类型'],
      ['size_bytes', '文件大小']
    ],
    Image: [
      ['bucket', '存储桶'],
      ['object_key', '图片路径'],
      ['content_type', '文件类型'],
      ['size_bytes', '文件大小']
    ],
    DigitalModel: [
      ['bucket', '存储桶'],
      ['object_key', '数模路径'],
      ['content_type', '文件类型'],
      ['size_bytes', '文件大小']
    ]
  }
  const selected = groups[className] || [
    ['status', '状态'],
    ['progress', '进度'],
    ['bucket', '存储桶'],
    ['object_key', '对象路径']
  ]
  return selected
    .map(([key, label]) => ({ key, label, value: p[key] }))
    .filter((item) => item.value !== undefined && item.value !== null && item.value !== '')
})

async function selectNode(node: any) {
  selectedNode.value = node
  const detail = await getNodeDetail(node.id)
  selectedProps.value = detail.props || {}
  selectedNodeLabels.value = detail.labels || []
  nodeRelations.value = (detail.relations || []).filter((item: any) => item.relation)
}

async function loadGraph() {
  graph.value = await queryGraph({
    nodeId: query.value.nodeId,
    depth: query.value.depth,
    limit: query.value.limit,
    labels: selectedLabels.value,
    relations: selectedRelations.value
  })
  if (graph.value.nodes?.[0]) await selectNode(graph.value.nodes[0])
}

function resetFilters() {
  selectedLabels.value = [...labelOptions.value]
  selectedRelations.value = [...relationOptions.value]
  query.value.depth = 2
  query.value.limit = 80
  loadGraph()
}

async function loadTrace() {
  if (!taskId.value) return
  trace.value = await getTaskTrace(taskId.value)
}

function openImage(row: any) {
  imagePreview.value = {
    ...row,
    url: traceImageUrl(row.image_id)
  }
  imageDialog.value = true
}

onMounted(async () => {
  ;[graphOptions.value, labelOptions.value, relationOptions.value] = await Promise.all([
    getGraphOptions(),
    getGraphLabels(),
    getGraphRelations()
  ])
  selectedLabels.value = [...labelOptions.value]
  selectedRelations.value = [...relationOptions.value]
  const preferred = graphOptions.value.find((item) => item.class === 'Product') || graphOptions.value[0]
  if (preferred) query.value.nodeId = preferred.node_id
  await loadGraph()
  tasks.value = await getTraceTasks()
  taskId.value = tasks.value.find((item) => item.task_id?.startsWith('TASK-SRC-'))?.task_id || tasks.value[0]?.task_id || ''
  await loadTrace()
})
</script>
