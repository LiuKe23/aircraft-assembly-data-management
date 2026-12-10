<template>
  <div class="planning-page">
    <div class="page-head">
      <div>
        <h2>规划数据工作台</h2>
        <p>围绕装配对象查看工艺操作、工程版本、来源事实和资源状态，并冻结方案采用的数据依据。</p>
      </div>
      <div class="head-actions">
        <el-button :loading="loading" @click="loadObjects">刷新</el-button>
      </div>
    </div>

    <div v-if="pageError" class="planning-alert error">{{ pageError }}</div>
    <div class="planning-layout">
      <section class="planning-rail">
        <div class="section-heading">
          <h3>装配对象</h3>
          <span>{{ objects.length }} 项</span>
        </div>
        <el-input v-model="productFilter" placeholder="按产品编号筛选" clearable @keyup.enter="loadObjects" />
        <div class="rail-actions"><el-button size="small" :loading="loading" @click="loadObjects">查询</el-button></div>
        <div v-if="loading" class="planning-empty">正在读取对象...</div>
        <el-table
          v-else
          :data="objectTree"
          row-key="object_id"
          :tree-props="{ children: 'children' }"
          highlight-current-row
          size="small"
          @row-click="selectObject"
        >
          <el-table-column prop="object_name" label="对象" min-width="150" show-overflow-tooltip />
          <el-table-column prop="object_type" label="类型" width="118" />
          <el-table-column label="操作" width="72">
            <template #default="{ row }"><el-button link type="primary" @click.stop="selectObject(row)">打开</el-button></template>
          </el-table-column>
        </el-table>
        <div v-if="!loading && !objects.length" class="planning-empty">没有匹配的装配对象</div>
      </section>

      <section class="planning-content">
        <div v-if="!selectedObject" class="planning-empty large">选择一个装配对象查看规划数据</div>
        <template v-else>
          <div class="object-banner">
            <div>
              <div class="eyebrow">{{ selectedObject.object_type }} · {{ selectedObject.product_id }}</div>
              <h3>{{ selectedObject.object_name }}</h3>
              <p>{{ selectedObject.object_code }} <span v-if="selectedObject.parent_object_id">· 父对象 {{ selectedObject.parent_object_id }}</span></p>
            </div>
            <el-button :loading="provenanceLoading" @click="showProvenance">来源记录</el-button>
          </div>

          <div v-if="contextError" class="planning-alert error">{{ contextError }}</div>
          <div v-if="contextLoading" class="planning-empty">正在读取对象关联数据...</div>

          <template v-else-if="context">
            <section class="planning-section">
              <div class="section-heading"><h3>工艺操作与资源</h3><span>{{ context.operations?.length || 0 }} 项操作</span></div>
              <el-table :data="context.operations || []" size="small" row-key="operation_id">
                <el-table-column label="采用" width="64">
                  <template #default="{ row }"><el-checkbox v-model="selectedOperations" :value="row.operation_id" /></template>
                </el-table-column>
                <el-table-column prop="sequence_no" label="顺序" width="72" />
                <el-table-column prop="operation_name" label="操作" min-width="170" />
                <el-table-column prop="operation_type" label="类型" width="120" />
                <el-table-column prop="target_object_id" label="作用对象" min-width="150" />
                <el-table-column prop="target_role" label="对象角色" width="120" />
              </el-table>
              <div class="resource-grid">
                <div>
                  <div class="subheading">设备能力</div>
                  <div v-for="item in context.resource_capabilities || []" :key="item.capability_id" class="data-row">
                    <strong>{{ item.equipment_name }} · {{ item.capability_type }}</strong>
                    <span>版本 {{ item.version_code }} · {{ formatJson(item.values_json) }}</span>
                  </div>
                  <div v-if="!context.resource_capabilities?.length" class="muted-line">该对象尚未关联设备能力</div>
                </div>
                <div>
                  <div class="subheading">可用状态</div>
                  <div v-for="item in context.resource_status || []" :key="item.snapshot_id" class="data-row status-row">
                    <el-checkbox v-model="selectedResources" :value="item.snapshot_id" :disabled="item.fetch_status !== 'SUCCESS' || isStale(item)" />
                    <strong>{{ item.equipment_id }} · {{ item.status || item.fetch_status }}</strong>
                    <span>{{ formatTime(item.observed_at) }} · {{ isStale(item) ? '已过期' : item.fetch_status }}</span>
                  </div>
                  <div class="resource-refresh">
                    <el-select v-model="equipmentToRefresh" placeholder="选择设备刷新状态" clearable>
                      <el-option v-for="item in equipmentOptions" :key="item.equipment_id" :label="`${item.equipment_name} (${item.equipment_id})`" :value="item.equipment_id" />
                    </el-select>
                    <el-button type="primary" :loading="refreshing" :disabled="!equipmentToRefresh" @click="refreshResource">{{ refreshing ? '正在获取...' : '刷新状态' }}</el-button>
                  </div>
                  <div v-if="resourceError" class="inline-error">{{ resourceError }}</div>
                </div>
              </div>
            </section>

            <section class="planning-section">
              <div class="section-heading"><h3>工程文件与参数版本</h3><span>{{ (context.assets?.length || 0) + (context.parameter_sets?.length || 0) }} 项</span></div>
              <el-table :data="context.assets || []" size="small" row-key="asset_version_id">
                <el-table-column label="采用" width="64">
                  <template #default="{ row }"><el-checkbox v-model="selectedAssets" :value="row.asset_version_id" /></template>
                </el-table-column>
                <el-table-column prop="asset_name" label="工程资料" min-width="210" />
                <el-table-column prop="version_code" label="版本" width="100" />
                <el-table-column prop="asset_type" label="类别" width="150" />
                <el-table-column prop="object_key" label="MinIO 对象" min-width="260" show-overflow-tooltip />
                <el-table-column prop="sha256" label="SHA-256" min-width="200" show-overflow-tooltip />
              </el-table>
              <div class="parameter-list">
                <div v-for="item in context.parameter_sets || []" :key="item.parameter_set_id" class="parameter-row">
                  <el-checkbox v-model="selectedParameters" :value="item.parameter_set_id" />
                  <strong>{{ item.parameter_code }} · {{ item.version_code }}</strong>
                  <code>{{ formatJson(item.values_json) }}</code>
                </div>
                <div v-if="!context.parameter_sets?.length" class="muted-line">没有关联的工艺参数版本</div>
              </div>
            </section>

            <section class="planning-section">
              <div class="section-heading"><h3>来源事实与人工确认</h3><span>{{ context.facts?.length || 0 }} 项</span></div>
              <el-table :data="context.facts || []" size="small" row-key="fact_id">
                <el-table-column prop="predicate" label="事实" min-width="190" />
                <el-table-column prop="value_json" label="候选值" min-width="190" show-overflow-tooltip />
                <el-table-column prop="source_locator" label="原始位置" min-width="170" show-overflow-tooltip />
                <el-table-column prop="confidence" label="置信度" width="92" />
                <el-table-column label="审核状态" width="115">
                  <template #default="{ row }"><span class="state-label" :class="row.review_status.toLowerCase()">{{ row.review_status }}</span></template>
                </el-table-column>
                <el-table-column label="操作" width="160" fixed="right">
                  <template #default="{ row }">
                    <template v-if="row.review_status === 'PENDING'">
                      <el-button link type="success" :loading="reviewingFact === row.fact_id" @click="reviewFact(row, 'CONFIRMED')">确认</el-button>
                      <el-button link type="danger" :loading="reviewingFact === row.fact_id" @click="reviewFact(row, 'REJECTED')">拒绝</el-button>
                    </template>
                    <el-checkbox v-else-if="row.review_status === 'CONFIRMED'" v-model="selectedFacts" :value="row.fact_id">纳入快照</el-checkbox>
                  </template>
                </el-table-column>
              </el-table>
            </section>

            <section class="planning-section snapshot-section">
              <div class="section-heading"><h3>确认规划依据</h3><span>创建后不可覆盖</span></div>
              <div class="snapshot-form">
                <el-input v-model="snapshotCode" placeholder="快照编号" />
                <el-input v-model="reviewer" placeholder="确认人" />
                <el-input v-model="snapshotNote" placeholder="备注（可选）" />
                <el-button type="primary" :loading="creatingSnapshot" :disabled="!snapshotCode || !reviewer" @click="submitSnapshot">
                  {{ creatingSnapshot ? '正在冻结数据依据...' : '确认并创建快照' }}
                </el-button>
              </div>
              <div v-if="snapshotError" class="inline-error">{{ snapshotError }}</div>
              <div v-if="createdSnapshot" class="snapshot-success">
                已创建 {{ createdSnapshot.snapshot_id }} · 本体 {{ createdSnapshot.ontology_version_id }} · 指纹 {{ createdSnapshot.mapping_fingerprint }}
              </div>
            </section>
          </template>
        </template>
      </section>
    </div>

    <el-dialog v-model="provenanceVisible" title="来源记录" width="min(720px, 92vw)" class="industrial-dialog">
      <div v-if="provenanceLoading" class="planning-empty">正在读取来源...</div>
      <div v-else-if="!provenanceData?.sources?.length" class="planning-empty">没有登记来源记录</div>
      <el-table v-else :data="provenanceData.sources" size="small">
        <el-table-column prop="source_system" label="来源系统" />
        <el-table-column prop="source_record_id" label="原始记录" />
        <el-table-column prop="source_version" label="来源版本" />
        <el-table-column prop="source_locator" label="原始位置" min-width="160" />
        <el-table-column prop="batch_id" label="批次" />
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  createPlanningSnapshot, getPlanningContext, getPlanningObjects, getPlanningProvenance,
  refreshPlanningResource, reviewPlanningFact
} from '../api/planning'

