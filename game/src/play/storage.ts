/** Одно сохранение в памяти браузера. Там, где она закрыта, игра идёт без сохранения. */
const KEY = 'zatishye.save'

export function readSave(): string | null {
  try {
    return localStorage.getItem(KEY)
  } catch {
    return null
  }
}

/** false — записать не удалось. */
export function writeSave(text: string): boolean {
  try {
    localStorage.setItem(KEY, text)
    return true
  } catch {
    return false
  }
}
