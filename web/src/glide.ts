/**
 * Numbers that travel to their target. The target can change on every frame and they bend towards
 * the new one without a jump, because the speed is kept. A critically damped spring: no bounce.
 */
export class Glide<K extends string> {
  readonly now: Record<K, number>
  private readonly speed: Record<K, number>
  private readonly stiff: number
  private seen: number | null = null

  /** `ms` is about how long it takes to arrive. Zero means at once. */
  constructor(from: Record<K, number>, ms: number) {
    this.now = { ...from }
    this.speed = Object.fromEntries(Object.keys(from).map((k) => [k, 0])) as Record<K, number>
    this.stiff = ms > 0 ? 5.5 / ms : Infinity
  }

  /** Call it once per frame. `time` is `performance.now()`; one that goes back is ignored. */
  towards(target: Record<K, number>, time: number): Record<K, number> {
    const passed = Math.max(0, Math.min(100, time - (this.seen ?? time)))
    this.seen = time
    for (const k in target) {
      if (this.stiff === Infinity) {
        this.now[k] = target[k]
        continue
      }
      const gap = this.now[k] - target[k]
      const pull = this.speed[k] + this.stiff * gap
      const fade = Math.exp(-this.stiff * passed)
      this.now[k] = target[k] + (gap + pull * passed) * fade
      this.speed[k] = (this.speed[k] - this.stiff * pull * passed) * fade
    }
    return this.now
  }
}
