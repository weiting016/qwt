<template>
  <div class="sidebar" :class="{ collapsed: isCollapsed }">
    <button class="toggle-btn" @click="isCollapsed = !isCollapsed" :title="isCollapsed ? 'Expand' : 'Collapse'">
      <span class="toggle-icon">{{ isCollapsed ? '&#9654;' : '&#9664;' }}</span>
    </button>

    <div class="sidebar-content" v-if="!isCollapsed">
      <!-- Books Section -->
      <div class="section">
        <div class="section-header" @click="booksExpanded = !booksExpanded">
          <span class="section-arrow">{{ booksExpanded ? '&#9660;' : '&#9654;' }}</span>
          <span class="section-title">Books</span>
        </div>
        <template v-if="booksExpanded">
          <div
            v-for="book in navStore.books"
            :key="book.bookId"
            class="sidebar-item"
            :class="{ active: book.bookId === navStore.currentBookId }"
            @click="navStore.selectBook(book.bookId)"
          >
            {{ book.title }}
          </div>
        </template>
      </div>

      <!-- Chapters Section -->
      <div class="section" v-if="navStore.chapters.length > 0">
        <div class="section-header" @click="chaptersExpanded = !chaptersExpanded">
          <span class="section-arrow">{{ chaptersExpanded ? '&#9660;' : '&#9654;' }}</span>
          <span class="section-title">Chapters</span>
        </div>
        <template v-if="chaptersExpanded">
          <div
            v-for="ch in navStore.chapters"
            :key="ch.chapterId"
            class="sidebar-item chapter-item"
            :class="{ active: ch.chapterId === navStore.currentChapterId }"
            @click="navStore.selectChapter(ch.chapterId)"
          >
            <span class="chapter-status">
              <span v-if="progressStore.isComplete(navStore.currentBookId, ch.chapterId)" class="ch-done">&#10003;</span>
              <span v-else-if="progressStore.getCompletionRatio(navStore.currentBookId, ch.chapterId) > 0" class="ch-partial">
                <svg width="14" height="14" viewBox="0 0 14 14">
                  <circle cx="7" cy="7" r="6" fill="none" stroke="#ddd" stroke-width="1.5"/>
                  <circle cx="7" cy="7" r="6" fill="none" stroke="var(--accent-current, #2563eb)" stroke-width="1.5"
                    :stroke-dasharray="2 * Math.PI * 6"
                    :stroke-dashoffset="2 * Math.PI * 6 * (1 - progressStore.getCompletionRatio(navStore.currentBookId, ch.chapterId))"
                    transform="rotate(-90 7 7)"
                  />
                </svg>
              </span>
              <span v-else class="ch-empty">&#9675;</span>
            </span>
            <span class="ch-title">{{ ch.title }}</span>
          </div>
        </template>
      </div>

      <!-- Spacer -->
      <div class="sidebar-spacer"></div>

      <!-- Import Book -->
      <div class="import-section">
        <button class="import-btn" @click="triggerUpload" :disabled="isUploading">
          {{ isUploading ? 'Uploading...' : '+ Import Book' }}
        </button>
        <input
          ref="fileInput"
          type="file"
          accept=".epub,.txt"
          style="display: none"
          @change="handleFileSelect"
        />
        <div v-if="parseStatus" class="parse-status">
          <span v-if="parseStatus.status === 'parsing'" class="parsing-hint">
            Parsing {{ parseStatus.bookTitle }}...
          </span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useNavigationStore } from '@/stores/navigation'
import { useProgressStore } from '@/stores/progress'

const navStore = useNavigationStore()
const progressStore = useProgressStore()

const isCollapsed = computed({
  get: () => navStore.sidebarCollapsed,
  set: (v: boolean) => { navStore.sidebarCollapsed = v },
})
const booksExpanded = ref(true)
const chaptersExpanded = ref(true)
const isUploading = ref(false)
const fileInput = ref<HTMLInputElement | null>(null)
const parseStatus = ref<{ status: string; bookTitle: string } | null>(null)

let pollTimer: ReturnType<typeof setInterval> | null = null

function triggerUpload() {
  fileInput.value?.click()
}

