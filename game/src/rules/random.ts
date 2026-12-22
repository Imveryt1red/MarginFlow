import type { Range } from '../data/balance.ts'

/** Генератор с зерном (mulberry32). Одно зерно — всегда один и тот же ход событий. */
export class Random {
  seed: number

  constructor(seed: number) {
    this.seed = seed >>> 0
  }

  /** Число от 0 до 1, не включая 1. */
  next(): number {
    this.seed = (this.seed + 0x6d2b79f5) >>> 0
    let t = this.seed
    t = Math.imul(t ^ (t >>> 15), t | 1)
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61)
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }

  between([low, high]: Range): number {
    return low + Math.floor(this.next() * (high - low + 1))
  }

  chance(percent: number): boolean {
    return this.next() * 100 < percent
  }

  pick<T>(list: readonly T[]): T {
    return list[Math.floor(this.next() * list.length)]
  }

  /** Выбор по весам: чем больше число, тем чаще. */
  weighted<K extends string>(weights: Partial<Record<K, number>>): K {
    const entries = Object.entries(weights) as [K, number][]
    let left = this.next() * entries.reduce((sum, [, weight]) => sum + weight, 0)
    for (const [key, weight] of entries) {
      left -= weight
      if (left < 0) return key
    }
    return entries[entries.length - 1][0]
  }
}
