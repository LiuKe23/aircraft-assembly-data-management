<template>
  <div>
    <div class="page-head">
      <div>
        <h2>本体与图谱建模</h2>
        <p>通过本体和映射规则，将多源数据组织为统一语义图谱，而不是简单复制数据库表结构。</p>
      </div>
    </div>

    <div class="cards four">
      <IndustrialCard title="当前查看版本" :value="selectedVersion" note="OntologyVersion" />
      <IndustrialCard title="本体类数量" :value="classes.length" note="OntologyClass" />
      <IndustrialCard title="本体关系数量" :value="relations.length" note="OntologyRelation" />
      <IndustrialCard title="映射规则数量" :value="activeMappingCount" note="Class / Relation Mapping" />
    </div>

    <IndustrialPanel title="本体版本管理">
      <div class="version-note">
        已发布版本默认只读。需要修改时，请在“本体结构视图”中基于当前版本进入“版本修订中”，系统会先复制为新版本，后续修改不会污染历史版本。
      </div>
      <el-table :data="visibleVersions" size="small">
        <el-table-column prop="version_id" label="版本号" width="160" />
        <el-table-column prop="status" label="状态" width="120" />
        <el-table-column prop="description" label="版本说明" />
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <button class="btn mini" @click="selectVersion(row.version_id)">查看</button>
            <button class="btn mini primary" :disabled="row.status === 'ACTIVE' || activatingVersion === row.version_id" @click="setActiveVersion(row.version_id)">
              {{ activatingVersion === row.version_id ? '启用中...' : '启用' }}
            </button>
          </template>
        </el-table-column>
      </el-table>
    </IndustrialPanel>

    <IndustrialPanel title="本体结构视图">
      <template #actions>
        <el-select v-model="selectedVersion" size="small" class="version-select" @change="selectVersion">
          <el-option
            v-for="item in versionOptions"
            :key="item.version_id"
            :label="`${item.version_id}｜${item.status}`"
            :value="item.version_id"
          />
        </el-select>
        <button v-if="!revisionMode" class="btn mini primary" @click="openVersionDialog">基于当前版本修订</button>
        <template v-else>
          <button class="btn mini primary" @click="finishRevision">完成修订</button>
          <button class="btn mini danger" @click="discardCurrentRevision">放弃修订</button>
        </template>
      </template>

      <div class="revision-bar" :class="{ active: revisionMode }">
        <template v-if="revisionMode">
          <strong>版本修订中</strong>
          <span>基于 {{ revisionBaseVersion }} 创建，当前修改只作用于 {{ selectedVersion }}；完成修订后才进入版本管理列表，放弃修订则直接丢弃。</span>
        </template>
        <template v-else>
          <strong>历史版本保护</strong>
          <span>当前为只读查看态。修改本体前请先进入版本修订，避免影响已发布版本。</span>
        </template>
      </div>

      <div class="ontology-editor">
        <div ref="ontologyChartRef" class="ontology-chart"></div>
        <div class="ontology-side">
          <div class="property-head">
            <span>{{ selectedTitle }}</span>
          </div>
          <table v-if="selectedOntology" class="detail-table">
            <tbody>
              <tr v-for="row in selectedRows" :key="row.key">
                <th>{{ row.key }}</th>
                <td>{{ row.value }}</td>
              </tr>
            </tbody>
          </table>
          <div v-else class="empty-tip">在图中点击本体类节点或关系边，可查看属性。进入版本修订后可编辑、删除或新增。</div>
          <div class="ontology-side-actions">
            <button class="btn primary" :disabled="!revisionMode" @click="openClassDialog()">新增类</button>
            <button class="btn primary" :disabled="!revisionMode" @click="openRelationDialog()">新增关系</button>
            <button class="btn" :disabled="!revisionMode || !selectedOntology" @click="editSelected">修改选中</button>
            <button class="btn danger" :disabled="!revisionMode || !selectedOntology" @click="deleteSelected">删除选中</button>
          </div>
        </div>
      </div>
    </IndustrialPanel>

    <IndustrialPanel title="数据源字段到图谱节点的映射">
      <el-table :data="classMappings" size="small" height="320">
        <el-table-column prop="class_name" label="本体类" width="180" />
        <el-table-column prop="source_table" label="源表" width="180" />
        <el-table-column prop="id_field" label="ID 字段" width="140" />
        <el-table-column prop="label_field" label="显示字段" width="140" />
        <el-table-column prop="event_entity_types" label="增量事件类型" width="180" />
        <el-table-column prop="event_filter_field" label="事件过滤字段" width="160" />
        <el-table-column prop="property_fields_json" label="业务属性字段" />
        <el-table-column label="启用" width="90">
          <template #default="{ row }">{{ row.active ? '是' : '否' }}</template>
        </el-table-column>
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <button class="btn mini" :disabled="!revisionMode" @click="openClassMappingDialog(row)">修改</button>
            <button class="btn mini danger" :disabled="!revisionMode" @click="openDeleteDialog('classMapping', row)">删除</button>
          </template>
        </el-table-column>
      </el-table>
    </IndustrialPanel>

    <IndustrialPanel title="数据源字段到图谱关系的映射">
      <el-table :data="relationMappings" size="small" height="320">
        <el-table-column prop="rule_id" label="规则ID" width="160" />
        <el-table-column prop="relation_name" label="本体关系" width="150" />
        <el-table-column prop="source_table" label="源表" width="180" />
        <el-table-column prop="from_field" label="source 字段" width="160" />
        <el-table-column prop="to_field" label="target 字段" width="160" />
        <el-table-column prop="event_entity_types" label="增量事件类型" width="180" />
        <el-table-column prop="event_filter_field" label="事件过滤字段" width="160" />
        <el-table-column prop="property_fields_json" label="关系属性字段" />
        <el-table-column label="启用" width="90">
          <template #default="{ row }">{{ row.active ? '是' : '否' }}</template>
        </el-table-column>
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <button class="btn mini" :disabled="!revisionMode" @click="openRelationMappingDialog(row)">修改</button>
            <button class="btn mini danger" :disabled="!revisionMode" @click="openDeleteDialog('relationMapping', row)">删除</button>
          </template>
        </el-table-column>
      </el-table>
    </IndustrialPanel>

    <IndustrialPanel title="数据入图校验">
      <el-table :data="validationRows" size="small">
        <el-table-column prop="item" label="校验项" width="220" />
        <el-table-column prop="result" label="结果" />
      </el-table>
    </IndustrialPanel>

    <el-dialog v-model="versionDialog" title="基于当前版本修订" width="560px" class="industrial-dialog">
      <div class="confirm-card version-confirm">
        <div class="confirm-icon">V</div>
        <div>
          <strong>基于 {{ selectedVersion }} 创建可编辑的新版本</strong>
          <p>系统会先复制当前版本的类、关系和映射规则，再进入“版本修订中”。后续编辑只作用于新版本，不会修改 {{ selectedVersion }}。</p>
        </div>
      </div>
      <div class="dialog-form">
        <label>目标版本号</label>
        <el-input v-model="versionForm.version_id" placeholder="例如 DMO-V2" />
        <label>版本说明</label>
        <el-input v-model="versionForm.description" type="textarea" :rows="3" />
      </div>
      <template #footer>
        <button class="btn" :disabled="versionPublishing" @click="versionDialog = false">取消</button>
        <button class="btn primary" :disabled="versionPublishing" @click="submitVersion">
          {{ versionPublishing ? '创建中...' : '进入版本修订' }}
        </button>
      </template>
    </el-dialog>

    <el-dialog v-model="classDialog" :title="classDialogMode === 'create' ? '新增本体类' : '修改本体类'" width="620px" class="industrial-dialog">
      <div class="dialog-form">
        <label>类名</label><el-input v-model="classForm.name" :disabled="classDialogMode === 'edit'" />
        <label>中文标签</label><el-input v-model="classForm.label" />
        <label>语义说明</label><el-input v-model="classForm.comment" type="textarea" :rows="3" />
        <el-switch v-model="classForm.active" active-text="启用" inactive-text="停用" />
      </div>
      <template #footer><button class="btn" @click="classDialog = false">取消</button><button class="btn primary" @click="submitClass">保存</button></template>
    </el-dialog>

    <el-dialog v-model="relationDialog" :title="relationDialogMode === 'create' ? '新增本体关系' : '修改本体关系'" width="720px" class="industrial-dialog">
      <div class="dialog-form two-col">
        <template v-if="relationDialogMode === 'edit'">
          <label>规则ID</label><el-input v-model="relationForm.rule_id" disabled />
        </template>
        <template v-else>
          <label>规则ID</label><div class="auto-id-tip">系统自动分配数字编号，用于区分同名关系规则</div>
        </template>
        <label>关系名</label><el-input v-model="relationForm.name" />
        <label>Domain</label><el-select v-model="relationForm.domain"><el-option v-for="c in classes" :key="c.name" :label="c.name" :value="c.name" /></el-select>
        <label>Range</label><el-select v-model="relationForm.range"><el-option v-for="c in classes" :key="c.name" :label="c.name" :value="c.name" /></el-select>
        <label>中文标签</label><el-input v-model="relationForm.label" />
        <label>语义说明</label><el-input v-model="relationForm.comment" type="textarea" :rows="3" />
        <label>启用状态</label><el-switch v-model="relationForm.active" active-text="启用" inactive-text="停用" />
      </div>
      <template #footer><button class="btn" @click="relationDialog = false">取消</button><button class="btn primary" @click="submitRelation">保存</button></template>
    </el-dialog>

    <el-dialog v-model="classMappingDialog" :title="classMappingMode === 'create' ? '新增类映射' : '修改类映射'" width="820px" class="industrial-dialog">
      <div class="dialog-form two-col">
        <label>本体类</label><el-select v-model="classMappingForm.class_name" :disabled="classMappingMode === 'edit'"><el-option v-for="c in classes" :key="c.name" :label="c.name" :value="c.name" /></el-select>
        <label>源表</label><el-input v-model="classMappingForm.source_table" />
        <label>源表别名</label><el-input v-model="classMappingForm.source_alias" />
        <label>ID 字段</label><el-input v-model="classMappingForm.id_field" />
        <label>显示字段</label><el-input v-model="classMappingForm.label_field" />
        <label>JOIN 条件</label><el-input v-model="classMappingForm.join_clause" />
        <label>过滤条件</label><el-input v-model="classMappingForm.where_clause" />
        <label>业务属性字段</label><el-input v-model="classMappingForm.property_fields_json" />
        <label>增量事件类型</label><el-input v-model="classMappingForm.event_entity_types" placeholder="例如 InspectionReport,Task" />
        <label>事件过滤字段</label><el-input v-model="classMappingForm.event_filter_field" placeholder="例如 r.report_id" />
        <label>启用状态</label><el-switch v-model="classMappingForm.active" active-text="启用" inactive-text="停用" />
      </div>
      <template #footer><button class="btn" :disabled="classMappingSaving || classMappingChecking" @click="classMappingDialog = false">取消</button><button class="btn" :disabled="classMappingSaving || classMappingChecking" @click="checkClassMapping">{{ classMappingChecking ? '预检中...' : '预检映射' }}</button><button class="btn primary" :disabled="classMappingSaving || classMappingChecking" @click="submitClassMapping">{{ classMappingSaving ? '保存中...' : '保存映射' }}</button></template>
    </el-dialog>

    <el-dialog v-model="relationMappingDialog" :title="relationMappingMode === 'create' ? '新增关系映射' : '修改关系映射'" width="820px" class="industrial-dialog">
      <div class="dialog-form two-col">
        <label>本体关系</label><el-select v-model="relationMappingForm.rule_id" :disabled="relationMappingMode === 'edit'"><el-option v-for="r in relations" :key="r.rule_id" :label="`${r.rule_id} | ${r.name}`" :value="r.rule_id" /></el-select>
        <label>源表</label><el-input v-model="relationMappingForm.source_table" />
        <label>源表别名</label><el-input v-model="relationMappingForm.source_alias" />
        <label>JOIN 条件</label><el-input v-model="relationMappingForm.join_clause" />
        <label>过滤条件</label><el-input v-model="relationMappingForm.where_clause" />
        <label>source 字段</label><el-input v-model="relationMappingForm.from_field" />
        <label>target 字段</label><el-input v-model="relationMappingForm.to_field" />
        <label>关系属性字段</label><el-input v-model="relationMappingForm.property_fields_json" />
        <label>增量事件类型</label><el-input v-model="relationMappingForm.event_entity_types" placeholder="例如 InspectionReport" />
        <label>事件过滤字段</label><el-input v-model="relationMappingForm.event_filter_field" placeholder="例如 r.report_id" />
        <label>启用状态</label><el-switch v-model="relationMappingForm.active" active-text="启用" inactive-text="停用" />
      </div>
      <template #footer><button class="btn" :disabled="relationMappingSaving || relationMappingChecking" @click="relationMappingDialog = false">取消</button><button class="btn" :disabled="relationMappingSaving || relationMappingChecking" @click="checkRelationMapping">{{ relationMappingChecking ? '预检中...' : '预检映射' }}</button><button class="btn primary" :disabled="relationMappingSaving || relationMappingChecking" @click="submitRelationMapping">{{ relationMappingSaving ? '保存中...' : '保存映射' }}</button></template>
    </el-dialog>

    <el-dialog v-model="deleteDialog" title="删除确认" width="520px" class="industrial-dialog">
      <div class="delete-text">
        <strong>{{ deleteTitle }}</strong>
        <p>当前删除会从当前修订版本中移除对应对象；删除后不再参与数据入图校验。</p>
      </div>
      <template #footer><button class="btn" @click="deleteDialog = false">取消</button><button class="btn danger" @click="submitDelete">确认删除</button></template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import * as echarts from 'echarts'
