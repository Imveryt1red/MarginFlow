/** Рисование интерфейса целыми пикселями: шрифт, перенос строк, рамки, иконки, полоски. */
import font from '../../assets/font/polustanok.json'
import { image } from './art.ts'
import { Pal, type BarColors } from './pal.ts'

/** x, y, ширина, высота, сдвиг сверху, шаг. */
type Glyph = [number, number, number, number, number, number]
const GLYPHS = new Map(Object.entries(font as unknown as Record<string, Glyph>))
const UNKNOWN = GLYPHS.get('?')!

/** Высота заглавной буквы: текст ставится по её верхнему краю. */
export const CAP = 7
const EDGE = 7

/** Сюда попадает текст, который не поместился. Проверка экранов требует, чтобы список был пуст. */
export const overflows = new Set<string>()

/** Лист глифов, окрашенный в нужный цвет палитры. */
const inks = new Map<string, HTMLCanvasElement>()

function ink(color: string): HTMLCanvasElement {
  let sheet = inks.get(color)
  if (!sheet) {
    const source = image('font/polustanok')
    sheet = document.createElement('canvas')
    sheet.width = source.width
    sheet.height = source.height
    const ctx = sheet.getContext('2d')!
    ctx.drawImage(source, 0, 0)
    ctx.globalCompositeOperation = 'source-in'
    ctx.fillStyle = color
    ctx.fillRect(0, 0, sheet.width, sheet.height)
    inks.set(color, sheet)
  }
  return sheet
}

export function textWidth(value: string): number {
  let width = 0
  for (const ch of value) width += (GLYPHS.get(ch) ?? UNKNOWN)[5]
  return width
}

/** Делит текст на строки не шире limit пикселей, перенос только по пробелам. */
export function wrap(value: string, limit: number): string[] {
  const lines: string[] = []
  let line = ''
  for (const word of value.split(' ').filter(Boolean)) {
    const candidate = line ? `${line} ${word}` : word
    if (!line || textWidth(candidate) <= limit) {
      line = candidate
    } else {
      lines.push(line)
      line = word
    }
  }
  if (line) lines.push(line)
  return lines
}

export class Brush {
  constructor(private readonly ctx: CanvasRenderingContext2D) {
    ctx.imageSmoothingEnabled = false
  }

  clear(): void {
    this.ctx.clearRect(0, 0, this.ctx.canvas.width, this.ctx.canvas.height)
  }

  rect(x: number, y: number, w: number, h: number, color: string): void {
    this.ctx.fillStyle = color
    this.ctx.fillRect(x, y, w, h)
  }

  /** Пишет строку и возвращает её ширину. maxWidth только проверяется. */
  text(x: number, y: number, value: string, color: string, maxWidth = Infinity): number {
    const width = textWidth(value)
    if (width > maxWidth) overflows.add(`«${value}»: ширина ${width} из ${maxWidth}`)
    this.glyphs(x + 1, y + 1, value, Pal.shadow)
    this.glyphs(x, y, value, color)
    return width
  }

  textRight(right: number, y: number, value: string, color: string): number {
    return this.text(right - textWidth(value), y, value, color)
  }

  textCenter(center: number, y: number, value: string, color: string, maxWidth = Infinity): number {
    return this.text(Math.floor(center - textWidth(value) / 2), y, value, color, maxWidth)
  }

  icon(name: string, x: number, y: number): void {
    this.ctx.drawImage(image(`icons/${name}`), x, y)
  }

  /** Рамка assets/ui/<name>.png: углы остаются как есть, середина тянется. */
  box(name: string, x: number, y: number, w: number, h: number): void {
    const img = image(`ui/${name}`)
    const foot = name.startsWith('button') ? EDGE + 1 : EDGE
    const cols = [[0, EDGE, x, EDGE], [EDGE, img.width - EDGE * 2, x + EDGE, w - EDGE * 2], [img.width - EDGE, EDGE, x + w - EDGE, EDGE]]
    const rows = [[0, EDGE, y, EDGE], [EDGE, img.height - EDGE - foot, y + EDGE, h - EDGE - foot], [img.height - foot, foot, y + h - foot, foot]]
    for (const [sx, sw, dx, dw] of cols) {
      for (const [sy, sh, dy, dh] of rows) {
        if (dw > 0 && dh > 0) this.ctx.drawImage(img, sx, sy, sw, sh, dx, dy, dw, dh)
      }
    }
  }

  bar(x: number, y: number, w: number, h: number, ratio: number, colors: BarColors): void {
    this.rect(x, y, w, h, Pal.shadow)
    x += 1; y += 1; w -= 2; h -= 2
    this.rect(x, y, w, h, Pal.barBack[1])
    this.rect(x, y, w, 1, Pal.barBack[0])
    const fill = ratio > 0 ? Math.max(1, Math.min(w, Math.round(w * ratio))) : 0
    if (fill > 0) {
      this.rect(x, y, fill, h, colors[1])
      this.rect(x, y, fill, 2, colors[0])
      this.rect(x, y + h - 2, fill, 2, colors[2])
    }
    // деления по четвертям, чтобы значение читалось на глаз
    for (let i = 1; i < 4; i++) this.rect(x + Math.round((w * i) / 4), y + h - 2, 1, 2, Pal.shadow)
  }

  private glyphs(x: number, y: number, value: string, color: string): void {
    const sheet = ink(color)
    for (const ch of value) {
      const [gx, gy, w, h, top, step] = GLYPHS.get(ch) ?? UNKNOWN
      if (w > 0) this.ctx.drawImage(sheet, gx, gy, w, h, x, y + top, w, h)
      x += step
    }
  }
}
