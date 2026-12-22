/**
 * БАЛАНС. Все числа игры лежат здесь, менять правила для этого не нужно.
 * Пары вида [8, 14] означают «случайно от 8 до 14». Шансы указаны в процентах.
 */
import type {
  AnomalyId, ArmorId, ArtifactId, EnemyId, EventId, ItemId, LocationId, MeetingId, QuestId, WeaponId,
} from './ids.ts'

export type Range = readonly [number, number]
/** Предмет или жетоны: насколько часто выпадает и сколько штук. */
export interface Drop { item: ItemId | 'money'; weight: number; amount: Range }

export interface EnemyStats {
  health: number
  damage: Range
  accuracy: number
  armor: number
  /** Шанс, что после обычного хода враг начнёт готовить сильный удар. */
  strongChance: number
  /** Во сколько раз сильный удар больнее обычного. */
  strongPower: number
  loot: readonly Drop[]
}

export interface ArtifactEffect {
  /** Предел здоровья и выносливости. */
  health?: number
  stamina?: number
  /** Меняется при каждом шаге разведки. */
  radiation?: number
  hunger?: number
  armor?: number
  damage?: number
  accuracy?: number
  flee?: number
}

/** Условия одного ответа при встрече. */
export interface Deal {
  take?: Partial<Record<ItemId | 'money', number>>
  give?: Partial<Record<ItemId | 'money', number>>
  /** Шанс, что всё пройдёт мирно. Без него — всегда мирно. */
  peace?: number
}

