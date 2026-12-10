<template>
  <div>
    <div class="page-head">
      <div>
        <h2>系统管理</h2>
        <p>面向中心端数据管理系统的用户权限、访问控制、操作日志与运行状态展示。</p>
      </div>
      <div class="head-actions"><button class="btn primary">新增用户</button><button class="btn">导出日志</button></div>
    </div>
    <div class="cards four">
      <IndustrialCard title="用户数量" :value="status.users?.length || 0" note="设计 / 工艺 / 质量 / 管理" />
      <IndustrialCard title="角色权限" value="6" note="Role-based access" />
      <IndustrialCard title="今日操作" :value="status.operationLogs?.length || 0" note="operation logs" />
      <IndustrialCard title="访问状态" value="NORMAL" note="access control active" />
    </div>
    <div class="grid two">
      <IndustrialPanel title="用户权限">
        <el-table :data="status.users" size="small"><el-table-column prop="user" label="用户" /><el-table-column prop="role" label="角色" /><el-table-column prop="modules" label="可访问模块" /><el-table-column prop="status" label="状态" /></el-table>
      </IndustrialPanel>
      <IndustrialPanel title="访问控制策略">
        <el-table :data="status.accessPolicies" size="small"><el-table-column prop="resource" label="资源" /><el-table-column prop="action" label="访问动作" /><el-table-column prop="role" label="授权角色" /><el-table-column prop="mode" label="控制方式" /></el-table>
      </IndustrialPanel>
    </div>
    <IndustrialPanel title="系统运行状态">
      <el-table :data="status.services" size="small"><el-table-column prop="name" label="服务" /><el-table-column prop="target" label="地址 / 资源" /><el-table-column prop="detail" label="说明" /><el-table-column prop="status" label="状态" /></el-table>
    </IndustrialPanel>
    <IndustrialPanel title="操作日志">
      <el-table :data="status.operationLogs" size="small"><el-table-column prop="time" label="时间" /><el-table-column prop="user" label="用户" /><el-table-column prop="object" label="对象" /><el-table-column prop="action" label="动作" /><el-table-column prop="result" label="结果" /></el-table>
    </IndustrialPanel>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import IndustrialCard from '../components/IndustrialCard.vue'
import IndustrialPanel from '../components/IndustrialPanel.vue'
import { getSystemStatus } from '../api/system'

const status = ref<any>({ users: [], accessPolicies: [], operationLogs: [], services: [] })
onMounted(async () => { status.value = await getSystemStatus() })
</script>
