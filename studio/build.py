"""Construit un logement : photos Cycles, lightmaps jour/soir et modèle GLB pour le navigateur.

blender -b -P build.py -- <slug> [test|photos|bake|all] [dossier_sortie]
"""
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from plans import HOMES, materials

args = sys.argv[sys.argv.index("--") + 1:]
SLUG, MODE = args[0], (args[1] if len(args) > 1 else "all")
OUT = args[2] if len(args) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "../public/homes")
TMP = f"{CACHE}/work/{SLUG}"
os.makedirs(TMP, exist_ok=True)
os.makedirs(f"{OUT}/{SLUG}", exist_ok=True)
T0 = time.time()
LM_RANGE = 10.0        # valeur HDR codée par 255 dans les lightmaps (même constante côté navigateur)


def log(*a):
    print(f"[{SLUG} {time.time() - T0:6.0f}s]", *a, flush=True)


plan, style, mirror, sky, sun_az, sun_alt = HOMES[SLUG]
reset(mirror)
M = materials(style)
rooms, H, shots, spawn = plan(M, style)
sc = bpy.context.scene
log("scène construite", len(bpy.data.objects), "objets")

# ---------------------------------------------------------------- lumière
az, alt = math.radians(sun_az), math.radians(sun_alt)
img = bpy.data.images.load(f"{ASSETS}/hdris/{sky}.hdr")
w, h = img.size
px = np.empty(w * h * 4, np.float32)
img.pixels.foreach_get(px)
px = px.reshape(h, w, 4)
lum = px[..., :3].mean(2)
u = np.unravel_index(np.argmax(lum), lum.shape)[1] / w
# Blender : direction = (-cos, ...) ; l'angle d'une colonne u vaut pi - 2*pi*u autour de Z
sky_rot = az - (math.pi - 2 * math.pi * u)
up = px[h // 2:, :, :3]
cap = np.percentile(up.mean(2), 97)
px[..., :3] *= np.minimum(1, cap / np.maximum(px[..., :3].max(2, keepdims=True), 1e-6))
strength = 1.15 / px[h // 2:, :, :3].mean()
env = bpy.data.images.new("sky", w, h, float_buffer=True)
env.pixels.foreach_set(px.ravel())
env.pack()
world = sc.world = bpy.data.worlds.new("w")
world.use_nodes = True
nt = world.node_tree
bg = nt.nodes["Background"]
e, mp, tc = (nt.nodes.new(t) for t in ("ShaderNodeTexEnvironment", "ShaderNodeMapping", "ShaderNodeTexCoord"))
e.image = env
mp.inputs["Rotation"].default_value = (0, 0, -sky_rot)
nt.links.new(tc.outputs["Generated"], mp.inputs[0])
nt.links.new(mp.outputs[0], e.inputs[0])
nt.links.new(e.outputs[0], bg.inputs[0])
bg.inputs[1].default_value = strength
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy, sun.data.angle, sun.data.color = 7.5, math.radians(1.2), (1, .93, .82)
sun.rotation_euler = Vector((math.cos(alt) * math.cos(az), math.cos(alt) * math.sin(az), math.sin(alt))).to_track_quat("Z", "Y").to_euler()
sc.collection.objects.link(sun)
lamps = []
for x, y, z, watt in LAMPS:
    spot = watt in (16, 7)
    d = bpy.data.lights.new("lamp", "SPOT" if spot else "POINT")
    d.energy, d.color, d.shadow_soft_size = watt * (2.4 if spot else 1.5), (1, .8, .58), .04
    if spot:
        d.spot_size, d.spot_blend = math.radians(125), .8
    o = bpy.data.objects.new("lamp", d)
    o.location = (x, y, z)
    sc.collection.objects.link(o)
    o["watt"] = d.energy
    lamps.append(o)


def lighting(day, evening):
    bg.inputs[1].default_value = strength * day
    sun.hide_render = day < .5
    # de jour les lampes restent allumées à faible puissance, comme sur une photo d'agence
    for o in lamps:
        o.data.energy = o["watt"] * (1 if evening else .45)
    MATS["bulb"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 14 if evening else 1.2
    MATS["shade"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 2.2 if evening else .15


sc.render.engine = "CYCLES"
cy = sc.cycles
cy.device, cy.use_denoising, cy.denoiser = "CPU", True, "OPENIMAGEDENOISE"
cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces, cy.transmission_bounces, cy.transparent_max_bounces = 10, 7, 4, 6, 16
cy.caustics_reflective = cy.caustics_refractive = False
cy.sample_clamp_indirect = 4
cy.use_adaptive_sampling, cy.adaptive_threshold = True, .08
sc.render.use_persistent_data = True
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"


# ---------------------------------------------------------------- photos
def shoot(i, spec, res, spp, name, exposure):
    pos, tgt, lens = spec
    cam = bpy.data.objects.get("cam")
    if not cam:
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.lens, cam.data.clip_start = lens, .05
    p, t = Vector((PX(pos[0]), *pos[1:])), Vector((PX(tgt[0]), *tgt[1:]))
    # verticales droites comme en photo d'architecture : caméra horizontale + décentrement
    flat = Vector((t.x - p.x, t.y - p.y, 0))
    cam.location = p
    cam.rotation_euler = flat.to_track_quat("-Z", "Y").to_euler()
    cam.data.shift_y = max(-.22, min(.22, (t.z - p.z) / flat.length * lens / 36 * .8))
    sc.render.resolution_x, sc.render.resolution_y = res
    cy.samples = spp
    sc.view_settings.exposure = exposure
    sc.render.image_settings.file_format, sc.render.image_settings.quality = "JPEG", 90
    sc.render.filepath = f"{TMP}/{name}.jpg"
    bpy.ops.render.render(write_still=True)
    log("photo", name)


def photos():
    test = MODE == "test"
    res, spp = ((480, 320), 12) if test else ((1200, 800), 20)
    for i, s in enumerate(shots):
        outside = s[0][1] < 0
        lighting(1, False)
        shoot(i, s, res, spp, f"{i + 1}", 0 if outside else 1.45)
    lighting(.03, True)
    shoot(9, shots[1] if plan.__name__ == "villa" else shots[0], res, spp, "evening", .9)
    if not test:
        for n in [str(i + 1) for i in range(len(shots))] + ["evening"]:
            subprocess.run(["magick", f"{TMP}/{n}.jpg", "-quality", "82", f"{OUT}/{SLUG}/{n}.webp"], check=True)


# ---------------------------------------------------------------- lightmaps
def select(objs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]


def fuse(kind):
    """Fusionne les objets d'un même groupe avec un second jeu d'UV unique pour la lumière."""
    objs = [o for o in bpy.data.objects if o.type == "MESH" and o.get("g") == kind]
    for o in objs:
        if o.data.users > 1:
            o.data = o.data.copy()
        for l in list(o.data.uv_layers)[1:]:
            o.data.uv_layers.remove(l)
        o.data.uv_layers[0].name = "UVMap"
    select(objs)
    bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = o.data.name = kind
    lm = o.data.uv_layers.new(name="LM")
    o.data.uv_layers.active = lm
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66 if kind == "arch" else 78), island_margin=.0, scale_to_bounds=False)
    # un rideau est une seule nappe : dépliée d'un bloc, elle garde un éclairage continu d'un pli à l'autre
    for i, slot in enumerate(o.material_slots):
        if kind == "prop" and slot.material and slot.material.name.startswith("curtain"):
            bpy.ops.mesh.select_all(action="DESELECT")
            o.active_material_index = i
            bpy.ops.object.material_slot_select()
            bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=0)
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(rotate=kind == "arch", margin_method="FRACTION", margin=.001 if kind == "prop" else .002, shape_method="CONVEX" if kind == "prop" else "AABB")
    bpy.ops.object.mode_set(mode="OBJECT")
    o.data.uv_layers["UVMap"].active_render = True
    log("fusion", kind, len(o.data.polygons), "faces")
    return o


def heal(a, seen):
    """Remplit les texels vides ou enfouis (sous un tapis, dans un matelas) avec la lumière voisine, sinon ils bavent en noir."""
    ok = seen.astype(np.float32)[..., None]
    levels = [(a * ok, ok)]
    while levels[-1][1].shape[0] > 1:
        c, w = (sum(x[i::2, j::2] for i in (0, 1) for j in (0, 1)) for x in levels[-1])
        levels.append((c / np.maximum(w, 1e-6) * (w > 0), (w > 0).astype(np.float32)))
    up = levels[-1][0]
    for c, w in reversed(levels[:-1]):
        up = np.repeat(np.repeat(up, 2, 0), 2, 1)
        up = np.where(w > 0, c, up)
    return up


def denoise(arr, name):
    """Débruite une image flottante avec OpenImageDenoise via le compositeur."""
    n = arr.shape[0]
    src = bpy.data.images.new("dn", n, n, float_buffer=True)
    src.pixels.foreach_set(arr.astype(np.float32).ravel())
    src.filepath_raw, src.file_format = f"{TMP}/{name}_raw.exr", "OPEN_EXR"
    src.save()
    ds = bpy.data.scenes.new("dn")
    ds.use_nodes = True
    t = ds.node_tree
    t.nodes.clear()
    i, d, c = t.nodes.new("CompositorNodeImage"), t.nodes.new("CompositorNodeDenoise"), t.nodes.new("CompositorNodeComposite")
    i.image = bpy.data.images.load(f"{TMP}/{name}_raw.exr")
    t.links.new(i.outputs[0], d.inputs[0])
    t.links.new(d.outputs[0], c.inputs[0])
    ds.render.resolution_x = ds.render.resolution_y = n
    ds.camera = bpy.data.objects.get("cam") or sc.camera
    ds.render.image_settings.file_format, ds.render.image_settings.color_depth = "OPEN_EXR", "32"
    ds.render.filepath = f"{TMP}/{name}_dn.exr"
    bpy.ops.render.render(write_still=True, scene=ds.name)
    r = bpy.data.images.load(f"{TMP}/{name}_dn.exr")
    out = np.empty(n * n * 4, np.float32)
    r.pixels.foreach_get(out)
    bpy.data.scenes.remove(ds)
    return out.reshape(n, n, 4)


def bake(o, kind, when, size, spp):
    im = bpy.data.images.new(f"{kind}_{when}", size, size, float_buffer=True)
    im.colorspace_settings.name = "Linear Rec.709"
    for m in o.data.materials:
        n = m.node_tree.nodes.get("BAKE") or m.node_tree.nodes.new("ShaderNodeTexImage")
        n.name, n.image = "BAKE", im
        uv = m.node_tree.nodes.get("BAKEUV") or m.node_tree.nodes.new("ShaderNodeUVMap")
        uv.name, uv.uv_map = "BAKEUV", "LM"
        m.node_tree.links.new(uv.outputs[0], n.inputs[0])
        m.node_tree.nodes.active = n
    o.data.uv_layers.active = o.data.uv_layers["LM"]
    select([o])
    cy.samples, cy.use_adaptive_sampling, cy.use_denoising = spp, False, False
    sc.render.bake.margin, sc.render.bake.margin_type = 6, "EXTEND"
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, use_clear=True)
    a = np.empty(size * size * 4, np.float32)
    im.pixels.foreach_get(a)
    raw = a.reshape(size, size, 4)
    seen = raw[..., :3].mean(2) > (.012 if when == "day" else .003)
    # d'abord débruiter, ensuite combler : l'inverse ferait passer les blocs comblés pour du détail
    a = heal(denoise(raw, f"{kind}_{when}")[..., :3], seen)
    enc = np.clip(a / LM_RANGE, 0, 1) ** (1 / 2.2)
    enc += (np.random.default_rng(1).random(enc.shape) - .5) / 255
    q = np_image(f"q_{kind}_{when}", enc, True)
    q.filepath_raw, q.file_format = f"{TMP}/lm_{kind}_{when}.png", "PNG"
    q.save()
    subprocess.run(["magick", f"{TMP}/lm_{kind}_{when}.png", "-quality", "90", "-define", "webp:use-sharp-yuv=1", f"{OUT}/{SLUG}/lm_{kind}_{when}.webp"], check=True)
    log("lightmap", kind, when, "moyenne", round(float(a.mean()), 3))


