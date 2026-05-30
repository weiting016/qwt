import { ref, computed } from 'vue'
import { defineStore } from 'pinia'
import type { BookInfo, ChapterInfo, Chunk } from '@/types/chunk'
import { useProgressStore } from './progress'

export const useNavigationStore = defineStore('navigation', () => {
  const books = ref<BookInfo[]>([])
  const currentBookId = ref<string>('')
  const currentChapterId = ref<string>('')
  const currentChapterData = ref<Chunk | null>(null)
  const isLoading = ref(false)
  const error = ref<string | null>(null)
  const sidebarCollapsed = ref(false)
  const difficulty = ref('cet4')
  const difficultyLevels = ref<{ id: string; label: string; order: number }[]>([])

  async function fetchDifficultyLevels() {
    try {
      const res = await fetch('/api/difficulty-levels')
      if (res.ok) {
        difficultyLevels.value = await res.json()
      }
    } catch {}
  }

  const currentBook = computed(() =>
    books.value.find(b => b.bookId === currentBookId.value) ?? null
  )

  const chapters = computed<ChapterInfo[]>(() =>
    currentBook.value?.chapters ?? []
  )

  async function fetchBooks() {
    isLoading.value = true
    error.value = null
    try {
      const res = await fetch('/api/books')
      if (!res.ok) throw new Error(`HTTP ${res.status}`)
      books.value = await res.json()
      if (books.value.length > 0 && !currentBookId.value) {
        await selectBook(books.value[0].bookId)
      }
    } catch (e: any) {
      error.value = e.message
    } finally {
      isLoading.value = false
    }
  }

  async function selectBook(bookId: string) {
    currentBookId.value = bookId
    currentChapterId.value = ''
    currentChapterData.value = null
    const book = books.value.find(b => b.bookId === bookId)
    if (book && book.chapters.length > 0) {
      // Find last incomplete chapter, or first chapter
      const progressStore = useProgressStore()
      let targetChapter = book.chapters[0]
      for (const ch of book.chapters) {
        const p = progressStore.load(bookId, ch.chapterId)
        if (p && !p.completed) {
          targetChapter = ch
          break
        }
        if (!p) {
          targetChapter = ch
          break
        }
      }
      await selectChapter(targetChapter.chapterId)
    }
  }

  async function selectChapter(chapterId: string) {
    currentChapterId.value = chapterId
    currentChapterData.value = null
    isLoading.value = true
    error.value = null
    try {
      const res = await fetch(`/api/books/${currentBookId.value}/chapters/${chapterId}?difficulty=${difficulty.value}`)
      if (!res.ok) throw new Error(`HTTP ${res.status}`)
      currentChapterData.value = await res.json()
    } catch (e: any) {
      error.value = e.message
    } finally {
      isLoading.value = false
    }
  }

  async function setDifficulty(level: string) {
    difficulty.value = level
    if (currentBookId.value && currentChapterId.value) {
      await selectChapter(currentChapterId.value)
    }
  }

  return {
    books,
    currentBookId,
    currentChapterId,
    currentChapterData,
    chapters,
    currentBook,
    isLoading,
    error,
    sidebarCollapsed,
    difficulty,
    difficultyLevels,
    fetchBooks,
    fetchDifficultyLevels,
    selectBook,
    selectChapter,
    setDifficulty,
  }
})
