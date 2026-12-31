"""Boîte à outils Blender : matériaux, architecture et mobilier paramétrique.

Convention : mètres, Z vers le haut, la « face avant » d'un meuble regarde -Y quand sa rotation vaut 0.
Chaque objet reçoit une étiquette obj["g"] qui décide de son traitement :
  arch  : murs/sols/plafonds  -> lightmap « arch »
  prop  : mobilier            -> lightmap « prop »
  occ   : volumes invisibles qui bloquent seulement la lumière
  live  : verre, eau, feuilles, ampoules, miroirs -> éclairés en direct dans le navigateur
"""
import math
import os
import random
import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

CACHE = os.path.expanduser(os.environ.get("STUDIO_CACHE", "~/.cache/appart3d-studio"))
ASSETS = f"{CACHE}/assets"
MIRROR = [0.0]          # largeur du plan quand il est construit en miroir, sinon 0
COLLIDERS = []          # rectangles [x0,y0,x1,y1] infranchissables
LAMPS = []              # points lumineux du mode « soir » : (x, y, z, watts)
MATS = {}
OPEN_AIR = [False]     # vrai pour une villa dont on voit l'extérieur


def PX(x):
    return MIRROR[0] - x if MIRROR[0] else x


def reset(mirror=0.0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MIRROR[0] = mirror
    for store in (COLLIDERS, LAMPS):
        store.clear()
    MATS.clear()
    random.seed(7)


# ------------------------------------------------------------------ matériaux
def lin(c):
    return tuple(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c)


def hexc(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def np_image(name, arr, noncolor=False):
    """Crée une image Blender depuis un tableau (h, w, 3) en valeurs sRGB 0..1."""
    h, w = arr.shape[:2]
    img = bpy.data.images.new(name, w, h)
    if noncolor:
        img.colorspace_settings.name = "Non-Color"
    img.pixels.foreach_set(np.dstack([np.clip(arr, 0, 1), np.ones((h, w))]).astype(np.float32).ravel())
    img.pack()
    return img


def tinted(path, target, contrast):
    """Recolore une texture : on garde son grain, on impose sa couleur moyenne."""
    src = bpy.data.images.load(path)
    w, h = src.size
    a = np.empty(w * h * 4, np.float32)
    src.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)[..., :3]
    bpy.data.images.remove(src)
    a = a / np.maximum(a.mean((0, 1)), .02)
    return np_image("tint", np.array(hexc(target)) * np.maximum(a, 0) ** contrast)


def mat(name, tex=None, color=None, scale=1.0, rough=.6, metal=0.0, contrast=1.0, bump=1.0, alpha=1.0, emit=0.0,
        image=None, rough_tex=True):
    """Matériau PBR. `scale` = taille en mètres couverte par une répétition de la texture."""
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Alpha"].default_value = alpha
    if color:
        b.inputs["Base Color"].default_value = (*lin(hexc(color)), 1)
    if emit:
        b.inputs["Emission Color"].default_value = (*lin(hexc(color)), 1)
        b.inputs["Emission Strength"].default_value = emit

    def node(img):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = img
        return n
    if image:
        nt.links.new(node(image).outputs[0], b.inputs["Base Color"])
    if tex:
        d = f"{ASSETS}/textures/{tex}"
        img = tinted(f"{d}/diff.jpg", color, contrast) if color else bpy.data.images.load(f"{d}/diff.jpg")
        nt.links.new(node(img).outputs[0], b.inputs["Base Color"])
        nor = bpy.data.images.load(f"{d}/nor.jpg")
        nor.colorspace_settings.name = "Non-Color"
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = bump
        nt.links.new(node(nor).outputs[0], nm.inputs["Color"])
        nt.links.new(nm.outputs[0], b.inputs["Normal"])
        if rough_tex:
            r = bpy.data.images.load(f"{d}/rough.jpg")
            r.colorspace_settings.name = "Non-Color"
            sep = nt.nodes.new("ShaderNodeSeparateColor")
            nt.links.new(node(r).outputs[0], sep.inputs[0])
            nt.links.new(sep.outputs["Green"], b.inputs["Roughness"])
    m["scale"] = scale
    MATS[name] = m
    return m


def fbm(n, seed, base=3, octaves=6):
    """Bruit fractal périodique (se répète sans couture)."""
    rng = np.random.default_rng(seed)
    out = np.zeros((n, n))
    y, x = np.mgrid[0:n, 0:n] / n
    for o in range(octaves):
        f = base * 2 ** o
        g = rng.random((f, f))
        xi, yi = x * f, y * f
        x0, y0 = xi.astype(int) % f, yi.astype(int) % f
        tx, ty = xi % 1, yi % 1
        tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
        x1, y1 = (x0 + 1) % f, (y0 + 1) % f
        out += ((g[y0, x0] * (1 - tx) + g[y0, x1] * tx) * (1 - ty) + (g[y1, x0] * (1 - tx) + g[y1, x1] * tx) * ty) / 2 ** o
    return out / 2


def marble(name, base, vein, scale=1.6, rough=.16, seed=3):
    if name in MATS:
        return MATS[name]
    n = 1024
    a, b = fbm(n, seed), fbm(n, seed + 1, 2)
    v = np.exp(-np.abs(a - .5 + (b - .5) * .5) * 42) * np.clip(fbm(n, seed + 2, 2) * 2.4 - .75, 0, 1)
    fine = np.exp(-np.abs(b - .47) * 90) * .3
    cloud = (fbm(n, seed + 5, 2)[..., None] - .5) * .05
    t = np.clip(v * .75 + fine, 0, 1)[..., None]
    return mat(name, image=np_image(name, np.array(hexc(base)) * (1 - t) + np.array(hexc(vein)) * t + cloud), rough=rough, scale=scale)


def art(name, bg, shapes, seed=1):
    """Tableau abstrait original : grands aplats organiques et grain de papier."""
    if name in MATS:
        return MATS[name]
    n = 512
    y, x = np.mgrid[0:n, 0:n] / n
    img = np.ones((n, n, 3)) * np.array(hexc(bg))
    w = (fbm(n, seed, 2) - .5) * .22
    for (cx, cy, rx, ry, col) in shapes:
        d = ((x - cx + w) / rx) ** 2 + ((y - cy + w) / ry) ** 2
        k = np.clip((1 - d) * 22, 0, 1)[..., None]
        img = img * (1 - k) + np.array(hexc(col)) * k
    return mat(name, image=np_image(name, img + (np.random.default_rng(2).random((n, n, 1)) - .5) * .04), rough=.8, scale=0)


def glass(name="glass", color="#eef6f5", alpha=.12):
    """Verre fin : transparent pour les ombres, reflets en incidence rasante (rendus Cycles)."""
    if name in MATS:
        return MATS[name]
    m = mat(name, color=color, rough=.02, alpha=alpha)
    nt = m.node_tree
    out = nt.nodes["Material Output"]
    mix, tr, gl, fr = (nt.nodes.new(f"ShaderNode{t}") for t in ("MixShader", "BsdfTransparent", "BsdfGlossy", "LayerWeight"))
    gl.inputs["Roughness"].default_value = .02
    fr.inputs["Blend"].default_value = .12
    tr.inputs["Color"].default_value = (*lin(hexc(color)), 1)
    nt.links.new(fr.outputs["Fresnel"], mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(gl.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    m["pbr"] = 1
    return m


# ------------------------------------------------------------------ géométrie
def obj(name, bm, m, g="prop", smooth=False, uv=True):
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    if uv:
        box_uv(bm, m.get("scale", 1) if m else 1)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    if m:
        me.materials.append(m)
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    o["g"] = g
    return o


def box_uv(bm, scale):
    """Projection cubique à l'échelle réelle ; scale=0 étire l'image sur la face entière."""
    lay = bm.loops.layers.uv.verify()
    if not scale:
        for f in bm.faces:
            ax = max(range(3), key=lambda i: abs(f.normal[i]))
            i, j = [(1, 2), (0, 2), (0, 1)][ax]
            lo = [min(v.co[k] for v in f.verts) for k in (i, j)]
            hi = [max(v.co[k] for v in f.verts) for k in (i, j)]
            for l in f.loops:
                l[lay].uv = ((l.vert.co[i] - lo[0]) / max(hi[0] - lo[0], 1e-5), (l.vert.co[j] - lo[1]) / max(hi[1] - lo[1], 1e-5))
        return
    for f in bm.faces:
        ax = max(range(3), key=lambda i: abs(f.normal[i]))
        i, j = [(1, 2), (0, 2), (0, 1)][ax]
        for l in f.loops:
            l[lay].uv = (l.vert.co[i] / scale, l.vert.co[j] / scale)


def box(name, size, at, m, g="prop", bevel=.004, seg=2):
    """Boîte posée : `at` = centre en x,y et BAS en z."""
    bm = bmesh.new()
    if name == "glass":      # une vitre = un seul plan : pas de réflexions internes, moitié moins de triangles
        ax = 0 if size[0] > size[1] else 1
        hw, hh = max(size[0], size[1]) / 2, size[2] / 2
        pts = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]
        bm.faces.new([bm.verts.new((at[0] + (u if ax == 0 else 0), at[1] + (u if ax else 0), at[2] + hh + v)) for u, v in pts])
        return obj(name, bm, m, g)
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    b = min(bevel, min(size) * .45)
    if b > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=b, segments=seg, profile=.5, affect="EDGES")
    bmesh.ops.translate(bm, vec=(at[0], at[1], at[2] + size[2] / 2), verts=bm.verts)
    o = obj(name, bm, m, g)
    if b > 0:
        smooth_by_angle(o)
    return o


def smooth_by_angle(o, angle=math.radians(40)):
    me = o.data
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    bm = bmesh.new()
    bm.from_mesh(me)
    for e in bm.edges:
        e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(0) < angle
    bm.to_mesh(me)
    bm.free()


def cyl(name, r, h, at, m, g="prop", r2=None, seg=28, axis="z", smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
    if axis != "z":
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi / 2, 3, "Y" if axis == "x" else "X"), verts=bm.verts)
        bmesh.ops.translate(bm, vec=at, verts=bm.verts)
    else:
        bmesh.ops.translate(bm, vec=(at[0], at[1], at[2] + h / 2), verts=bm.verts)
    o = obj(name, bm, m, g)
    if smooth:
        smooth_by_angle(o)
    return o