const loading = ref(false)
const contextLoading = ref(false)
const refreshing = ref(false)
const creatingSnapshot = ref(false)
const provenanceLoading = ref(false)
const reviewingFact = ref('')
const pageError = ref('')
const contextError = ref('')
const resourceError = ref('')
const snapshotError = ref('')
const productFilter = ref('')
const objects = ref<any[]>([])
const context = ref<any>(null)
const selectedObject = ref<any>(null)
const equipmentToRefresh = ref('')
const selectedOperations = ref<string[]>([])
const selectedAssets = ref<string[]>([])
const selectedParameters = ref<string[]>([])
const selectedFacts = ref<string[]>([])
const selectedResources = ref<string[]>([])
const snapshotCode = ref('')
const reviewer = ref('')
const snapshotNote = ref('')
const createdSnapshot = ref<any>(null)
const provenanceVisible = ref(false)
const provenanceData = ref<any>(null)

const objectTree = computed(() => {
  const nodes = new Map<string, any>()
  for (const object of objects.value) nodes.set(object.object_id, { ...object, children: [] })
  const roots: any[] = []
  for (const node of nodes.values()) {
    const parent = node.parent_object_id ? nodes.get(node.parent_object_id) : null
    if (parent) parent.children.push(node)
    else roots.push(node)
  }
  return roots
})
const equipmentOptions = computed(() => {
  const byId = new Map<string, any>()
  for (const item of context.value?.resource_capabilities || []) byId.set(item.equipment_id, item)
  for (const item of context.value?.resource_status || []) if (!byId.has(item.equipment_id)) byId.set(item.equipment_id, item)
  return [...byId.values()]
})

