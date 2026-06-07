<template>
  <div>
    <div class="page-head">
      <div>
        <h2>数据资源管理</h2>
        <p>统一管理 MySQL 结构化业务数据、Neo4j 图谱资源、MinIO 文件资源和中心端同步记录。</p>
      </div>
      <div class="head-actions">
        <button class="btn primary" @click="openWriteDialog('generate')">生成实例图</button>
        <button class="btn" @click="openWriteDialog('sync')">同步一次 MySQL 事件</button>
        <button class="btn" @click="openWriteDialog('status')">演示任务/设备状态同步</button>
      </div>
    </div>

    <div class="cards four">
      <IndustrialCard title="MySQL 任务记录" :value="summary.mysql?.tasks || 0" note="结构化业务数据" />
      <IndustrialCard title="Neo4j 节点" :value="summary.neo4j?.nodes || 0" note="语义图谱资源" />
      <IndustrialCard title="Neo4j 关系" :value="summary.neo4j?.edges || 0" note="对象关联关系" />
      <IndustrialCard title="MinIO 对象" :value="summary.mysql?.minio_objects || 0" note="文件资源指针" />
    </div>

    <div class="grid two">
      <IndustrialPanel title="数据源状态">
        <el-table :data="sourceRows" size="small">
          <el-table-column prop="name" label="数据源" />
          <el-table-column prop="role" label="中心端职责" />
          <el-table-column prop="range" label="资源范围" />
          <el-table-column prop="status" label="状态">
            <template #default="{ row }">
              <span class="status-pill ok">{{ row.status }}</span>
            </template>
          </el-table-column>
        </el-table>
      </IndustrialPanel>

      <IndustrialPanel title="文件资源目录">
        <el-table :data="summary.files || []" size="small" height="260">
          <el-table-column prop="bucket" label="bucket" />
          <el-table-column prop="object_key" label="object_key" />
          <el-table-column prop="content_type" label="类型" />
          <el-table-column prop="size_bytes" label="大小" />
        </el-table>
      </IndustrialPanel>
    </div>

    <IndustrialPanel title="基于本体自动生成实例图过程">
      <div class="process-note">
        点击“生成实例图”后，系统从 <b>ame.holeschedule</b> 抽取下一条未生成来源，
        写入 <b>data_integration_demo</b> 中的产品批次、任务域、任务、孔特征和文件资源绑定等业务表，
        再由 Neo4j 中的本体类、关系和映射规则自动生成实例图。
      </div>

      <el-table :data="generationSteps" size="small" empty-text="尚未执行生成实例图">
        <el-table-column prop="step" label="步骤" width="180" />
        <el-table-column prop="detail" label="运行结果" />
      </el-table>

      <div class="table-caption">ame.holeschedule 来源数据与中心端语义对象映射</div>
      <el-table :data="generationCandidates" size="small" height="220" style="margin-top: 8px">
        <el-table-column prop="source_id" label="来源序号" width="90" />
        <el-table-column prop="source_table" label="来源表" width="150" />
        <el-table-column prop="fixture_id" label="fixtureID" width="100" />
        <el-table-column prop="sortie_code" label="SortieCode" width="120" />
        <el-table-column prop="task_no" label="TaskId" width="90" />
        <el-table-column prop="hole_count" label="孔数量" width="80" />
        <el-table-column label="HoleID 范围" width="150">
          <template #default="{ row }">{{ row.first_hole_id }} - {{ row.last_hole_id }}</template>
        </el-table-column>
        <el-table-column prop="product_id" label="映射为 Product" min-width="130" />
        <el-table-column prop="domain_id" label="映射为 TaskDomain" min-width="150" />
        <el-table-column label="入图状态" width="120">
          <template #default="{ row }">
            <span :class="['status-pill', row.generated_domain_id ? 'ok' : 'wait']">
              {{ row.generated_domain_id ? '已生成' : '待生成' }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="generated_at" label="生成时间" min-width="160" />
      </el-table>
    </IndustrialPanel>

    <IndustrialPanel title="数据同步记录">
      <el-table :data="syncEvents" size="small">
        <el-table-column prop="event_id" label="事件ID" />
        <el-table-column prop="entity_type" label="实体类型" />
        <el-table-column prop="entity_id" label="实体ID" />
        <el-table-column prop="operation" label="操作" />
        <el-table-column prop="sync_status" label="同步状态" />
        <el-table-column prop="latency_ms" label="延迟(ms)" />
      </el-table>
    </IndustrialPanel>

    <el-dialog v-model="writeDialog" :title="writeDialogTitle" width="620px" class="industrial-dialog">
      <div class="confirm-card">
        <div class="confirm-icon">!</div>
        <div>
          <strong>{{ writeDialogTitle }}</strong>
          <p>{{ writeDialogText }}</p>
          <p class="confirm-note">该操作会写入 MySQL 或 Neo4j；前端会向后端发送 confirm=true 后才执行。</p>
        </div>
      </div>
      <template #footer>
        <button class="btn" @click="writeDialog = false">取消</button>
        <button class="btn primary" :disabled="executing" @click="executeWrite">
          {{ executing ? '执行中...' : '确认执行' }}
        </button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ElMessage } from 'element-plus'
