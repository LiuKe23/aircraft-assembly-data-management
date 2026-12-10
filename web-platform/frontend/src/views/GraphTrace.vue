<template>
  <div>
    <div class="page-head">
      <div>
        <h2>图谱查询与追溯分析</h2>
        <p>基于 Neo4j 实现跨产品、任务域、孔、设备、工艺和文件资源的关联查询与追溯分析。</p>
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
          <el-select v-model="query.nodeId" filterable placeholder="选择产品 / 任务域 / 任务 / 设备 / 文件">
            <el-option
              v-for="item in graphOptions"
              :key="item.node_id"
              :label="optionLabel(item)"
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
            <tr><th>类型</th><td>{{ displayNodeType }}</td></tr>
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

    <IndustrialPanel title="产品 / 零件中心追溯">
      <div class="query-row">
        <el-select v-model="productId" filterable allow-create default-first-option clearable placeholder="选择或输入 product_id" @change="loadProductTrace">
          <el-option
            v-for="item in products"
            :key="item.product_id"
            :label="`${item.label || item.product_id} · ${item.product_id}`"
            :value="item.product_id"
          />
        </el-select>
        <button class="btn" :disabled="productLoading || !productId" @click="loadProductTrace">
          {{ productLoading ? '查询中...' : '查询产品' }}
        </button>
        <span class="muted">本体版本：{{ productTrace.version_id || '-' }}</span>
      </div>
      <el-alert v-if="productError" type="error" :title="productError" :closable="false" show-icon />
      <div v-else-if="productId && productTrace.product" class="trace-product-result">
        <div class="cards four">
          <IndustrialCard title="产品编号" :value="productTrace.product.node_id || productId" note="product_id" />
          <IndustrialCard title="任务数量" :value="productTrace.tasks?.length || 0" note="Task" />
          <IndustrialCard title="任务域数量" :value="productTrace.domains?.length || 0" note="TaskDomain" />
          <IndustrialCard title="附件数量" :value="productTrace.attachments?.length || 0" note="MinIO pointer" />
        </div>
        <el-table :data="productTrace.tasks || []" size="small" style="margin-bottom: 14px">
          <el-table-column prop="node_id" label="任务ID" />
          <el-table-column prop="label" label="任务名称" />
          <el-table-column prop="status" label="状态" />
          <el-table-column prop="progress" label="进度" />
        </el-table>
        <el-table :data="productTrace.domains || []" size="small" style="margin-bottom: 14px">
          <el-table-column prop="node_id" label="任务域" />
          <el-table-column prop="label" label="名称" />
          <el-table-column prop="domain_code" label="编码" />
          <el-table-column prop="hole_count" label="孔数量" />
        </el-table>
        <el-table :data="productTrace.holes || []" size="small" style="margin-bottom: 14px">
          <el-table-column prop="node_id" label="孔特征" />
          <el-table-column prop="diameter_mm" label="孔径" />
          <el-table-column prop="x" label="X" />
          <el-table-column prop="y" label="Y" />
          <el-table-column prop="z" label="Z" />
        </el-table>
        <el-table :data="productTrace.process_parameters || []" size="small" style="margin-bottom: 14px">
          <el-table-column prop="param_id" label="参数ID" />
          <el-table-column prop="domain_id" label="任务域" />
          <el-table-column prop="process_id" label="工艺" />
          <el-table-column prop="tool_id" label="刀具" />
          <el-table-column prop="nominal_diameter" label="公称孔径" />
          <el-table-column prop="press_force" label="压紧力" />
          <el-table-column prop="countersink_speed" label="锪窝转速" />
        </el-table>
        <el-table :data="productTrace.latest_samples || []" size="small" style="margin-bottom: 14px">
          <el-table-column prop="domain_id" label="任务域" />
          <el-table-column prop="equipment_id" label="设备" />
          <el-table-column prop="sample_time" label="最新采样时间" />
          <el-table-column prop="spindle_speed" label="主轴转速" />
          <el-table-column prop="feed_speed" label="进给速度" />
          <el-table-column prop="temperature" label="温度" />
        </el-table>
        <el-table :data="productTrace.attachments || []" size="small">
          <el-table-column prop="node_id" label="文件对象" />
          <el-table-column prop="file_usage" label="用途" />
          <el-table-column prop="bucket" label="Bucket" />
          <el-table-column prop="object_key" label="MinIO 对象键" show-overflow-tooltip />
          <el-table-column prop="content_type" label="类型" />
        </el-table>
      </div>
      <el-empty v-else description="请选择一个产品或零件编号" />
    </IndustrialPanel>

    <IndustrialPanel title="任务域追溯示例">
      <div class="query-row">
        <el-select v-model="taskId" filterable @change="loadTrace">
          <el-option v-for="item in tasks" :key="item.task_id" :label="optionLabel(item)" :value="item.task_id" />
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
            <button v-if="row.image_id" class="btn tiny" @click="openImage(row)">查看图片</button>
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
import { getProductTrace, getTaskTrace, getTraceProducts, getTraceTasks, traceImageUrl } from '../api/trace'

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
const products = ref<any[]>([])
const productId = ref('')
const productTrace = ref<any>({})
const productLoading = ref(false)
const productError = ref('')
const imageDialog = ref(false)
const imagePreview = ref<any>({})

