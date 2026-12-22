/** Предметы: названия, иконки и описания. Числа — в balance.ts. */
import type { ArmorId, ArtifactId, ItemId, WeaponId } from './ids.ts'

export interface Item {
  name: string
  icon: string
  kind: 'supply' | 'weapon' | 'armor' | 'artifact'
  info: string
}

/** В этом порядке вещи лежат в списках. */
export const ITEMS: Record<ItemId, Item> = {
  medkit: { name: 'Аптечка', icon: 'item_medkit', kind: 'supply', info: 'Бинты, жгут и что-то горькое в ампуле.' },
  food: { name: 'Тушёнка', icon: 'item_food', kind: 'supply', info: 'Срок годности стёрт, но банка целая.' },
  bolt: { name: 'Болты', icon: 'item_bolt', kind: 'supply', info: 'Покажут безопасный путь через аномалию.' },
  ammo: { name: 'Патроны', icon: 'item_ammo_box', kind: 'supply', info: 'Подходят к карабину и обрезу.' },
  shotgun: { name: 'Обрез', icon: 'item_shotgun', kind: 'weapon', info: 'Хорош вблизи, вдаль лучше не стрелять.' },
  rifle: { name: 'Карабин «Верста»', icon: 'item_rifle', kind: 'weapon', info: 'Бьёт далеко и точно.' },
  jacket: { name: 'Походная куртка', icon: 'item_jacket', kind: 'armor', info: 'Плотный брезент, карманы под болты.' },
  vest: { name: 'Бронежилет', icon: 'item_vest', kind: 'armor', info: 'Тяжёлый, зато держит пулю.' },
  warm_stone: { name: 'Тёплый камень', icon: 'artifact_warm_stone', kind: 'artifact', info: 'Греет даже в ледяной воде.' },
  hollow_nut: { name: 'Пустой орех', icon: 'artifact_hollow_nut', kind: 'artifact', info: 'Внутри темнее, чем должно быть.' },
  quiet_note: { name: 'Тихая нота', icon: 'artifact_quiet_note', kind: 'artifact', info: 'Колокольчик, который не звенит.' },
  bloodstone: { name: 'Кровяник', icon: 'artifact_bloodstone', kind: 'artifact', info: 'Пульсирует в такт сердцу хозяина.' },
  thunder_tear: { name: 'Слеза грома', icon: 'artifact_thunder_tear', kind: 'artifact', info: 'Бьёт током, если сжать в кулаке.' },
  rusty_heart: { name: 'Ржавое сердце', icon: 'artifact_rusty_heart', kind: 'artifact', info: 'Тикает, хотя механизма внутри нет.' },
  glass_moss: { name: 'Стеклянный мох', icon: 'artifact_glass_moss', kind: 'artifact', info: 'Растёт только у кислотных ключей.' },
  wormwood_eye: { name: 'Полынный глаз', icon: 'artifact_wormwood_eye', kind: 'artifact', info: 'Зрачок всегда смотрит на аномалию.' },
}

export const ITEM_IDS = Object.keys(ITEMS) as ItemId[]
export const isWeapon = (id: ItemId): id is WeaponId => ITEMS[id].kind === 'weapon'
export const isArmor = (id: ItemId): id is ArmorId => ITEMS[id].kind === 'armor'
export const isArtifact = (id: ItemId): id is ArtifactId => ITEMS[id].kind === 'artifact'

/** Детектор есть всегда: его нельзя продать или потерять. */
export const DETECTOR = { name: 'Детектор «Сверчок»', icon: 'item_detector', info: 'Стрекочет чаще, когда артефакт рядом.' }
