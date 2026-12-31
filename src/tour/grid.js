// Collisions et recherche de chemin sur une grille au sol. Coordonnées du plan : x vers la droite, y vers le nord (three : z = -y).
const CELL = 0.12
export const RADIUS = 0.2

export class Grid {
  constructor(colliders, rooms) {
    this.colliders = colliders
    const pad = 0.5
    const xs = colliders.flatMap(c => [c[0], c[2]]), ys = colliders.flatMap(c => [c[1], c[3]])
    this.x0 = Math.min(...xs) - pad
    this.y0 = Math.min(...ys) - pad
    this.w = Math.ceil((Math.max(...xs) + pad - this.x0) / CELL)
    this.h = Math.ceil((Math.max(...ys) + pad - this.y0) / CELL)
    this.blocked = new Uint8Array(this.w * this.h)
    const r = RADIUS + 0.03
    for (const [a, b, c, d] of colliders)
      for (let j = Math.max(0, Math.floor((b - r - this.y0) / CELL)); j <= Math.min(this.h - 1, (d + r - this.y0) / CELL); j++)
        for (let i = Math.max(0, Math.floor((a - r - this.x0) / CELL)); i <= Math.min(this.w - 1, (c + r - this.x0) / CELL); i++) {
          const x = this.x0 + (i + 0.5) * CELL, y = this.y0 + (j + 0.5) * CELL
          if (x > a - r && x < c + r && y > b - r && y < d + r) this.blocked[j * this.w + i] = 1
        }
    this.rooms = rooms
    this.floodFrom(rooms[0].at)
  }

  cell(x, y) {
    const i = Math.floor((x - this.x0) / CELL), j = Math.floor((y - this.y0) / CELL)
    return i < 0 || j < 0 || i >= this.w || j >= this.h ? -1 : j * this.w + i
  }

  point(k) {
    return [this.x0 + ((k % this.w) + 0.5) * CELL, this.y0 + (Math.floor(k / this.w) + 0.5) * CELL]
  }

  // Zone réellement atteignable à pied depuis le séjour : interdit de viser un point derrière un mur.
  floodFrom([x, y]) {
    this.reach = new Uint8Array(this.w * this.h)
    const start = this.freeNear(x, y, false)
    if (start < 0) return
    const queue = [start]
    this.reach[start] = 1
    while (queue.length) {
      const k = queue.pop()
      for (const n of this.around(k)) if (!this.blocked[n] && !this.reach[n]) { this.reach[n] = 1; queue.push(n) }
    }
  }

  around(k) {
    const i = k % this.w, out = []
    if (i > 0) out.push(k - 1)
    if (i < this.w - 1) out.push(k + 1)
    if (k >= this.w) out.push(k - this.w)
    if (k < this.w * (this.h - 1)) out.push(k + this.w)
    return out
  }

  freeNear(x, y, reachable = true, max = 1.4) {
    let best = -1, dist = max * max
    for (let k = 0; k < this.blocked.length; k++) {
      if (reachable ? !this.reach[k] : this.blocked[k]) continue
      const [a, b] = this.point(k), d = (a - x) ** 2 + (b - y) ** 2
      if (d < dist) { dist = d; best = k }
    }
    return best
  }

  // A* en 8 directions puis lissage : on supprime les étapes inutiles quand la ligne droite est libre.
  path(from, to) {
    const s = this.freeNear(...from), e = this.freeNear(...to)
    if (s < 0 || e < 0) return null
    const { w } = this, ex = e % w, ey = Math.floor(e / w)
    const cost = new Float32Array(this.blocked.length).fill(Infinity), prev = new Int32Array(this.blocked.length).fill(-1)
    const heur = k => Math.hypot((k % w) - ex, Math.floor(k / w) - ey)
    const buckets = [[s]]
    cost[s] = 0
    const push = (k, f) => { const b = Math.round(f); (buckets[b] ||= []).push(k) }
    for (let b = 0; b < buckets.length; b++) {
      while (buckets[b]?.length) {
        const k = buckets[b].pop()
        if (k === e) { b = buckets.length; break }
        const i = k % w
        for (let dj = -1; dj <= 1; dj++) for (let di = -1; di <= 1; di++) {
          if (!di && !dj) continue
          const n = k + dj * w + di
          if (i + di < 0 || i + di >= w || !this.reach[n] || !this.reach[k + di] || !this.reach[k + dj * w]) continue
          const c = cost[k] + Math.hypot(di, dj)
          if (c < cost[n] - 1e-4) { cost[n] = c; prev[n] = k; push(n, Math.max(b, c + heur(n))) }
        }
      }
    }
    if (prev[e] < 0 && s !== e) return null
    const cells = [e]
    while (prev[cells[0]] >= 0) cells.unshift(prev[cells[0]])
    const pts = cells.map(k => this.point(k)), out = [pts[0]]
    for (let i = 0; i < pts.length - 1;) {
      let j = pts.length - 1
      while (j > i + 1 && !this.clear(pts[i], pts[j])) j--
      out.push(pts[j])
      i = j
    }
    return out
  }

  clear(a, b) {
    const n = Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / (CELL / 2))
    for (let i = 0; i <= n; i++) if (!this.reach[this.cell(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)]) return false
    return true
  }

  // Repousse un disque hors des obstacles : on glisse le long des murs au lieu de rester collé.
  slide(x, y) {
    for (let pass = 0; pass < 3; pass++)
      for (const [a, b, c, d] of this.colliders) {
        const px = Math.max(a, Math.min(c, x)), py = Math.max(b, Math.min(d, y))
        const dx = x - px, dy = y - py, dist = Math.hypot(dx, dy)
        if (dist >= RADIUS) continue
        if (dist > 1e-5) { x = px + dx / dist * RADIUS; y = py + dy / dist * RADIUS }
        else {
          const m = [x - a, c - x, y - b, d - y], k = m.indexOf(Math.min(...m))
          if (k === 0) x = a - RADIUS; else if (k === 1) x = c + RADIUS; else if (k === 2) y = b - RADIUS; else y = d + RADIUS
        }
      }
    return [x, y]
  }
}
