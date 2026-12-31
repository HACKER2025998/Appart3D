<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import * as THREE from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'

const props = defineProps({ property: { type: Object, required: true } })
const host = ref(null)
const activeRoom = ref('Overview')
let renderer
let scene
let camera
let controls
let animationFrame
let resizeObserver

const rooms = {
  Overview: { position: [12, 10, 14], target: [0, 0.7, 0] },
  Living: { position: [3, 5, 8], target: [0, 0.5, 2] },
  Bedroom: { position: [-6, 5, 2], target: [-3, 0.6, 0] },
  Kitchen: { position: [5, 5, -5], target: [3, 0.8, -2] },
  Bathroom: { position: [-5, 4, -4], target: [-3, 0.7, -2] },
}

function material(color, roughness = 0.8) {
  return new THREE.MeshStandardMaterial({ color, roughness })
}

function box(parent, size, position, color, options = {}) {
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(...size), material(color, options.roughness))
  mesh.position.set(...position)
  mesh.castShadow = true
  mesh.receiveShadow = true
  parent.add(mesh)
  return mesh
}

function cylinder(parent, radiusTop, radiusBottom, height, position, color) {
  const mesh = new THREE.Mesh(
    new THREE.CylinderGeometry(radiusTop, radiusBottom, height, 24),
    material(color),
  )
  mesh.position.set(...position)
  mesh.castShadow = true
  parent.add(mesh)
  return mesh
}

function addPlant(parent, x, z) {
  cylinder(parent, 0.22, 0.17, 0.38, [x, 0.2, z], '#bd7754')
  for (let index = 0; index < 7; index += 1) {
    const angle = (index / 7) * Math.PI * 2
    const leaf = new THREE.Mesh(new THREE.SphereGeometry(0.14, 10, 8), material('#657b5a'))
    leaf.scale.set(0.55, 1.8, 0.55)
    leaf.position.set(x + Math.cos(angle) * 0.16, 0.6 + (index % 3) * 0.1, z + Math.sin(angle) * 0.16)
    leaf.rotation.z = Math.cos(angle) * 0.5
    parent.add(leaf)
  }
}

