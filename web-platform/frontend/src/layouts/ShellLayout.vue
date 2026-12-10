<template>
  <div class="app-shell">
    <header class="top-bar">
      <h1>活动翼面装配中心端数据管理系统</h1>
      <div class="online-dot"><span></span>MySQL / Neo4j / MinIO 在线</div>
    </header>
    <aside class="side-bar">
      <div class="logo">AIRCRAFT ASSEMBLY SYSTEM</div>
      <nav>
        <RouterLink to="/system">系统管理</RouterLink>
        <RouterLink to="/resources">数据资源管理</RouterLink>
        <RouterLink to="/ontology">本体与图谱建模</RouterLink>
        <RouterLink to="/assembly-data">装配数据展示</RouterLink>
        <RouterLink to="/trace">图谱查询与追溯分析</RouterLink>
        <RouterLink to="/planning">规划数据工作台</RouterLink>
      </nav>
    </aside>
    <main class="main-area">
      <RouterView />
    </main>
  </div>
</template>
