import type Phaser from 'phaser'

/**
 * Держит кадр по центру окна и увеличивает его в целое число раз.
 * Считаем в физических пикселях экрана: на телефоне их в 2–4 раза больше, чем пикселей страницы.
 */
export function keepWholePixels(game: Phaser.Game): void {
  const fit = () => {
    const density = window.devicePixelRatio || 1
    const { width, height } = game.scale
    const screenWidth = Math.round(window.innerWidth * density)
    const screenHeight = Math.round(window.innerHeight * density)
    const zoom = Math.max(1, Math.floor(Math.min(screenWidth / width, screenHeight / height)))
    const margin = (free: number) => `${Math.max(0, Math.floor(free / 2)) / density}px`
    game.canvas.style.marginLeft = margin(screenWidth - width * zoom)
    game.canvas.style.marginTop = margin(screenHeight - height * zoom)
    game.scale.setZoom(zoom / density)
  }
  window.addEventListener('resize', fit)
  fit()
}