import { ElMessage, ElMessageBox } from 'element-plus'
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import IndustrialCard from '../components/IndustrialCard.vue'
import IndustrialPanel from '../components/IndustrialPanel.vue'
import {
  activateVersion, addClass, addRelation, completeRevision, deleteClass, deleteClassMapping, deleteRelation, deleteRelationMapping, discardRevision,
  getClassMappings, getClasses, getRelations, getRelationMappings, getValidation, getVersions,
  publishVersion, saveClassMapping, saveRelationMapping, setClassActive, setRelationActive,
  updateClass, updateRelation, validateClassMapping, validateRelationMapping
} from '../api/ontology'

const selectedVersion = ref('DMO-V1')
const versions = ref<any[]>([])
const classes = ref<any[]>([])
const relations = ref<any[]>([])
const classMappings = ref<any[]>([])
const relationMappings = ref<any[]>([])
const validation = ref<any>({})
const ontologyChartRef = ref<HTMLDivElement>()
let ontologyChart: echarts.ECharts | undefined

const revisionMode = ref(false)
const revisionBaseVersion = ref('')
const versionDialog = ref(false)
const versionPublishing = ref(false)
const activatingVersion = ref('')
const classDialog = ref(false)
const relationDialog = ref(false)
const classMappingDialog = ref(false)
const relationMappingDialog = ref(false)
const classMappingSaving = ref(false)
const relationMappingSaving = ref(false)
const classMappingChecking = ref(false)
const relationMappingChecking = ref(false)
const deleteDialog = ref(false)
const classDialogMode = ref<'create' | 'edit'>('create')
const relationDialogMode = ref<'create' | 'edit'>('create')
const classMappingMode = ref<'create' | 'edit'>('create')
const relationMappingMode = ref<'create' | 'edit'>('create')
const deleteTarget = ref<{ type: 'class' | 'relation' | 'classMapping' | 'relationMapping'; row: any } | null>(null)
const selectedOntology = ref<{ type: 'class' | 'relation'; id: string; row: any } | null>(null)

