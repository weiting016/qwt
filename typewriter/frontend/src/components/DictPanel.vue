<template>
  <div class="dict-panel" :class="{ collapsed: isCollapsed }">
    <button class="toggle-btn" @click="isCollapsed = !isCollapsed" :title="isCollapsed ? '展开词典' : '收起'">
      <span class="toggle-icon">{{ isCollapsed ? '&#9664;' : '&#9654;' }}</span>
    </button>

    <div class="dict-content" v-if="!isCollapsed">
      <div v-if="!entry" class="dict-empty">打字时自动显示词典</div>
      <template v-else>
        <div class="dict-header">
          <span class="dict-word">{{ entry.word }}</span>
          <span v-if="entry.phonetic" class="dict-phonetic">/{{ entry.phonetic }}/</span>
        </div>

        <div class="dict-section" v-if="entry.translation">
          <div class="dict-label">中文释义</div>
          <div
            v-for="(line, i) in entry.translation.split('\n')"
            :key="i"
            class="dict-line"
          >{{ line }}</div>
        </div>

        <div class="dict-section" v-if="entry.definition">
          <div class="dict-label">英文释义</div>
          <div class="dict-line dict-en">{{ entry.definition }}</div>
        </div>

        <div class="dict-section" v-if="entry.pos">
          <div class="dict-label">词性</div>
          <div class="dict-line">{{ entry.pos }}</div>
        </div>
      </template>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'
import { useTypingStore } from '@/stores/typing'

interface DictEntry {
  word: string
  phonetic: string | null
  translation: string | null
  definition: string | null
  pos: string | null
  isBasic: boolean
}

const store = useTypingStore()
const isCollapsed = ref(false)
const entry = ref<DictEntry | null>(null)

watch(() => store.currentWord, async (word) => {
  if (!word || !/[a-zA-Z]/.test(word.text) || word.isBasic) {
    entry.value = null
    return
  }
  try {
    const res = await fetch(`/api/dictionary/${encodeURIComponent(word.text)}`)
    if (res.ok) {
      entry.value = await res.json()
    }
  } catch {}
}, { immediate: true })
</script>

<style scoped>
.dict-panel {
  position: fixed;
  right: 0;
  top: 0;
  bottom: 0;
  width: 240px;
  background: #fff;
  border-left: 1px solid #e8e0d4;
  z-index: 50;
  display: flex;
  flex-direction: column;
  transition: width 0.25s ease;
  overflow: hidden;
}

.dict-panel.collapsed {
  width: 36px;
}

.toggle-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  height: 40px;
  border: none;
  background: var(--bg-secondary, #f5efe6);
  cursor: pointer;
  color: #888;
  font-size: 0.7rem;
  border-bottom: 1px solid #e8e0d4;
  flex-shrink: 0;
}

.toggle-btn:hover {
  background: #ede6d8;
  color: #555;
}

.toggle-icon {
  font-size: 0.6rem;
}

.dict-content {
  flex: 1;
  overflow-y: auto;
  padding: 16px;
}

.dict-empty {
  color: #ccc;
  font-size: 0.8rem;
  text-align: center;
  margin-top: 40px;
}

.dict-header {
  margin-bottom: 16px;
}

.dict-word {
  display: block;
  font-size: 1.4rem;
  font-weight: 700;
  color: var(--text-primary, #2c2c2c);
}

.dict-phonetic {
  display: block;
  font-size: 0.85rem;
  color: #888;
  margin-top: 2px;
  font-style: italic;
}

.dict-section {
  margin-bottom: 14px;
}

.dict-label {
  font-size: 0.65rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: #bbb;
  margin-bottom: 4px;
}

.dict-line {
  font-size: 0.82rem;
  color: #555;
  line-height: 1.5;
  padding: 1px 0;
}

.dict-en {
  font-size: 0.78rem;
  color: #777;
}
</style>
