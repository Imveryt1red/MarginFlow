import assert from 'node:assert/strict'
import { test } from 'node:test'
import { BALANCE } from '../src/data/balance.ts'
import { ITEM_IDS } from '../src/data/items.ts'
import { listData } from '../src/rules/lists.ts'
import { buy, buyBlocked, buyPrice, packSize, sell, sellBlocked, sellPrice } from '../src/rules/trade.ts'
import { choose, fresh, stateOf } from './helpers.ts'

const rows = (game: ReturnType<typeof fresh>) => () => listData(game, stateOf(game, 'list')).rows.map(({ name }) => name)

test('цена продажи любой вещи ниже цены покупки', () => {
  for (const id of ITEM_IDS) {
    assert.ok(sellPrice(id) < buyPrice(id), id)
    assert.ok(sellPrice(id) > 0, id)
  }
})

test('покупка: жетоны уходят торговцу, товар — в рюкзак', () => {
  const game = fresh({ money: 200 })
  buy(game, 'ammo')
  assert.equal(game.data.money, 200 - buyPrice('ammo'))
  assert.equal(game.data.shop.money, BALANCE.trade.money + buyPrice('ammo'))
  assert.equal(game.count('ammo'), BALANCE.start.bag.ammo! + packSize('ammo'))
  assert.equal(game.data.shop.stock.ammo, BALANCE.trade.stock.ammo! - 1)
})

test('продажа: вещь уходит торговцу, жетоны — герою, и её можно выкупить дороже', () => {
  const game = fresh({ money: 0, bag: { warm_stone: 1 } })
  sell(game, 'warm_stone')
  assert.equal(game.data.money, sellPrice('warm_stone'))
  assert.equal(game.count('warm_stone'), 0)
  assert.equal(game.data.shop.stock.warm_stone, 1)
  assert.match(buyBlocked(game, 'warm_stone'), /Не хватает жетонов/)
})

test('жетоны не берутся из воздуха', () => {
  const game = fresh({ money: 700, bag: { bloodstone: 1, ammo: 30 } })
  const total = () => game.data.money + game.data.shop.money
  const before = total()
  for (const act of [() => buy(game, 'medkit'), () => sell(game, 'bloodstone'), () => sell(game, 'ammo'), () => buy(game, 'bolt')]) {
    act()
    assert.equal(total(), before)
  }
})

test('не хватает жетонов: причина названа, ничего не изменилось', () => {
  const game = fresh({ money: buyPrice('medkit') - 1 })
  assert.match(buyBlocked(game, 'medkit'), /Не хватает жетонов/)
  const before = structuredClone({ ...game.data, log: [] })
  buy(game, 'medkit')
  assert.deepEqual({ ...game.data, log: [] }, before)
})

test('товар заканчивается', () => {
  const game = fresh({ money: 99999 })
  for (let i = 0; i < BALANCE.trade.stock.medkit!; i++) buy(game, 'medkit')
  assert.match(buyBlocked(game, 'medkit'), /Товар кончился/)
  const had = game.count('medkit')
  buy(game, 'medkit')
  assert.equal(game.count('medkit'), had)
})

test('жетоны торговца заканчиваются, в минус он не уходит', () => {
  const game = fresh({ bag: { wormwood_eye: 5 } })
  for (let i = 0; i < 5; i++) sell(game, 'wormwood_eye')
  assert.equal(game.count('wormwood_eye'), 4)
  assert.ok(game.data.shop.money >= 0)
  assert.match(sellBlocked(game, 'wormwood_eye'), /У Фрола осталось/)
})

test('неполную пачку продать нельзя', () => {
  const game = fresh({ bag: { ammo: 9 } })
  assert.match(sellBlocked(game, 'ammo'), /по 10 штук/)
  sell(game, 'ammo')
  assert.equal(game.count('ammo'), 9)
})

test('новый день возвращает торговцу жетоны и товар', () => {
  const game = fresh({ money: 5000 })
  buy(game, 'vest')
  sell(game, 'vest')
  game.act('rest')
  assert.deepEqual(game.data.shop, { money: BALANCE.trade.money, stock: BALANCE.trade.stock })
})

test('купить и сразу продать всегда невыгодно', () => {
  for (const id of ITEM_IDS) {
    const game = fresh({ money: 1000, shop: { money: 1000, stock: { [id]: 1 } } })
    buy(game, id)
    sell(game, id)
    assert.ok(game.data.money < 1000, id)
  }
})

test('торговля кнопками: продать последнюю вещь и купить патроны', () => {
  const game = fresh({ money: 0, bag: { warm_stone: 1 } })
  game.act('trade')
  choose(game, rows(game), 'Продать свои вещи')
  choose(game, rows(game), 'Тёплый камень')
  assert.equal(stateOf(game, 'list').index, 0, 'выделение осталось внутри списка')
  choose(game, rows(game), 'Вернуться к покупкам')
  choose(game, rows(game), 'Патроны')
  game.act('close')
  stateOf(game, 'base')
  assert.deepEqual(game.data.bag, { ammo: 10 })
  assert.equal(game.data.money, sellPrice('warm_stone') - buyPrice('ammo'))
})
