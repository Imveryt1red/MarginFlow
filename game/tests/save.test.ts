import assert from 'node:assert/strict'
import { test } from 'node:test'
import { BALANCE } from '../src/data/balance.ts'
import { Game } from '../src/rules/game.ts'
import { newGame, pack, unpack } from '../src/rules/save.ts'
import { allowed, fresh, inCombat, inPlace } from './helpers.ts'

test('после каждого события сохранение читается без потерь', () => {
  const seen = new Set<string>()
  for (let seed = 1; seed <= 40; seed++) {
    const game = fresh({}, seed)
    for (let i = 0; i < 150; i++) {
      const choices = allowed(game)
      game.act(choices[(seed * 7 + i * 13) % choices.length])
      seen.add(game.state.name)
      assert.deepEqual(unpack(pack(game.data)), game.data, `зерно ${seed}, шаг ${i}, ${JSON.stringify(game.state)}`)
    }
  }
  assert.deepEqual([...seen].sort(), ['anomaly', 'base', 'combat', 'detector', 'list', 'location'])
})

test('загруженная игра продолжается точно так же, как незакрытая', () => {
  let events = 0
  for (let seed = 1; seed <= 40; seed++) {
    const game = inPlace('forest', { health: 100 }, seed)
    const play = (one: Game, from: number) => {
      let roll = seed * 1000 + from
      for (let i = 0; i < 40; i++) {
        const choices = allowed(one)
        roll = (Math.imul(roll, 1103515245) + 12345) >>> 0
        const id = one.state.name === 'location' && choices.includes('explore') ? 'explore' : choices[(roll >>> 16) % choices.length]
        if (id === 'explore' || id === 'attack') events++
        one.act(id)
      }
    }
    play(game, 0)
    const loaded = new Game(unpack(pack(game.data))!)
    play(game, 1)
    play(loaded, 1)
    assert.deepEqual(loaded.data, game.data)
  }
  assert.ok(events > 500, `случайных событий слишком мало: ${events}`)
})

test('бой загружается с того же места', () => {
  const game = inCombat('kolyuchnik', { health: 17, strong: true, stunned: 0, corroded: 0 }, { health: 33 })
  assert.deepEqual(unpack(pack(game.data)), game.data)
})

test('новые игры не делят между собой данные', () => {
  const one = newGame(1)
  one.bag.ammo = 0
  one.shop.stock.medkit = 0
  one.quests.guide.taken = true
  assert.equal(newGame(2).bag.ammo, BALANCE.start.bag.ammo)
  assert.notEqual(newGame(2).shop.stock.medkit, 0)
  assert.equal(newGame(2).quests.guide.taken, false)
})

test('испорченный текст не ломает загрузку', () => {
  const good = pack(newGame(5))
  for (const text of ['', ' ', 'null', '[]', '{}', '42', '"да"', 'не json', good.slice(0, -1), good.slice(10), good.replace('"version":1', '"version":9')]) {
    assert.equal(unpack(text), null, text.slice(0, 40))
  }
  assert.ok(unpack(good))
})

test('запись с невозможными значениями отклоняется', () => {
  const broken: Record<string, (data: any) => void> = {
    'отрицательные жетоны': (d) => { d.money = -5 },
    'дробное здоровье': (d) => { d.health = 50.5 },
    'здоровье выше предела': (d) => { d.health = 500 },
    'мёртвый герой': (d) => { d.health = 0 },
    'радиация текстом': (d) => { d.radiation = '10' },
    'нет рюкзака': (d) => { delete d.bag },
    'неизвестный предмет': (d) => { d.bag.sword = 1 },
    'предмет из прототипа': (d) => { d.bag.toString = 1 },
    'отрицательные патроны': (d) => { d.bag.ammo = -1 },
    'броня вместо оружия': (d) => { d.weapon = 'vest' },
    'три артефакта на поясе': (d) => { d.worn = ['bloodstone', 'bloodstone', 'bloodstone'] },
    'нет товара': (d) => { d.shop = {} },
    'нет локации в разведке': (d) => { delete d.progress.swamp },
    'разведка больше 100': (d) => { d.progress.forest = 101 },
    'нет заданий': (d) => { d.quests = {} },
    'неизвестное состояние': (d) => { d.state = { name: 'moon' } },
    'вылазка без места': (d) => { d.place = null },
    'неизвестное место': (d) => { d.place = 'city' },
    'детектор без сигнала': (d) => { d.state = { name: 'detector' } },
    'сигнал за краем': (d) => { d.signal = { artifact: 'bloodstone', target: 9, slot: 3, moves: 2 } },
    'бой с неизвестным врагом': (d) => { d.state = { name: 'combat', enemy: 'dragon', health: 1, strong: false, stunned: 0, corroded: 0 } },
    'аномалия без вида': (d) => { d.state = { name: 'anomaly', mapped: false } },
    'строка за краем списка': (d) => { d.state = { name: 'list', list: 'bag', index: 99 } },
    'встреча без имени': (d) => { d.state = { name: 'list', list: 'meeting', index: 0 } },
    'журнал не список': (d) => { d.log = 'пусто' },
  }
  for (const [what, spoil] of Object.entries(broken)) {
    const data = structuredClone(inPlace('forest').data)
    assert.ok(unpack(pack(data)), 'до порчи запись целая')
    spoil(data)
    assert.equal(unpack(pack(data)), null, what)
  }
})
