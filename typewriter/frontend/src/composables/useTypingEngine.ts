import { onMounted, onUnmounted } from 'vue'
import { useTypingStore } from '@/stores/typing'
import { useAudio } from './useAudio'

export function useTypingEngine() {
  const store = useTypingStore()
  const { speak } = useAudio()

  function onKeyDown(e: KeyboardEvent) {
    // Ignore modifier combos
    if (e.ctrlKey || e.altKey || e.metaKey) return
    // Ignore function keys and other non-character keys (except Backspace)
    if (e.key.length > 1 && e.key !== 'Backspace') return

    e.preventDefault()

    const result = store.handleKeyPress(e.key)
    if (result.completedWord) {
      speak(result.completedWord.text)
    }
  }

  onMounted(() => window.addEventListener('keydown', onKeyDown))
  onUnmounted(() => window.removeEventListener('keydown', onKeyDown))
}
