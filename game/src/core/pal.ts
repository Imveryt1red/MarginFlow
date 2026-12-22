/** Смысловые имена цветов. Все значения берутся из palette/palette.json. */
import palette from '../../palette/palette.json'

export type Family = keyof typeof palette
export type Tone = 'good' | 'bad' | 'warn' | 'info'
/** Полоска: блик, основной цвет, тень. */
export type BarColors = readonly [string, string, string]

export function pick(family: Family, number: number): string {
  const hex = palette[family][number - 1]
  if (hex === undefined) throw new Error(`В палитре нет цвета ${family} ${number}`)
  return '#' + hex
}

const bar = (family: Family, a: number, b: number, c: number): BarColors => [pick(family, a), pick(family, b), pick(family, c)]

export const Pal = {
  text: pick('ui', 1),
  textSoft: pick('ui', 6),
  textOld: pick('ui', 11),
  textOff: pick('ui', 16),
  shadow: pick('ui', 32),
  back: pick('ui', 32),
  accent: pick('light', 5),
  line: pick('ui', 18),
  logFresh: pick('ui', 26),
  logFlash: pick('ui', 23),

  health: bar('blood', 5, 9, 14),
  stamina: bar('neon', 11, 13, 15),
  radiation: bar('radiation', 4, 9, 14),
  hunger: bar('light', 11, 16, 18),
  progress: bar('anomaly', 18, 19, 21),
  barBack: [pick('ui', 30), pick('ui', 28)] as const,
}

/** Цвет подписи об изменении: хорошее, плохое, внимание или просто сведения. */
export const TONES: Record<Tone, string> = {
  good: pick('nature', 7),
  bad: pick('blood', 4),
  warn: pick('light', 10),
  info: pick('anomaly', 17),
}