const versionForm = reactive({ version_id: '', description: '' })
const classForm = reactive<any>({ name: '', label: '', comment: '', active: true })
const relationForm = reactive<any>({ rule_id: '', name: '', label: '', domain: '', range: '', comment: '', active: true })
const classMappingForm = reactive<any>({ class_name: '', source_table: '', source_alias: 's', id_field: '', label_field: '', join_clause: '', where_clause: '', property_fields_json: '', event_entity_types: '', event_filter_field: '', active: true })
const relationMappingForm = reactive<any>({ rule_id: '', source_table: '', source_alias: 's', join_clause: '', where_clause: '', from_field: '', to_field: '', property_fields_json: '', event_entity_types: '', event_filter_field: '', active: true })

const activeMappingCount = computed(() => classMappings.value.filter((x) => x.active).length + relationMappings.value.filter((x) => x.active).length)
const visibleVersions = computed(() => {
  return versions.value.filter((item) => item.status !== 'REVISING')
})
const versionOptions = computed(() => {
  if (!revisionMode.value) return visibleVersions.value
  return versions.value.filter((item) => item.status !== 'REVISING' || item.version_id === selectedVersion.value)
})
const validationRows = computed(() => [
  { item: '缺少类映射', result: (validation.value.missing_class_mappings || []).filter(Boolean).join(', ') || '通过' },
  { item: '缺少关系映射', result: (validation.value.missing_relation_mappings || []).filter(Boolean).join(', ') || '通过' },
  { item: '缺少 Domain/Range', result: (validation.value.missing_domain_range || []).filter(Boolean).join(', ') || '通过' }
])
const deleteTitle = computed(() => {
  if (!deleteTarget.value) return ''
  const row = deleteTarget.value.row
  const map: any = {
    class: `确认删除本体类：${row.name}`,
    relation: `确认删除本体关系：${row.rule_id}`,
    classMapping: `确认删除类映射：${row.class_name}`,
    relationMapping: `确认删除关系映射：${row.rule_id}`
  }
  return map[deleteTarget.value.type]
})
const selectedTitle = computed(() => {
  if (!selectedOntology.value) return '本体属性'
  return selectedOntology.value.type === 'class' ? '本体类属性' : '本体关系属性'
})
const selectedRows = computed(() => {
  if (!selectedOntology.value) return []
  const row = selectedOntology.value.row
  return selectedOntology.value.type === 'class'
    ? [
        { key: '类名', value: row.name },
        { key: '中文标签', value: row.label || '-' },
        { key: '语义说明', value: row.comment || '-' },
        { key: '启用状态', value: row.active ? '启用' : '停用' }
      ]
    : [
        { key: '规则ID', value: row.rule_id },
        { key: '关系名', value: row.name },
        { key: 'Domain', value: row.domain },
        { key: 'Range', value: row.range },
        { key: '中文标签', value: row.label || '-' },
        { key: '语义说明', value: row.comment || '-' },
        { key: '启用状态', value: row.active ? '启用' : '停用' }
      ]
})

