<template>
  <RouterView />
</template>

<script setup lang="ts">
import { RouterView } from 'vue-router'
</script>

<style>
:root {
  --bg-primary: #faf6f0;
  --bg-secondary: #f5efe6;
  --text-primary: #2c2c2c;
  --text-dimmed: #bbb;
  --accent-correct: #16a34a;
  --accent-error: #dc2626;
  --accent-current: #2563eb;
}

* {
  box-sizing: border-box;
}

body {
  background: var(--bg-primary);
  color: var(--text-primary);
  font-family: 'Georgia', 'Noto Serif SC', serif;
  margin: 0;
  min-height: 100vh;
}

#app {
  min-height: 100vh;
}
</style>
