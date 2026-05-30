<template>
  <span
    class="typing-word"
    :class="{
      'word-active': isCurrent,
      'word-correct': state === 'correct',
      'word-error': isError
    }"
  >
    <span class="word-chars">
      <span
        v-for="(char, index) in word.text"
        :key="index"
        class="char"
        :class="charClass(index)"
      >{{ char }}</span>
      <span
        v-if="word.suffix"
        class="char char-suffix"
        :class="{
          'char-correct': state === 'correct',
          'char-pending': state !== 'correct'
        }"
      >{{ word.suffix }}</span>
    </span>
    <!-- <span v-if="!word.isBasic && word.translation" class="word-translation">
      {{ word.translation }}
      <span v-if="word.phonetic" class="word-phonetic">{{ word.phonetic }}</span>
    </span> -->
  </span>
</template>

<script setup lang="ts">
import type { Word } from '@/types/chunk'
import type { WordState } from '@/stores/typing'

const props = defineProps<{
  word: Word
  state: WordState
  typedChars: string
  isCurrent: boolean
  isError: boolean
}>()

function isLetter(char: string): boolean {
  return /[a-zA-Z]/.test(char)
}

function charClass(index: number): string {
  if (index < props.typedChars.length) {
    return 'char-correct'
  }
  if (index === props.typedChars.length && props.isCurrent) {
    // If current char is not a letter (auto-skipped punctuation), show as correct
    if (!isLetter(props.word.text[index])) {
      return 'char-correct'
    }
    return 'char-current'
  }
  return 'char-pending'
}
</script>

<style scoped>
.typing-word {
  display: inline-flex;
  flex-direction: column;
  align-items: center;
  margin: 0 4px;
  padding: 2px 1px;
  border-radius: 4px;
  transition: all 0.2s ease;
  position: relative;
}

.word-chars {
  display: inline-flex;
  font-size: 1.3rem;
  letter-spacing: 0.02em;
  white-space: nowrap;
}

.char {
  display: inline-block;
  font-family: 'Georgia', 'Noto Serif SC', serif;
  transition: color 0.15s ease;
}

.char-correct {
  color: var(--accent-correct);
}

.char-current {
  color: var(--text-primary);
  border-right: 2px solid var(--accent-current);
  animation: blink 1s infinite;
  margin-right: -2px;
  padding-right: 1px;
}

.char-pending {
  color: var(--text-dimmed);
}

.char-suffix {
  margin-left: 0;
}

.word-active {
  transform: scale(1.1);
  font-weight: 600;
}

.word-correct .char-correct {
  color: var(--accent-correct);
}

.word-error {
  animation: shake 0.3s ease;
}

.word-error .char {
  color: var(--accent-error) !important;
}

.word-translation {
  display: block;
  font-size: 0.65rem;
  color: #999;
  margin-top: 1px;
  font-weight: 400;
  letter-spacing: 0;
  white-space: nowrap;
}

.word-phonetic {
  color: #bbb;
  margin-left: 3px;
  font-style: italic;
}

@keyframes shake {
  0%, 100% { transform: translateX(0); }
  25% { transform: translateX(-4px); }
  75% { transform: translateX(4px); }
}

@keyframes blink {
  0%, 100% { border-color: var(--accent-current); }
  50% { border-color: transparent; }
}
</style>