export const BALANCE = {
  /** С чем начинается новая игра. */
  start: {
    health: 100, stamina: 100, radiation: 0, hunger: 20, money: 150,
    weapon: 'shotgun' as WeaponId, armor: 'jacket' as ArmorId,
    bag: { ammo: 14, medkit: 1, food: 2, bolt: 4 } as Partial<Record<ItemId, number>>,
  },

  /** Пределы без артефактов. Радиация и голод всегда от 0 до 100. */
  limits: { health: 100, stamina: 100 },

  explore: { stamina: 10, hunger: 3 },
  /** Начиная с этих значений голод и радиация отнимают здоровье на каждом шаге. */
  hungerPain: { from: 80, health: 4 },
  radiationPain: { from: 50, health: 4 },

  items: {
    food: { hunger: -30, stamina: 25 },
    medkit: { health: 35 },
  },

  weapons: {
    shotgun: { damage: [12, 18], accuracy: 70 },
    rifle: { damage: [17, 24], accuracy: 85 },
  } as Record<WeaponId, { damage: Range; accuracy: number }>,

  armors: {
    jacket: { armor: 3, stamina: 0 },
    vest: { armor: 7, stamina: -10 },
  } as Record<ArmorId, { armor: number; stamina: number }>,

  artifactsWorn: 2,
  artifacts: {
    warm_stone: { health: 20, radiation: 2 },
    thunder_tear: { stamina: 25, health: -10 },
    hollow_nut: { armor: 4, hunger: 3 },
    glass_moss: { radiation: -3, armor: -2 },
    quiet_note: { flee: 20, accuracy: -5 },
    bloodstone: { damage: 6, health: -15 },
    rusty_heart: { armor: 6, stamina: -20 },
    wormwood_eye: { accuracy: 10, radiation: 3 },
  } as Record<ArtifactId, ArtifactEffect>,

  combat: {
    /** Какая доля урона проходит через защиту. */
    defended: 0.3,
    /** Прибавка к точности врага при сильном ударе. */
    strongAccuracy: 15,
    fleeChance: 55,
    /** Особенности врагов. */
    ramStun: 1,
    acidArmor: 2,
    silenceFlee: 30,
    theft: { chance: 45, money: [10, 35] as Range },
  },

  enemies: {
    kolyuchnik: {
      health: 50, damage: [12, 18], accuracy: 74, armor: 1, strongChance: 45, strongPower: 2,
      loot: [
        { item: 'food', weight: 3, amount: [1, 1] },
        { item: 'bolt', weight: 3, amount: [2, 4] },
        { item: 'ammo', weight: 4, amount: [4, 8] },
      ],
    },
    topyanik: {
      health: 78, damage: [13, 19], accuracy: 72, armor: 2, strongChance: 30, strongPower: 1.7,
      loot: [
        { item: 'ammo', weight: 4, amount: [6, 12] },
        { item: 'medkit', weight: 3, amount: [1, 1] },
        { item: 'glass_moss', weight: 1, amount: [1, 1] },
      ],
    },
    molchun: {
      health: 95, damage: [13, 18], accuracy: 68, armor: 3, strongChance: 30, strongPower: 1.8,
      loot: [
        { item: 'medkit', weight: 4, amount: [1, 2] },
        { item: 'ammo', weight: 4, amount: [6, 12] },
        { item: 'hollow_nut', weight: 1, amount: [1, 1] },
      ],
    },
    marauder: {
      health: 42, damage: [11, 16], accuracy: 74, armor: 0, strongChance: 25, strongPower: 1.6,
      loot: [
        { item: 'money', weight: 5, amount: [20, 50] },
        { item: 'food', weight: 2, amount: [1, 1] },
        { item: 'medkit', weight: 1, amount: [1, 1] },
      ],
    },
    deserter: {
      health: 54, damage: [13, 18], accuracy: 78, armor: 5, strongChance: 30, strongPower: 1.6,
      loot: [
        { item: 'ammo', weight: 5, amount: [6, 14] },
        { item: 'money', weight: 3, amount: [30, 80] },
        { item: 'medkit', weight: 2, amount: [1, 1] },
      ],
    },
  } as Record<EnemyId, EnemyStats>,

  /**
   * step — сколько процентов разведки даёт шаг, radiation — облучение за шаг.
   * events, enemies, anomalies, meetings, artifacts — веса: чем больше число, тем чаще.
   */
  locations: {
    forest: {
      step: [4, 7], radiation: [0, 1], detectorMoves: 5,
      events: { find: 24, enemy: 25, anomaly: 16, signal: 8, meeting: 9, nothing: 18 },
      enemies: { kolyuchnik: 3, marauder: 2 },
      anomalies: { gravity: 3, electric: 1 },
      meetings: { toll: 2, wounded: 2, hungry: 1 },
      artifacts: { warm_stone: 4, hollow_nut: 3, quiet_note: 1 },
      finds: [
        { item: 'food', weight: 3, amount: [1, 1] },
        { item: 'bolt', weight: 3, amount: [1, 3] },
        { item: 'ammo', weight: 3, amount: [2, 5] },
        { item: 'money', weight: 3, amount: [8, 25] },
        { item: 'medkit', weight: 1, amount: [1, 1] },
      ],
    },
    village: {
      step: [3, 6], radiation: [0, 2], detectorMoves: 5,
      events: { find: 26, enemy: 27, anomaly: 15, signal: 8, meeting: 11, nothing: 13 },
      enemies: { marauder: 3, deserter: 2, kolyuchnik: 1 },
      anomalies: { fire: 3, gravity: 1 },
      meetings: { toll: 3, wounded: 1, hungry: 2 },
      artifacts: { quiet_note: 4, bloodstone: 3, warm_stone: 1 },
      finds: [
        { item: 'food', weight: 4, amount: [1, 2] },
        { item: 'money', weight: 4, amount: [15, 45] },
        { item: 'ammo', weight: 3, amount: [3, 7] },
        { item: 'medkit', weight: 2, amount: [1, 1] },
        { item: 'bolt', weight: 1, amount: [2, 4] },
      ],
    },
    factory: {
      step: [3, 5], radiation: [1, 3], detectorMoves: 4,
      events: { find: 25, enemy: 26, anomaly: 17, signal: 9, meeting: 8, nothing: 15 },
      enemies: { deserter: 3, molchun: 3, marauder: 1 },
      anomalies: { electric: 3, fire: 2 },
      meetings: { toll: 1, wounded: 1, hungry: 3 },
      artifacts: { rusty_heart: 4, thunder_tear: 4, bloodstone: 1 },
      finds: [
        { item: 'bolt', weight: 4, amount: [3, 6] },
        { item: 'ammo', weight: 4, amount: [5, 10] },
        { item: 'money', weight: 3, amount: [30, 70] },
        { item: 'medkit', weight: 2, amount: [1, 1] },
      ],
    },
    swamp: {
      step: [2, 5], radiation: [2, 4], detectorMoves: 4,
      events: { find: 24, enemy: 28, anomaly: 22, signal: 11, meeting: 5, nothing: 10 },
      enemies: { topyanik: 4, molchun: 1, kolyuchnik: 1 },
      anomalies: { acid: 4, gravity: 1 },
      meetings: { wounded: 2, hungry: 1 },
      artifacts: { wormwood_eye: 4, glass_moss: 4, thunder_tear: 1 },
      finds: [
        { item: 'ammo', weight: 3, amount: [6, 12] },
        { item: 'medkit', weight: 3, amount: [1, 1] },
        { item: 'food', weight: 2, amount: [1, 2] },
        { item: 'money', weight: 3, amount: [40, 100] },
      ],
    },
  } as Record<LocationId, {
    step: Range
    radiation: Range
    detectorMoves: number
    events: Record<EventId, number>
    enemies: Partial<Record<EnemyId, number>>
    anomalies: Partial<Record<AnomalyId, number>>
    meetings: Partial<Record<MeetingId, number>>
    artifacts: Partial<Record<ArtifactId, number>>
    finds: readonly Drop[]
  }>,

  /** Меток на земле 7, герой начинает со средней. */
  detector: { slots: 7, mistakeAnomaly: 50 },

  anomaly: {
    bypass: 15,
    /** Обход по пути, который показал болт. */
    bypassSafe: 5,
    risk: 45,
    riskSafe: 75,
    /** Шанс, что добыча окажется артефактом. */
    artifact: 20,
    loot: [
      { item: 'money', weight: 4, amount: [20, 60] },
      { item: 'ammo', weight: 3, amount: [4, 9] },
      { item: 'medkit', weight: 2, amount: [1, 1] },
      { item: 'food', weight: 2, amount: [1, 2] },
    ] as readonly Drop[],
    harm: {
      fire: { health: [18, 28] },
      electric: { health: [12, 20], stamina: [10, 20] },
      gravity: { health: [15, 25] },
      acid: { health: [14, 24], radiation: [8, 14] },
    } as Record<AnomalyId, { health: Range; stamina?: Range; radiation?: Range }>,
  },

  meetings: {
    toll: { pay: { take: { money: 40 } }, persuade: { peace: 50 } },
    hungry: { feed: { take: { food: 1 }, give: { ammo: 8 } }, refuse: { peace: 65 } },
    wounded: { help: { take: { medkit: 1 }, give: { money: 110 } }, pass: {} },
  } as Record<MeetingId, Record<string, Deal>>,

  trade: {
    /** Доля цены, которую торговец даёт за вещь. */
    sellShare: 0.5,
    /** Жетоны и товар, которые торговец привозит на каждый новый день. */
    money: 500,
    stock: { medkit: 3, food: 5, bolt: 3, ammo: 4, rifle: 1, vest: 1 } as Partial<Record<ItemId, number>>,
    /** price — цена покупки, pack — сколько штук в пачке. */
    goods: {
      medkit: { price: 90, pack: 1 },
      food: { price: 30, pack: 1 },
      bolt: { price: 15, pack: 5 },
      ammo: { price: 60, pack: 10 },
      shotgun: { price: 220, pack: 1 },
      rifle: { price: 900, pack: 1 },
      jacket: { price: 120, pack: 1 },
      vest: { price: 700, pack: 1 },
      warm_stone: { price: 320, pack: 1 },
      hollow_nut: { price: 300, pack: 1 },
      quiet_note: { price: 380, pack: 1 },
      bloodstone: { price: 440, pack: 1 },
      thunder_tear: { price: 520, pack: 1 },
      rusty_heart: { price: 560, pack: 1 },
      glass_moss: { price: 600, pack: 1 },
      wormwood_eye: { price: 640, pack: 1 },
    } as Record<ItemId, { price: number; pack: number }>,
  },

  /** Цена за единицу здоровья и радиации у медика. */
  medic: { health: 1, radiation: 2 },
  rest: { health: 25, radiation: -10, hunger: 15 },

  quests: {
    kill_kolyuchnik: 150,
    kill_molchun: 380,
    kill_topyanik: 450,
    bring_warm_stone: 240,
    bring_bloodstone: 330,
    bring_rusty_heart: 420,
    bring_glass_moss: 460,
  } as Record<QuestId, number>,

  /** Гибель: сколько вещей из рюкзака теряется и с чем герой приходит в себя. */
  death: { lostShare: 0.5, health: 40, stamina: 50, radiationMax: 30, hungerMax: 50 },
}
