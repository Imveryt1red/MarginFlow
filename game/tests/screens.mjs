/**
 * Проверка экранов в настоящем браузере. Сначала соберите игру: npm run build
 *
 *   node tests/screens.mjs [--out=папка]
 *
 * Открывает собранный файл в окнах разных размеров и на каждом: показывает все экраны,
 * листает списки, нажимает все кнопки мышью, касанием и клавишами, проверяет, что текст
 * помещается, а пиксели игры целые. С --out сохраняет скриншоты. Код выхода 1 — есть ошибки.
 */
import { mkdirSync } from 'node:fs'
import { createRequire } from 'node:module'
import { fileURLToPath } from 'node:url'

const { chromium } = createRequire(import.meta.url)('playwright')

const GAME = new URL('../builds/web/index.html', import.meta.url).href
const OUT = process.argv.find((arg) => arg.startsWith('--out='))?.slice(6)
const FRAME = { width: 270, height: 480 }

/** zoom — во сколько раз должна вырасти картинка в физических пикселях. */
const WINDOWS = [
  { name: 'window', width: 540, height: 960, density: 1, zoom: 2 },
  { name: 'phone', width: 360, height: 800, density: 3, zoom: 4, touch: true },
  { name: 'laptop', width: 1280, height: 720, density: 1.5, zoom: 2 },
  { name: 'small', width: 320, height: 568, density: 2, zoom: 2, touch: true },
]

