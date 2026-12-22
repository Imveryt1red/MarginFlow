import assert from 'node:assert/strict'
import { test } from 'node:test'
import { ANOMALIES } from '../src/data/anomalies.ts'
import { BALANCE } from '../src/data/balance.ts'
import type { AnomalyId, MeetingId } from '../src/data/ids.ts'
import { LOCATION_IDS, LOCATIONS } from '../src/data/locations.ts'
import { MEETINGS } from '../src/data/people.ts'
import { signalLevel } from '../src/rules/detector.ts'
import { WAYS, type Game } from '../src/rules/game.ts'
import { listData } from '../src/rules/lists.ts'
import { unpack, pack } from '../src/rules/save.ts'
import { ACTIONS, type StateName } from '../src/rules/types.ts'
import { baseChores, foray } from './bot.ts'
import { allowed, choose, fresh, inPlace, rolls, stateOf, texts } from './helpers.ts'

const rows = (game: Game) => () => listData(game, stateOf(game, 'list')).rows.map(({ name }) => name)
const SUCCESS = 0
const FAIL = 0.999

test('автомат: лишние переходы запрещены, в каждом состоянии ровно 4 кнопки', () => {
  for (const [from, ways] of Object.entries(WAYS)) {
    assert.equal(ACTIONS[from as StateName].length, 4)
    assert.ok(ways.length > 0)
  }
  const game = fresh()
  assert.throws(() => game.enter({ name: 'combat', enemy: 'marauder', health: 1, strong: false, stunned: 0, corroded: 0 }), /Нет перехода/)
  assert.throws(() => game.act('attack'), /Кнопки attack нет/)
})

test('полный цикл: база — вылазка — артефакт — бой — возврат — продажа — покупка', () => {
  // Играет автомат, только кнопками. Подходящую вылазку ищем среди первых ста судеб.
  let done = 0
  for (let seed = 1; seed <= 100; seed++) {
    const game = fresh({}, seed)
    const said: string[] = []
    const press = (id: Parameters<Game['act']>[0]) => {
      const beats = game.act(id)
      said.push(...texts(beats))
      assert.deepEqual(unpack(pack(game.data)), game.data)
      return beats
    }
    foray(game, 'Сонный бор', press)
    stateOf(game, 'base')
    baseChores(game, press)
    stateOf(game, 'base')
    const order = ['Вы вошли в Сонный бор', 'Вы подняли артефакт', 'Добыча|добыча', 'Вы вернулись на полустанок', 'Продано', 'Куплено']
    let at = -1
    const inOrder = order.every((mark) => {
      at = said.findIndex((text, i) => i > at && new RegExp(mark).test(text))
      return at >= 0
    })
    if (inOrder) done++
  }
  assert.ok(done >= 3, `полный цикл прошёл только в ${done} судьбах из 100`)
})

test('разведка тратит силы, а без сил недоступна', () => {
  const game = rolls(inPlace('forest'), SUCCESS)
  game.act('explore')
  assert.equal(game.data.stamina, 100 - BALANCE.explore.stamina)
  assert.equal(game.data.hunger, BALANCE.start.hunger + BALANCE.explore.hunger)
  assert.match(inPlace('forest', { stamina: BALANCE.explore.stamina - 1 }).blocked().explore!, /Нет сил/)
})

test('события случаются с шансами из баланса', () => {
  for (const place of LOCATION_IDS) {
    const count = { find: 0, enemy: 0, anomaly: 0, signal: 0, meeting: 0, nothing: 0 }
    const tries = 6000
    const game = inPlace(place)
    for (let i = 0; i < tries; i++) {
      Object.assign(game.data, { state: { name: 'location' }, signal: null, stamina: 100, hunger: 0, radiation: 0, health: 100 })
      const beats = game.act('explore')
      const { state, signal } = game.data
      if (signal) count.signal++
      else if (state.name === 'combat') count.enemy++
      else if (state.name === 'anomaly') count.anomaly++
      else if (state.name === 'list') count.meeting++
      else if (beats.some(({ fx }) => fx === 'find')) count.find++
      else count.nothing++
    }
    const weights = BALANCE.locations[place].events
    const total = Object.values(weights).reduce((a, b) => a + b)
    for (const [event, weight] of Object.entries(weights)) {
      const got = (count[event as keyof typeof count] / tries) * 100
      assert.ok(Math.abs(got - (weight / total) * 100) < 2.5, `${place}/${event}: ${got.toFixed(1)}% вместо ${weight}%`)
    }
  }
})

