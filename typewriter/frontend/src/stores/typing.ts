import { ref, computed } from 'vue'
import { defineStore } from 'pinia'
import type { Chunk, Word } from '@/types/chunk'
import { demoChunk } from '@/data/demo'

export type WordState = 'pending' | 'active' | 'correct' | 'error'

export const useTypingStore = defineStore('typing', () => {
  // ── State ──────────────────────────────────────────────────────
  const chunk = ref<Chunk>(demoChunk)
  const currentSentenceIndex = ref(0)
  const currentWordIndex = ref(0)
  const currentCharIndex = ref(0)
  const typed = ref<Map<string, string>>(new Map())
  const wordStates = ref<Map<string, WordState>>(new Map())
  const isShaking = ref(false)
  const errorWordId = ref<string | null>(null)

  // ── Initialization ────────────────────────────────────────────
  function init() {
    chunk.value = demoChunk
    currentSentenceIndex.value = 0
    currentWordIndex.value = 0
    currentCharIndex.value = 0
    typed.value = new Map()
    wordStates.value = new Map()
    isShaking.value = false
    errorWordId.value = null

    // Mark all words as pending, first word as active
    for (const sentence of chunk.value.sentences) {
      for (const word of sentence.words) {
        wordStates.value.set(word.id, 'pending')
      }
    }
    const firstWord = chunk.value.sentences[0].words[0]
    if (firstWord) {
      wordStates.value.set(firstWord.id, 'active')
      skipPurePunctuationWords()
    }
  }

  // ── Helpers ───────────────────────────────────────────────────
  function isLetter(char: string): boolean {
    return /[a-zA-Z]/.test(char)
  }

  function skipNonLetters(word: Word) {
    while (currentCharIndex.value < word.text.length && !isLetter(word.text[currentCharIndex.value])) {
      const current = typed.value.get(word.id) ?? ''
      typed.value.set(word.id, current + word.text[currentCharIndex.value])
      currentCharIndex.value++
    }
  }

  function advanceToNextWord() {
    const sentence = chunk.value.sentences[currentSentenceIndex.value]
    if (currentWordIndex.value + 1 < sentence.words.length) {
      currentWordIndex.value++
    } else if (currentSentenceIndex.value + 1 < chunk.value.sentences.length) {
      currentSentenceIndex.value++
      currentWordIndex.value = 0
    }
    const nextWord = currentWord.value
    if (nextWord) {
      wordStates.value.set(nextWord.id, 'active')
    }
    return nextWord
  }

  function skipPurePunctuationWords() {
    // Skip words that are entirely punctuation (e.g. standalone quotes)
    let word = currentWord.value
    while (word) {
      skipNonLetters(word)
      if (currentCharIndex.value >= word.text.length) {
        wordStates.value.set(word.id, 'correct')
        currentCharIndex.value = 0
        word = advanceToNextWord()
      } else {
        break
      }
    }
  }
  function flattenWords(): Word[] {
    const words: Word[] = []
    for (const sentence of chunk.value.sentences) {
      for (const word of sentence.words) {
        words.push(word)
      }
    }
    return words
  }

  function totalWordsInChunk(): number {
    let count = 0
    for (const sentence of chunk.value.sentences) {
      count += sentence.words.length
    }
    return count
  }

  // ── Getters ───────────────────────────────────────────────────
  const currentWord = computed<Word | null>(() => {
    const sentences = chunk.value.sentences
    if (currentSentenceIndex.value >= sentences.length) return null
    const sentence = sentences[currentSentenceIndex.value]
    if (currentWordIndex.value >= sentence.words.length) return null
    return sentence.words[currentWordIndex.value]
  })

  const expectedChar = computed<string | null>(() => {
    const word = currentWord.value
    if (!word) return null
    if (currentCharIndex.value >= word.text.length) return null
    return word.text[currentCharIndex.value]
  })

  const totalWords = computed(() => totalWordsInChunk())

  const typedWords = computed(() => {
    let count = 0
    for (const sentence of chunk.value.sentences) {
      for (const word of sentence.words) {
        if (wordStates.value.get(word.id) === 'correct') {
          count++
        }
      }
    }
    return count
  })

  const progress = computed(() => {
    const total = totalWords.value
    if (total === 0) return 0
    return typedWords.value / total
  })

  const isChunkComplete = computed(() => {
    const sentences = chunk.value.sentences
    if (sentences.length === 0) return false
    const lastSentence = sentences[sentences.length - 1]
    const lastWord = lastSentence.words[lastSentence.words.length - 1]
    return wordStates.value.get(lastWord.id) === 'correct'
  })

  // ── Action: handleKeyPress ────────────────────────────────────
  function handleKeyPress(key: string): { success: boolean; completedWord: Word | null } {
    const word = currentWord.value
    if (!word) return { success: false, completedWord: null }

    // ── Backspace ────────────────────────────────────────
    if (key === 'Backspace') {
      if (currentCharIndex.value > 0) {
        currentCharIndex.value--
        const current = typed.value.get(word.id) ?? ''
        typed.value.set(word.id, current.slice(0, -1))
      }
      return { success: true, completedWord: null }
    }

    // ── Ignore invalid keys ──────────────────────────────
    if (key.length !== 1) return { success: false, completedWord: null }
    if (!/^[a-zA-Z'\-]$/.test(key)) return { success: false, completedWord: null }

    const expected = word.text[currentCharIndex.value]

    if (key.toLowerCase() === expected.toLowerCase()) {
      // ── Correct key (case-insensitive) ──────────────────
      const current = typed.value.get(word.id) ?? ''
      typed.value.set(word.id, current + expected) // store original casing
      currentCharIndex.value++

      // Auto-skip non-letter chars (apostrophes, hyphens, etc.)
      skipNonLetters(word)

      // Word completed?
      if (currentCharIndex.value >= word.text.length) {
        wordStates.value.set(word.id, 'correct')
        currentCharIndex.value = 0

        const completedWord = word

        // Advance to next word
        const sentence = chunk.value.sentences[currentSentenceIndex.value]
        if (currentWordIndex.value + 1 < sentence.words.length) {
          currentWordIndex.value++
        } else if (currentSentenceIndex.value + 1 < chunk.value.sentences.length) {
          currentSentenceIndex.value++
          currentWordIndex.value = 0
        }
        // else: chunk is complete, currentWord will be null

        // Set next word as active
        const nextWord = currentWord.value
        if (nextWord) {
          wordStates.value.set(nextWord.id, 'active')
          skipPurePunctuationWords()
        }

        return { success: true, completedWord }
      }

      return { success: true, completedWord: null }
    } else {
      // ── Wrong key ──────────────────────────────────────
      isShaking.value = true
      errorWordId.value = word.id
      typed.value.set(word.id, '')
      currentCharIndex.value = 0
      wordStates.value.set(word.id, 'error')

      setTimeout(() => {
        isShaking.value = false
        errorWordId.value = null
        // Restore to active if still the current word
        const w = currentWord.value
        if (w) {
          wordStates.value.set(w.id, 'active')
        }
      }, 300)

      return { success: false, completedWord: null }
    }
  }

  // ── Load external chunk ──────────────────────────────────────
  function loadChunk(newChunk: Chunk) {
    chunk.value = newChunk
    currentSentenceIndex.value = 0
    currentWordIndex.value = 0
    currentCharIndex.value = 0
    typed.value = new Map()
    wordStates.value = new Map()
    isShaking.value = false
    errorWordId.value = null

    for (const sentence of newChunk.sentences) {
      for (const word of sentence.words) {
        wordStates.value.set(word.id, 'pending')
      }
    }
    const firstWord = newChunk.sentences[0]?.words[0]
    if (firstWord) {
      wordStates.value.set(firstWord.id, 'active')
      skipPurePunctuationWords()
    }
  }

  // ── Jump to a specific word ──────────────────────────────────
  function jumpTo(sentenceIndex: number, wordIndex: number) {
    for (let si = 0; si < sentenceIndex; si++) {
      for (const w of chunk.value.sentences[si].words) {
        wordStates.value.set(w.id, 'correct')
        typed.value.set(w.id, w.text)
      }
    }
    for (let wi = 0; wi < wordIndex; wi++) {
      const w = chunk.value.sentences[sentenceIndex].words[wi]
      wordStates.value.set(w.id, 'correct')
      typed.value.set(w.id, w.text)
    }

    currentSentenceIndex.value = sentenceIndex
    currentWordIndex.value = wordIndex
    currentCharIndex.value = 0

    // Clear typed for current and remaining words
    for (let si = sentenceIndex; si < chunk.value.sentences.length; si++) {
      const startWi = si === sentenceIndex ? wordIndex : 0
      for (let wi = startWi; wi < chunk.value.sentences[si].words.length; wi++) {
        const w = chunk.value.sentences[si].words[wi]
        if (wi === startWi) {
          wordStates.value.set(w.id, 'active')
          if (si === sentenceIndex) skipPurePunctuationWords()
        } else {
          wordStates.value.set(w.id, 'pending')
        }
        typed.value.set(w.id, '')
      }
    }
  }

  // ── Initialize on creation ────────────────────────────────────
  init()

  return {
    // state
    chunk,
    currentSentenceIndex,
    currentWordIndex,
    currentCharIndex,
    typed,
    wordStates,
    isShaking,
    errorWordId,
    // getters
    currentWord,
    expectedChar,
    totalWords,
    typedWords,
    progress,
    isChunkComplete,
    // actions
    handleKeyPress,
    loadChunk,
    jumpTo,
    init
  }
})
