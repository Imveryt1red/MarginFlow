import assert from 'node:assert/strict'
import { test } from 'node:test'
import { BALANCE } from '../src/data/balance.ts'
import { ENEMIES } from '../src/data/enemies.ts'
import type { EnemyId } from '../src/data/ids.ts'
import { accuracy, armor, fleeChance } from '../src/rules/combat.ts'
import { fresh, inCombat, rolls, stateOf, texts } from './helpers.ts'

const HIT = 0
const MISS = 0.999
const enemies = Object.keys(ENEMIES) as EnemyId[]

test('попадание тратит патрон и отнимает урон за вычетом брони врага', () => {
  for (const enemy of enemies) {
    const game = rolls(inCombat(enemy), HIT)
    game.act('attack')
    const damage = BALANCE.weapons.shotgun.damage[0] - BALANCE.enemies[enemy].armor
    assert.equal(stateOf(game, 'combat').health, 40 - damage, enemy)
    assert.equal(game.count('ammo'), BALANCE.start.bag.ammo! - 1)
  }
})

test('промах тоже тратит патрон, но врага не ранит', () => {
  const game = rolls(inCombat('marauder'), MISS)
  const said = texts(game.act('attack'))
  assert.equal(stateOf(game, 'combat').health, 40)
  assert.equal(game.count('ammo'), BALANCE.start.bag.ammo! - 1)
  assert.match(said[0], /мимо/)
})

test('без патронов атака недоступна и ничего не меняет', () => {
  const game = inCombat('marauder', {}, { bag: { medkit: 1 } })
  assert.match(game.blocked().attack!, /Патронов нет/)
  const before = structuredClone({ ...game.data, log: [] })
  game.act('attack')
  assert.deepEqual({ ...game.data, log: [] }, before)
})

test('броня героя уменьшает урон, но хотя бы 1 проходит', () => {
  const [low] = BALANCE.enemies.marauder.damage
  const jacket = rolls(inCombat('marauder', {}, { money: 0 }), MISS, HIT)
  jacket.act('attack')
  assert.equal(jacket.data.health, 100 - (low - BALANCE.armors.jacket.armor))
  const tank = rolls(inCombat('marauder', {}, { money: 0, armor: 'vest', worn: ['rusty_heart', 'hollow_nut'] }), MISS, HIT)
  tank.act('attack')
  assert.equal(tank.data.health, 99)
})

test('перед сильным ударом всегда есть предупреждение за ход', () => {
  let strongBlows = 0
  for (const enemy of enemies) {
    for (let seed = 1; seed <= 60; seed++) {
      const game = inCombat(enemy, { health: BALANCE.enemies[enemy].health }, { seed })
      let warned = false
      for (let turn = 0; turn < 12 && game.state.name === 'combat'; turn++) {
        const beats = game.act('attack')
        const said = beats.flatMap(({ log }) => (log ? [log] : []))
        const strong = said.some(({ text }) => text.startsWith(ENEMIES[enemy].strongHits) || text === ENEMIES[enemy].strongMisses)
        if (strong) {
          strongBlows++
          assert.ok(warned, `${enemy}, зерно ${seed}: сильный удар без предупреждения`)
        }
        warned = said.some(({ change }) => change === 'Защищайтесь!')
      }
    }
  }
  assert.ok(strongBlows > 100, `сильных ударов слишком мало: ${strongBlows}`)
})

test('защита заметно ослабляет сильный удар', () => {
  for (const enemy of enemies) {
    const loss = (action: 'defend' | 'medkit') => {
      const game = rolls(inCombat(enemy, { strong: true }, { health: 60, bag: { medkit: 1 } }), HIT)
      const healed = action === 'medkit' ? BALANCE.items.medkit.health : 0
      game.act(action)
      return 60 + healed - game.data.health
    }
    assert.ok(loss('defend') * 2.5 <= loss('medkit'), `${enemy}: ${loss('defend')} против ${loss('medkit')}`)
  }
})

test('колючник после тарана в защиту пропускает ход', () => {
  const game = rolls(inCombat('kolyuchnik', { strong: true }), HIT)
  game.act('defend')
  assert.equal(stateOf(game, 'combat').stunned, 1)
  const { health } = game.data
  const said = texts(game.act('attack'))
  assert.equal(game.data.health, health)
  assert.match(said.join(), /пропускает ход/)
  assert.equal(stateOf(game, 'combat').stunned, 0)
})

