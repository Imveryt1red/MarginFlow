/** Пошаговый бой: сначала ход героя, потом ответ врага. */
import { BALANCE } from '../data/balance.ts'
import type { EnemyId } from '../data/ids.ts'
import { ENEMIES } from '../data/enemies.ts'
import { die } from './death.ts'
import type { Game, Rules } from './game.ts'
import { advance } from './location.ts'
import { noteKill } from './quests.ts'
import { signed } from './text.ts'
import type { StateOf } from './types.ts'

type Fight = StateOf<'combat'>

export function startCombat(game: Game, enemy: EnemyId, appears = ENEMIES[enemy].appears): void {
  const { health } = BALANCE.enemies[enemy]
  game.enter({ name: 'combat', enemy, health, strong: false, stunned: 0, corroded: 0 })
  game.say(appears)
}

export const accuracy = (game: Game): number =>
  clampChance(BALANCE.weapons[game.data.weapon].accuracy + game.bonus('accuracy'))

export const armor = (game: Game, corroded = 0): number =>
  Math.max(0, BALANCE.armors[game.data.armor].armor + game.bonus('armor') - corroded)

export const fleeChance = (game: Game, enemy: EnemyId): number => clampChance(
  BALANCE.combat.fleeChance + game.bonus('flee') - (ENEMIES[enemy].trait === 'silence' ? BALANCE.combat.silenceFlee : 0))

/** Урон после брони. Попадание всегда отнимает хотя бы 1. */
export const damageAfterArmor = (damage: number, protection: number): number => Math.max(1, Math.round(damage - protection))

export const combat: Rules<'combat'> = {
  act: {
    attack(game, fight) {
      const enemy = ENEMIES[fight.enemy]
      game.give('ammo', -1)
      if (!game.random.chance(accuracy(game))) {
        game.say('Выстрел ушёл мимо.', 'Патроны −1', 'info', 'miss')
        return enemyTurn(game, fight, false)
      }
      const rolled = game.random.between(BALANCE.weapons[game.data.weapon].damage) + game.bonus('damage')
      const damage = Math.min(fight.health, damageAfterArmor(rolled, BALANCE.enemies[fight.enemy].armor))
      fight.health -= damage
      game.say('Вы попали.', signed(enemy.name, -damage), 'good', 'hit')
      if (fight.health <= 0) win(game, fight)
      else enemyTurn(game, fight, false)
    },
    defend(game, fight) {
      game.show('guard')
      enemyTurn(game, fight, true)
    },
    medkit(game, fight) {
      useMedkit(game)
      enemyTurn(game, fight, false)
    },
    flee(game, fight) {
      if (game.random.chance(fleeChance(game, fight.enemy))) {
        game.enter({ name: 'location' })
        game.say('Вы оторвались. Разведка не продвинулась.')
        return
      }
      game.say('Убежать не вышло.')
      enemyTurn(game, fight, false)
    },
  },
  blocked(game) {
    return {
      ...(game.count('ammo') === 0 && { attack: 'Патронов нет. Защищайтесь или бегите.' }),
      ...medkitBlocked(game, 'medkit'),
    }
  },
}

/** Аптечкой можно лечиться и в бою, и из рюкзака. */
export function useMedkit(game: Game): void {
  game.give('medkit', -1)
  game.say('Вы перевязали раны.', game.changeText('health', BALANCE.items.medkit.health), 'good', 'heal')
}

export function medkitBlocked<K extends string>(game: Game, key: K): Partial<Record<K, string>> {
  const reason = game.count('medkit') === 0 ? 'Аптечек не осталось.'
    : game.data.health >= game.limit('health') ? 'Вы здоровы, аптечка не нужна.' : ''
  return (reason ? { [key]: reason } : {}) as Partial<Record<K, string>>
}

function enemyTurn(game: Game, fight: Fight, defended: boolean): void {
  const enemy = ENEMIES[fight.enemy]
  const rules = BALANCE.enemies[fight.enemy]
  if (fight.stunned > 0) {
    fight.stunned -= 1
    game.say(`${enemy.name} оглушён и пропускает ход.`, undefined, 'good')
    return
  }
  const { strong } = fight
  fight.strong = false
  const hit = game.random.chance(clampChance(rules.accuracy + (strong ? BALANCE.combat.strongAccuracy : 0)))
  if (hit) {
    const rolled = game.random.between(rules.damage) * (strong ? rules.strongPower : 1)
    const full = damageAfterArmor(rolled, armor(game, fight.corroded))
    const damage = defended ? Math.max(1, Math.round(full * BALANCE.combat.defended)) : full
    const text = defended ? 'Вы закрылись, удар прошёл вскользь.' : strong ? enemy.strongHits : enemy.hits
    game.say(text, game.changeText('health', -damage), 'bad', defended ? 'enemy_blocked' : 'enemy_hits')
    if (game.data.health <= 0) return die(game)
    afterHit(game, fight, defended)
  } else {
    game.say(strong ? enemy.strongMisses : enemy.misses, undefined, undefined, 'enemy_misses')
  }
  if (enemy.trait === 'ram' && strong && (defended || !hit)) {
    fight.stunned = BALANCE.combat.ramStun
    game.say(`${enemy.name} оглушил сам себя.`, 'Он пропустит ход', 'good')
  } else if (!strong && game.random.chance(rules.strongChance)) {
    fight.strong = true
    game.say(enemy.prepares, 'Защищайтесь!', 'warn')
  }
}

/** Особенности, которые срабатывают при попадании. Защита от них спасает. */
function afterHit(game: Game, fight: Fight, defended: boolean): void {
  if (defended) return
  const { trait, name } = ENEMIES[fight.enemy]
  if (trait === 'acid' && armor(game, fight.corroded) > 0) {
    const loss = Math.min(BALANCE.combat.acidArmor, armor(game, fight.corroded))
    fight.corroded += loss
    game.say('Кислота разъедает броню до конца боя.', signed('Броня', -loss), 'bad')
  }
  if (trait === 'theft' && game.data.money > 0 && game.random.chance(BALANCE.combat.theft.chance)) {
    const stolen = Math.min(game.data.money, game.random.between(BALANCE.combat.theft.money))
    game.give('money', -stolen)
    game.say(`${name} сорвал с пояса кошель.`, signed('Жетоны', -stolen), 'bad')
  }
}

function win(game: Game, fight: Fight): void {
  game.say(ENEMIES[fight.enemy].dies, undefined, undefined, 'enemy_dies')
  noteKill(game, fight.enemy)
  const found = game.loot(BALANCE.enemies[fight.enemy].loot)
  game.enter({ name: 'location' })
  game.say('Путь свободен. Рядом нашлась добыча.', found, 'good')
  advance(game)
}

function clampChance(value: number): number {
  return Math.max(5, Math.min(95, value))
}
