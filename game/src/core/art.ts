/** Картинки игры. Ключ — путь внутри assets без расширения, например icons/btn_attack. */
import type Phaser from 'phaser'

const urls = import.meta.glob<string>('../../assets/**/*.png', { eager: true, import: 'default' })
const images = new Map<string, HTMLImageElement>()

/** Ширина кадра там, где он не квадратный. Остальные полосы делятся на квадраты. */
const FRAME_WIDTH: Record<string, number> = { 'fx/campfire': 24, 'ui/detector': 48 }
const STRIPS = /^(characters|mutants|anomalies|fx)\//
const NOT_STRIPS = /^fx\/shadow_/

export async function loadArt(): Promise<void> {
  await Promise.all(Object.entries(urls).map(async ([path, url]) => {
    const image = new Image()
    image.src = url
    await image.decode()
    images.set(path.replace(/^.*\/assets\//, '').replace(/\.png$/, ''), image)
  }))
}

export function image(key: string): HTMLImageElement {
  const found = images.get(key)
  if (!found) throw new Error(`Нет картинки ${key}`)
  return found
}

export const hasImage = (key: string): boolean => images.has(key)

/** Отдаёт картинки Phaser. Иконки и рамки рисует Brush, им текстуры не нужны. */
export function registerTextures(textures: Phaser.Textures.TextureManager): void {
  for (const [key, img] of images) {
    if (key in FRAME_WIDTH || (STRIPS.test(key) && !NOT_STRIPS.test(key))) {
      textures.addSpriteSheet(key, img, { frameWidth: FRAME_WIDTH[key] ?? img.height, frameHeight: img.height })
    } else {
      textures.addImage(key, img)
    }
  }
}