def bakes():
    test = MODE == "test"
    sc.render.use_persistent_data = False
    size, spp = (512, 8) if test else (2048, 30)
    arch, prop = fuse("arch"), fuse("prop")
    hide = {"glass", "water", "mirror", "bulb", "shade"}
    for o in bpy.data.objects:
        if o.type == "MESH" and o.get("g") == "live":
            o.hide_render = any(m and m.name in hide for m in o.data.materials)
    if not sc.camera:
        c = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        sc.collection.objects.link(c)
        sc.camera = c
    for when, d, ev in (("day", 1, False), ("eve", .02, True)):
        lighting(d, ev)
        bake(arch, "arch", when, size if when == "day" or test else size // 2, spp)
        bake(prop, "prop", when, size, spp)


def export():
    for m in bpy.data.materials:
        if m.use_nodes and m.get("pbr"):
            t = m.node_tree
            t.links.new(t.nodes["Principled BSDF"].outputs[0], t.nodes["Material Output"].inputs[0])
        if m.use_nodes and (n := m.node_tree.nodes.get("BAKE")):
            m.node_tree.nodes.remove(n)
            m.node_tree.nodes.remove(m.node_tree.nodes["BAKEUV"])
    live = {}
    for o in list(bpy.data.objects):
        if o.type == "MESH" and o.get("g") == "live":
            if o.data.users > 1:
                o.data = o.data.copy()
            for l in o.data.uv_layers:
                l.name = "UVMap"
                break
            key = o.data.materials[0].name.split(".")[0]
            live.setdefault(key if key in ("glass", "water", "bulb", "shade") else o.name, []).append(o)
    for key, objs in live.items():
        select(objs)
        if len(objs) > 1:
            bpy.ops.object.join()
        bpy.context.view_layer.objects.active.name = f"live_{key}"
    # les volumes « occ » n'ont servi qu'à bloquer la lumière : ils ne partent pas dans le navigateur
    sel = [o for o in bpy.data.objects if o.type == "MESH" and o.get("g") and o["g"] != "occ"]
    for o in sel:
        o.hide_render = False
        # au-delà de 512 px, une texture d'accessoire ne se voit pas à l'écran
    for m in bpy.data.materials:        # WebP refuse les images à un seul canal : on les passe en RVB
        for n in (m.node_tree.nodes if m.use_nodes else []):
            if n.type == "TEX_IMAGE" and n.image and (n.image.channels == 1 or n.image.depth == 8):
                old = n.image
                w1, h1 = old.size
                a = np.empty(w1 * h1 * old.channels, np.float32)
                old.pixels.foreach_get(a)
                a = a[::old.channels]
                n.image = np_image(old.name + "_rgb", np.repeat(a.reshape(h1, w1, 1), 3, 2), True)
    for im in bpy.data.images:
        if im.size[0] > 1024:
            im.scale(1024, int(1024 * im.size[1] / im.size[0]))
    select(sel)
    bpy.ops.export_scene.gltf(filepath=f"{OUT}/{SLUG}/home.glb", use_selection=True, export_format="GLB", export_image_format="WEBP", export_image_quality=78,
                              export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6, export_draco_position_quantization=14,
                              export_draco_texcoord_quantization=14, export_draco_normal_quantization=10, export_yup=True, export_apply=False, export_animations=False)
    f3 = lambda x, y: [round(PX(x), 3), round(y, 3)]
    data = dict(slug=SLUG, height=H, sky=sky, skyRotation=round(sky_rot, 4), lightmapRange=LM_RANGE, sun=[round(sun_az, 1), sun_alt],
                spawn=dict(at=f3(*spawn[:2]), look=f3(*spawn[2:])),
                rooms=[dict(key=r["key"], rect=[*f3(min(r["rect"][0::2], key=PX), r["rect"][1]), *f3(max(r["rect"][0::2], key=PX), r["rect"][3])], at=f3(*r["view"][:2]), look=f3(*r["view"][2:])) for r in rooms],
                colliders=[[round(v, 2) for v in c] for c in COLLIDERS])
    json.dump(data, open(f"{OUT}/{SLUG}/tour.json", "w"), separators=(",", ":"))
    log("GLB", round(os.path.getsize(f"{OUT}/{SLUG}/home.glb") / 1e6, 1), "Mo")


if MODE in ("test", "photos", "all"):
    photos()
if MODE in ("test", "bake", "all"):
    bakes()
    export()
log("terminé")