test('кислота топяника снимает броню только до конца боя', () => {
  const game = rolls(inCombat('topyanik'), MISS, HIT)
  game.act('attack')
  const { corroded } = stateOf(game, 'combat')
  assert.equal(corroded, BALANCE.combat.acidArmor)
  assert.equal(armor(game, corroded), BALANCE.armors.jacket.armor - corroded)
  assert.equal(armor(game), BALANCE.armors.jacket.armor)
})

test('от молчуна убежать труднее, чем от остальных', () => {
  const game = fresh()
  for (const enemy of enemies) {
    const expected = BALANCE.combat.fleeChance - (enemy === 'molchun' ? BALANCE.combat.silenceFlee : 0)
    assert.equal(fleeChance(game, enemy), expected)
  }
})

test('мародёр крадёт не больше, чем есть, а защита спасает кошель', () => {
  const poor = rolls(inCombat('marauder', {}, { money: 3 }), MISS, HIT)
  poor.act('attack')
  assert.equal(poor.data.money, 0)
  const guarded = rolls(inCombat('marauder', {}, { money: 100 }), HIT)
  guarded.act('defend')
  assert.equal(guarded.data.money, 100)
})

test('дезертир защищён лучше остальных', () => {
  for (const enemy of enemies) {
    if (enemy !== 'deserter') assert.ok(BALANCE.enemies.deserter.armor > BALANCE.enemies[enemy].armor)
  }
})

test('побег уводит в локацию без продвижения, неудача стоит хода', () => {
  const lucky = rolls(inCombat('marauder'), HIT)
  lucky.act('flee')
  stateOf(lucky, 'location')
  assert.equal(lucky.data.progress.forest, 0)
  const slow = rolls(inCombat('marauder', {}, { money: 0 }), MISS, HIT)
  slow.act('flee')
  stateOf(slow, 'combat')
  assert.ok(slow.data.health < 100)
})

test('аптечка лечит не выше предела и тратится', () => {
  const game = rolls(inCombat('marauder', {}, { health: 80, bag: { medkit: 2 } }), MISS)
  game.act('medkit')
  assert.equal(game.data.health, 100)
  assert.equal(game.count('medkit'), 1)
  assert.match(game.blocked().medkit!, /здоровы/)
})

test('артефакты меняют точность, броню, урон и побег', () => {
  const plain = fresh()
  const sharp = fresh({ worn: ['wormwood_eye', 'bloodstone'] })
  assert.equal(accuracy(sharp), accuracy(plain) + BALANCE.artifacts.wormwood_eye.accuracy!)
  assert.equal(armor(fresh({ worn: ['hollow_nut'] })), armor(plain) + BALANCE.artifacts.hollow_nut.armor!)
  assert.equal(fleeChance(fresh({ worn: ['quiet_note'] }), 'marauder'), fleeChance(plain, 'marauder') + BALANCE.artifacts.quiet_note.flee!)
  const strong = rolls(inCombat('marauder', {}, { worn: ['bloodstone'], health: 80 }), HIT)
  strong.act('attack')
  assert.equal(stateOf(strong, 'combat').health, 40 - BALANCE.weapons.shotgun.damage[0] - BALANCE.artifacts.bloodstone.damage!)
})

test('победа даёт добычу и продвигает разведку', () => {
  const game = rolls(inCombat('marauder', { health: 1 }), HIT)
  const said = texts(game.act('attack'))
  stateOf(game, 'location')
  assert.equal(game.data.money, BALANCE.start.money + BALANCE.enemies.marauder.loot[0].amount[0])
  assert.equal(game.data.progress.forest, BALANCE.locations.forest.step[0])
  assert.ok(said.some((text) => text.includes(ENEMIES.marauder.dies)))
})

test('гибель: база, новый день, часть вещей потеряна, надетое цело', () => {
  const bag = { ammo: 20, medkit: 4, food: 6, bloodstone: 2 }
  const game = rolls(inCombat('deserter', {}, {
    health: 1, bag: { ...bag }, worn: ['quiet_note'], weapon: 'rifle', armor: 'vest', stamina: 60, radiation: 80, money: 77,
  }), MISS, HIT)
  game.act('attack')
  stateOf(game, 'base')
  assert.equal(game.data.place, null)
  assert.equal(game.data.day, 2)
  assert.equal(game.data.health, BALANCE.death.health)
  assert.equal(game.data.radiation, BALANCE.death.radiationMax)
  assert.deepEqual([game.data.weapon, game.data.armor, game.data.worn, game.data.money], ['rifle', 'vest', ['quiet_note'], 77])
  assert.deepEqual(game.data.bag, { ammo: 10, medkit: 2, food: 3, bloodstone: 1 })
})