async function check(browser, size, fail) {
  const context = await browser.newContext({
    viewport: { width: size.width, height: size.height }, deviceScaleFactor: size.density, hasTouch: !!size.touch,
  })
  const page = await context.newPage()
  page.on('pageerror', (error) => fail(`сбой: ${error.message}`))
  page.on('console', (message) => { if (message.type() === 'error') fail(`консоль: ${message.text()}`) })
  await page.goto(GAME)
  await page.waitForFunction(() => window.demo, null, { timeout: 8000 })
  const cdp = await context.newCDPSession(page)

  const order = await page.evaluate(() => window.demo.order)
  const open = (id) => page.evaluate((name) => window.demo.open(name), id)
  const current = () => page.evaluate(() => window.demo.current)
  const buttons = () => page.evaluate(() => window.demo.scene.buttons.buttons.map((b) => ({
    id: b.info?.id, reason: b.info?.reason, x: b.x + b.width / 2, y: b.y + b.height / 2,
  })))
  const last = () => page.evaluate(() => window.demo.scene.journal.last?.text)
  const expect = async (id, what) => {
    const now = await current()
    if (now !== id) fail(`${what}: открыт экран ${now} вместо ${id}`)
  }
  const shoot = async (name) => {
    if (!OUT) return
    mkdirSync(`${OUT}/${size.name}`, { recursive: true })
    await page.screenshot({ path: `${OUT}/${size.name}/${name}.png` })
  }

  // Кадр увеличен в целое число раз и стоит ровно по пикселям экрана.
  const box = await page.evaluate(() => {
    const r = document.querySelector('canvas').getBoundingClientRect()
    return { x: r.x, y: r.y, width: r.width, height: r.height }
  })
  for (const side of ['width', 'height']) {
    const zoom = (box[side] * size.density) / FRAME[side]
    if (Math.abs(zoom - size.zoom) > 0.001) fail(`масштаб ${side} ${zoom} вместо ${size.zoom}`)
  }
  for (const side of ['x', 'y']) {
    const at = box[side] * size.density
    if (Math.abs(at - Math.round(at)) > 0.02) fail(`кадр сдвинут на долю пикселя: ${side} = ${at}`)
  }
  const place = ({ x, y }) => ({ x: box.x + (x * box.width) / FRAME.width, y: box.y + (y * box.height) / FRAME.height })
  const finger = async (type, point) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: point ? [point] : [] })
  const press = async (at) => {
    const point = place(at)
    if (size.touch) {
      await finger('touchStart', point)
      await finger('touchEnd')
    } else {
      await page.mouse.click(point.x, point.y)
    }
  }

  for (const [i, id] of order.entries()) {
    await open(id)
    await page.waitForTimeout(id === 'detector' ? 480 : 300) // детектор снимаем в момент вспышки
    await shoot(`${String(i + 1).padStart(2, '0')}_${id}`)
    const set = await buttons()
    if (set.length !== 4 || set.some((b) => !b.id)) fail(`${id}: кнопок не четыре`)
    for (const button of set) {
      await open(id)
      const before = await last()
      await press(button)
      await page.waitForTimeout(40)
      if (button.reason) {
        await expect(id, `${id}/${button.id}`)
        if ((await last()) !== button.reason) fail(`${id}/${button.id}: причина не показана`)
      } else if (['attack', 'defend', 'medkit', 'bolt', 'bypass', 'risk', 'rest', 'left', 'right'].includes(button.id)) {
        if ((await last()) === before) fail(`${id}/${button.id}: нет ответа на нажатие`)
      }
    }
    await open(id)
    const rows = await page.evaluate(() => window.demo.scene.view.rowCount ?? 0)
    for (let row = 0; row < rows; row++) await page.keyboard.press('2')
  }
  if (order.length !== 19) fail(`экранов ${order.length} вместо 19`)

  // Переходы кнопками, клавишами и краями картинки.
  await open('forest')
  await open('base')
  await page.keyboard.press('1')
  await expect('trade', 'клавиша 1')
  await page.keyboard.press('4')
  await expect('base', 'клавиша 4')
  await page.keyboard.press('ArrowRight')
  await expect('forest', 'стрелка вправо')
  await press({ x: 20, y: 100 })
  await expect('base', 'левый край картинки')
  const [, , , travel] = await buttons()
  await press(travel)
  await expect('forest', 'кнопка «В путь»')
  await press({ x: 201, y: 453 })
  await expect('base', 'кнопка «Уйти»')

  // Палец или курсор ушёл с кнопки: нажатия быть не должно.
  const from = place(travel)
  const to = place({ x: travel.x, y: travel.y - 120 })
  if (size.touch) {
    await finger('touchStart', from)
    await finger('touchMove', to)
    await finger('touchEnd')
  } else {
    await page.mouse.move(from.x, from.y)
    await page.mouse.down()
    await page.mouse.move(to.x, to.y)
    await page.mouse.up()
  }
  await expect('base', 'отмена нажатия')

  // «Исследовать» приводит к событию, а уход раньше времени его отменяет.
  await open('forest')
  await page.keyboard.press('1')
  await page.waitForTimeout(1300)
  await expect('kolyuchnik', '«Исследовать»')
  await open('forest')
  await page.keyboard.press('1')
  await page.keyboard.press('4')
  await page.waitForTimeout(1300)
  await expect('base', 'уход во время разведки')

  await open('forest')
  await page.keyboard.down('1')
  await page.waitForTimeout(400)
  await shoot('20_button_pressed')
  await page.keyboard.up('1')
  for (const [id, key, wait, name] of [
    ['deserter', '1', 300, '21_attack'], ['kolyuchnik', '2', 380, '22_defend'], ['electric', '1', 350, '23_bolt'],
  ]) {
    await open(id)
    await page.waitForTimeout(100)
    await page.keyboard.press(key)
    await page.waitForTimeout(wait)
    await shoot(name)
  }

  for (const text of await page.evaluate(() => [...window.demo.overflows])) fail(`не помещается: ${text}`)
  await context.close()
}

const browser = await chromium.launch({ args: ['--force-color-profile=srgb'] })
const results = await Promise.all(WINDOWS.map(async (size) => {
  const errors = []
  await check(browser, size, (text) => errors.push(text)).catch((error) => errors.push(`проверка прервана: ${error.message}`))
  return errors
}))
await browser.close()
let total = 0
results.forEach((errors, i) => {
  const { name, width, height, density, zoom } = WINDOWS[i]
  total += errors.length
  console.log(`${name}: ${width}x${height}, плотность ${density}, масштаб x${zoom} — ошибок ${errors.length}`)
  for (const error of new Set(errors)) console.log('   ПЛОХО', error)
})
console.log(`Файл: ${fileURLToPath(GAME)}. Всего ошибок: ${total}.`)
process.exit(total ? 1 : 0)
