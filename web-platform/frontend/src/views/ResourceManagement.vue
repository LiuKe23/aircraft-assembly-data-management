<template>
  <div>
    <div class="page-head">
      <div>
        <h2>数据资源管理</h2>
        <p>统一查看 MySQL 业务事实、MinIO 文件资源、Outbox 状态和 Neo4j 本体投影。</p>
      </div>
      <div class="head-actions">
        <button class="btn" :disabled="loading" @click="load">{{ loading ? '刷新中...' : '刷新状态' }}</button>
        <button class="btn primary" :disabled="!preflight.ok || executing" @click="openWriteDialog('rebuild')">重建本体实例图</button>
        <button class="btn" :disabled="executing" @click="openWriteDialog('sync')">同步一次 MySQL 事件</button>
        <button class="btn" :disabled="executing" @click="openWriteDialog('status')">演示任务/设备状态同步</button>
      </div>
    </div>

    <IndustrialPanel title="本体投影状态">
      <template #actions>
        <el-select v-model="projectionVersion" size="small" style="width: 180px" @change="loadProjection">
          <el-option
            v-for="item in versions"
            :key="item.version_id"
            :label="`${item.version_id}｜${item.status}`"
            :value="item.version_id"
          />
        </el-select>
      </template>
      <div class="consistency-bar">
        <span class="status-pill ok">活动版本 {{ activeVersion.version_id || '-' }}</span>
        <span :class="['status-pill', preflight.ok ? 'ok' : 'wait']">{{ preflight.ok ? '映射预检通过' : '映射预检失败' }}</span>
        <span>类映射 {{ preflight.class_mapping_count || 0 }}</span>
        <span>关系映射 {{ preflight.relation_mapping_count || 0 }}</span>
        <span>预计节点 {{ preflight.nodes || 0 }}</span>
        <span>预计关系 {{ preflight.edges || 0 }}</span>
        <span>最近运行 {{ projection.status || 'NOT_BUILT' }}</span>
      </div>
      <el-alert
        v-if="!preflight.ok"
        type="warning"
        :closable="false"
        :title="`映射预检发现 ${(preflight.errors || []).length} 个问题，实例图未被修改。`"
        show-icon
      />
      <el-table v-if="preflight.errors?.length" :data="preflight.errors" size="small" style="margin-top: 12px">
        <el-table-column prop="kind" label="类型" width="110" />
        <el-table-column prop="mapping" label="映射" width="180" />
        <el-table-column prop="error" label="错误" />
      </el-table>
      <el-table v-else :data="[projection]" size="small" style="margin-top: 12px" empty-text="尚未执行投影">
        <el-table-column prop="run_id" label="运行ID" min-width="240" />
        <el-table-column prop="status" label="状态" width="120" />
        <el-table-column prop="nodes_loaded" label="节点" width="90" />
        <el-table-column prop="edges_loaded" label="关系" width="90" />
        <el-table-column prop="completed_at" label="完成时间" min-width="190" />
      </el-table>
    </IndustrialPanel>

    <IndustrialPanel title="数据链路一致性">
      <div class="consistency-bar">
        <span :class="['status-pill', consistency.ok ? 'ok' : 'wait']">{{ consistency.ok ? '一致' : '需要检查' }}</span>
        <span>待同步 {{ consistency.mysql?.outbox?.pending || 0 }}</span>
        <span>处理中 {{ consistency.mysql?.outbox?.processing || 0 }}</span>
        <span>失败 {{ consistency.mysql?.outbox?.failed || 0 }}</span>
        <span>死信 {{ consistency.mysql?.outbox?.dead || 0 }}</span>
        <span>重复位置 {{ consistency.mysql?.duplicate_locations?.length || 0 }}</span>
        <span>MinIO 缺失 {{ consistency.minio?.missing?.length || 0 }}</span>
        <span>Neo4j 缺失 {{ consistency.neo4j?.missing_entities?.length || 0 }}</span>
      </div>
      <el-alert
        v-if="consistency.error || consistency.minio?.error || consistency.neo4j?.error"
        type="warning"
        :closable="false"
        :title="consistency.error || consistency.minio?.error || consistency.neo4j?.error"
        show-icon
      />
    </IndustrialPanel>

    <div class="cards four">
      <IndustrialCard title="MySQL 任务记录" :value="summary.mysql?.tasks || 0" note="结构化业务数据" />
      <IndustrialCard title="Neo4j 节点" :value="summary.neo4j?.nodes || 0" note="活动本体版本" />
      <IndustrialCard title="Neo4j 关系" :value="summary.neo4j?.edges || 0" note="语义关联" />
      <IndustrialCard title="MinIO 对象" :value="summary.mysql?.minio_objects || 0" note="MySQL 文件指针" />
    </div>

    <IndustrialPanel title="最近采集批次">
      <el-table :data="ingestBatches" size="small" empty-text="暂无采集批次">
        <el-table-column prop="batch_id" label="批次ID" min-width="220" />
        <el-table-column prop="source" label="来源" width="100" />
        <el-table-column prop="schema_version" label="契约" width="80" />
        <el-table-column prop="status" label="状态" width="110">
          <template #default="{ row }">
            <span :class="['status-pill', ['COMMITTED', 'ACCEPTED'].includes(row.status) ? 'ok' : 'wait']">{{ row.status }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="accepted" label="接收" width="75" />
        <el-table-column prop="minio_written" label="文件" width="75" />
        <el-table-column prop="outbox_events" label="事件" width="75" />
        <el-table-column prop="compensation_status" label="补偿状态" width="150" />
        <el-table-column prop="created_at" label="创建时间" min-width="170" />
      </el-table>
    </IndustrialPanel>

    <div class="grid two">
      <IndustrialPanel title="数据源状态">
        <el-table :data="sourceRows" size="small">
          <el-table-column prop="name" label="数据源" />
          <el-table-column prop="role" label="职责" />
          <el-table-column prop="range" label="资源范围" />
          <el-table-column prop="status" label="状态">
            <template #default="{ row }">
              <span :class="['status-pill', row.status === 'ONLINE' ? 'ok' : 'wait']">{{ row.status }}</span>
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
          <p class="confirm-note">确认后才会执行写操作，失败时页面会保留并显示后端返回的原因。</p>
        </div>
      </div>
      <template #footer>
        <button class="btn" :disabled="executing" @click="writeDialog = false">取消</button>
        <button class="btn primary" :disabled="executing || (writeAction === 'rebuild' && !preflight.ok)" @click="executeWrite">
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
import { getActiveVersion, getMappingPreflight, getVersions } from '../api/ontology'
import {
  getConsistencyCheck,
  getIngestBatches,
  getProjectionStatus,
  getResourceSummary,
  getSyncEvents,
  requestGraphRegenerate,
  requestSyncOnce,
  requestTaskEquipmentSyncDemo
} from '../api/resources'
import { getSystemStatus } from '../api/system'

type WriteAction = 'rebuild' | 'sync' | 'status'

const summary = ref<any>({ mysql: {}, neo4j: {}, files: [] })
const syncEvents = ref<any[]>([])
const consistency = ref<any>({ mysql: { outbox: {} }, minio: {}, neo4j: {} })
const ingestBatches = ref<any[]>([])
const systemStatus = ref<any>({ services: [] })
const versions = ref<any[]>([])
const activeVersion = ref<any>({})
const projectionVersion = ref('')
const preflight = ref<any>({ ok: false, errors: [] })
const projection = ref<any>({ status: 'NOT_BUILT' })
const writeDialog = ref(false)
const writeAction = ref<WriteAction>('rebuild')
const executing = ref(false)
const loading = ref(false)

const serviceStatus = computed(() => Object.fromEntries(
  (systemStatus.value.services || []).map((service: any) => [service.name, service.status])
))

const sourceRows = computed(() => [
  { name: 'MySQL', role: '业务事实主库', range: '产品、任务、工艺、孔特征、设备状态', status: serviceStatus.value.MySQL || 'UNKNOWN' },
  { name: 'Neo4j', role: '本体投影库', range: '本体、映射、实例节点和语义关系', status: serviceStatus.value.Neo4j || 'UNKNOWN' },
  { name: 'MinIO', role: '对象内容主库', range: '图片、工艺文档、数模文件', status: serviceStatus.value.MinIO || 'UNKNOWN' }
])

const writeDialogTitle = computed(() => {
  if (writeAction.value === 'rebuild') return `重建 ${projectionVersion.value} 实例图`
  if (writeAction.value === 'status') return '演示任务/设备状态同步'
  return '同步一次 MySQL 事件'
})

const writeDialogText = computed(() => {
  if (writeAction.value === 'rebuild') {
    return `系统将按 ${projectionVersion.value} 的映射快照原子替换该版本实例图；其他本体版本不受影响。`
  }
  if (writeAction.value === 'status') {
    return '系统将更新一条 MySQL 任务和设备状态，并通过 Outbox 增量投影到当前活动本体版本。'
  }
  return '系统将领取可用的 MySQL Outbox 事件，并写入当前活动本体版本。'
})

async function loadProjection() {
  if (!projectionVersion.value) return
  try {
    const [nextPreflight, nextProjection] = await Promise.all([
      getMappingPreflight(projectionVersion.value),
      getProjectionStatus(projectionVersion.value)
    ])
    preflight.value = nextPreflight
    projection.value = nextProjection
  } catch (error: any) {
    preflight.value = { ok: false, errors: [{ kind: 'system', error: error?.message || String(error) }] }
    projection.value = { status: 'ERROR' }
  }
}

async function load() {
  loading.value = true
  try {
    const [nextSummary, nextEvents, nextConsistency, nextBatches, nextSystem, nextVersions, nextActive] = await Promise.all([
      getResourceSummary(),
      getSyncEvents(),
      getConsistencyCheck(),
      getIngestBatches(),
      getSystemStatus(),
      getVersions(),
      getActiveVersion()
    ])
    summary.value = nextSummary
    syncEvents.value = nextEvents
    consistency.value = nextConsistency
    ingestBatches.value = nextBatches
    systemStatus.value = nextSystem
    versions.value = nextVersions
    activeVersion.value = nextActive
    if (!versions.value.some((item) => item.version_id === projectionVersion.value)) {
      projectionVersion.value = nextActive.version_id || versions.value[0]?.version_id || ''
    }
    await loadProjection()
  } catch (error: any) {
    ElMessage.error(error?.message || String(error))
  } finally {
    loading.value = false
  }
}

function openWriteDialog(action: WriteAction) {
  writeAction.value = action
  writeDialog.value = true
}

function reportWriteResult(result: any, successText: string) {
  if (result?.executed === false || result?.ok === false) {
    ElMessage.error(result.message || result.error || '操作未执行')
    return false
  }
  ElMessage.success(result?.message || successText)
  return true
}

async function executeWrite() {
  if (executing.value) return
  executing.value = true
  try {
    const result = writeAction.value === 'rebuild'
      ? await requestGraphRegenerate(projectionVersion.value, true)
      : writeAction.value === 'status'
        ? await requestTaskEquipmentSyncDemo(true)
        : await requestSyncOnce(true)
    const successText = writeAction.value === 'rebuild'
      ? `已重建实例图：节点 ${result.nodes_loaded || 0}，关系 ${result.edges_loaded || 0}`
      : writeAction.value === 'status'
        ? '已同步任务进度和设备状态'
        : `已同步 ${result.synced || 0} 条 MySQL 事件`
    if (reportWriteResult(result, successText)) {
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
