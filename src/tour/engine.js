// Moteur de visite : charge un logement exporté par studio/build.py et le rend parcourable dans le navigateur.
// La lumière vient de lightmaps calculées par Cycles (jour et soir) ; le navigateur n'ajoute que reflets, vitres, eau et feuillages.
import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { DRACOLoader } from 'three/examples/jsm/loaders/DRACOLoader.js'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import { Reflector } from 'three/examples/jsm/objects/Reflector.js'
import { Grid } from './grid.js'

const EYE = 1.6, WALK = 2.1
const INSIDE = 2.35, OUTSIDE = 1.15     // exposition : l'œil s'adapte en passant dehors
// même « look » contrasté que les photos Cycles : une courbe de puissance dans l'espace AgX
THREE.ShaderChunk.tonemapping_pars_fragment = THREE.ShaderChunk.tonemapping_pars_fragment.replace('// v = agxLook(v, look);',
  'color = pow(max(color * 1.05, 0.0), vec3(1.62)); color = max(mix(vec3(dot(color, vec3(0.2126, 0.7152, 0.0722))), color, 1.12), 0.0);')
const ease = t => t * t * (3 - 2 * t)
const wrap = a => Math.atan2(Math.sin(a), Math.cos(a))

export class TourEngine {
  constructor(canvas, { onProgress = () => {}, onMove = () => {}, onMode = () => {} } = {}) {
    Object.assign(this, { canvas, onProgress, onMove, onMode })
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' })
    this.renderer.toneMapping = THREE.AgXToneMapping
    this.renderer.toneMappingExposure = INSIDE
    this.maxRatio = Math.min(devicePixelRatio || 1, 2)
    this.ratio = Math.min(this.maxRatio, 1.5)
    this.scene = new THREE.Scene()
    this.camera = new THREE.PerspectiveCamera(68, 1, 0.05, 400)
    this.camera.rotation.order = 'YXZ'
    this.pos = [0, 0]; this.yaw = 0; this.pitch = 0
    this.keys = new Set(); this.stick = [0, 0]
    this.evening = 0; this.eveningTarget = 0
    this.mode = 'walk'
    this.clock = new THREE.Timer()
    this.frames = 0; this.frameTime = 0
    this.abort = new AbortController()
    this.bind()
    this.observer = new ResizeObserver(() => this.resize())
    this.observer.observe(canvas.parentElement)
    this.resize()
  }

  // ---------------------------------------------------------------- chargement
  async load(slug) {
    const base = `/homes/${slug}/`
    const res = await fetch(base + 'tour.json', { signal: this.abort.signal })
    if (!res.ok || !res.headers.get('content-type')?.includes('json')) throw new Error('tour_missing')
    this.tour = await res.json()
    const parts = {}
    const report = (key, value) => { parts[key] = value; this.onProgress((parts.glb || 0) * 0.75 + (parts.maps || 0) * 0.25) }
    const texture = new THREE.TextureLoader()
    let done = 0
    const map = async url => {
      const t = await texture.loadAsync(url)
      report('maps', ++done / 5)
      return t
    }
    const draco = new DRACOLoader().setDecoderPath('/draco/')
    const loader = new GLTFLoader().setDRACOLoader(draco)
    const [gltf, sky, ...lights] = await Promise.all([
      loader.loadAsync(base + 'home.glb', e => report('glb', e.total ? e.loaded / e.total : 0.5)),
      map(`/sky/${this.tour.sky}.webp`),
      ...['arch_day', 'arch_eve', 'prop_day', 'prop_eve'].map(n => map(`${base}lm_${n}.webp`)),
    ])
    draco.dispose()
    if (this.disposed) return
    report('glb', 1)
    this.lights = { arch: this.blender(lights[0], lights[1]), prop: this.blender(lights[2], lights[3]) }
    this.grid = new Grid(this.tour.colliders, this.tour.rooms)
    this.addSky(sky)
    this.addHome(gltf.scene)
    this.mixLight()
    this.probes = new Map()
    this.capture()
    this.goto(this.tour.spawn.at, this.tour.spawn.look)
    await this.renderer.compileAsync(this.scene, this.camera)
    this.renderer.setAnimationLoop(() => this.tick())
  }