function renderOntologyChart() {
  if (!ontologyChartRef.value) return
  if (!ontologyChart) {
    ontologyChart = echarts.init(ontologyChartRef.value)
    ontologyChart.on('click', (params: any) => {
      if (params.dataType === 'node') {
        selectedOntology.value = { type: 'class', id: params.data.id, row: params.data.raw }
      }
      if (params.dataType === 'edge') {
        selectedOntology.value = { type: 'relation', id: params.data.id, row: params.data.raw }
      }
    })
    window.addEventListener('resize', resizeChart)
  }
  ontologyChart.setOption({
    backgroundColor: 'transparent',
    tooltip: {
      formatter: (p: any) => p.dataType === 'edge'
        ? `${p.data.raw.domain} -[${p.data.raw.name}]-> ${p.data.raw.range}`
        : `${p.data.raw.name}<br/>${p.data.raw.comment || ''}`
    },
    series: [{
      type: 'graph',
      layout: 'force',
      roam: true,
      draggable: true,
      symbol: 'circle',
      symbolSize: 86,
      force: { repulsion: 520, edgeLength: 190, gravity: 0.08 },
      label: {
        show: true,
        position: 'inside',
        color: '#e7f5ff',
        width: 72,
        overflow: 'truncate',
        fontSize: 11,
        fontWeight: 700,
        formatter: (p: any) => p.data.raw.name
      },
      edgeLabel: {
        show: true,
        color: '#cfefff',
        backgroundColor: 'rgba(7,29,53,.86)',
        borderColor: 'rgba(57,200,255,.38)',
        borderWidth: 1,
        borderRadius: 10,
        padding: [3, 7],
        fontSize: 10,
        formatter: (p: any) => p.data.raw.name
      },
      lineStyle: { color: '#7fbdf0', width: 1.8, curveness: 0.18 },
      edgeSymbol: ['none', 'arrow'],
      edgeSymbolSize: [0, 12],
      emphasis: { focus: 'adjacency', lineStyle: { width: 3 } },
      data: classes.value.map((item) => ({
        id: item.name,
        name: item.name,
        raw: item,
        itemStyle: {
          color: item.active ? '#0d63a8' : '#49677d',
          borderColor: item.active ? '#39c8ff' : '#7f9aae',
          borderWidth: selectedOntology.value?.id === item.name ? 4 : 2,
          shadowBlur: 16,
          shadowColor: item.active ? 'rgba(57,200,255,.45)' : 'rgba(127,154,174,.25)'
        }
      })),
      links: relations.value
        .filter((item) => item.domain && item.range)
        .map((item) => ({
          id: item.rule_id,
          source: item.domain,
          target: item.range,
          raw: item,
          lineStyle: { opacity: item.active ? 0.9 : 0.28 },
          label: { opacity: item.active ? 1 : 0.45 }
        }))
    }]
  }, true)
}
function resizeChart() { ontologyChart?.resize() }