import { computed, onMounted, ref } from 'vue'
import IndustrialCard from '../components/IndustrialCard.vue'
import IndustrialPanel from '../components/IndustrialPanel.vue'
import {
  getGraphGenerationCandidates,
  getResourceSummary,
  getSyncEvents,
  requestGraphGenerateInstance,
  requestSyncOnce,
  requestTaskEquipmentSyncDemo
} from '../api/resources'

type WriteAction = 'generate' | 'sync' | 'status'

const summary = ref<any>({ mysql: {}, neo4j: {}, files: [] })
const syncEvents = ref<any[]>([])
const generationCandidates = ref<any[]>([])
const generationSteps = ref<any[]>([])
const writeDialog = ref(false)
const writeAction = ref<WriteAction>('generate')
const executing = ref(false)

const sourceRows = computed(() => [
  { name: 'MySQL', role: '业务主库', range: '产品、任务、任务域、孔特征、设备状态', status: 'ONLINE' },
  { name: 'Neo4j', role: '语义图谱库', range: '本体、映射、实例节点和实例关系', status: 'ONLINE' },
  { name: 'MinIO', role: '对象存储', range: '图片、工艺文档、数模文件', status: 'READY' }
])

const writeDialogTitle = computed(() => {
  if (writeAction.value === 'generate') return '生成实例图'
  if (writeAction.value === 'status') return '演示任务/设备状态同步'
  return '同步一次 MySQL 事件'
})

const writeDialogText = computed(() => {
  if (writeAction.value === 'generate') {
    return '系统将从 ame.holeschedule 选择下一条未生成来源，写入 data_integration_demo 的业务表，再按当前本体和映射规则生成 Neo4j 实例图。'
  }
  if (writeAction.value === 'status') {
    return '系统将先更新 MySQL 中一个任务的进度和一台设备的状态，触发 sync_outbox 事件，然后同步到 Neo4j。'
  }
  return '系统将读取 MySQL sync_outbox 中的待同步事件，并把任务进度、设备状态等变化写入 Neo4j。'
})

async function load() {
  summary.value = await getResourceSummary()
  syncEvents.value = await getSyncEvents()
  generationCandidates.value = await getGraphGenerationCandidates()
}

function openWriteDialog(action: WriteAction) {
  writeAction.value = action
  writeDialog.value = true
}

function reportWriteResult(result: any, successText: string) {
  if (result?.executed === false) {
    ElMessage.error(result.message || result.error || '操作未执行')
    return false
  }
  ElMessage.success(result?.message || successText)
  return true
}

async function executeWrite() {
  executing.value = true
  try {
    const result = writeAction.value === 'generate'
      ? await requestGraphGenerateInstance(true)
      : writeAction.value === 'status'
        ? await requestTaskEquipmentSyncDemo(true)
        : await requestSyncOnce(true)
    const successText = writeAction.value === 'generate'
      ? `已生成实例图：节点 ${result.nodes_loaded || 0}，关系 ${result.edges_loaded || 0}`
      : writeAction.value === 'status'
        ? result.message || '已同步任务进度和设备状态'
        : `已同步 ${result.synced || 0} 条 MySQL 事件`
    const ok = reportWriteResult(result, successText)
    if (ok) {
      if (writeAction.value === 'generate') {
        generationSteps.value = result.steps || []
      }
      writeDialog.value = false
      await load()
    }
  } catch (error: any) {
    ElMessage.error(error?.message || String(error))
  } finally {
    executing.value = false
  }
}

onMounted(load)
</script>
