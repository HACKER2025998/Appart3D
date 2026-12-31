"""Images originales de l'accueil et de la connexion.

blender -b -P scenes.py -- hero|facade <largeur> <échantillons> <fichier.png>
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *

WHAT, WIDTH, SPP, OUT = sys.argv[-4], int(sys.argv[-3]), int(sys.argv[-2]), sys.argv[-1]
reset()
sc = bpy.context.scene


def sky(hdri, rot, strength, lift=None, camera=1.0):
    """Ciel HDRI ; `lift` éclaircit et adoucit seulement ce que voit la caméra."""
    w = sc.world = bpy.data.worlds.new("w")
    w.use_nodes = True
    nt = w.node_tree
    bg, out = nt.nodes["Background"], nt.nodes["World Output"]
    e, m, t = (nt.nodes.new(x) for x in ("ShaderNodeTexEnvironment", "ShaderNodeMapping", "ShaderNodeTexCoord"))
    e.image = bpy.data.images.load(f"{ASSETS}/hdris/{hdri}.hdr")
    m.inputs["Rotation"].default_value = (0, 0, math.radians(rot))
    nt.links.new(t.outputs["Generated"], m.inputs[0])
    nt.links.new(m.outputs[0], e.inputs[0])
    nt.links.new(e.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = strength
    if lift:
        bg2, mix, lp, mx = (nt.nodes.new(x) for x in ("ShaderNodeBackground", "ShaderNodeMixShader", "ShaderNodeLightPath", "ShaderNodeMixRGB"))
        mx.inputs[0].default_value = lift[0]
        mx.inputs[2].default_value = (*lin(hexc(lift[1])), 1)
        gain = nt.nodes.new("ShaderNodeVectorMath")
        gain.operation = "SCALE"
        gain.inputs["Scale"].default_value = camera
        nt.links.new(e.outputs[0], gain.inputs[0])
        nt.links.new(gain.outputs[0], mx.inputs[1])
        nt.links.new(mx.outputs[0], bg2.inputs[0])
        nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0])
        nt.links.new(bg.outputs[0], mix.inputs[1])
        nt.links.new(bg2.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs[0])


def sunlight(az, alt, e, angle=1.5, color=(1, .94, .86)):
    a, b = math.radians(az), math.radians(alt)
    s = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    s.data.energy, s.data.angle, s.data.color = e, math.radians(angle), color
    s.rotation_euler = Vector((math.cos(b) * math.cos(a), math.cos(b) * math.sin(a), math.sin(b))).to_track_quat("Z", "Y").to_euler()
    sc.collection.objects.link(s)


def camera(at, to, lens, shift=0.0, level=True):
    c = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(c)
    c.location, c.data.lens, c.data.shift_y, c.data.clip_end = at, lens, shift, 800
    d = Vector(to) - Vector(at)
    if level:
        d.z = 0
    c.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    sc.camera = c


def base():
    mat("frame", color="#dfe3e6", rough=.35, metal=.4)
    mat("steel", color="#c9c6c0", rough=.24, metal=1)
    mat("black", color="#1c1d1f", rough=.42)
    mat("bulb", color="#ffe2b0", emit=6)


def hero():
    base()
    white = mat("white", "painted_plaster_wall", "#f6f4f0", 3, contrast=.2, bump=.15, rough=.85, rough_tex=False)
    stone = mat("stone", "marble_01", "#f1ede6", 3.4, contrast=.35, bump=.3, rough=.75, rough_tex=False)
    warm = mat("warm", color="#e9dcc8", rough=.9)
    sand = mat("sand", color="#efe3d2", rough=.9)
    oak = mat("wood", "oak_veneer_01", "#c8a67c", 1.2, contrast=.8, bump=.3, rough=.5, rough_tex=False)
    B = lambda s, a, m=white: box("v", s, a, m, bevel=.015)
    # volumes : grande boîte vitrée basse, étage en porte-à-faux, aile gauche
    B((15, .35, 4.2), (7.5, 8, .9))                        # mur du fond du séjour
    B((.35, 8, 4.2), (14.9, 4, .9))
    B((3.2, 8, 4.2), (-1.4, 4.2, .9), stone)
    B((18.4, 10.4, .55), (6.6, 3.2, 5.1))                  # toit débordant
    B((15.4, 8.2, .3), (7.4, 4, .6), stone)                # dalle
    B((4.6, 6.5, 5.2), (17.4, 4.6, .6), stone)             # bloc droit
    B((8.2, 7, 2.9), (3.4, 6.4, 5.6))                      # étage
    B((9, 7.6, .35), (3.4, 6.2, 8.45))
    B((7, 6, 3.6), (-6.4, 6.4, .9), stone)                 # aile gauche
    B((7.6, 6.8, .4), (-6.4, 6.2, 4.5))
    B((3.2, .05, 1.7), (1.7, 2.88, 6.2), glass_dark())
    for i in range(6):                                      # baie du séjour
        x = .35 + i * 2.42
        box("fr", (.07, .1, 4.2), (x, .5, .9), MATS["frame"])
        if i < 6:
            box("glass", (2.35, .01, 4.1), (x + 1.21, .5, .95), glass("glass", "#f3f7f8"), "live", bevel=0)
    box("fr", (14.6, .1, .07), (7.4, .5, .9), MATS["frame"])
    # intérieur visible derrière la vitre
    B((14.4, .1, 4.1), (7.4, 7.7, .9), warm)
    B((.3, 4.5, 4.2), (5.4, 5.5, .9), warm)
    MATS["dark"] = MATS["black"]
    fab = mat("sofa", "rough_linen", "#e6dccd", .5, bump=.8, rough=.95, rough_tex=False)
    s = sofa(8.6, 4.4, 0, 3.4, fab, oak)
    for p in s:
        p.location.z += .9
    model("modern_arm_chair_01", 11.6, 2.8, .9, 40)
    model("coffee_table_round_01", 8.6, 2.6, .9)
    model("potted_plant_02", 2.4, 2.2, .9, 0, 2.0)
    curtain(13.4, 14.6, .85, 4, fab)
    for x in (3, 6.5, 9, 12):
        l = bpy.data.objects.new("l", bpy.data.lights.new("l", "AREA"))
        l.data.energy, l.data.size, l.data.color, l.location = 95, 1.4, (1, .82, .62), (x, 4, 4.95)
        sc.collection.objects.link(l)
    # terrasses en gradins et bassin
    B((26, 2.4, .3), (3, -1.2, .6), stone)
    B((22, 2.2, .3), (6, -3.1, .3), stone)
    B((30, 2.4, .3), (4, -4.9, 0), stone)
    B((60, 60, .4), (0, 33, .1), stone)
    B((11, 5, .35), (-10.5, -2.4, .25), stone)
    B((16, .35, 1.6), (-14, 9.6, .5))
    water = mat("water", color="#8fb7cc", rough=.02)
    nt = water.node_tree
    g, n, bp, mp, tc, mixs, df = (nt.nodes.new(x) for x in ("ShaderNodeBsdfGlossy", "ShaderNodeTexNoise", "ShaderNodeBump", "ShaderNodeMapping", "ShaderNodeTexCoord", "ShaderNodeMixShader", "ShaderNodeBsdfDiffuse"))
    g.inputs["Roughness"].default_value = .015
    g.inputs["Color"].default_value = (.86, .93, .97, 1)
    df.inputs["Color"].default_value = (*lin(hexc("#a9c8d8")), 1)
    mixs.inputs[0].default_value = .72
    mp.inputs["Scale"].default_value = (.35, 1.5, 1)
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 1.5, 4
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = .22, .12
    for a, b in ((tc.outputs["Object"], mp.inputs[0]), (mp.outputs[0], n.inputs[0]), (n.outputs[0], bp.inputs["Height"]), (bp.outputs[0], g.inputs["Normal"]),
                 (df.outputs[0], mixs.inputs[1]), (g.outputs[0], mixs.inputs[2]), (mixs.outputs[0], nt.nodes["Material Output"].inputs[0])):
        nt.links.new(a, b)
    bm = bmesh.new()
    bm.faces.new([bm.verts.new(v) for v in ((-90, -60, .06), (110, -60, .06), (110, 2, .06), (-90, 2, .06))])
    obj("water", bm, water, "live")
    # rochers blancs, sable, arbre en fleur
    rock = mat("rock", color="#ece6dd", rough=.9)
    for x, y, k, r in ((-5.6, -3.9, .8, 20), (-7.4, -4.4, 1.1, 80), (-13.5, -4.2, 1.3, 140), (-3.9, -4.4, .5, 200), (-16.5, -3.4, 1.2, 10), (16.8, -4.2, .8, 100), (18.4, -3.6, 1.2, 40)):
        for o in model("boulder_01", x, y, .1, r, k):
            o.data.materials.clear()
            o.data.materials.append(rock)
    t = model("jacaranda_tree", -10.6, -.6, .4, 35, .47)
    leaf_ = bpy.data.materials.new("blossom")
    leaf_.use_nodes = True
    for o in t:
        for sl in o.material_slots:
            m = sl.material
            b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            for l in list(b.inputs["Base Color"].links):
                m.node_tree.links.remove(l)
            leafy = "lea" in m.name
            b.inputs["Base Color"].default_value = (*lin(hexc("#fffaf3" if leafy else "#4a3b33")), 1)
            if leafy:
                b.inputs["Subsurface Weight"].default_value = 0
                b.inputs["Transmission Weight"].default_value = 0
                b.inputs["Emission Color"].default_value = (1, .97, .93, 1)
                b.inputs["Emission Strength"].default_value = .12
    sky("kloofendal_48d_partly_cloudy_puresky", 118, .62, (.42, "#a9cbe6"), 1.15)
    sunlight(232, 34, 4.2)
    camera((17.5, -21, 2.0), (4.2, 2.5, 2.0), 27, .2)
    return 1.25


def glass_dark():
    m = mat("gdark", color="#5f7480", rough=.05, metal=.6)
    return m


def facade():
    """Immeuble plissé vu d'en bas : panneaux perforés, garde-corps, ciel laiteux."""
    base()
    conc = mat("conc", "painted_plaster_wall", "#c9ccd0", 3, contrast=.4, bump=.2, rough=.8, rough_tex=False)
    alu = mat("alu", color="#d7dade", rough=.38, metal=.75)
    dark = mat("dk", color="#262b2f", rough=.6)
    win = mat("win", color="#38505a", rough=.05, metal=.7)
    mesh = mat("mesh", color="#dfe2e5", rough=.42, metal=.6)
    nt = mesh.node_tree                                     # perforation : losanges transparents
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs[0])

    def mth(op, a, b=None):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                nt.links.new(v, n.inputs[i])
        return n.outputs[0]
    row = mth("FLOOR", mth("MULTIPLY", sep.outputs[1], 11))
    fx = mth("ABSOLUTE", mth("SUBTRACT", mth("FRACT", mth("ADD", mth("MULTIPLY", sep.outputs[0], 6), mth("MULTIPLY", mth("MODULO", row, 2), .5))), .5))
    fy = mth("ABSOLUTE", mth("SUBTRACT", mth("FRACT", mth("MULTIPLY", sep.outputs[1], 11)), .5))
    hole = mth("LESS_THAN", mth("ADD", fx, mth("MULTIPLY", fy, .8)), .38)
    bs, tr, mx = nt.nodes["Principled BSDF"], nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(hole, mx.inputs[0])
    nt.links.new(bs.outputs[0], mx.inputs[1])
    nt.links.new(tr.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], nt.nodes["Material Output"].inputs[0])
    H, bay, deep = 3.1, 4.6, 1.5
    zig = [Vector((i * bay, (0 if i % 2 else deep) + 0.0, 0)) for i in range(-6, 9)]

    def panel(a, b, z, h, m, off=0, t=.04, name="p"):
        d = b - a
        L = d.length
        o = box(name, (L, t, h), (L / 2, off, 0), m, bevel=0)
        o.matrix_world = Matrix.Translation(a + Vector((0, 0, z))) @ Matrix.Rotation(math.atan2(d.y, d.x), 4, "Z")
        return o
    rng = random.Random(5)
    for f in range(0, 9):
        z = f * H
        for i in range(len(zig) - 1):
            a, b = zig[i], zig[i + 1]
            L = (b - a).length
            u = (b - a) / L
            bm = bmesh.new()                                # dalle plissée
            pts = [a, b, Vector((b.x, 9, 0)), Vector((a.x, 9, 0))]
            lo, hi = [bm.verts.new(p + Vector((0, 0, z - .22))) for p in pts], [bm.verts.new(p + Vector((0, 0, z))) for p in pts]
            bm.faces.new(lo[::-1])
            bm.faces.new(hi)
            for k in range(4):
                bm.faces.new((lo[k], lo[(k + 1) % 4], hi[(k + 1) % 4], hi[k]))
            obj("slab", bm, conc, "arch")
            panel(a, b, z - .26, .3, alu, -.05, .05)
            back = Vector((0, 1.7, 0))                      # fond de loggia
            panel(a + back, b + back, z, H - .2, dark)
            panel(a + back + u * .5, b + back - u * .5, z + .1, H - .5, win, -.05)
            k = 3
            closed = rng.choice([(0,), (0, 1), (2,), (1, 2), (0, 2), ()]) if f < 8 else ()
            for j in range(k):
                p, q = a + u * (L * j / k), a + u * (L * (j + 1) / k)
                if j in closed:
                    s = panel(p + u * .04, q - u * .04, z + .06, H - .34, mesh, -.09, .001)
                    for w in (p + u * .04, q - u * .04):
                        panel(w - u * .02, w + u * .02, z + .04, H - .3, alu, -.09, .05)
                    panel(p, q, z + .04, .05, alu, -.09, .05)
                    panel(p, q, z + H - .32, .05, alu, -.09, .05)
            panel(a, b, z + 1.05, .05, alu, -.03, .05)
            for j in range(int(L / .13)):
                w = a + u * (.13 * j + .06)
                box("bar", (.014, .014, 1.05), (w.x, w.y - .03, z), alu, bevel=0)
            box("post", (.09, .09, H), (a.x, a.y - .03, z - .1), alu, bevel=0)
    top = 9 * H
    for i in range(len(zig) - 1):
        a, b = zig[i], zig[i + 1]
        panel(a, b, top - .3, .7, alu, -.06, .1)
    sky("kloofendal_overcast_puresky", 60, 1.0, (.6, "#f3f6fa"), 1.3)
    sunlight(215, 48, 1.6, 8, (1, .97, .94))
    camera((-15.5, -10.5, 1.2), (16, 5.5, 22.5), 30, 0, False)
    sc.camera.rotation_euler.rotate_axis("Z", math.radians(-9))
    return 1.35


exposure = hero() if WHAT == "hero" else facade()
sc.render.engine = "CYCLES"
c = sc.cycles
c.device, c.samples, c.use_denoising, c.denoiser = "CPU", SPP, True, "OPENIMAGEDENOISE"
c.max_bounces, c.transparent_max_bounces, c.use_adaptive_sampling, c.adaptive_threshold = 6, 24, True, .05
c.caustics_reflective = c.caustics_refractive = False
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = exposure - 1
ratio = 1600 / 1000 if WHAT == "hero" else 1600 / 1100
sc.render.resolution_x, sc.render.resolution_y = WIDTH, int(WIDTH / ratio)
sc.render.image_settings.file_format = "PNG"
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