async function load() {
  versions.value = await getVersions()
  if (!versions.value.some((item) => item.version_id === selectedVersion.value)) {
    selectedVersion.value = versions.value.find((item) => item.status === 'ACTIVE')?.version_id || versions.value[0]?.version_id || 'DMO-V1'
  }
  await loadVersionData()
}
async function loadVersionData() {
  ;[classes.value, relations.value, classMappings.value, relationMappings.value, validation.value] = await Promise.all([
    getClasses(selectedVersion.value),
    getRelations(selectedVersion.value),
    getClassMappings(selectedVersion.value),
    getRelationMappings(selectedVersion.value),
    getValidation(selectedVersion.value)
  ])
  selectedOntology.value = null
  await nextTick()
  renderOntologyChart()
}
function resultMessage(result: any) {
  result?.ok === false ? ElMessage.warning(result.message || '操作未完成') : ElMessage.success(result?.message || '操作完成')
}
function requireRevision() {
  if (revisionMode.value) return true
  ElMessage.warning('已发布版本为只读。请先点击“基于当前版本修订”，再进行新增、修改或删除。')
  return false
}
function nextVersionId() {
  const ids = versions.value.map((item) => String(item.version_id || ''))
  const nums = ids
    .map((id) => /^DMO-V(\d+)$/i.exec(id)?.[1])
    .filter(Boolean)
    .map((num) => Number(num))
  const next = nums.length ? Math.max(...nums) + 1 : 2
  return `DMO-V${next}`
}
function openVersionDialog() {
  Object.assign(versionForm, {
    version_id: nextVersionId(),
    description: `基于 ${selectedVersion.value} 修订形成的新版本`
  })
  versionDialog.value = true
}
async function selectVersion(versionId: string) {
  if (revisionMode.value && versionId !== selectedVersion.value) {
    revisionMode.value = false
    revisionBaseVersion.value = ''
  }
  selectedVersion.value = versionId
  await loadVersionData()
}
async function finishRevision() {
  const r = await completeRevision(selectedVersion.value)
  resultMessage(r)
  revisionMode.value = false
  revisionBaseVersion.value = ''
  await load()
}
async function discardCurrentRevision() {
  const baseVersion = revisionBaseVersion.value
  const r = await discardRevision(selectedVersion.value)
  resultMessage(r)
  revisionMode.value = false
  revisionBaseVersion.value = ''
  selectedVersion.value = baseVersion || versions.value.find((item) => item.status === 'ACTIVE')?.version_id || 'DMO-V1'
  await load()
}
function openClassDialog(row?: any) {
  if (!requireRevision()) return
  classDialogMode.value = row ? 'edit' : 'create'
  Object.assign(classForm, row ? { name: row.name, label: row.label, comment: row.comment, active: row.active } : { name: '', label: '', comment: '', active: true })
  classDialog.value = true
}
function openRelationDialog(row?: any) {
  if (!requireRevision()) return
  relationDialogMode.value = row ? 'edit' : 'create'
  const selectedClass = selectedOntology.value?.type === 'class' ? selectedOntology.value.row.name : ''
  Object.assign(
    relationForm,
    row
      ? { rule_id: row.rule_id, name: row.name, label: row.label, domain: row.domain, range: row.range, comment: row.comment, active: row.active }
      : { rule_id: '', name: '', label: '', domain: selectedClass, range: '', comment: '', active: true }
  )
  relationDialog.value = true
}
function openClassMappingDialog(row?: any) {
  if (!requireRevision()) return
  classMappingMode.value = row ? 'edit' : 'create'
  Object.assign(classMappingForm, row ? { source_alias: 's', event_entity_types: '', event_filter_field: '', active: true, ...row } : { class_name: '', source_table: '', source_alias: 's', id_field: '', label_field: '', join_clause: '', where_clause: '', property_fields_json: '', event_entity_types: '', event_filter_field: '', active: true })
  classMappingDialog.value = true
}
function openRelationMappingDialog(row?: any) {
  if (!requireRevision()) return
  relationMappingMode.value = row ? 'edit' : 'create'
  Object.assign(relationMappingForm, row ? { source_alias: 's', event_entity_types: '', event_filter_field: '', active: true, ...row } : { rule_id: '', source_table: '', source_alias: 's', join_clause: '', where_clause: '', from_field: '', to_field: '', property_fields_json: '', event_entity_types: '', event_filter_field: '', active: true })
  relationMappingDialog.value = true
}
function openDeleteDialog(type: 'class' | 'relation' | 'classMapping' | 'relationMapping', row: any) {
  if (!requireRevision()) return
  deleteTarget.value = { type, row }
  deleteDialog.value = true
}
function editSelected() {
  if (!selectedOntology.value) return
  selectedOntology.value.type === 'class' ? openClassDialog(selectedOntology.value.row) : openRelationDialog(selectedOntology.value.row)
}
function deleteSelected() {
  if (!selectedOntology.value) return
  selectedOntology.value.type === 'class' ? openDeleteDialog('class', selectedOntology.value.row) : openDeleteDialog('relation', selectedOntology.value.row)
}

