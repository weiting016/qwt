import type { Chunk } from '@/types/chunk'

export const demoChunk: Chunk = {
  bookId: 'project-hail-mary',
  chunkIndex: 0,
  sentences: [
    {
      sentenceId: 's1',
      originalText: "What's two plus two?",
      words: [
        {
          id: 's1-w1',
          text: "What's",
          suffix: '',
          isBasic: true,
          translation: null,
          phonetic: null
        },
        {
          id: 's1-w2',
          text: 'two',
          suffix: '',
          isBasic: true,
          translation: null,
          phonetic: null
        },
        {
          id: 's1-w3',
          text: 'plus',
          suffix: '',
          isBasic: true,
          translation: null,
          phonetic: null
        },
        {
          id: 's1-w4',
          text: 'two',
          suffix: '?',
          isBasic: true,
          translation: null,
          phonetic: null
        }
      ]
    },
    {
      sentenceId: 's2',
      originalText: 'Something about the question irritates me.',
      words: [
        {
          id: 's2-w1',
          text: 'Something',
          suffix: '',
          isBasic: true,
          translation: null,
          phonetic: null
        },
        {
          id: 's2-w2',
          text: 'about',
          suffix: '',
          isBasic: true,
          translation: null,
          phonetic: null
        },
        {
          id: 's2-w3',
          text: 'the',
          suffix: '',
          isBasic: true,
          translation: null,
          phonetic: null
        },
        {
          id: 's2-w4',
          text: 'question',
          suffix: '',
          isBasic: false,
          translation: '问题',
          phonetic: '/ˈkwestʃən/'
        },
        {
          id: 's2-w5',
          text: 'irritates',
          suffix: '',
          isBasic: false,
          translation: '激怒',
          phonetic: '/ˈɪrɪteɪt/'
        },
        {
          id: 's2-w6',
          text: 'me',
          suffix: '.',
          isBasic: true,
          translation: null,
          phonetic: null
        }
      ]
    }
  ]
}
