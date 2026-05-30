import { reactive } from 'vue'
import { defineStore } from 'pinia'

interface ChapterProgress {
  lastSentenceIndex: number
  lastWordIndex: number
  completedWords: number
  totalWords: number
  completed: boolean
}

function storageKey(bookId: string, chapterId: string): string {
  return `tw_prog_${bookId}_${chapterId}`
}

export const useProgressStore = defineStore('progress', () => {
  const cache = reactive<Record<string, ChapterProgress>>({})

  function load(bookId: string, chapterId: string): ChapterProgress | null {
    const key = storageKey(bookId, chapterId)
    if (cache[key]) return cache[key]
    try {
      const raw = localStorage.getItem(key)
      if (raw) {
        cache[key] = JSON.parse(raw)
        return cache[key]
      }
    } catch {}
    return null
  }

  function save(
    bookId: string,
    chapterId: string,
    sentenceIndex: number,
    wordIndex: number,
    completedWords: number,
    totalWords: number,
  ) {
    const key = storageKey(bookId, chapterId)
    const progress: ChapterProgress = {
      lastSentenceIndex: sentenceIndex,
      lastWordIndex: wordIndex,
      completedWords,
      totalWords,
      completed: completedWords >= totalWords,
    }
    cache[key] = progress
    localStorage.setItem(key, JSON.stringify(progress))
  }

  function markComplete(bookId: string, chapterId: string, totalWords: number) {
    save(bookId, chapterId, 0, 0, totalWords, totalWords)
  }

  function getCompletionRatio(bookId: string, chapterId: string): number {
    const p = load(bookId, chapterId)
    if (!p || p.totalWords === 0) return 0
    return p.completedWords / p.totalWords
  }

  function isComplete(bookId: string, chapterId: string): boolean {
    const p = load(bookId, chapterId)
    return p?.completed ?? false
  }

  return { load, save, markComplete, getCompletionRatio, isComplete }
})
