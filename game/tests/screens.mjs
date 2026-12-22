/**
 * Проверка игры в настоящем браузере. Сначала соберите игру: npm run build
 *
 *   node tests/screens.mjs [--out=папка]
 *
 * Открывает собранный файл в окнах разных размеров. На каждом показывает все экраны, листает
 * все списки, нажимает все кнопки мышью или пальцем, проверяет, что текст помещается, а пиксели
 * целые. Затем проходит полный цикл вылазки, перезагружает страницу посреди боя и портит
 * сохранение. С --out сохраняет скриншоты. Код выхода 1 — есть ошибки.
 */
import { mkdirSync } from 'node:fs'
import { createRequire } from 'node:module'
import { fileURLToPath } from 'node:url'
import { Game } from '../src/rules/game.ts'
import { newGame, pack } from '../src/rules/save.ts'
import { ACTIONS } from '../src/rules/types.ts'
import { baseChores, foray } from './bot.ts'
import { SCREENS } from './states.ts'

const { chromium } = createRequire(import.meta.url)('playwright')

const GAME = new URL('../builds/web/index.html', import.meta.url).href
const OUT = process.argv.find((arg) => arg.startsWith('--out='))?.slice(6)
const FRAME = { width: 270, height: 480 }
const KEY = 'zatishye.save'

/** zoom — во сколько раз должна вырасти картинка в физических пикселях. */
const WINDOWS = [
  { name: 'window', width: 540, height: 960, density: 1, zoom: 2 },
  { name: 'phone', width: 360, height: 800, density: 3, zoom: 4, touch: true },
  { name: 'laptop', width: 1280, height: 720, density: 1.5, zoom: 2 },
  { name: 'small', width: 320, height: 568, density: 2, zoom: 2, touch: true },
]

/** Судьба, в которой есть весь цикл: артефакт, бой, возвращение, продажа и покупка. */
function cycle() {
  for (let seed = 1; seed < 500; seed++) {
    const game = new Game(newGame(seed))
    const presses = []
    let said = ''
    const press = (id) => {
      presses.push(id)
      const beats = game.act(id)
      for (const { log } of beats) if (log) said += `${log.text}\n`
      return beats
    }
    foray(game, 'Сонный бор', press)
    baseChores(game, press)
    if (/Вы подняли артефакт[^]*Путь свободен[^]*Вы вернулись[^]*Продано[^]*Куплено/.test(said)) return { seed, presses, end: pack(game.data) }
  }
  throw new Error('Не нашлось судьбы с полным циклом')
}

async function openGame(browser, size, fail, prepare) {
  const context = await browser.newContext({
    viewport: { width: size.width, height: size.height }, deviceScaleFactor: size.density, hasTouch: !!size.touch,
  })
  if (prepare) await context.addInitScript(prepare)
  const page = await context.newPage()
  page.on('pageerror', (error) => fail(`сбой: ${error.message}`))
  page.on('console', (message) => { if (message.type() === 'error') fail(`консоль: ${message.text()}`) })
  await page.goto(GAME)
  await ready(page)
  return { context, page }
}

const ready = (page) => page.waitForFunction(() => window.zatishye, null, { timeout: 8000 })
const load = (page, data) => page.evaluate((d) => window.zatishye.start(d), data)
const data = (page) => page.evaluate(() => JSON.stringify(window.zatishye.game.data))
const last = (page) => page.evaluate(() => window.zatishye.scene.journal.last?.text)
const settled = (page) => page.waitForFunction(() => !window.zatishye.busy, null, { timeout: 8000 })
/** Второе нажатие во время движения сразу показывает итог. */
const skip = (page) => page.evaluate(() => { if (window.zatishye.busy) window.zatishye.press('skip') })
const buttons = (page) => page.evaluate(() => window.zatishye.scene.buttons.buttons.map((b) => ({
  id: b.info?.id, reason: b.info?.reason, x: b.x + b.width / 2, y: b.y + b.height / 2,
})))

async function checkScreens(browser, size, fail) {
  const { context, page } = await openGame(browser, size, fail)
  const cdp = await context.newCDPSession(page)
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
  const finger = (type, point) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: point ? [point] : [] })
  const press = async (at) => {
    const point = place(at)
    if (!size.touch) return page.mouse.click(point.x, point.y)
    await finger('touchStart', point)
    await finger('touchEnd')
  }

  for (const [i, [id, save]] of Object.entries(SCREENS).entries()) {
    await load(page, save)
    await page.waitForTimeout(id === 'detector' ? 480 : 250) // детектор снимаем в момент вспышки
    await shoot(`${String(i + 1).padStart(2, '0')}_${id}`)
    const set = await buttons(page)
    if (set.map((b) => b.id).join() !== ACTIONS[save.state.name].join()) fail(`${id}: не те кнопки: ${set.map((b) => b.id)}`)
    for (const button of set) {
      await load(page, save)
      const before = await data(page)
      await press(button)
      await page.waitForTimeout(30)
      await skip(page)
      const same = (await data(page)) === before
      if (button.reason && (!same || (await last(page)) !== button.reason)) fail(`${id}/${button.id}: недоступная кнопка должна только назвать причину`)
      if (!button.reason && same) fail(`${id}/${button.id}: нажатие ничего не изменило`)
    }
    if (save.state.name === 'list') {
      await load(page, save)
      const rows = await page.evaluate(() => window.zatishye.scene.view.shown.rows.length)
      for (let row = 0; row < rows; row++) await page.keyboard.press('2')
      if ((await data(page)) !== pack(save)) fail(`${id}: список не вернулся к началу по кругу`)
    }
  }

  // Палец или курсор ушёл с кнопки: нажатия быть не должно.
  await load(page, SCREENS.base)
  const travel = (await buttons(page))[3]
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
  if ((await data(page)) !== pack(SCREENS.base)) fail('отменённое нажатие сработало')

  await page.keyboard.down('1')
  await page.waitForTimeout(100)
  await shoot('30_button_pressed')
  await page.keyboard.up('1')
  for (const [id, key, wait, name] of [
    ['topyanik', '1', 300, '31_attack'], ['kolyuchnik', '2', 700, '32_defend'], ['fire', '1', 350, '33_bolt'], ['forest', '1', 400, '34_walk'],
  ]) {
    await load(page, SCREENS[id])
    await page.keyboard.press(key)
    await page.waitForTimeout(wait)
    await shoot(name)
  }
  for (const text of await page.evaluate(() => [...window.zatishye.overflows])) fail(`не помещается: ${text}`)
  await context.close()
}