const attachmentChildLabels = ['DigitalModel', 'ProcessDocument', 'Image', 'OntologyFile']

function looksGarbled(value: string) {
  return /\?\?|Ã|Â|ä|å|æ|ç|è|é|툽|늴|�|[\u0080-\u00ff]/.test(value)
}

function optionLabel(item: any) {
  const text = String(item?.label || item?.name || '').trim()
  if (text && !looksGarbled(text)) return text
  const id = String(item?.node_id || item?.task_id || item?.product_id || '').trim()
  if (id.startsWith('DOMAIN-')) return `Task Domain ${id.replace('DOMAIN-', '')}`
  if (id.startsWith('TASK-')) return id
  if (/^[0-9A-Z]+$/.test(id)) return `Batch ${id}`
  return id || '-'
}

const traceRows = computed(() => {
  const c = trace.value.context || {}
  return [
    { relation: 'Task operatesOn Product', source: c.task_id, target: c.product_id },
    { relation: 'TaskDomain belongsTo Task', source: c.task_domain_id, target: c.task_id },
    { relation: 'TaskDomain allocatedTo Equipment', source: c.task_domain_id, target: c.equipment_id },
    { relation: 'TaskDomain requiresProcess Process', source: c.task_domain_id, target: c.process_id },
    { relation: 'TaskDomain contains HoleFeature', source: c.task_domain_id, target: '孔特征列表' },
    { relation: 'TaskDomain hasAttachment ProcessDocument', source: c.task_domain_id, target: c.doc_id },
    { relation: 'Product hasAttachment DigitalModel', source: c.product_id, target: c.model_id }
  ]
})

const displayNodeType = computed(() => {
  const className = selectedNode.value?.class || selectedNodeLabels.value.find((item) => item !== 'DemoEntity')
  if (!className) return '-'
  if (selectedNodeLabels.value.includes('Attachment') && attachmentChildLabels.includes(className)) {
    return `${className}（继承自 Attachment）`
  }
  return className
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
    ProcessParameter: [
      ['nominal_diameter', '名义孔径'],
      ['press_force', '压脚压力'],
      ['countersink_speed', '锪窝转速'],
      ['countersink_feed', '锪窝进给'],
      ['tool_id', '刀具编号']
    ],
    ProcessPrameter: [
      ['nominal_diameter', '名义孔径'],
      ['press_force', '压脚压力'],
      ['countersink_speed', '锪窝转速'],
      ['countersink_feed', '锪窝进给'],
      ['tool_id', '刀具编号']
    ],
    Equipment: [
      ['status', '设备状态'],
      ['capability', '设备能力'],
      ['updated_at', '更新时间']
    ],
    HoleFeature: [
      ['hole_id', '孔编号'],
      ['diameter_mm', '孔径'],
      ['x', 'X'],
      ['y', 'Y'],
      ['z', 'Z']
    ],
    ProcessDocument: fileRows('工艺文档路径'),
    Image: fileRows('图片路径'),
    DigitalModel: fileRows('数模路径'),
    OntologyFile: fileRows('本体文件路径'),
    Attachment: fileRows('文件路径')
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

function fileRows(pathLabel: string): Array<[string, string]> {
  return [
    ['file_usage', '文件用途'],
    ['bucket', '存储桶'],
    ['object_key', pathLabel],
    ['content_type', '文件类型'],
    ['size_bytes', '文件大小']
  ]
}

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

async function loadProductTrace() {
  if (!productId.value) {
    productTrace.value = {}
    return
  }
  productLoading.value = true
  productError.value = ''
  try {
    productTrace.value = await getProductTrace(productId.value)
  } catch (error: any) {
    productTrace.value = {}
    productError.value = error?.message || '产品追溯查询失败'
  } finally {
    productLoading.value = false
  }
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
  const productResult = await getTraceProducts()
  products.value = productResult.items || []
  productId.value = products.value[0]?.product_id || ''
  await loadProductTrace()
})
</script>