def soft(name, size, at, m, r=.06, puff=.03, cuts=14, wrinkle=0.0, seed=0, g="prop"):
    """Coussin : boîte arrondie, bombée et légèrement froissée."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    h = Vector(size) / 2
    r = min(r, min(h) * .98)
    inner = Vector((h.x - r, h.y - r, h.z - r))
    for v in bm.verts:
        u = v.co.copy()
        p = Vector((u.x * h.x, u.y * h.y, u.z * h.z))
        q = Vector([max(-inner[i], min(inner[i], p[i])) for i in range(3)])
        d = p - q
        if d.length > 1e-6:
            p = q + d.normalized() * r
        k = puff * (1 - u.x ** 2) * (1 - u.y ** 2)
        p.z += k * (1 if u.z > 0 else -.15) * abs(u.z)
        p.y += puff * .5 * (1 - u.x ** 2) * (1 - u.z ** 2) * u.y * abs(u.y)
        if wrinkle:
            n = noise.fractal(Vector((p.x * 5 + seed, p.y * 5, p.z * 5)), 1.0, 2.0, 4)
            p += d.normalized() * n * wrinkle if d.length > 1e-6 else Vector((0, 0, n * wrinkle))
        v.co = p + Vector(at) + Vector((0, 0, h.z))
    o = obj(name, bm, m, g, smooth=True)
    return o


def pillow(name, w, h, t, m, seed=0):
    """Oreiller dressé (épaisseur selon Y), coins pincés."""
    n = 16
    bm = bmesh.new()
    rows = {}
    for s in (1, -1):
        for i in range(n + 1):
            for j in range(n + 1):
                u, v = i / n * 2 - 1, j / n * 2 - 1
                e = max(0, (1 - u ** 4) * (1 - v ** 4))
                edge = i in (0, n) or j in (0, n)
                if edge and s == -1:
                    rows[s, i, j] = rows[1, i, j]
                    continue
                pin = 1 - .07 * (u * u * v * v) + .0 * e
                wr = noise.noise(Vector((u * 2.5 + seed, v * 2.5, s))) * .012 * e
                rows[s, i, j] = bm.verts.new((u * w / 2 * pin * (1 - .05 * (1 - v * v) * abs(u)), -s * (t / 2 * e ** .55 + wr), v * h / 2 * pin + h / 2))
        for i in range(n):
            for j in range(n):
                q = [rows[s, i, j], rows[s, i + 1, j], rows[s, i + 1, j + 1], rows[s, i, j + 1]]
                bm.faces.new(q if s == 1 else q[::-1])
    return obj(name, bm, m, smooth=True)


def lathe(name, profile, m, at=(0, 0, 0), seg=40, squash=1.0, g="prop"):
    bm = bmesh.new()
    rings = [[bm.verts.new((r * math.cos(a) + at[0], r * math.sin(a) * squash + at[1], z + at[2]))
              for a in (2 * math.pi * k / seg for k in range(seg))] for r, z in profile]
    for a, b in zip(rings, rings[1:]):
        for k in range(seg):
            bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
    if profile[0][0] > .001:
        bm.faces.new(rings[0][::-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = obj(name, bm, m, g)
    smooth_by_angle(o, math.radians(50))
    return o


def tube(name, pts, r, m, g="prop", seg=12):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = r, seg // 4, True
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    for p, c in zip(sp.bezier_points, pts):
        p.co, p.handle_left_type, p.handle_right_type = c, "AUTO", "AUTO"
    tmp = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(tmp)
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tmp)
    bm = bmesh.new()
    bm.from_mesh(me)
    me.materials.clear()
    return obj(name, bm, m, g, smooth=True)


def place(parts, x, y, z=0, r=0, collide=True, name=None):
    """Pose un groupe de pièces dans le plan (avec miroir éventuel) et enregistre sa collision."""
    parts = [p for p in (parts if isinstance(parts, (list, tuple)) else [parts]) if p]
    bpy.context.view_layer.update()
    M = Matrix.Translation((PX(x), y, z)) @ Matrix.Rotation(math.radians(-r if MIRROR[0] else r), 4, "Z")
    for p in parts:
        p.matrix_world = M @ p.matrix_world
    bpy.context.view_layer.update()
    if collide:
        pts = [p.matrix_world @ Vector(c) for p in parts for c in p.bound_box]
        COLLIDERS.append([round(f(getattr(q, a) for q in pts), 3) for f, a in ((min, "x"), (min, "y"), (max, "x"), (max, "y"))])
    return parts


def model(name, x, y, z=0, r=0, scale=1.0, collide=True, live=None, only=None):
    """Importe un modèle Poly Haven et le pose dans la scène."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f"{ASSETS}/models/{name}/{name}.gltf")
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == "MESH"]
    bpy.context.view_layer.update()
    if only is not None:
        meshes = [meshes[i] for i in only]
        c = sum((o.matrix_world.translation for o in meshes), Vector()) / len(meshes)
        for o in meshes:
            o.matrix_world.translation -= Vector((c.x, c.y, 0))
    for o in new:           # certains modèles sont animés (portes) : la pose de l'animation écraserait la nôtre
        o.animation_data_clear()
    for o in meshes:
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = Matrix.Scale(scale, 4) @ mw
        leafy = any(k in (s.material.name if s.material else "") for s in o.material_slots for k in ("lea", "plant_04", "fern", "shrub", "anthurium"))
        o["g"] = "live" if (leafy if live is None else live) else "prop"
    for o in new:
        if o not in meshes:
            bpy.data.objects.remove(o)
    return place(meshes, x, y, z, r, collide)