test('100% разведки открывает следующую локацию', () => {
  const game = rolls(inPlace('forest', { progress: { forest: 99, village: 0, factory: 0, swamp: 0 } }), SUCCESS)
  assert.match(texts(game.act('explore')).join(), /Открыто: Малые Перегоны/)
  assert.equal(game.data.progress.forest, 100)
  game.act('leave')
  game.act('travel')
  choose(game, rows(game), 'Завод') // закрыта: выбор ничего не меняет
  stateOf(game, 'list')
  choose(game, rows(game), 'Малые Перегоны')
  stateOf(game, 'location')
  assert.equal(game.data.place, 'village')
})

test('голод и радиация выше порога отнимают здоровье и могут убить', () => {
  const game = rolls(inPlace('forest', { hunger: 90, radiation: 70 }), SUCCESS)
  game.act('explore')
  assert.equal(game.data.health, 100 - BALANCE.hungerPain.health - BALANCE.radiationPain.health)
  const dying = rolls(inPlace('forest', { hunger: 90, health: 2 }), SUCCESS)
  dying.act('explore')
  stateOf(dying, 'base')
})

test('детектор: чем ближе артефакт, тем сильнее сигнал; ходы ограничены', () => {
  const at = (slot: number) => signalLevel({ artifact: 'bloodstone', target: 5, slot, moves: 1 })
  assert.deepEqual([0, 1, 2, 3, 4, 5, 6].map(at), [0, 0, 1, 2, 3, 4, 3])
  const game = inPlace('forest', { state: { name: 'detector' }, signal: { artifact: 'bloodstone', target: 5, slot: 3, moves: 2 } })
  game.act('right')
  game.act('right')
  assert.match(game.blocked().left!, /Ходы кончились/)
  assert.match(game.blocked().right!, /Ходы кончились/)
  game.act('take')
  stateOf(game, 'location')
  assert.equal(game.count('bloodstone'), 1)
  assert.equal(game.data.signal, null)
})

test('детектор: ошибка может привести в аномалию', () => {
  const search = () => inPlace('forest', { state: { name: 'detector' }, signal: { artifact: 'bloodstone', target: 5, slot: 3, moves: 2 } })
  const unlucky = rolls(search(), SUCCESS)
  unlucky.act('take')
  stateOf(unlucky, 'anomaly')
  const lucky = rolls(search(), FAIL)
  lucky.act('take')
  stateOf(lucky, 'location')
  for (const game of [unlucky, lucky]) assert.equal(game.count('bloodstone') + Number(!!game.data.signal), 0)
})

test('детектор можно убрать и достать снова, ходы не вернутся', () => {
  const game = inPlace('forest', { state: { name: 'detector' }, signal: { artifact: 'bloodstone', target: 5, slot: 3, moves: 2 } })
  game.act('left')
  game.act('stow')
  game.act('detector')
  assert.equal(game.data.signal!.moves, 1)
  game.act('left')
  game.act('stow')
  assert.equal(game.data.signal, null, 'истраченный сигнал не мешает новому')
})

test('аномалия: болт удешевляет обход и делает риск разумнее', () => {
  for (const anomaly of Object.keys(ANOMALIES) as AnomalyId[]) {
    const game = inPlace('forest', { state: { name: 'anomaly', anomaly, mapped: false } })
    game.act('bolt')
    assert.equal(game.count('bolt'), BALANCE.start.bag.bolt! - 1)
    assert.match(game.blocked().bolt!, /уже виден/)
    game.act('bypass')
    assert.equal(game.data.stamina, 100 - BALANCE.anomaly.bypassSafe)
    assert.ok(game.data.progress.forest > 0)
    const risky = inPlace('forest', { state: { name: 'anomaly', anomaly, mapped: false } })
    rolls(risky, (BALANCE.anomaly.risk + 5) / 100).act('risk')
    assert.ok(risky.data.health < 100, 'без болта этот бросок — провал')
    const wise = inPlace('forest', { state: { name: 'anomaly', anomaly, mapped: true } })
    rolls(wise, (BALANCE.anomaly.risk + 5) / 100).act('risk')
    assert.equal(wise.data.health, 100, 'с болтом тот же бросок — успех')
  }
  assert.ok(BALANCE.anomaly.bypassSafe < BALANCE.anomaly.bypass && BALANCE.anomaly.riskSafe > BALANCE.anomaly.risk)
})