async function loadObjects() {
  loading.value = true
  pageError.value = ''
  try {
    const result = await getPlanningObjects(productFilter.value.trim() || undefined)
    objects.value = result.items || []
    if (selectedObject.value) {
      const match = objects.value.find((item) => item.object_id === selectedObject.value.object_id)
      if (match) await selectObject(match)
      else { selectedObject.value = null; context.value = null }
    }
  } catch (error: any) {
    pageError.value = error?.message || '装配对象读取失败'
  } finally {
    loading.value = false
  }
}

async function selectObject(row: any) {
  selectedObject.value = row
  contextLoading.value = true
  contextError.value = ''
  resourceError.value = ''
  try {
    context.value = await getPlanningContext(row.object_id)
    selectedOperations.value = []
    selectedAssets.value = []
    selectedParameters.value = []
    selectedFacts.value = []
    selectedResources.value = []
    equipmentToRefresh.value = equipmentOptions.value[0]?.equipment_id || ''
  } catch (error: any) {
    contextError.value = error?.message || '对象关联数据读取失败'
    context.value = null
  } finally {
    contextLoading.value = false
  }
}

async function reviewFact(fact: any, decision: 'CONFIRMED' | 'REJECTED') {
  let rejectionReason: string | undefined
  if (decision === 'REJECTED') {
    try {
      const result = await ElMessageBox.prompt('填写拒绝原因，系统会保留该审核记录。', '拒绝候选事实', {
        confirmButtonText: '提交拒绝', cancelButtonText: '取消', inputPlaceholder: '拒绝原因'
      })
      rejectionReason = String(result.value || '').trim()
      if (!rejectionReason) return
    } catch { return }
  } else {
    try { await ElMessageBox.confirm(`确认事实“${fact.predicate}”及其当前候选值？`, '确认候选事实', { confirmButtonText: '确认', cancelButtonText: '取消' }) }
    catch { return }
  }
  reviewingFact.value = fact.fact_id
  try {
    const result = await reviewPlanningFact(fact.fact_id, { decision, reviewer: reviewer.value || 'process-engineer', rejection_reason: rejectionReason, confirm: true })
    if (!result.ok) throw new Error(result.message || '事实审核未完成')
    ElMessage.success(decision === 'CONFIRMED' ? '事实已确认，已排入图谱投影' : '事实已拒绝并保留原因')
    await selectObject(selectedObject.value)
  } catch (error: any) {
    ElMessage.error(error?.message || '事实审核失败')
  } finally {
    reviewingFact.value = ''
  }
}

