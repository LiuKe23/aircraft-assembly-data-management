<template>
  <section class="industrial-panel">
    <div class="panel-title">
      <span class="pill">{{ title }}</span>
      <slot name="actions" />
    </div>
    <slot />
  </section>
</template>

<script setup lang="ts">
defineProps<{ title: string }>()
</script>