# ------------------------------------------------------------------ architecture
def slab(name, x0, y0, x1, y1, z, t, m, g="arch", keep=0):
    """Dalle horizontale ; keep=1 ne garde que le dessus, keep=-1 que le dessous (économise la lightmap)."""
    a, b = sorted((PX(x0), PX(x1)))
    if keep:
        zz = z + t if keep > 0 else z
        bm = bmesh.new()
        c = [bm.verts.new(v) for v in ((a, y0, zz), (b, y0, zz), (b, y1, zz), (a, y1, zz))]
        bm.faces.new(c if keep > 0 else c[::-1])
        return obj(name, bm, m, g)
    return box(name, (b - a, y1 - y0, t), ((a + b) / 2, (y0 + y1) / 2, z), m, g, bevel=0)


def wall(x1, y1, x2, y2, h, t, ml, mr, ops=(), frame=None, z0=0.0, solid=True):
    """Mur droit avec ouvertures.

    ml/mr : matériau à gauche/à droite quand on marche de (x1,y1) vers (x2,y2).
    ops   : (position, largeur, allège, linteau, type) avec type = win | slide | door | open
    """
    if MIRROR[0]:
        x1, x2, ml, mr = PX(x1), PX(x2), mr, ml
    A, B = Vector((x1, y1, 0)), Vector((x2, y2, 0))
    L = (B - A).length
    d = (B - A) / L
    n = Vector((-d.y, d.x, 0))
    us = sorted({0, L, *(o[0] for o in ops), *(o[0] + o[1] for o in ops)})
    zs = sorted({z0, h, *(o[2] for o in ops if o[2] > z0), *(o[3] for o in ops)})
    solid_cell = lambda u, z: not any(o[0] < u < o[0] + o[1] and o[2] < z < o[3] for o in ops)
    grid = {(i, k): solid_cell((us[i] + us[i + 1]) / 2, (zs[k] + zs[k + 1]) / 2) for i in range(len(us) - 1) for k in range(len(zs) - 1)}
    P = lambda u, z, s: A + d * u + n * (s * t / 2) + Vector((0, 0, z))
    for side, m in ((1, ml), (-1, mr)):
        bm = bmesh.new()

        def quad(*c):
            bm.faces.new([bm.verts.new(p) for p in c])
        for (i, k), s in grid.items():
            if not s:
                continue
            u0, u1, a, b = us[i], us[i + 1], zs[k], zs[k + 1]
            q = [P(u0, a, side), P(u1, a, side), P(u1, b, side), P(u0, b, side)]
            quad(*(q[::-1] if side == 1 else q))
            # tranches visibles : chaque côté du mur en fournit la moitié
            C = lambda u, z: P(u, z, 0)
            for (di, dk, e) in ((-1, 0, (u0, a, u0, b)), (1, 0, (u1, b, u1, a)), (0, -1, (u1, a, u0, a)), (0, 1, (u0, b, u1, b))):
                nb = grid.get((i + di, k + dk))
                if nb or (nb is None and dk):
                    continue
                q = [P(e[0], e[1], side), P(e[2], e[3], side), C(e[2], e[3]), C(e[0], e[1])]
                quad(*(q if side == 1 else q[::-1]))
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        bmesh.ops.dissolve_limit(bm, angle_limit=.01, verts=bm.verts, edges=bm.edges)
        obj("wall", bm, m, "occ" if m.name == "facade" and not OPEN_AIR[0] and (y1 or y2) else "arch")
        if m.get("skirt") and z0 == 0:
            cuts = [0, *(v for o in sorted(ops) if o[2] < .1 for v in (o[0], o[0] + o[1])), L]
            for s0, s1 in zip(cuts[::2], cuts[1::2]):
                if s1 - s0 > .06:
                    k = box("skirt", (s1 - s0, .014, .09), ((s0 + s1) / 2, side * (t / 2 + .007), 0), MATS["skirt"], "arch", bevel=0)
                    _orient([k], A, d)
    if solid:
        for i in range(len(us) - 1):
            mid = (us[i] + us[i + 1]) / 2
            hit = [o for o in ops if o[0] < mid < o[0] + o[1]]
            if not hit or hit[0][2] > .15:
                _col(A + d * us[i], A + d * us[i + 1], t)
    for o in ops:
        if o[4] in ("win", "slide"):
            window(A + d * o[0], d, n, o[1], o[2], o[3], frame, o[4] == "slide")
        elif o[4] == "door":
            leaf(A + d * o[0], d, n, o[1], o[3], t)
            _col(A + d * o[0], A + d * (o[0] + o[1]), t)