function buildApartment() {
  scene = new THREE.Scene()
  scene.background = new THREE.Color('#cbd7d1')
  scene.fog = new THREE.Fog('#cbd7d1', 20, 45)
  camera = new THREE.PerspectiveCamera(43, 1, 0.1, 100)
  camera.position.set(...rooms.Overview.position)
  renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false })
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2))
  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = THREE.PCFSoftShadowMap
  renderer.outputColorSpace = THREE.SRGBColorSpace
  renderer.toneMapping = THREE.ACESFilmicToneMapping
  renderer.toneMappingExposure = 1.15
  host.value.appendChild(renderer.domElement)

  scene.add(new THREE.HemisphereLight('#fff4df', '#637169', 2.2))
  const sun = new THREE.DirectionalLight('#fff5dc', 3.4)
  sun.position.set(-5, 10, 8)
  sun.castShadow = true
  sun.shadow.mapSize.set(1024, 1024)
  scene.add(sun)

  const home = new THREE.Group()
  scene.add(home)
  box(home, [10, 0.2, 8], [0, -0.1, 0], '#d5b58b')
  box(home, [10, 0.08, 8], [0, 0.01, 0], '#b9895f')
  const wall = '#f1eee5'
  box(home, [10, 2.8, 0.16], [0, 1.4, -4], wall)
  box(home, [0.16, 2.8, 8], [-5, 1.4, 0], wall)
  box(home, [0.16, 2.8, 3.0], [5, 1.4, -2.5], wall)
  box(home, [0.16, 2.8, 2.4], [5, 1.4, 2.8], wall)
  box(home, [0.16, 2.8, 2.1], [0, 1.4, 2.9], '#e2dbcd')
  box(home, [3.2, 2.8, 0.14], [3.35, 1.4, 0], '#e2dbcd')
  box(home, [1.5, 2.45, 0.08], [0, 1.55, -3.88], '#b6d0cf')
  box(home, [0.08, 2.45, 1.4], [-4.88, 1.55, -0.3], '#b6d0cf')

  // Living room, with sofa, low table and wall art.
  box(home, [2.7, 0.4, 0.9], [0.2, 0.38, 2.4], '#c3aa8d')
  box(home, [2.7, 0.9, 0.22], [0.2, 0.9, 2.75], '#c3aa8d')
  box(home, [0.22, 0.72, 0.9], [-1.15, 0.7, 2.4], '#d8c6ac')
  box(home, [0.22, 0.72, 0.9], [1.55, 0.7, 2.4], '#d8c6ac')
  box(home, [1.5, 0.12, 0.75], [0.2, 0.52, 0.9], '#9b654a')
  for (const x of [-0.48, 0.88]) box(home, [0.07, 0.5, 0.07], [x, 0.25, 0.63], '#2e3833')
  box(home, [0.7, 0.08, 0.45], [1.7, 0.6, -2.4], '#5b4436')

  // Bedroom with a bed, headboard and bedside lamps.
  box(home, [2.6, 0.35, 2.1], [-3.35, 0.43, 0.1], '#eee9e0')
  box(home, [2.75, 0.35, 0.2], [-3.35, 0.85, -1.0], '#98704f')
  box(home, [1.2, 0.12, 0.55], [-3.35, 0.66, 0.75], '#ffffff')
  box(home, [0.5, 0.6, 0.48], [-4.55, 0.3, -1.4], '#9e7452')
  box(home, [0.5, 0.6, 0.48], [-2.15, 0.3, -1.4], '#9e7452')
  cylinder(home, 0.11, 0.11, 0.35, [-4.55, 0.78, -1.4], '#f1cf8b')
  cylinder(home, 0.11, 0.11, 0.35, [-2.15, 0.78, -1.4], '#f1cf8b')

  // Kitchen counter, sink, cooktop and cabinets.
  box(home, [3.0, 0.9, 0.75], [3.35, 0.48, -2.9], '#c0aa8d')
  box(home, [3.08, 0.1, 0.83], [3.35, 0.98, -2.9], '#eee8dd')
  box(home, [0.9, 0.7, 0.13], [2.5, 1.42, -3.82], '#a77d59')
  box(home, [0.75, 0.08, 0.48], [2.55, 1.04, -2.9], '#657b7a')
  for (const x of [2.1, 3.1, 4.1]) box(home, [0.7, 0.7, 0.1], [x, 1.46, -3.87], '#ddd2c0')

  // Bathroom fixtures are visible through the open cutaway walls.
  box(home, [1.55, 0.12, 1.6], [-3.0, 0.12, -2.75], '#d8ded8')
  box(home, [0.9, 0.2, 0.65], [-3.0, 0.46, -3.2], '#ffffff')
  box(home, [0.75, 0.62, 0.6], [-3.0, 0.42, -1.75], '#f7f3ed')
  box(home, [1.2, 2.2, 0.07], [-3.0, 1.2, -3.9], '#b5cccc', { roughness: 0.2 })
  addPlant(home, 4.15, 1.8)
  addPlant(home, -4.2, 2.8)

  controls = new OrbitControls(camera, renderer.domElement)
  controls.target.set(...rooms.Overview.target)
  controls.enableDamping = true
  controls.dampingFactor = 0.06
  controls.minDistance = 7
  controls.maxDistance = 24
  controls.maxPolarAngle = Math.PI / 2.05
  controls.update()
  resizeObserver = new ResizeObserver(resize)
  resizeObserver.observe(host.value)
  resize()
  const render = () => {
    controls.update()
    renderer.render(scene, camera)
    animationFrame = requestAnimationFrame(render)
  }
  render()
}

function resize() {
  if (!host.value || !renderer || !camera) return
  const width = host.value.clientWidth
  const height = host.value.clientHeight
  if (!width || !height) return
  camera.aspect = width / height
  camera.updateProjectionMatrix()
  renderer.setSize(width, height, false)
}

function goToRoom(room) {
  activeRoom.value = room
  camera.position.set(...rooms[room].position)
  controls.target.set(...rooms[room].target)
  controls.update()
}

onMounted(buildApartment)
onBeforeUnmount(() => {
  cancelAnimationFrame(animationFrame)
  resizeObserver?.disconnect()
  controls?.dispose()
  scene?.traverse((object) => {
    object.geometry?.dispose()
    if (Array.isArray(object.material)) object.material.forEach((item) => item.dispose())
    else object.material?.dispose()
  })
  renderer?.dispose()
  renderer?.domElement.remove()
})
</script>

<template>
  <div class="apartment-viewer">
    <div ref="host" class="viewer-canvas" role="img" :aria-label="`Interactive 3D cutaway model of ${property.name}`"></div>
    <div class="viewer-hint">Drag to rotate · scroll to zoom</div>
    <div class="viewer-room-nav">
      <button v-for="room in Object.keys(rooms)" :key="room" :class="{ selected: activeRoom === room }" @click="goToRoom(room)">{{ room }}</button>
    </div>
  </div>
</template>
