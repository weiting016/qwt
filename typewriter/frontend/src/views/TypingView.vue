<template>
  <div class="typing-view">
    <Sidebar />
    <DictPanel />

    <div class="main-content" :class="{ 'sidebar-collapsed': navStore.sidebarCollapsed }">
      <!-- Loading state -->
      <div v-if="navStore.isLoading && !navStore.currentChapterData" class="loading">
        Loading...
      </div>

      <!-- Error state -->
      <div v-else-if="navStore.error" class="error-msg">
        {{ navStore.error }}
      </div>

      <!-- No data -->
      <div v-else-if="!navStore.currentChapterData" class="loading">
        Select a chapter to start typing.
      </div>

      <!-- Typing content -->
      <template v-else>
        <!-- Sticky Top Bar -->
        <div class="top-bar">
          <div class="progress-track">
            <div class="progress-bar" :style="{ width: (progress * 100) + '%' }"></div>
          </div>
          <div class="stats-bar">
            <span class="stat">{{ navStore.currentChapterData?.chapterTitle }}</span>
            <span class="stat">{{ typedWords }} / {{ totalWords }}</span>
            <span class="stat">{{ Math.round(progress * 100) }}%</span>
            <select
              class="difficulty-select"
              :value="navStore.difficulty"
              @change="navStore.setDifficulty(($event.target as HTMLSelectElement).value)"
            >
              <option v-for="level in navStore.difficultyLevels" :key="level.id" :value="level.id">
                {{ level.label }}
              </option>
            </select>
            <button class="sound-btn" @click="toggleSound" :title="soundEnabled ? '关闭声音' : '开启声音'">
              {{ soundEnabled ? '🔊' : '🔇' }}
            </button>
          </div>
        </div>

        <!-- Book Reading Area -->
        <div class="book-area">
          <!-- Completed sentences -->
          <div
            v-for="(sentence, si) in completedSentences"
            :key="sentence.sentenceId"
            class="context-sentence completed-sentence"
          >
            <span
              v-for="word in sentence.words"
              :key="word.id"
              class="clickable-word completed-word"
              @click="handleWordClick(si, sentence.words.indexOf(word))"
            >{{ word.text }}{{ word.suffix }}</span>
          </div>

          <!-- Current typing box -->
          <div ref="typingBoxRef" class="typing-box" v-if="currentSentence && !isChunkComplete">
            <TypingLine
              :sentence="currentSentence"
              :current-word-index="currentWordIndex"
              :typed="typed"
              :word-states="wordStates"
              :error-word-id="errorWordId"
            />
          </div>

          <!-- Upcoming sentences -->
          <div
            v-for="(sentence, si) in upcomingSentences"
            :key="sentence.sentenceId"
            class="context-sentence upcoming-sentence"
          >
            <span
              v-for="word in sentence.words"
              :key="word.id"
              class="clickable-word upcoming-word"
              @click="handleWordClick(si + currentSentenceIndex + 1, sentence.words.indexOf(word))"
            >{{ word.text }}{{ word.suffix }}</span>
          </div>
        </div>

        <!-- Completion -->
        <div v-if="isChunkComplete" class="completion-overlay">
          <div class="completion-card">
            <h2>Chapter Complete!</h2>
            <p>You typed all {{ totalWords }} words correctly.</p>
            <button class="restart-btn" @click="restart">Practice Again</button>
          </div>
        </div>

        <!-- Hint -->
        <div class="hint" v-if="!isChunkComplete">
          <span class="hint-label">Next:</span>
          <span class="hint-char">{{ displayHint }}</span>
        </div>
      </template>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch, nextTick, onMounted } from 'vue'
import { useTypingStore } from '@/stores/typing'
import { useNavigationStore } from '@/stores/navigation'
import { useProgressStore } from '@/stores/progress'
import { useTypingEngine } from '@/composables/useTypingEngine'
import TypingLine from '@/components/TypingLine.vue'
import Sidebar from '@/components/Sidebar.vue'
import DictPanel from '@/components/DictPanel.vue'

const store = useTypingStore()
const navStore = useNavigationStore()
const progressStore = useProgressStore()
useTypingEngine()

