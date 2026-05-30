export function useAudio() {
  function speak(text: string) {
    if (localStorage.getItem('tw_sound_enabled') === 'false') return
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel()
      const utterance = new SpeechSynthesisUtterance(text)
      utterance.lang = 'en-US'
      utterance.rate = 0.9
      window.speechSynthesis.speak(utterance)
    }
  }

  return { speak }
}