test('отступление от аномалии бесплатно, но разведку не двигает', () => {
  const game = inPlace('forest', { state: { name: 'anomaly', anomaly: 'fire', mapped: false } })
  game.act('retreat')
  stateOf(game, 'location')
  assert.equal(game.data.progress.forest, 0)
})

test('встречи: договориться, заплатить, подраться или уйти', () => {
  const meet = (meeting: MeetingId, changes = {}) => inPlace('forest', { state: { name: 'list', list: 'meeting', index: 0, meeting }, ...changes })
  const paid = meet('toll')
  choose(paid, rows(paid), 'Заплатить')
  stateOf(paid, 'location')
  assert.equal(paid.data.money, BALANCE.start.money - 40)
  const angry = rolls(meet('toll'), FAIL)
  choose(angry, rows(angry), 'Договориться')
  assert.equal(stateOf(angry, 'combat').enemy, 'marauder')
  const calm = rolls(meet('toll'), SUCCESS)
  choose(calm, rows(calm), 'Договориться')
  stateOf(calm, 'location')
  const kind = meet('hungry')
  choose(kind, rows(kind), 'Отдать тушёнку')
  assert.equal(kind.count('ammo'), BALANCE.start.bag.ammo! + 8)
  const poor = meet('wounded', { bag: {} })
  choose(poor, rows(poor), 'Отдать аптечку')
  stateOf(poor, 'list')
  for (const id of Object.keys(MEETINGS) as MeetingId[]) {
    const fight = meet(id)
    choose(fight, rows(fight), 'Напасть')
    assert.equal(stateOf(fight, 'combat').enemy, MEETINGS[id].who)
    const away = meet(id)
    away.act('close')
    stateOf(away, 'location')
    assert.equal(away.data.progress.forest, 0)
  }
})

test('артефакты: не больше двух, бонус и минус действуют и снимаются', () => {
  const game = inPlace('forest', { bag: { warm_stone: 1, thunder_tear: 1, bloodstone: 1 } })
  game.act('inventory')
  for (const name of ['Тёплый камень', 'Слеза грома']) choose(game, rows(game), name)
  assert.equal(game.stats.healthMax, 110)
  assert.equal(game.stats.staminaMax, 125)
  choose(game, rows(game), 'Кровяник')
  assert.equal(game.data.worn.length, 2)
  assert.match(game.blocked().select!, /Сначала снимите/)
  choose(game, rows(game), 'Слеза грома')
  choose(game, rows(game), 'Тёплый камень')
  assert.deepEqual([game.stats.healthMax, game.stats.staminaMax, game.data.worn.length], [100, 100, 0])
  const dirty = rolls(inPlace('forest', { worn: ['warm_stone'] }), SUCCESS)
  dirty.act('explore')
  assert.equal(dirty.data.radiation, BALANCE.locations.forest.radiation[0] + BALANCE.artifacts.warm_stone.radiation!)
})

test('у каждого артефакта есть и бонус, и минус', () => {
  const up = { health: 1, stamina: 1, radiation: -1, hunger: -1, armor: 1, damage: 1, accuracy: 1, flee: 1 }
  for (const [id, effect] of Object.entries(BALANCE.artifacts)) {
    const signs = Object.entries(effect).map(([kind, value]) => Math.sign(value * up[kind as keyof typeof up]))
    assert.ok(signs.includes(1) && signs.includes(-1), id)
  }
})