const typingBoxRef = ref<HTMLElement | null>(null)
const soundEnabled = ref(localStorage.getItem('tw_sound_enabled') !== 'false')

function toggleSound() {
  soundEnabled.value = !soundEnabled.value
  localStorage.setItem('tw_sound_enabled', String(soundEnabled.value))
}

const currentSentenceIndex = computed(() => store.currentSentenceIndex)
const currentWordIndex = computed(() => store.currentWordIndex)
const typed = computed(() => store.typed)
const wordStates = computed(() => store.wordStates)
const errorWordId = computed(() => store.errorWordId)
const totalWords = computed(() => store.totalWords)
const typedWords = computed(() => store.typedWords)
const progress = computed(() => store.progress)
const isChunkComplete = computed(() => store.isChunkComplete)

const sentences = computed(() => store.chunk.sentences)

const currentSentence = computed(() => {
  const idx = currentSentenceIndex.value
  if (idx < sentences.value.length) return sentences.value[idx]
  return null
})

const completedSentences = computed(() => {
  return sentences.value.slice(0, currentSentenceIndex.value)
})

const upcomingSentences = computed(() => {
  return sentences.value.slice(currentSentenceIndex.value + 1)
})

const displayHint = computed(() => {
  const word = store.currentWord
  if (!word) return ''
  // Find the next letter character from current position
  for (let i = store.currentCharIndex; i < word.text.length; i++) {
    if (/[a-zA-Z]/.test(word.text[i])) return word.text[i]
  }
  return ''
})

function handleWordClick(sentenceIndex: number, wordIndex: number) {
  store.jumpTo(sentenceIndex, wordIndex)
  nextTick(() => {
    typingBoxRef.value?.scrollIntoView({ behavior: 'smooth', block: 'center' })
  })
}

// Auto-scroll typing box when sentence changes
watch(currentSentenceIndex, () => {
  nextTick(() => {
    typingBoxRef.value?.scrollIntoView({ behavior: 'smooth', block: 'center' })
  })
})

// Load chapter data into typing store when navigation changes
watch(() => navStore.currentChapterData, (data) => {
  if (data) {
    store.loadChunk(data)
    // Restore progress if available
    const saved = progressStore.load(navStore.currentBookId, navStore.currentChapterId)
    if (saved && !saved.completed && saved.lastSentenceIndex > 0) {
      store.jumpTo(saved.lastSentenceIndex, saved.lastWordIndex)
    }
  }
})

// Save progress on typing changes
watch([() => store.typedWords, () => store.currentSentenceIndex, () => store.currentWordIndex], () => {
  const bookId = navStore.currentBookId
  const chapterId = navStore.currentChapterId
  if (!bookId || !chapterId) return
  if (store.isChunkComplete) {
    progressStore.markComplete(bookId, chapterId, store.totalWords)
  } else {
    progressStore.save(
      bookId, chapterId,
      store.currentSentenceIndex,
      store.currentWordIndex,
      store.typedWords,
      store.totalWords,
    )
  }
})

onMounted(() => {
  navStore.fetchDifficultyLevels()
  navStore.fetchBooks()
})

function restart() {
  store.init()
}
</script>

<style scoped>
.typing-view {
  min-height: 100vh;
  display: flex;
  position: relative;
}

.main-content {
  flex: 1;
  margin-left: 280px;
  margin-right: 240px;
  display: flex;
  flex-direction: column;
  align-items: center;
  transition: margin-left 0.25s ease, margin-right 0.25s ease;
}

.main-content.sidebar-collapsed {
  margin-left: 44px;
}

/* Loading & Error */
.loading, .error-msg {
  margin-top: 40vh;
  color: #999;
  font-size: 1.1rem;
}