def _col(a, b, t):
    COLLIDERS.append([round(min(a.x, b.x) - t / 2, 3), round(min(a.y, b.y) - t / 2, 3), round(max(a.x, b.x) + t / 2, 3), round(max(a.y, b.y) + t / 2, 3)])


def _orient(parts, origin, d):
    M = Matrix.Translation(origin) @ Matrix.Rotation(math.atan2(d.y, d.x), 4, "Z")
    for p in parts:
        p.matrix_world = M @ p.matrix_world


def window(origin, d, n, w, sill, head, frame, slide):
    f = frame or MATS["frame"]
    gl = glass()
    k = max(1, round(w / 1.35))
    pw = w / k
    parts, H = [], head - sill
    parts += [box("fr", (w, .07, .05), (w / 2, 0, head - .05), f), box("fr", (w, .07, .03 if slide else .05), (w / 2, 0, sill), f)]
    parts += [box("fr", (.05, .07, H), (x, 0, sill), f) for x in (.025, w - .025)]
    for i in range(k):
        # panneau coulissant ouvert : le premier vantail est rangé derrière le deuxième
        opened = slide and i == 0 and k > 1
        x0, dy = (pw if opened else i * pw), (.05 if opened else 0)
        parts += [box("fr", (.04, .04, H), (x, dy, sill), f) for x in (x0 + .02, x0 + pw - .02)]
        pane = box("glass", (pw - .08, .012, H - .08), (x0 + pw / 2, dy, sill + .04), gl, "live", bevel=0)
        parts.append(pane)
        if not opened and slide:
            _col(origin + d * (i * pw), origin + d * ((i + 1) * pw), .1)
    _orient(parts, origin, d)


def leaf(origin, d, n, w, h, t):
    wood, steel = MATS["door"], MATS["steel"]
    p = [box("leaf", (w - .1, .05, h - .05), (w / 2, 0, 0), wood), box("fr", (w, t + .02, .05), (w / 2, 0, h - .05), wood)]
    p += [box("fr", (.05, t + .02, h), (x, 0, 0), wood) for x in (.025, w - .025)]
    for s in (-1, 1):
        p += [cyl("hd", .011, .13, (w - .2, s * .07, 1.02), steel, axis="x"), cyl("hd", .022, .02, (w - .14, s * .035, 1.02), steel, axis="y")]
    _orient(p, origin, d)


def curtain(x0, x1, y, h, m, r=0, folds=None):
    """Rideau plissé suspendu entre x0 et x1."""
    w = abs(x1 - x0)
    k = folds or max(4, int(w / .11))
    bm = bmesh.new()
    nx, nz = k * 8, 10
    vs = [[bm.verts.new(((i / nx - .5) * w, math.sin(i / nx * k * 2 * math.pi) * (.028 + .018 * (1 - j / nz)) + .006 * math.sin(i * 1.7 + j), .015 + (h - .03) * j / nz))
           for j in range(nz + 1)] for i in range(nx + 1)]
    for i in range(nx):
        for j in range(nz):
            bm.faces.new((vs[i][j], vs[i][j + 1], vs[i + 1][j + 1], vs[i + 1][j]))     # face tournée vers la pièce : c'est elle qui est éclairée
    return place(obj("curtain", bm, m, smooth=True), (x0 + x1) / 2, y, 0, r, collide=False)