async function handleFileSelect(e: Event) {
  const target = e.target as HTMLInputElement
  const file = target.files?.[0]
  if (!file) return

  isUploading.value = true
  try {
    const formData = new FormData()
    formData.append('file', file)
    const res = await fetch('/api/books/upload', { method: 'POST', body: formData })
    if (!res.ok) {
      const err = await res.json()
      alert(err.detail || 'Upload failed')
      return
    }
    const data = await res.json()
    parseStatus.value = { status: 'parsing', bookTitle: data.title || file.name }

    // Poll parse status
    pollTimer = setInterval(async () => {
      try {
        const r = await fetch(`/api/books/${data.bookId}/parse-status`)
        const s = await r.json()
        if (s.status === 'ready') {
          if (pollTimer) { clearInterval(pollTimer); pollTimer = null }
          parseStatus.value = null
          alert(`"${data.title}" is ready!`)
          navStore.fetchBooks()
        } else if (s.status === 'error') {
          if (pollTimer) { clearInterval(pollTimer); pollTimer = null }
          parseStatus.value = null
          alert(`Parse failed for "${data.title}"`)
        }
      } catch {
        if (pollTimer) { clearInterval(pollTimer); pollTimer = null }
      }
    }, 2000)
  } catch (e: any) {
    alert(e.message || 'Upload failed')
  } finally {
    isUploading.value = false
    if (fileInput.value) fileInput.value.value = ''
  }
}

onUnmounted(() => {
  if (pollTimer) clearInterval(pollTimer)
})
</script>

<style scoped>
.sidebar {
  position: fixed;
  left: 0;
  top: 0;
  bottom: 0;
  width: 280px;
  background: #fff;
  border-right: 1px solid #e8e0d4;
  z-index: 50;
  display: flex;
  flex-direction: column;
  transition: width 0.25s ease;
  overflow: hidden;
}

.sidebar.collapsed {
  width: 44px;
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
  font-size: 0.8rem;
  border-bottom: 1px solid #e8e0d4;
  flex-shrink: 0;
}

.toggle-btn:hover {
  background: #ede6d8;
  color: #555;
}

.toggle-icon {
  font-size: 0.7rem;
}

.sidebar-content {
  flex: 1;
  overflow-y: auto;
  padding: 8px 0;
  display: flex;
  flex-direction: column;
}

.section {
  margin-bottom: 4px;
}

.section-header {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 16px;
  cursor: pointer;
  user-select: none;
  transition: background 0.15s;
}

.section-header:hover {
  background: var(--bg-secondary, #f5efe6);
}

.section-arrow {
  font-size: 0.55rem;
  color: #bbb;
  width: 10px;
}

.section-title {
  font-size: 0.7rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: #aaa;
}

.sidebar-item {
  padding: 7px 16px 7px 24px;
  cursor: pointer;
  font-size: 0.85rem;
  color: #666;
  transition: all 0.15s ease;
  border-left: 3px solid transparent;
}

.sidebar-item:hover {
  background: var(--bg-secondary, #f5efe6);
  color: #333;
}

.sidebar-item.active {
  color: var(--accent-current, #2563eb);
  background: rgba(37, 99, 235, 0.04);
  border-left-color: var(--accent-current, #2563eb);
  font-weight: 500;
}

.chapter-item {
  padding-left: 24px;
  font-size: 0.82rem;
  display: flex;
  align-items: center;
  gap: 6px;
}

.chapter-status {
  flex-shrink: 0;
  width: 14px;
  height: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 0.65rem;
}

.ch-done {
  color: var(--accent-correct, #16a34a);
  font-weight: 700;
}

.ch-partial svg {
  display: block;
}

.ch-empty {
  color: #ddd;
  font-size: 0.8rem;
}

.ch-title {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.sidebar-spacer {
  flex: 1;
}

/* Import Section */
.import-section {
  padding: 12px 16px;
  border-top: 1px solid #e8e0d4;
  flex-shrink: 0;
}

.import-btn {
  width: 100%;
  padding: 8px 12px;
  border: 1px dashed #ccc;
  border-radius: 6px;
  background: transparent;
  color: #888;
  font-size: 0.8rem;
  cursor: pointer;
  transition: all 0.15s;
  font-family: inherit;
}

.import-btn:hover:not(:disabled) {
  border-color: var(--accent-current, #2563eb);
  color: var(--accent-current, #2563eb);
  background: rgba(37, 99, 235, 0.03);
}

.import-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.parse-status {
  margin-top: 8px;
  font-size: 0.75rem;
  color: #999;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}
</style>