  addSky(texture) {
    texture.colorSpace = THREE.SRGBColorSpace
    texture.wrapS = THREE.RepeatWrapping
    const geometry = new THREE.SphereGeometry(180, 64, 32), p = geometry.attributes.position, uv = geometry.attributes.uv
    // même orientation que le ciel de Blender ; l'azimut est repris par sommet, donc sans couture
    for (let i = 0; i < p.count; i++) {
      const u = uv.getX(i), az = u * 2 * Math.PI, r = Math.hypot(p.getX(i), p.getZ(i))
      p.setX(i, Math.cos(az) * r); p.setZ(i, -Math.sin(az) * r)
      uv.setX(i, (Math.PI + this.tour.skyRotation) / (2 * Math.PI) - u)
    }
    this.sky = new THREE.Mesh(geometry, new THREE.MeshBasicMaterial({ map: texture, side: THREE.DoubleSide, toneMapped: false, depthWrite: false }))
    this.sky.renderOrder = -1
    this.scene.add(this.sky)
  }

  addHome(root) {
    this.ceilings = []; this.glow = []; this.floors = []
    const mirrors = [], anisotropy = Math.min(8, this.renderer.capabilities.getMaxAnisotropy())
    root.updateMatrixWorld(true)
    root.traverse(o => {
      if (!o.isMesh) return
      let top = o
      while (top.parent && top.parent !== root) top = top.parent
      const kind = top.name, m = o.material, name = m.name
      if (m.map) m.map.anisotropy = anisotropy
      if (kind === 'arch' || kind === 'prop') {
        const map = this.lights[kind].target.texture
        map.channel = 1
        m.lightMap = map
        m.lightMapIntensity = Math.PI      // le bake contient la lumière déjà divisée par pi
        m.onBeforeCompile = bakedOnly
        m.envMapIntensity = kind === 'arch' ? 0.55 : 0.8
        if (kind === 'arch') this.floors.push(o)
        if (kind === 'arch' && ['ceil', 'facade'].some(n => name.startsWith(n))) this.ceilings.push(o)
      } else if (name.startsWith('glass')) {
        o.material = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.03, transparent: true, opacity: 0.09, side: THREE.DoubleSide, depthWrite: false, envMapIntensity: 1.2 })
      } else if (name.startsWith('water')) {
        this.ripples = rippleTexture()
        o.geometry.computeBoundingBox()
        const s = o.geometry.boundingBox.getSize(new THREE.Vector3()), p = o.geometry.attributes.position
        o.geometry.setAttribute('uv', new THREE.BufferAttribute(new Float32Array([...Array(p.count).keys()].flatMap(i => [p.getX(i) / 3, p.getZ(i) / 3])), 2))
        o.material = new THREE.MeshStandardMaterial({ color: 0x8fd3de, roughness: 0.04, transparent: true, opacity: 0.5, normalMap: this.ripples, normalScale: new THREE.Vector2(0.35, 0.35), envMapIntensity: 1.6 })
        if (!s.x) o.visible = false
      } else if (name.startsWith('mirror')) mirrors.push(o)
      else if (name.startsWith('bulb') || name.startsWith('shade')) { this.glow.push(m); m.userData.bulb = name.startsWith('bulb') }
      else { m.alphaTest = Math.max(m.alphaTest, 0.4); m.transparent = false; m.side = THREE.DoubleSide; m.roughness = Math.max(m.roughness, 0.55) }
    })
    for (const o of mirrors) this.addMirror(o)
    this.scene.add(root)
    this.home = root
    this.marker = new THREE.Mesh(new THREE.RingGeometry(0.16, 0.2, 48).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.85, toneMapped: false, depthWrite: false }))
    this.marker.visible = false
    this.scene.add(this.marker)
  }

  addMirror(o) {
    const box = new THREE.Box3().setFromObject(o), size = box.getSize(new THREE.Vector3()), c = box.getCenter(new THREE.Vector3())
    const alongX = size.x > size.z
    const room = this.tour.rooms.map(r => [(r.rect[0] + r.rect[2]) / 2, -(r.rect[1] + r.rect[3]) / 2]).sort((a, b) => Math.hypot(a[0] - c.x, a[1] - c.z) - Math.hypot(b[0] - c.x, b[1] - c.z))[0]
    const mirror = new Reflector(new THREE.PlaneGeometry(alongX ? size.x : size.z, size.y), { textureWidth: 768, textureHeight: 768, clipBias: 0.003, color: 0xe8ecec })
    mirror.rotation.y = alongX ? (room[1] > c.z ? 0 : Math.PI) : (room[0] > c.x ? Math.PI / 2 : -Math.PI / 2)
    mirror.position.copy(c).add(new THREE.Vector3(0, 0, 0.004).applyEuler(mirror.rotation))
    o.visible = false
    this.scene.add(mirror)
    ;(this.mirrors ||= []).push(mirror)
  }

  // Mélange les lightmaps jour et soir dans une texture HDR : un fondu coûte une seule petite passe de rendu.
  blender(day, eve) {
    for (const t of [day, eve]) { t.flipY = false; t.colorSpace = THREE.NoColorSpace; t.generateMipmaps = false; t.minFilter = THREE.LinearFilter }
    const target = new THREE.WebGLRenderTarget(day.image.width, day.image.height, { type: THREE.HalfFloatType, depthBuffer: false })
    const material = new THREE.ShaderMaterial({
      uniforms: { day: { value: day }, eve: { value: eve }, k: { value: 0 }, range: { value: this.tour.lightmapRange } },
      vertexShader: 'varying vec2 v; void main(){ v = uv; gl_Position = vec4(position.xy, 0., 1.); }',
      fragmentShader: `uniform sampler2D day, eve; uniform float k, range; varying vec2 v;
        vec3 dec(sampler2D t){ return pow(texture2D(t, v).rgb, vec3(2.2)) * range; }
        void main(){ gl_FragColor = vec4(mix(dec(day), dec(eve), k), 1.); }`,
      depthTest: false, depthWrite: false, toneMapped: false,
    })
    const scene = new THREE.Scene()
    const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), material)
    quad.frustumCulled = false
    scene.add(quad)
    return { target, material, scene, camera: new THREE.Camera() }
  }

  mixLight() {
    const k = ease(this.evening)
    for (const l of Object.values(this.lights)) {
      l.material.uniforms.k.value = k
      this.renderer.setRenderTarget(l.target)
      this.renderer.render(l.scene, l.camera)
    }
    this.renderer.setRenderTarget(null)
    this.tintSky()
    for (const m of this.glow) m.emissiveIntensity = m.userData.bulb ? 1 + 5 * k : 0.25 + 1.1 * k
  }

  // De l'intérieur, le dehors paraît plus lumineux, comme sur une photo exposée pour la pièce.
  tintSky() {
    const k = ease(this.evening), v = 1 + 0.32 * (this.glare ?? 1) * (1 - k)
    this.sky.material.color.setRGB(v * (1 - 0.93 * k), v * (1 - 0.9 * k), v * (1 - 0.8 * k))
  }

  // Une sonde de reflets par pièce, capturée depuis son centre.
  capture() {
    const pmrem = new THREE.PMREMGenerator(this.renderer), exposure = this.renderer.toneMappingExposure
    const target = new THREE.WebGLCubeRenderTarget(256, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter })
    const cube = new THREE.CubeCamera(0.05, 300, target)
    const hidden = [...(this.mirrors || []), this.marker].filter(o => o.visible)
    hidden.forEach(o => { o.visible = false })
    this.scene.environment = null
    const spots = this.tour.rooms.map(r => [r.key, (r.rect[0] + r.rect[2]) / 2, (r.rect[1] + r.rect[3]) / 2])
    const [sx, sy] = [this.tour.rooms[0].at[0], Math.min(...this.tour.rooms.map(r => r.rect[1])) - 1]
    spots.push(['outside', sx, sy])
    for (const [key, x, y] of spots) {
      cube.position.set(x, 1.5, -y)
      cube.update(this.renderer, this.scene)
      this.probes.get(key)?.dispose()
      this.probes.set(key, pmrem.fromCubemap(target.texture))
    }
    hidden.forEach(o => { o.visible = true })
    target.dispose(); pmrem.dispose()
    this.renderer.toneMappingExposure = exposure
    this.room = null
  }

  // ---------------------------------------------------------------- commandes
  bind() {
    const c = this.canvas, on = (t, e, f, o) => t.addEventListener(e, f, { signal: this.abort.signal, ...o })
    let drag = null
    on(c, 'pointerdown', e => { if (this.mode !== 'walk') return; drag = { x: e.clientX, y: e.clientY, id: e.pointerId, moved: 0 }; c.setPointerCapture(e.pointerId) })
    on(c, 'pointermove', e => {
      if (this.mode !== 'walk') return
      if (drag?.id === e.pointerId) {
        const dx = e.clientX - drag.x, dy = e.clientY - drag.y, k = this.camera.fov / c.clientHeight * Math.PI / 180 * 1.15
        drag.moved += Math.abs(dx) + Math.abs(dy)
        if (drag.moved > 6) { this.yaw += dx * k; this.pitch = Math.max(-1.35, Math.min(1.35, this.pitch + dy * k)); this.turn = null }
        drag.x = e.clientX; drag.y = e.clientY
      } else if (e.pointerType === 'mouse') this.hover = e
    })
    on(c, 'pointerup', e => {
      const click = drag && drag.moved <= 6
      drag = null
      if (this.mode === 'walk' && click) { const p = this.pick(e); if (p) this.walkTo(p) }
    })
    on(c, 'click', e => { if (this.mode === 'orbit' && !this.orbitMoved) { const p = this.pick(e); if (p) this.enter(p) } })
    on(c, 'pointercancel', () => { drag = null })
    on(c, 'pointerleave', () => { this.hover = null; if (this.marker) this.marker.visible = false })
    on(c, 'wheel', e => { if (this.mode !== 'walk') return; e.preventDefault(); this.camera.fov = Math.max(30, Math.min(80, this.camera.fov + e.deltaY * 0.03)); this.camera.updateProjectionMatrix() }, { passive: false })
    const typing = e => /INPUT|TEXTAREA|SELECT/.test(e.target.tagName) || e.ctrlKey || e.metaKey || e.altKey
    on(window, 'keydown', e => {
      if (typing(e)) return
      if (/^(Arrow|Key[WASDQZ]$|Shift)/.test(e.code)) { this.keys.add(e.code); if (e.code.startsWith('Arrow')) e.preventDefault() }
      if (e.code === 'KeyE' && !e.repeat) this.setEvening(!this.eveningTarget)
    })
    on(window, 'keyup', e => this.keys.delete(e.code))
    on(window, 'blur', () => this.keys.clear())
  }

  pick(e) {
    const r = this.canvas.getBoundingClientRect()
    const ray = new THREE.Raycaster()
    ray.setFromCamera(new THREE.Vector2((e.clientX - r.left) / r.width * 2 - 1, 1 - (e.clientY - r.top) / r.height * 2), this.camera)
    // intersection avec le plan du sol, refusée si un mur est touché avant
    const p = ray.ray.intersectPlane(new THREE.Plane(new THREE.Vector3(0, 1, 0), 0), new THREE.Vector3())
    if (!p || p.distanceTo(this.camera.position) > 60) return null
    if (this.mode === 'walk') {
      const wall = ray.intersectObjects(this.floors.filter(o => o.visible), false)[0]
      if (wall && wall.distance < p.distanceTo(this.camera.position) - 0.15) return null
      if (p.distanceTo(this.camera.position) > 14) return null
    }
    return this.grid.freeNear(p.x, -p.z, true, 0.5) < 0 && this.mode === 'walk' ? null : [p.x, -p.z]
  }

  walkTo(to, look, fast = false) {
    const path = this.grid.path(this.pos, to)
    if (!path || path.length < 2) { if (look) this.face(look); return }
    let length = 0
    for (let i = 1; i < path.length; i++) length += Math.hypot(path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1])
    this.route = { path, i: 1, speed: fast ? Math.max(2.4, length / 3.2) : WALK, look, steer: !!look }
    this.turn = null
  }

  gotoRoom(key) {
    const r = this.tour.rooms.find(r => r.key === key)
    if (this.mode === 'orbit') { this.setMode('walk'); this.goto(r.at, r.look) } else this.walkTo(r.at, r.look, true)
  }

  goto(at, look) {
    const k = this.grid.freeNear(...at)
    this.pos = k < 0 ? [...at] : this.grid.point(k)
    this.route = null
    this.yaw = Math.atan2(this.pos[0] - look[0], look[1] - this.pos[1]); this.pitch = -0.06
  }

  face(look) { this.turn = { yaw: Math.atan2(this.pos[0] - look[0], look[1] - this.pos[1]), pitch: -0.06 } }

  enter(p) {
    const room = this.tour.rooms.find(r => p[0] > r.rect[0] && p[0] < r.rect[2] && p[1] > r.rect[1] && p[1] < r.rect[3])
    if (!room) return
    this.setMode('walk'); this.goto(p, room.look)
  }

  setEvening(on) { this.eveningTarget = on ? 1 : 0; this.onMode({ evening: !!on, mode: this.mode }) }

  // 'walk' : à la première personne ; 'orbit' : maquette vue d'en haut, plafonds retirés
  setMode(mode) {
    if (mode === this.mode || !this.home) return
    this.mode = mode
    const orbit = mode === 'orbit'
    for (const o of this.ceilings) o.visible = !orbit
    this.sky.visible = !orbit
    this.marker.visible = false
    if (orbit) {
      const rects = this.tour.rooms.map(r => r.rect)
      const x0 = Math.min(...rects.map(r => r[0])), x1 = Math.max(...rects.map(r => r[2])), y0 = Math.min(...rects.map(r => r[1])), y1 = Math.max(...rects.map(r => r[3]))
      const c = new THREE.Vector3((x0 + x1) / 2, 0, -(y0 + y1) / 2), size = Math.max(x1 - x0, (y1 - y0) * 1.5) * Math.max(1, 1.25 / this.camera.aspect)
      this.scene.background = new THREE.Color(this.evening > 0.5 ? 0x16242c : 0xdfe9f3)
      this.camera.fov = 40
      this.camera.position.set(c.x + size * 0.12, size * 1.05, c.z + size * 0.85)
      this.orbit = new OrbitControls(this.camera, this.canvas)
      Object.assign(this.orbit, { enableDamping: true, maxPolarAngle: 1.35, minDistance: 4, maxDistance: size * 2.2 })
      this.orbit.target.copy(c)
      this.orbit.addEventListener('start', () => { this.orbitMoved = false })
      this.orbit.addEventListener('change', () => { if (this.orbit.state !== -1) this.orbitMoved = true })
    } else {
      this.orbit?.dispose(); this.orbit = null
      this.scene.background = null
      this.camera.fov = 68
      this.camera.rotation.order = 'YXZ'
    }
    this.camera.updateProjectionMatrix()
    this.onMode({ evening: !!this.eveningTarget, mode })
  }

  // ---------------------------------------------------------------- boucle
  tick() {
    this.clock.update()
    const dt = Math.min(this.clock.getDelta(), 0.05)
    this.adapt(dt)
    if (this.evening !== this.eveningTarget) {
      const d = this.eveningTarget - this.evening
      this.evening = Math.abs(d) < dt ? this.eveningTarget : this.evening + Math.sign(d) * dt / 1.2
      this.evening = Math.max(0, Math.min(1, this.evening))
      this.mixLight()
      if (this.evening === this.eveningTarget) this.capture()
      if (this.mode === 'orbit') this.scene.background.set(this.evening > 0.5 ? 0x16242c : 0xdfe9f3)
    }
    if (this.ripples) { this.ripples.offset.x += dt * 0.02; this.ripples.offset.y += dt * 0.013 }
    if (this.mode === 'orbit') this.orbit.update(); else this.walk(dt)
    this.reflect(dt)
    this.renderer.render(this.scene, this.camera)
  }

  walk(dt) {
    const k = this.keys, has = (...c) => c.some(x => k.has(x))
    let f = has('KeyW', 'KeyZ', 'ArrowUp') - has('KeyS', 'ArrowDown') - this.stick[1], s = has('KeyD') - has('KeyA', 'KeyQ') + this.stick[0]
    this.yaw += (has('ArrowLeft') - has('ArrowRight')) * dt * 1.7
    let moving = 0
    if (f || s) {
      this.route = null; this.turn = null
      const n = Math.max(1, Math.hypot(f, s)), v = WALK * (has('ShiftLeft', 'ShiftRight') ? 1.8 : 1) * dt / n
      moving = v / dt
      this.pos = this.grid.slide(this.pos[0] + (-Math.sin(this.yaw) * f + Math.cos(this.yaw) * s) * v, this.pos[1] + (Math.cos(this.yaw) * f + Math.sin(this.yaw) * s) * v)
    } else if (this.route) {
      const r = this.route
      let left = r.speed * dt
      while (left > 0 && r.i < r.path.length) {
        const [x, y] = r.path[r.i], dx = x - this.pos[0], dy = y - this.pos[1], d = Math.hypot(dx, dy)
        if (d <= left) { this.pos = [x, y]; left -= d; r.i++ } else { this.pos = [this.pos[0] + dx / d * left, this.pos[1] + dy / d * left]; left = 0; if (r.steer) this.yaw += wrap(Math.atan2(-dx, dy) - this.yaw) * Math.min(1, dt * 4) }
      }
      moving = r.speed
      if (r.steer) this.pitch += (-0.05 - this.pitch) * Math.min(1, dt * 3)
      if (r.i >= r.path.length) { this.route = null; if (r.look) this.face(r.look) }
    }
    if (this.turn) {
      const d = wrap(this.turn.yaw - this.yaw)
      this.yaw += d * Math.min(1, dt * 4.5); this.pitch += (this.turn.pitch - this.pitch) * Math.min(1, dt * 4.5)
      if (Math.abs(d) < 0.004) this.turn = null
    }
    this.step = (this.step || 0) + moving * dt * 4.4
    this.bob = (this.bob || 0) + ((moving ? 0.013 : 0) - (this.bob || 0)) * Math.min(1, dt * 6)
    this.camera.position.set(this.pos[0], EYE + Math.sin(this.step) * this.bob, -this.pos[1])
    this.camera.rotation.set(this.pitch, this.yaw, 0)
    if (this.hover && !moving) {
      const p = this.pick(this.hover)
      this.marker.visible = !!p
      if (p) this.marker.position.set(p[0], 0.03, -p[1])
      this.hover = null
    } else if (moving) this.marker.visible = false
    this.onMove(this.pos, this.yaw)
  }

  // Reflets et exposition suivent la pièce où l'on se trouve.
  reflect(dt) {
    const [x, y] = this.pos
    const room = this.mode === 'orbit' ? 'living' : this.tour.rooms.find(r => x >= r.rect[0] && x <= r.rect[2] && y >= r.rect[1] && y <= r.rect[3])?.key || 'outside'
    if (room !== this.room) { this.room = room; this.scene.environment = this.probes.get(room).texture }
    const goal = room === 'outside' ? OUTSIDE + (INSIDE - OUTSIDE) * this.evening : INSIDE - 0.9 * this.evening
    this.glare = (this.renderer.toneMappingExposure - OUTSIDE) / (INSIDE - OUTSIDE)
    this.tintSky()
    this.renderer.toneMappingExposure += (goal - this.renderer.toneMappingExposure) * Math.min(1, dt * 2.5)
  }

  // Baisse ou remonte la résolution selon la fluidité mesurée : jouable sur téléphone comme sur PC.
  adapt(dt) {
    this.frames++; this.frameTime += dt
    if (this.frames < 50) return
    const fps = this.frames / this.frameTime
    this.fps = fps
    this.frames = this.frameTime = 0
    const next = fps < 34 ? this.ratio * 0.84 : fps > 56 ? this.ratio * 1.08 : this.ratio
    const r = Math.max(0.6, Math.min(this.maxRatio, next))
    if (Math.abs(r - this.ratio) > 0.02) { this.ratio = r; this.resize() }
  }

  resize() {
    const { clientWidth: w, clientHeight: h } = this.canvas.parentElement
    if (!w || !h) return
    this.renderer.setPixelRatio(this.ratio)
    this.renderer.setSize(w, h, false)
    this.camera.aspect = w / h
    this.camera.updateProjectionMatrix()
  }

  dispose() {
    this.disposed = true
    this.renderer.setAnimationLoop(null)
    this.abort.abort()
    this.observer.disconnect()
    this.orbit?.dispose()
    this.mirrors?.forEach(m => m.dispose())
    this.probes?.forEach(p => p.dispose())
    if (this.lights) for (const l of Object.values(this.lights)) l.target.dispose()
    this.scene.traverse(o => { o.geometry?.dispose(); for (const m of [o.material].flat()) if (m) { for (const v of Object.values(m)) if (v?.isTexture) v.dispose(); m.dispose() } })
    this.renderer.dispose()
  }
}