/** Полный цикл клавишами с настоящими движениями, только ускоренными. */
async function checkCycle(browser, _size, fail) {
  const { context, page } = await openGame(browser, WINDOWS[0], fail)
  const { seed, presses, end } = cycle()
  await load(page, newGame(seed))
  await page.evaluate(() => {
    const { scene } = window.zatishye
    scene.time.timeScale = 6
    scene.tweens.timeScale = 6
  })
  for (const id of presses) {
    const at = (await buttons(page)).findIndex((b) => b.id === id)
    if (at < 0) return fail(`полный цикл: нет кнопки ${id}`)
    await page.keyboard.press(String(at + 1))
    await settled(page)
  }
  if ((await data(page)) !== end) fail('полный цикл в браузере закончился не так, как в правилах')
  console.log(`полный цикл: судьба ${seed}, нажатий ${presses.length}`)
  await context.close()
}

/** Сохранение: перезагрузка посреди боя, порча записи и запрет на запись. */
async function checkSaves(browser, _size, fail) {
  const { context, page } = await openGame(browser, WINDOWS[0], fail)
  await load(page, SCREENS.kolyuchnik)
  await page.keyboard.press('2')
  const before = await data(page) // движение ещё идёт, но событие уже записано
  await page.reload()
  await ready(page)
  if ((await data(page)) !== before) fail('после перезагрузки бой не продолжился с того же места')
  await page.evaluate((key) => localStorage.setItem(key, localStorage.getItem(key).slice(0, 200)), KEY)
  await page.reload()
  await ready(page)
  if (!/повреждено/.test(await last(page))) fail('о повреждённом сохранении не сказано')
  if (JSON.parse(await data(page)).state.name !== 'base') fail('после порчи сохранения игра не началась заново')
  await context.close()

  const closed = await openGame(browser, WINDOWS[0], fail, () => {
    Object.defineProperty(window, 'localStorage', { get() { throw new Error('закрыто') } })
  })
  if (!/не даёт сохранить/.test(await last(closed.page))) fail('о невозможности сохранить не сказано')
  await closed.page.keyboard.press('3')
  await skip(closed.page)
  if (JSON.parse(await data(closed.page)).day !== 2) fail('без сохранения игра не работает')
  await closed.context.close()
}

/** Тысячи случайных нажатий: ищем сбои и текст, который не поместился. */
async function checkTexts(browser, _size, fail) {
  const { context, page } = await openGame(browser, WINDOWS[0], fail)
  const saves = Object.values(SCREENS)
  await page.evaluate((all) => {
    const z = window.zatishye
    let roll = 1
    for (let i = 0; i < 2500; i++) {
      if (i % 60 === 0) z.start(structuredClone({ ...all[(i / 60) % all.length], seed: i }))
      const can = z.scene.buttons.buttons.filter((b) => b.enabled)
      roll = (Math.imul(roll, 1103515245) + 12345) >>> 0
      z.press(can[(roll >>> 16) % can.length].info.id)
      while (z.busy) z.press('skip')
    }
  }, saves)
  for (const text of await page.evaluate(() => [...window.zatishye.overflows])) fail(`не помещается: ${text}`)
  await context.close()
}

const browser = await chromium.launch({ args: ['--force-color-profile=srgb'] })
const jobs = [
  ...WINDOWS.map((size) => [`${size.name}: ${size.width}x${size.height}, плотность ${size.density}, масштаб x${size.zoom}`, checkScreens, size]),
  ['полный цикл', checkCycle], ['сохранения', checkSaves], ['случайные нажатия', checkTexts],
]
const results = await Promise.all(jobs.map(async ([, job, size]) => {
  const errors = []
  await job(browser, size, (text) => errors.push(text)).catch((error) => errors.push(`проверка прервана: ${error.message}`))
  return errors
}))
await browser.close()
let total = 0
results.forEach((errors, i) => {
  total += errors.length
  console.log(`${jobs[i][0]} — ошибок ${errors.length}`)
  for (const error of new Set(errors)) console.log('   ПЛОХО', error)
})
console.log(`Файл: ${fileURLToPath(GAME)}. Всего ошибок: ${total}.`)
process.exit(total ? 1 : 0)