async function setActiveVersion(versionId: string) {
  try {
    await ElMessageBox.confirm(
      `仅当 ${versionId} 的映射、全量投影和 Outbox 检查全部通过时才会启用。`,
      '确认启用本体版本',
      { confirmButtonText: '确认启用', cancelButtonText: '取消', type: 'warning' }
    )
  } catch {
    return
  }
  activatingVersion.value = versionId
  try {
    const r = await activateVersion(versionId, true)
    resultMessage(r)
    if (r?.ok !== false) {
      revisionMode.value = false
      revisionBaseVersion.value = ''
      selectedVersion.value = versionId
      await load()
    }
  } catch (error: any) {
    ElMessage.error(error?.message || '启用本体版本失败')
  } finally {
    activatingVersion.value = ''
  }
}
async function submitVersion() {
  if (versionPublishing.value) return
  const baseVersion = selectedVersion.value
  versionPublishing.value = true
  try {
    const r = await publishVersion({ source_version: baseVersion, ...versionForm })
    resultMessage(r)
    if (r?.ok !== false) {
      versionDialog.value = false
      selectedVersion.value = r.version_id || versionForm.version_id
      revisionBaseVersion.value = baseVersion
      revisionMode.value = true
    }
    await load()
  } catch (error: any) {
    ElMessage.error(error?.message || '创建修订版本失败')
  } finally {
    versionPublishing.value = false
  }
}
async function submitClass() {
  if (!requireRevision()) return
  const payload = { version_id: selectedVersion.value, label: classForm.label, comment: classForm.comment, active: classForm.active }
  const r = classDialogMode.value === 'create' ? await addClass({ ...payload, name: classForm.name }) : await updateClass(classForm.name, payload)
  resultMessage(r)
  if (r?.ok !== false) classDialog.value = false
  await loadVersionData()
}
async function submitRelation() {
  if (!requireRevision()) return
  const payload = {
    version_id: selectedVersion.value,
    ...relationForm,
    rule_id: relationDialogMode.value === 'create' ? '' : relationForm.rule_id
  }
  const r = relationDialogMode.value === 'create' ? await addRelation(payload) : await updateRelation(relationForm.rule_id, payload)
  resultMessage(r)
  if (r?.ok !== false) relationDialog.value = false
  await loadVersionData()
}
async function submitClassMapping() {
  if (!requireRevision()) return
  if (!classMappingForm.class_name) return ElMessage.warning('请选择本体类')
  classMappingSaving.value = true
  try {
    const r = await saveClassMapping(classMappingForm.class_name, { version_id: selectedVersion.value, ...classMappingForm })
    resultMessage(r)
    if (r?.ok !== false) classMappingDialog.value = false
    await loadVersionData()
  } catch (error: any) {
    ElMessage.error(error?.message || '类映射保存失败')
  } finally {
    classMappingSaving.value = false
  }
}
function mappingCheckMessage(result: any) {
  const rows = Number(result?.sample_rows || 0)
  const warnings = Array.isArray(result?.warnings) ? result.warnings.filter(Boolean) : []
  if (warnings.length) {
    ElMessage.warning(`预检通过，样例 ${rows} 行；${warnings.join('；')}`)
  } else {
    ElMessage.success(`预检通过，读取样例 ${rows} 行`)
  }
}
async function checkClassMapping() {
  if (!classMappingForm.class_name) return ElMessage.warning('请选择本体类')
  classMappingChecking.value = true
  try {
    const result = await validateClassMapping(classMappingForm.class_name, { version_id: selectedVersion.value, ...classMappingForm })
    mappingCheckMessage(result)
  } catch (error: any) {
    ElMessage.error(error?.message || '类映射预检失败')
  } finally {
    classMappingChecking.value = false
  }
}
async function submitRelationMapping() {
  if (!requireRevision()) return
  if (!relationMappingForm.rule_id) return ElMessage.warning('请选择本体关系')
  relationMappingSaving.value = true
  try {
    const r = await saveRelationMapping(relationMappingForm.rule_id, { version_id: selectedVersion.value, ...relationMappingForm })
    resultMessage(r)
    if (r?.ok !== false) relationMappingDialog.value = false
    await loadVersionData()
  } catch (error: any) {
    ElMessage.error(error?.message || '关系映射保存失败')
  } finally {
    relationMappingSaving.value = false
  }
}
async function checkRelationMapping() {
  if (!relationMappingForm.rule_id) return ElMessage.warning('请选择本体关系')
  relationMappingChecking.value = true
  try {
    const result = await validateRelationMapping(relationMappingForm.rule_id, { version_id: selectedVersion.value, ...relationMappingForm })
    mappingCheckMessage(result)
  } catch (error: any) {
    ElMessage.error(error?.message || '关系映射预检失败')
  } finally {
    relationMappingChecking.value = false
  }
}
async function submitDelete() {
  if (!requireRevision()) return
  if (!deleteTarget.value) return
  const { type, row } = deleteTarget.value
  const r = type === 'class'
    ? await deleteClass(row.name, selectedVersion.value)
    : type === 'relation'
      ? await deleteRelation(row.rule_id, selectedVersion.value)
      : type === 'classMapping'
        ? await deleteClassMapping(row.class_name, selectedVersion.value)
        : await deleteRelationMapping(row.rule_id, selectedVersion.value)
  resultMessage(r)
  deleteDialog.value = false
  selectedOntology.value = null
  await loadVersionData()
}
async function toggleClass(row: any) {
  if (!requireRevision()) {
    await loadVersionData()
    return
  }
  resultMessage(await setClassActive(row.name, { version_id: selectedVersion.value, active: row.active }))
  renderOntologyChart()
}
async function toggleRelation(row: any) {
  if (!requireRevision()) {
    await loadVersionData()
    return
  }
  resultMessage(await setRelationActive(row.rule_id, { version_id: selectedVersion.value, active: row.active }))
  renderOntologyChart()
}

watch([classes, relations, selectedOntology], () => nextTick(renderOntologyChart), { deep: true })
onMounted(load)
onBeforeUnmount(() => {
  window.removeEventListener('resize', resizeChart)
  ontologyChart?.dispose()
})
</script>

<style scoped>
.version-note,
.revision-bar {
  margin-bottom: 14px;
  padding: 10px 14px;
  border: 1px solid rgba(62, 180, 255, .22);
  border-radius: 8px;
  background: rgba(8, 39, 72, .52);
  color: #9ec8e8;
  font-size: 13px;
}
.revision-bar {
  display: flex;
  gap: 12px;
  align-items: center;
}
.revision-bar strong {
  color: #56d7ff;
}
.revision-bar.active {
  border-color: rgba(83, 214, 255, .5);
  box-shadow: inset 0 0 18px rgba(22, 129, 211, .18);
}
.auto-id-tip {
  min-height: 32px;
  display: flex;
  align-items: center;
  padding: 0 12px;
  border: 1px solid rgba(62, 180, 255, .22);
  border-radius: 6px;
  background: rgba(8, 39, 72, .45);
  color: #9ec8e8;
  font-size: 13px;
}
</style>
