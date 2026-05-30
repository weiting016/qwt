<template>
  <div class="typing-line">
    <TypingWord
      v-for="word in sentence.words"
      :key="word.id"
      :word="word"
      :state="wordStates.get(word.id) ?? 'pending'"
      :typed-chars="typed.get(word.id) ?? ''"
      :is-current="word.id === currentWordId"
      :is-error="word.id === errorWordId"
    />
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import type { Sentence } from '@/types/chunk'
import type { WordState } from '@/stores/typing'
import TypingWord from './TypingWord.vue'

const props = defineProps<{
  sentence: Sentence
  currentWordIndex: number
  typed: Map<string, string>
  wordStates: Map<string, WordState>
  errorWordId: string | null
}>()

const currentWordId = computed(() => {
  if (props.currentWordIndex >= 0 && props.currentWordIndex < props.sentence.words.length) {
    return props.sentence.words[props.currentWordIndex].id
  }
  return null
})
</script>

<style scoped>
.typing-line {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: center;
  gap: 4px 0;
  padding: 16px 0;
  line-height: 2.5;
}
</style>