// Les surfaces « bakées » ont déjà toute leur lumière diffuse : on retire celle de l'environnement, on garde ses reflets.
const mapsChunk = THREE.ShaderChunk.lights_fragment_maps.replace('irradiance += getIBLIrradiance( geometryNormal );', '')
function bakedOnly(shader) {
  shader.fragmentShader = shader.fragmentShader.replace('#include <lights_fragment_maps>', mapsChunk)
}

function rippleTexture() {
  const n = 256, data = new Uint8Array(n * n * 4), h = new Float32Array(n * n), T = 2 * Math.PI
  const waves = [[1, 2, 0.3], [3, -1, 1.7], [-2, 4, 4.1], [5, 3, 2.2], [-4, -5, 0.9], [7, -2, 5.2]]
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) h[y * n + x] = waves.reduce((s, [a, b, p]) => s + Math.sin((a * x + b * y) / n * T + p) / Math.hypot(a, b), 0)
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    const dx = h[y * n + (x + 1) % n] - h[y * n + (x + n - 1) % n], dy = h[((y + 1) % n) * n + x] - h[((y + n - 1) % n) * n + x], i = (y * n + x) * 4
    const v = new THREE.Vector3(-dx * 5, -dy * 5, 1).normalize()
    data.set([v.x * 127 + 128, v.y * 127 + 128, v.z * 127 + 128, 255], i)
  }
  const t = new THREE.DataTexture(data, n, n)
  t.wrapS = t.wrapT = THREE.RepeatWrapping
  t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true
  t.needsUpdate = true
  return t
}
