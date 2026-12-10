<template>
  <div ref="chartRef" class="graph-viewer"></div>
</template>

<script setup lang="ts">
import * as echarts from 'echarts'
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'

const props = defineProps<{ nodes: any[]; edges: any[] }>()
const emit = defineEmits<{ nodeClick: [node: any] }>()
const chartRef = ref<HTMLDivElement>()
let chart: echarts.ECharts | undefined

function nodeColor(nodeClass: string) {
  if (nodeClass === 'Product') return '#1687ff'
  if (['TaskDomain', 'HoleFeature'].includes(nodeClass)) return '#35e59a'
  if (nodeClass === 'Task') return '#ff8a2a'
  if (nodeClass === 'Equipment') return '#ff5f6d'
  if (nodeClass === 'Process') return '#8c6cff'
  if (['DigitalModel', 'ProcessDocument', 'Image', 'OntologyFile'].includes(nodeClass)) return '#6f8fab'
  return '#8fb3d6'
}

function shortText(value: string, maxLength = 8) {
  const text = String(value || '')
  return text.length > maxLength ? `${text.slice(0, maxLength - 1)}...` : text
}

function render() {
  if (!chart) return
  chart.setOption({
    backgroundColor: 'transparent',
    tooltip: {},
    series: [
      {
        type: 'graph',
        layout: 'force',
        roam: true,
        draggable: true,
        symbolSize: 74,
        force: { repulsion: 360, edgeLength: 155 },
        label: {
          show: true,
          position: 'inside',
          color: '#ffffff',
          fontSize: 11,
          fontWeight: 700,
          lineHeight: 13,
          overflow: 'truncate',
          width: 58,
          formatter: (p: any) => {
            const node = p.data.value || {}
            const name = shortText(node.displayLabel || node.label || node.id || '')
            if (['DigitalModel', 'ProcessDocument', 'Image', 'OntologyFile'].includes(node.class)) {
              return `${name}\n${node.class}`
            }
            return name
          }
        },
        edgeLabel: { show: true, color: '#9edcff', fontSize: 10, formatter: (p: any) => p.data.relation },
        lineStyle: { color: '#7fb7e8', width: 1.5, curveness: 0.18 },
        edgeSymbol: ['none', 'arrow'],
        edgeSymbolSize: [0, 12],
        emphasis: {
          focus: 'adjacency',
          lineStyle: { width: 2.4 }
        },
        data: props.nodes.map((node) => ({
          id: node.id,
          name: node.displayLabel || node.label || node.id,
          value: node,
          itemStyle: { color: nodeColor(node.class) },
          category: node.class
        })),
        links: props.edges.map((edge) => ({
          source: edge.source,
          target: edge.target,
          relation: edge.relation
        }))
      }
    ]
  })
  chart.resize()
}

onMounted(async () => {
  await nextTick()
  if (!chartRef.value) return
  chart = echarts.init(chartRef.value)
  chart.on('click', (params: any) => {
    if (params.dataType === 'node') emit('nodeClick', params.data.value)
  })
  render()
  window.addEventListener('resize', () => chart?.resize())
})

watch(() => [props.nodes, props.edges], async () => {
  await nextTick()
  render()
}, { deep: true })
onBeforeUnmount(() => chart?.dispose())
</script>