async function refreshResource() {
  if (!equipmentToRefresh.value) return
  refreshing.value = true
  resourceError.value = ''
  try {
    const result = await refreshPlanningResource(equipmentToRefresh.value, { confirm: true, ttl_seconds: 300 })
    if (!result.ok) throw new Error(result.error_message || '资源状态获取失败')
    ElMessage.success(`已获取 ${result.equipment_id} 状态：${result.status}`)
    await selectObject(selectedObject.value)
  } catch (error: any) {
    resourceError.value = error?.message || '资源状态刷新失败；历史快照未被覆盖'
  } finally {
    refreshing.value = false
  }
}

async function submitSnapshot() {
  if (!selectedObject.value) return
  try { await ElMessageBox.confirm('将冻结所选文件版本、参数、已确认事实和有效资源状态，创建后不可修改。', '确认规划依据', { confirmButtonText: '创建快照', cancelButtonText: '返回' }) }
  catch { return }
  creatingSnapshot.value = true
  snapshotError.value = ''
  createdSnapshot.value = null
  try {
    createdSnapshot.value = await createPlanningSnapshot({
      snapshot_code: snapshotCode.value, object_id: selectedObject.value.object_id,
      operation_ids: selectedOperations.value, asset_version_ids: selectedAssets.value,
      parameter_set_ids: selectedParameters.value, fact_ids: selectedFacts.value,
      resource_snapshot_ids: selectedResources.value, confirmed_by: reviewer.value,
      note: snapshotNote.value || null, confirm: true
    })
    ElMessage.success('规划依据快照已创建')
  } catch (error: any) {
    snapshotError.value = error?.message || '快照创建失败'
  } finally {
    creatingSnapshot.value = false
  }
}

async function showProvenance() {
  if (!selectedObject.value) return
  provenanceVisible.value = true
  provenanceLoading.value = true
  try { provenanceData.value = await getPlanningProvenance('AssemblyObject', selectedObject.value.object_id) }
  catch (error: any) { provenanceData.value = { sources: [] }; ElMessage.error(error?.message || '来源记录读取失败') }
  finally { provenanceLoading.value = false }
}

function isStale(row: any) { return new Date(row.expires_at).getTime() <= Date.now() }
function formatTime(value: string) { return value ? new Date(value).toLocaleString() : '-' }
function formatJson(value: any) {
  if (typeof value === 'string') { try { return JSON.stringify(JSON.parse(value)) } catch { return value } }
  return JSON.stringify(value || {})
}

onMounted(loadObjects)
</script>
