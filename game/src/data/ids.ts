/** Имена всего, что есть в игре. Опечатку в данных найдёт npm run build. */
export type LocationId = 'forest' | 'village' | 'factory' | 'swamp'
export type EventId = 'find' | 'enemy' | 'anomaly' | 'signal' | 'meeting' | 'nothing'
export type EnemyId = 'kolyuchnik' | 'topyanik' | 'molchun' | 'marauder' | 'deserter'
export type AnomalyId = 'fire' | 'electric' | 'gravity' | 'acid'
export type MeetingId = 'toll' | 'hungry' | 'wounded'
export type PersonId = 'trader' | 'medic' | 'guide'
export type QuestId =
  | 'kill_kolyuchnik' | 'kill_molchun' | 'kill_topyanik'
  | 'bring_warm_stone' | 'bring_bloodstone' | 'bring_rusty_heart' | 'bring_glass_moss'

export type WeaponId = 'shotgun' | 'rifle'
export type ArmorId = 'jacket' | 'vest'
export type ArtifactId =
  | 'warm_stone' | 'thunder_tear' | 'hollow_nut' | 'glass_moss'
  | 'quiet_note' | 'bloodstone' | 'rusty_heart' | 'wormwood_eye'
export type SupplyId = 'medkit' | 'food' | 'bolt' | 'ammo'
export type ItemId = SupplyId | WeaponId | ArmorId | ArtifactId
