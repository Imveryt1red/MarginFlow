/** Вещи героя: еда, лечение, оружие, броня и артефакты. */
import { BALANCE } from '../data/balance.ts'
import type { ArtifactId, ItemId } from '../data/ids.ts'
import { isArmor, isArtifact, isWeapon, ITEMS } from '../data/items.ts'
import { medkitBlocked, useMedkit } from './combat.ts'
import type { Game } from './game.ts'
import { signed } from './text.ts'
import type { Tone } from './types.ts'

/** Почему вещь из рюкзака сейчас не применить. */
export function useBlocked(game: Game, item: ItemId): string {
  if (item === 'bolt') return 'Болты бросают в аномалию кнопкой «Бросить болт».'
  if (item === 'ammo') return 'Патроны тратятся сами при выстреле.'
  if (item === 'medkit') return medkitBlocked(game, 'use').use ?? ''
  if (item === 'food') {
    return game.data.hunger === 0 && game.data.stamina >= game.limit('stamina') ? 'Вы сыты и полны сил.' : ''
  }
  if (isArtifact(item) && game.data.worn.length >= BALANCE.artifactsWorn) {
    return `Надето артефактов: ${BALANCE.artifactsWorn} из ${BALANCE.artifactsWorn}. Сначала снимите один.`
  }
  return ''
}

export function useItem(game: Game, item: ItemId): void {
  if (item === 'medkit') return useMedkit(game)
  if (item === 'food') {
    const { hunger, stamina } = BALANCE.items.food
    game.give('food', -1)
    const changes = [game.changeText('hunger', hunger), game.changeText('stamina', stamina)].filter(Boolean)
    return game.say('Вы съели банку тушёнки.', changes.join(', '), 'good')
  }
  const { data } = game
  if (isWeapon(item)) {
    game.give(item, -1)
    game.give(data.weapon, 1)
    data.weapon = item
    game.say(`Теперь в руках: ${ITEMS[item].name}.`)
  } else if (isArmor(item)) {
    game.give(item, -1)
    game.give(data.armor, 1)
    data.armor = item
    game.say(`Теперь надето: ${ITEMS[item].name}.`)
  } else if (isArtifact(item)) {
    game.give(item, -1)
    data.worn.push(item)
    game.say(`Вы повесили на пояс: ${ITEMS[item].name}.`)
  }
  fitLimits(game)
}

export function takeOff(game: Game, artifact: ArtifactId): void {
  game.data.worn.splice(game.data.worn.indexOf(artifact), 1)
  game.give(artifact, 1)
  game.say(`Вы сняли с пояса: ${ITEMS[artifact].name}.`)
  fitLimits(game)
}

/** Предел мог стать ниже: лишнее здоровье и выносливость пропадают. */
function fitLimits(game: Game): void {
  game.change('health', 0)
  game.change('stamina', 0)
}

const PER_STEP = ' за шаг'
/** Подпись, единица и куда хорошо меняться: 1 — вверх, −1 — вниз. */
const EFFECTS = {
  health: ['Здоровье', '', 1], stamina: ['Выносливость', '', 1], radiation: ['Радиация', PER_STEP, -1],
  hunger: ['Голод', PER_STEP, -1], armor: ['Броня', '', 1], damage: ['Урон', '', 1],
  accuracy: ['Точность', '%', 1], flee: ['Побег', '%', 1],
} as const

/** Что делает вещь, для описания в списках. */
export function effectsOf(item: ItemId): [string, Tone][] {
  if (item === 'medkit') return [[signed('Здоровье', BALANCE.items.medkit.health), 'good']]
  if (item === 'food') {
    const { hunger, stamina } = BALANCE.items.food
    return [[signed('Голод', hunger), 'good'], [signed('Выносливость', stamina), 'good']]
  }
  if (isWeapon(item)) {
    const { damage, accuracy } = BALANCE.weapons[item]
    return [[`Урон ${damage[0]}–${damage[1]}`, 'good'], [`Точность ${accuracy}%`, 'good']]
  }
  if (isArmor(item)) {
    const { armor, stamina } = BALANCE.armors[item]
    return [[signed('Броня', armor), 'good'], ...(stamina ? [[signed('Выносливость', stamina), 'bad'] as [string, Tone]] : [])]
  }
  if (!isArtifact(item)) return []
  return (Object.entries(BALANCE.artifacts[item]) as [keyof typeof EFFECTS, number][]).map(([kind, value]) => {
    const [name, unit, up] = EFFECTS[kind]
    return [signed(name, value, unit), value * up > 0 ? 'good' : 'bad']
  })
}
