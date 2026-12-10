import { createRouter, createWebHistory } from 'vue-router'
import SystemManagement from '../views/SystemManagement.vue'
import ResourceManagement from '../views/ResourceManagement.vue'
import OntologyModeling from '../views/OntologyModeling.vue'
import GraphTrace from '../views/GraphTrace.vue'
import AssemblyData from '../views/AssemblyData.vue'
import PlanningData from '../views/PlanningData.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', redirect: '/system' },
    { path: '/system', name: 'system', component: SystemManagement },
    { path: '/resources', name: 'resources', component: ResourceManagement },
    { path: '/ontology', name: 'ontology', component: OntologyModeling },
    { path: '/assembly-data', name: 'assembly-data', component: AssemblyData },
    { path: '/trace', name: 'trace', component: GraphTrace },
    { path: '/planning', name: 'planning', component: PlanningData }
  ]
})

export default router
