<template>
  <div class="industrial-card">
    <span>{{ title }}</span>
    <strong>{{ value }}</strong>
    <em>{{ note }}</em>
  </div>
</template>

<script setup lang="ts">
defineProps<{ title: string; value: string | number; note: string }>()
</script>