test('смена оружия и брони возвращает старые вещи в рюкзак', () => {
  const game = inPlace('forest', { bag: { rifle: 1, vest: 1 } })
  game.act('inventory')
  choose(game, rows(game), 'Карабин')
  choose(game, rows(game), 'Бронежилет')
  assert.deepEqual(game.data.bag, { shotgun: 1, jacket: 1 })
  assert.equal(game.data.stamina, 90, 'предел выносливости стал ниже')
})

test('задание «убить»: считаются только убийства после разговора', () => {
  const game = fresh({ money: 0 })
  game.act('talk')
  choose(game, rows(game), 'Осип')
  choose(game, rows(game), 'Взять: «Гул в бору»')
  assert.match(game.blocked().select!, /ещё не выполнено/)
  game.act('close')
  game.act('close')
  game.act('travel')
  choose(game, rows(game), 'Сонный бор')
  game.enter({ name: 'combat', enemy: 'kolyuchnik', health: 1, strong: false, stunned: 0, corroded: 0 })
  rolls(game, SUCCESS).act('attack')
  assert.equal(game.data.quests.guide.killed, true)
  game.act('leave')
  game.act('talk')
  choose(game, rows(game), 'Осип')
  choose(game, rows(game), 'Сдать: «Гул в бору»')
  assert.equal(game.data.money, BALANCE.quests.kill_kolyuchnik)
  assert.deepEqual(game.data.quests.guide, { index: 1, taken: false, killed: false })
  assert.match(game.blocked().select!, /Сначала откройте дорогу: Завод/)
})

test('задание «принести»: артефакт с пояса надо сначала снять', () => {
  const game = fresh({ money: 0, worn: ['warm_stone'] })
  game.act('talk')
  choose(game, rows(game), 'Фрол')
  choose(game, rows(game), 'Взять: «Камень для печки»')
  assert.match(game.blocked().select!, /снимите/)
  game.data.worn = []
  game.data.bag = { warm_stone: 1 }
  choose(game, rows(game), 'Сдать')
  assert.deepEqual([game.data.money, game.count('warm_stone')], [BALANCE.quests.bring_warm_stone, 0])
})

test('медик лечит раны и радиацию за жетоны, отдых — бесплатно', () => {
  const game = fresh({ money: 100, health: 70, radiation: 20 })
  game.act('talk')
  choose(game, rows(game), 'Вера')
  choose(game, rows(game), 'Залечить раны')
  choose(game, rows(game), 'Вывести радиацию')
  assert.deepEqual([game.data.health, game.data.radiation, game.data.money], [100, 0, 100 - 30 - 40])
  const tired = fresh({ health: 40, stamina: 5, radiation: 15 })
  tired.act('rest')
  assert.deepEqual([tired.data.health, tired.data.stamina, tired.data.radiation, tired.data.day], [65, 100, 5, 2])
})

test('случайный игрок: 300 судеб по 500 нажатий без поломок и тупиков', () => {
  const met = new Set<string>()
  for (let seed = 1; seed <= 300; seed++) {
    const all = { forest: 100, village: 100, factory: 100, swamp: 0 }
    const game = fresh(seed % 2 ? {} : { progress: all, money: 3000 }, seed)
    let roll = seed
    for (let i = 0; i < 500; i++) {
      const choices = allowed(game)
      assert.ok(choices.length > 0, `тупик: ${JSON.stringify(game.data)}`)
      roll = (Math.imul(roll, 1103515245) + 12345) >>> 0
      game.act(choices[(roll >>> 16) % choices.length])
      met.add(game.state.name === 'list' ? `list/${game.state.list}` : game.state.name)
      const { data, stats } = game
      for (const [key, value] of Object.entries(stats)) assert.ok(Number.isInteger(value) && value >= 0, `${key} = ${value}`)
      assert.ok(data.health > 0 && data.health <= stats.healthMax && data.stamina <= stats.staminaMax)
      assert.ok(data.radiation <= 100 && data.hunger <= 100 && data.shop.money >= 0)
      assert.ok(Object.values(data.bag).every((count) => count > 0))
    }
  }
  assert.equal(met.size, 12, [...met].sort().join(', '))
  assert.equal(Object.keys(LOCATIONS).length, LOCATION_IDS.length)
})