# ------------------------------------------------------------------ mobilier paramétrique
def sofa(x, y, r, w, fabric, legs, cushions=None, chaise=0):
    """Canapé bas contemporain ; `chaise` ajoute une méridienne du côté indiqué (+1 / -1)."""
    d, arm, seat = .98, .2, max(2, round((w - .4) / .85))
    iw = (w - 2 * arm) / seat
    p = [soft("sofa", (w - .04, d - .04, .2), (0, 0, .1), fabric, .035, 0, 10)]
    p += [soft("sofa", (arm, d, .5), (s * (w - arm) / 2, 0, .1), fabric, .06, .01, 10) for s in (-1, 1)]
    p.append(soft("sofa", (w - 2 * arm + .02, .24, .62), (0, d / 2 - .12, .1), fabric, .07, 0, 10))
    for i in range(seat):
        cx = -w / 2 + arm + iw * (i + .5)
        long = chaise and i == (seat - 1 if chaise > 0 else 0)
        dd = .74 + (.72 if long else 0)
        p.append(soft("sofa", (iw - .012, dd, .19), (cx, d / 2 - .24 - dd / 2, .29), fabric, .06, .035, 14, .004, i))
        if long:
            p.append(soft("sofa", (iw + arm - .02, .76, .2), (cx + arm / 2 * chaise, -d / 2 - .33, .1), fabric, .035, 0, 10))
        b = soft("sofa", (iw - .02, .2, .46), (cx, d / 2 - .33, .46), fabric, .08, .05, 14, .006, i + 9)
        b.matrix_world = Matrix.Translation((0, .0, 0)) @ b.matrix_world
        p.append(b)
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.append(cyl("leg", .018, .1, (sx * (w / 2 - .12), sy * (d / 2 - .1), 0), legs))
    for i, m in enumerate(cushions or []):
        c = pillow("cushion", .48, .46, .17, m, i)
        side = -1 if i % 2 == 0 else 1
        c.matrix_world = Matrix.Translation((side * (w / 2 - arm - .27 - .3 * (i // 2)), d / 2 - .52 - .06 * (i // 2), .5)) @ Matrix.Rotation(math.radians(side * 14), 4, "Z") @ Matrix.Rotation(math.radians(-16), 4, "X")
        p.append(c)
    return place(p, x, y, 0, r)


def bed(x, y, r, w, frame, sheet, duvet, throw, headm, side=True, lamp=True):
    """Lit double fait : la tête est côté +Y local."""
    L = 2.05
    p = [box("bed", (w + .1, L + .06, .22), (0, 0, .08), frame, bevel=.02), box("bed", (w - .2, L - .2, .08), (0, 0, 0), MATS["dark"])]
    p += [soft("head", ((w + .5) / 4 - .008, .11, .82), (-(w + .5) / 2 + (w + .5) / 4 * (i + .5), L / 2 + .09, .22), headm, .045, .02, 10) for i in range(4)]
    p.append(soft("matt", (w, L, .24), (0, 0, .28), sheet, .06, .01, 10))
    # couette : boîte souple plus large que le matelas, plis fractals
    dv = soft("duvet", (w + .14, L * .7, .30), (0, -L * .165, .27), duvet, .075, .035, 40, .012, 4)
    p.append(dv)
    p.append(soft("fold", (w + .15, .34, .12), (0, L * .17, .50), sheet, .05, .02, 26, .012, 8))
    p.append(soft("throw", (w + .2, .56, .335), (0, -L * .3, .27), throw, .085, .045, 34, .006, 12))
    for i, (sx, rot, sz, mm, dy) in enumerate(((-1, -24, .5, sheet, 0), (1, -24, .5, sheet, 0), (-1, -30, .44, duvet, -.19), (1, -30, .44, duvet, -.19), (0, -34, .36, throw, -.36))):
        q = pillow("pillow", .68 if i < 2 else (.6 if i < 4 else .56), sz, .2, mm, i)
        q.matrix_world = Matrix.Translation((sx * w * .245, L / 2 - .17 + dy, .515)) @ Matrix.Rotation(math.radians(rot), 4, "X")
        p.append(q)
    place(p, x, y, 0, r)
    if side:
        a = math.radians(r)
        for s in (-1, 1):
            ox, oy = s * (w / 2 + .36), L / 2 - .15
            X, Y = x + ox * math.cos(a) - oy * math.sin(a), y + ox * math.sin(a) + oy * math.cos(a)
            place([box("night", (.46, .4, .34), (0, 0, .14), frame, bevel=.008), box("night", (.42, .012, .13), (0, -.2, .31), frame, bevel=.003),
                   box("night", (.36, .3, .14), (0, 0, 0), MATS["dark"])], X, Y, 0, r)
            if lamp:
                table_lamp(X, Y, .48)


def table_lamp(x, y, z):
    base = lathe("lamp", [(.0, 0), (.055, 0), (.075, .05), (.06, .13), (.02, .19), (.012, .24), (.012, .3)], MATS["ceramic"])
    shade = lathe("shade", [(.13, .24), (.095, .43), (.093, .43), (.128, .24)], MATS["shade"], g="live")
    place([base, shade], x, y, z, 0, collide=False)
    LAMPS.append((PX(x), y, z + .34, 9))


def floor_lamp(x, y, r=0):
    p = [cyl("fl", .14, .02, (0, 0, 0), MATS["black"]), tube("fl", [(0, 0, .02), (0, .02, .9), (0, -.02, 1.5), (0, -.22, 1.68), (0, -.42, 1.58)], .009, MATS["black"])]
    p.append(lathe("shade", [(.02, 1.6), (.09, 1.58), (.17, 1.44), (.165, 1.44), (.085, 1.57)], MATS["black"], (0, -.44, 0)))
    p.append(lathe("bulb", [(0, 1.45), (.035, 1.47), (.04, 1.51), (0, 1.55)], MATS["bulb"], (0, -.44, 0), seg=16, g="live"))
    place(p, x, y, 0, r, collide=False)
    a = math.radians(r)
    LAMPS.append((PX(x + .44 * math.sin(a)), y - .44 * math.cos(a), 1.40, 26))


def pendant(x, y, ceil, drop, kind="dome", m=None):
    m = m or MATS["black"]
    z = ceil - drop
    p = [cyl("cord", .003, drop - .1, (0, 0, z + .1), MATS["black"], seg=8), cyl("rose", .045, .025, (0, 0, ceil - .025), m)]
    if kind == "dome":
        p.append(lathe("dome", [(.0, .16), (.03, .155), (.1, .12), (.16, .04), (.17, 0), (.165, 0), (.095, .112), (0, .15)], m, (0, 0, z)))
        p.append(lathe("bulb", [(0, .02), (.035, .035), (.038, .07), (0, .11)], MATS["bulb"], (0, 0, z), seg=16, g="live"))
        zl = z - .03
    elif kind == "globe":
        p.append(lathe("bulb", [(.13 * math.sin(a), .13 - .13 * math.cos(a)) for a in np.linspace(0, math.pi, 16)], MATS["bulb"], (0, 0, z - .1), g="live"))
        zl = z - .16
    else:  # panier tressé
        prof = [(.05, .3), (.17, .27), (.26, .16), (.27, .05), (.24, 0)]
        p.append(lathe("rattan", prof, MATS["rattan"], (0, 0, z - .05)))
        p.append(lathe("bulb", [(0, .04), (.04, .06), (.045, .1), (0, .15)], MATS["bulb"], (0, 0, z - .02), seg=16, g="live"))
        zl = z - .08
    place(p, x, y, 0, 0, collide=False)
    LAMPS.append((PX(x), y, zl, 30))


def downlights(pts, ceil, w=16):
    for x, y in pts:
        place([cyl("dl", .048, .006, (0, 0, ceil - .006), MATS["white"]), cyl("bulb", .034, .008, (0, 0, ceil - .009), MATS["bulb"], "live")], x, y, 0, 0, collide=False)
        LAMPS.append((PX(x), y, ceil - .04, w))


def rug(x, y, w, d, m, r=0):
    return place(soft("rug", (w, d, .018), (0, 0, .001), m, .008, 0, 8), x, y, 0, r, collide=False)


def tv(x, y, r, w=1.45, z=.95, collide=False):
    h = w * .565
    return place([box("tv", (w, .035, h), (0, 0, z), MATS["black"], bevel=.006), box("screen", (w - .02, .002, h - .02), (0, -.0185, z + .01), MATS["screen"], bevel=0)], x, y, 0, r, collide)


def painting(x, y, z, r, w, h, m):
    """Cadre mural : le dos touche le mur, l'image regarde -Y local."""
    f = MATS["door"]
    p = [box("art", (w, .012, h), (0, 0, z), m, bevel=0)]
    p += [box("frm", (w + .04, .03, .02), (0, 0, z + k), f, bevel=.002) for k in (-.02, h)] + [box("frm", (.02, .03, h), (s * (w / 2 + .01), 0, z), f, bevel=.002) for s in (-1, 1)]
    return place(p, x, y, 0, r, collide=False)


def table(x, y, r, w, d, top, legs, h=.75, round_=False):
    p = [cyl("table", w / 2, .035, (0, 0, h - .035), top, seg=56) if round_ else box("table", (w, d, .035), (0, 0, h - .035), top, bevel=.01)]
    if round_:
        p += [cyl("table", .05, h - .06, (0, 0, .02), legs), cyl("table", .3, .02, (0, 0, 0), legs, seg=48)]
    else:
        for sx in (-1, 1):
            p += [box("leg", (.05, d - .16, .05), (sx * (w / 2 - .25), 0, h - .085), legs)]
            p += [box("leg", (.05, .05, h - .035), (sx * (w / 2 - .25), sy * (d / 2 - .1), 0), legs) for sy in (-1, 1)]
    return place(p, x, y, 0, r)


def chair(x, y, r, wood, fabric):
    """Chaise de salle à manger : assise bouclée, dossier cintré."""
    p = [soft("chair", (.47, .46, .08), (0, 0, .41), fabric, .035, .012, 10)]
    bm = bmesh.new()
    n, m_ = 18, 6
    for s, off in ((1, 0), (-1, .04)):
        vs = [[bm.verts.new((math.sin(a) * (.255 + off), math.cos(a) * (.23 + off) - .0, .6 + .2 * j / m_ + (.02 * math.cos(a * 1.3)))) for j in range(m_ + 1)] for a in np.linspace(-1.75, 1.75, n + 1)]
        for i in range(n):
            for j in range(m_):
                q = (vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1])
                bm.faces.new(q if s == 1 else q[::-1])
        if s == 1:
            first = vs
    for j in range(m_):
        for i, flip in ((0, 1), (n, 0)):
            q = (first[i][j], first[i][j + 1], vs[i][j + 1], vs[i][j])
            bm.faces.new(q if flip else q[::-1])
    for i in range(n):
        for j, flip in ((0, 0), (m_, 1)):
            q = (first[i][j], first[i + 1][j], vs[i + 1][j], vs[i][j])
            bm.faces.new(q[::-1] if flip == 0 else q)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    p.append(obj("chair", bm, fabric, smooth=True))
    for sx in (-1, 1):
        p += [tube("leg", [(sx * .19, -.18, .42), (sx * .215, -.205, 0)], .014, wood), tube("leg", [(sx * .23, .12, .66), (sx * .2, .19, .42), (sx * .225, .23, 0)], .014, wood)]
    return place(p, x, y, 0, r)


def stool(x, y, r, wood, fabric, h=.66):
    p = [soft("stool", (.4, .38, .07), (0, 0, h - .05), fabric, .03, .01, 10), soft("stool", (.4, .05, .2), (0, .18, h + .06), fabric, .024, 0, 8)]
    p += [tube("leg", [(sx * .15, sy * .14, h - .03), (sx * .2, sy * .19, 0)], .012, wood) for sx in (-1, 1) for sy in (-1, 1)]
    p += [tube("leg", [(sx * .185, -.175, .22), (sx * .185, .175, .22)], .008, wood) for sx in (-1, 1)] + [tube("leg", [(-.185, -.175, .22), (.185, -.175, .22)], .008, wood)]
    return place(p, x, y, 0, r)


def faucet(at, m, h=.3, reach=.2):
    x, y, z = at
    return [tube("tap", [(x, y, z), (x, y, z + h * .8), (x, y - reach * .5, z + h), (x, y - reach, z + h * .78)], .011, m), cyl("tap", .022, .02, (x, y, z), m), cyl("tap", .007, .07, (x + .05, y, z + .06), m, axis="x")]


def kitchen(x, y, r, w, front, top, splash, upper=True):
    """Linéaire de cuisine adossé au mur (y = mur, profondeur vers -Y local) avec frigo, four, plaque, évier."""
    d, p = .62, []
    fr = .74
    # colonne réfrigérateur encastré à gauche
    p += [box("k", (fr, d, 2.3), (-w / 2 + fr / 2, -d / 2, 0), front), box("k", (fr - .012, .02, 1.42), (-w / 2 + fr / 2, -d - .01, .82), front, bevel=.003), box("k", (fr - .012, .02, .7), (-w / 2 + fr / 2, -d - .01, .1), front, bevel=.003)]
    p += [box("h", (.012, .02, .6), (-w / 2 + fr - .06, -d - .04, 1.0), MATS["steel"]), box("h", (.012, .02, .3), (-w / 2 + fr - .06, -d - .04, .45), MATS["steel"])]
    bw, x0 = w - fr, -w / 2 + fr
    p += [box("k", (bw, d - .04, .78), (x0 + bw / 2, -d / 2 + .02, .1), front, bevel=0), box("k", (bw, d - .1, .1), (x0 + bw / 2, -d / 2 + .05, 0), MATS["dark"], bevel=0)]
    n = max(3, round(bw / .6))
    cw = bw / n
    oven = n // 2
    for i in range(n):
        cx = x0 + cw * (i + .5)
        if i == oven:
            p += [box("oven", (cw - .006, .022, .6), (cx, -d + .01, .27), MATS["screen"], bevel=.004), cyl("h", .008, cw - .12, (cx, -d - .035, .8), MATS["steel"], axis="x"), box("k", (cw - .006, .02, .15), (cx, -d + .01, .11), front, bevel=.003)]
        elif i % 2:
            p += [box("k", (cw - .006, .02, .376), (cx, -d + .01, z), front, bevel=.003) for z in (.112, .494)]
        else:
            p.append(box("k", (cw - .006, .02, .758), (cx, -d + .01, .112), front, bevel=.003))
    p.append(box("top", (bw, d + .02, .03), (x0 + bw / 2, -d / 2 - .01, .88), top, bevel=.003))
    p.append(box("splash", (bw, .012, .56 if upper else .3), (x0 + bw / 2, -.006, .91), splash, bevel=0))
    ox = x0 + cw * (oven + .5)
    p.append(box("hob", (.58, .5, .006), (ox, -d / 2, .91), MATS["screen"], bevel=.002))
    sx = x0 + bw * (.8 if oven < n * .6 else .2)
    p += [box("sink", (.52, .4, .004), (sx, -d / 2 + .0, .9095), MATS["steel"], bevel=0), box("sink", (.48, .36, .003), (sx, -d / 2, .9115), MATS["black"], bevel=.001)] + faucet((sx, -.1, .91), MATS["steel"])
    if upper:
        p.append(box("k", (bw, .35, .8), (x0 + bw / 2, -.175, 1.5), front, bevel=0))
        p += [box("k", (cw - .006, .02, .792), (x0 + cw * (i + .5), -.36, 1.504), front, bevel=.003) for i in range(n)]
        p.append(box("led", (bw - .1, .02, .006), (x0 + bw / 2, -.3, 1.493), MATS["bulb"], "live", bevel=0))
        a = math.radians(r)
        for k in (.25, .75):
            lx, ly = x0 + bw * k, -.28
            LAMPS.append((PX(x + lx * math.cos(a) - ly * math.sin(a)), y + lx * math.sin(a) + ly * math.cos(a), 1.46, 7))
    return place(p, x, y, 0, r)


def island(x, y, r, w, front, top, d=.95):
    p = [box("isl", (w - .1, d - .36, .86), (0, .12, 0), front), box("top", (w, d, .04), (0, 0, .86), top, bevel=.004)]
    p += [box("isl", (.04, d, .86), (s * (w / 2 - .02), 0, 0), top, bevel=.003) for s in (-1, 1)]
    return place(p, x, y, 0, r)


def wardrobe(x, y, r, w, front, h=2.4):
    n = max(2, round(w / .55))
    p = [box("w", (w, .56, h), (0, -.28, 0), front, bevel=.002)]
    for i in range(n):
        cx = -w / 2 + w / n * (i + .5)
        p.append(box("w", (w / n - .006, .02, h - .1), (cx, -.57, .08), front, bevel=.003))
        p.append(box("h", (.012, .018, .9), (cx + (.5 if i % 2 == 0 else -.5) * w / n * .82, -.587, .75), MATS["black"], bevel=.002))
    return place(p, x, y, 0, r)


def toilet(x, y, r):
    c, p = MATS["ceramic"], []
    bowl = lathe("wc", [(.0, .06), (.1, .06), (.13, .12), (.17, .28), (.185, .38), (.18, .4), (.0, .4)], c, (0, -.36, 0), squash=1.35)
    seat = lathe("wc", [(.0, .405), (.19, .405), (.195, .415), (.19, .43), (.0, .435)], c, (0, -.36, 0), squash=1.33)
    p += [bowl, seat, soft("wc", (.34, .3, .33), (0, -.15, .07), c, .06, 0, 8), box("wc", (.22, .012, .15), (0, -.008, 1.0), MATS["white"], bevel=.004), cyl("wc", .03, .01, (-.045, -.018, 1.075), MATS["steel"], axis="y"), cyl("wc", .03, .01, (.045, -.018, 1.075), MATS["steel"], axis="y")]
    return place(p, x, y, 0, r)


def vanity(x, y, r, w, front, top, basins=1):
    p = [box("v", (w, .5, .42), (0, -.25, .38), front), box("v", (w - .006, .02, .2), (0, -.505, .385), front, bevel=.003), box("v", (w - .006, .02, .2), (0, -.505, .59), front, bevel=.003), box("top", (w + .02, .52, .025), (0, -.26, .8), top, bevel=.003)]
    for i in range(basins):
        bx = (i + .5) / basins * w - w / 2
        p.append(lathe("basin", [(.0, .0), (.12, .0), (.19, .06), (.205, .125), (.195, .125), (.175, .06), (.1, .02), (.0, .015)], MATS["ceramic"], (bx, -.27, .825)))
        p += faucet((bx, -.06, .825), MATS["steel"], .27, .16)
    place(p, x, y, 0, r)
    a = math.radians(r)
    fr = box("mfr", (w * .92, .02, .92), (0, -.012, 1.12), MATS["steel"], bevel=.004)
    mi = box("mirror", (w * .92 - .02, .004, .9), (0, -.025, 1.13), MATS["mirror"], "live", bevel=0)
    led = box("led", (w * .8, .03, .012), (0, -.03, 2.07), MATS["bulb"], "live", bevel=0)
    place([fr, mi, led], x, y, 0, r, collide=False)
    LAMPS.append((PX(x + .16 * math.sin(a)), y - .16 * math.cos(a), 2.05, 16))


def shower(x, y, w, d, wall_y, glass_side):
    """Douche à l'italienne : receveur, paroi de verre et colonne chromée fixée au mur du fond."""
    p = [box("tray", (w, d, .02), (0, 0, .002), MATS["ceramic"], bevel=.004), box("drain", (.5, .06, .003), (0, d / 2 - .1, .022), MATS["steel"], bevel=0)]
    s = MATS["steel"]
    yb = d / 2 - .03
    p += [tube("col", [(0, yb, .95), (0, yb, 2.1), (0, yb - .1, 2.2), (0, yb - .36, 2.2)], .011, s), cyl("rain", .13, .012, (0, yb - .36, 2.17), s, seg=40), box("mix", (.26, .05, .05), (0, yb, 1.05), s, bevel=.015), tube("hose", [(.09, yb - .03, 1.05), (.17, yb - .06, .75), (.16, yb - .04, 1.2), (.12, yb - .04, 1.55)], .006, s)]
    place(p, x, y, 0, 0, collide=False)
    g = box("glass", (.01, d - .12, 2.0), (glass_side * w / 2, .0, .02), glass(), "live", bevel=0)
    e = box("mfr", (.02, .02, 2.0), (glass_side * w / 2, -d / 2 + .06, .02), MATS["steel"])
    place([g, e], x, y, 0, 0)


def bathtub(x, y, r):
    c = MATS["ceramic"]
    prof = [(.0, .0), (.26, .0), (.31, .06), (.36, .5), (.375, .58), (.365, .59), (.345, .56), (.31, .2), (.24, .13), (.0, .12)]
    t = lathe("tub", prof, c, squash=2.15, seg=64)
    s = MATS["steel"]
    f = [tube("tap", [(.5, .3, 0), (.5, .3, .8), (.44, .3, .95), (.28, .3, .92)], .013, s), cyl("tap", .035, .015, (.5, .3, 0), s)]
    return place([t] + f, x, y, 0, r)


def towels(x, y, r, m):
    p = [cyl("rail", .009, .6, (0, -.06, 1.25), MATS["steel"], axis="x"), soft("towel", (.42, .045, .62), (0, -.06, .66), m, .02, .004, 10, .004)]
    return place(p, x, y, 0, r, collide=False)


def books(x, y, z, r=0, n=4):
    cols = ["#d9d2c5", "#8a9a93", "#2f4148", "#c08f6d", "#efece6", "#5a6b73"]
    p, h = [], 0
    for i in range(n):
        t = random.uniform(.018, .035)
        b = box("book", (random.uniform(.2, .27), random.uniform(.15, .2), t), (0, 0, h), mat(f"book{i % 6}", color=cols[i % 6], rough=.7), bevel=.002)
        b.matrix_world = Matrix.Rotation(random.uniform(-.2, .2), 4, "Z") @ b.matrix_world
        p.append(b)
        h += t
    place(p, x, y, z, r, collide=False)
    return z + h


def railing(x0, y0, x1, y1, h=1.05):
    """Garde-corps en verre et main courante."""
    if MIRROR[0]:
        x0, x1 = PX(x0), PX(x1)
    A, B = Vector((x0, y0, 0)), Vector((x1, y1, 0))
    L = (B - A).length
    n = max(1, round(L / 1.5))
    p = [box("rail", (L, .045, .03), (L / 2, 0, h), MATS["frame"]), box("rail", (L, .06, .05), (L / 2, 0, 0), MATS["frame"])]
    p += [box("glass", (L / n - .03, .014, h - .07), (L / n * (i + .5), 0, .05), glass(), "live", bevel=0) for i in range(n)]
    _orient(p, A, (B - A) / L)
    _col(A, B, .1)
