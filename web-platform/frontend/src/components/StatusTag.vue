<template>
  <span class="status-tag" :class="state">{{ text }}</span>
</template>

<script setup lang="ts">
withDefaults(defineProps<{ text: string; state?: 'on' | 'off' | 'wait' }>(), { state: 'on' })
</script>
