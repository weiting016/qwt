export interface Word {
  id: string
  text: string
  suffix: string
  isBasic: boolean
  translation: string | null
  phonetic: string | null
}

export interface Sentence {
  sentenceId: string
  originalText: string
  words: Word[]
}

export interface Chunk {
  bookId: string
  chapterId: string
  chapterTitle: string
  chapterIndex: number
  sentences: Sentence[]
}

export interface ChapterInfo {
  chapterId: string
  title: string
  index: number
}

export interface BookInfo {
  bookId: string
  title: string
  author: string
  chapters: ChapterInfo[]
}