.error-msg {
  color: var(--accent-error, #dc2626);
}

/* Sticky Top Bar */
.top-bar {
  position: sticky;
  top: 0;
  z-index: 10;
  background: rgba(250, 246, 240, 0.95);
  backdrop-filter: blur(8px);
  border-bottom: 1px solid #e8e0d4;
}

.progress-track {
  width: 100%;
  height: 3px;
  background: var(--bg-secondary, #f5efe6);
}

.progress-bar {
  height: 100%;
  background: var(--accent-correct, #16a34a);
  transition: width 0.3s ease;
  border-radius: 0 2px 2px 0;
}

/* Stats Bar */
.stats-bar {
  width: 100%;
  max-width: 800px;
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px 24px;
  font-size: 0.78rem;
  color: #aaa;
  margin: 0 auto;
}

.stat {
  font-variant-numeric: tabular-nums;
}

.difficulty-select {
  margin-left: auto;
  padding: 2px 8px;
  border: 1px solid #ddd;
  border-radius: 4px;
  font-size: 0.75rem;
  color: #666;
  background: #fff;
  cursor: pointer;
  font-family: inherit;
  outline: none;
}

.difficulty-select:hover {
  border-color: var(--accent-current, #2563eb);
}

.difficulty-select:focus {
  border-color: var(--accent-current, #2563eb);
  box-shadow: 0 0 0 2px rgba(37, 99, 235, 0.1);
}

.sound-btn {
  background: none;
  border: 1px solid #ddd;
  border-radius: 4px;
  padding: 2px 6px;
  cursor: pointer;
  font-size: 0.85rem;
  line-height: 1;
  transition: border-color 0.15s;
}

.sound-btn:hover {
  border-color: var(--accent-current, #2563eb);
}

/* Book Reading Area */
.book-area {
  flex: 1;
  width: 100%;
  max-width: 700px;
  padding: 24px 24px 120px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

/* Context Sentences */
.context-sentence {
  padding: 4px 0;
  line-height: 1.8;
  font-size: 1rem;
  font-family: 'Georgia', 'Noto Serif SC', serif;
}

.completed-sentence {
  color: var(--accent-correct, #16a34a);
  opacity: 0.6;
}

.upcoming-sentence {
  color: #bbb;
}

/* Clickable words */
.clickable-word {
  cursor: pointer;
  border-radius: 2px;
  transition: background 0.15s;
}

.clickable-word:hover {
  background: rgba(37, 99, 235, 0.08);
}

/* Typing Box */
.typing-box {
  margin: 12px 0;
  padding: 20px 28px;
  border: 2px solid var(--accent-current, #2563eb);
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.85);
  box-shadow: 0 2px 16px rgba(37, 99, 235, 0.08);
  scroll-margin: 40vh;
}

/* Completion Overlay */
.completion-overlay {
  position: fixed;
  inset: 0;
  background: rgba(250, 246, 240, 0.92);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 100;
  animation: fadeIn 0.4s ease;
}

.completion-card {
  background: white;
  padding: 48px 64px;
  border-radius: 16px;
  text-align: center;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
}

.completion-card h2 {
  font-size: 2rem;
  margin: 0 0 12px;
  color: var(--accent-correct, #16a34a);
}

.completion-card p {
  color: #888;
  margin: 0 0 24px;
}

.restart-btn {
  background: var(--accent-current, #2563eb);
  color: white;
  border: none;
  padding: 10px 32px;
  border-radius: 8px;
  font-size: 1rem;
  cursor: pointer;
  font-family: inherit;
  transition: background 0.2s;
}

.restart-btn:hover {
  background: #1d4ed8;
}

/* Hint */
.hint {
  position: fixed;
  bottom: 24px;
  left: 50%;
  transform: translateX(-50%);
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 0.85rem;
  color: #999;
  background: white;
  padding: 8px 20px;
  border-radius: 20px;
  box-shadow: 0 1px 8px rgba(0, 0, 0, 0.06);
  z-index: 10;
}

.hint-label {
  font-weight: 500;
}

.hint-char {
  display: inline-block;
  width: 24px;
  height: 24px;
  line-height: 24px;
  text-align: center;
  background: var(--bg-secondary, #f5efe6);
  border-radius: 4px;
  font-weight: 600;
  color: var(--text-primary, #2c2c2c);
  font-size: 0.9rem;
  text-transform: lowercase;
}

@keyframes fadeIn {
  from { opacity: 0; }
  to { opacity: 1; }
}
</style>
