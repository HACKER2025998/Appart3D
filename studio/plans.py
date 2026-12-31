"""Les trois plans d'appartement et les huit logements du catalogue.

Un plan est une fonction qui dessine murs, sols et mobilier avec kit.py puis renvoie ses pièces et ses points de vue photo.
Un logement = plan + style (matériaux) + ciel + miroir éventuel. Pour en créer un nouveau, ajouter une entrée dans HOMES.
"""
from kit import *

WOODS = {"oak": ("laminate_floor_02", "#c4a682"), "herring": ("herringbone_parquet", "#b08d68"), "smoked": ("wood_floor", "#8d6f55"), "pale": ("laminate_floor_02", "#d8c6ac")}


def materials(s):
    """Palette commune + variantes du style `s`."""
    f, fc = WOODS[s["floor"]]
    out = {
        "floor": mat("floor", f, fc, 2.2, contrast=.9, bump=.5),
        "wall": mat("wall", "painted_plaster_wall", s.get("wall", "#f1efec"), 2.4, contrast=.25, bump=.25, rough=.9, rough_tex=False),
        "accent": mat("accent", s.get("accent_tex", "clay_plaster"), s["accent"], 2.2, contrast=.5, bump=.5, rough=.9, rough_tex=False),
        "ceil": mat("ceil", color="#f6f4f0", rough=.95),
        "tile": mat("tile", s.get("tile_tex", "marble_01"), s["tile"], 2.4, contrast=.75, bump=.4, rough=.35, rough_tex=False),
        "bfloor": mat("bfloor", "large_floor_tiles_02", s.get("bfloor", "#b9b2a7"), 2.4, contrast=.45, bump=.4, rough=.4, rough_tex=False),
        "deck": mat("deck", "marble_01", s.get("deck", "#ddd6ca"), 2.8, contrast=.6, bump=.6, rough=.7, rough_tex=False),
        "facade": mat("facade", "painted_plaster_wall", "#f4f1ec", 3, contrast=.25, bump=.3, rough=.9, rough_tex=False),
        "front": mat("front", *(s["front"]), bump=.3) if len(s["front"]) == 3 else mat("front", color=s["front"][0], rough=.5),
        "wood": mat("wood", "oak_veneer_01" if s["wood"] != "dark" else "walnut_veneer", "#c09a6f" if s["wood"] != "dark" else "#6d4a35", 1.1, contrast=.9, bump=.3, rough=.5, rough_tex=False),
        "sofa": mat("sofa", s.get("sofa_tex", "rough_linen"), s["sofa"], .5, contrast=.9, bump=.9, rough=.95, rough_tex=False),
        "boucle": mat("boucle", "curly_teddy_natural", s["boucle"], .5, contrast=.9, bump=1, rough=1, rough_tex=False),
        "sheet": mat("sheet", "cotton_jersey", "#f3efe8", .4, contrast=.5, bump=.5, rough=.95, rough_tex=False),
        "duvet": mat("duvet", "rough_linen", s["duvet"], .6, contrast=.6, bump=.7, rough=.95, rough_tex=False),
        "throw": mat("throw", "poly_wool_herringbone", s["throw"], .35, contrast=.9, bump=1, rough=1, rough_tex=False),
        "rug": mat("rug", "curly_teddy_natural", s["rug"], .7, contrast=1.3, bump=1, rough=1, rough_tex=False),
        "curtain": mat("curtain", "rough_linen", s.get("curtain", "#e9e3d8"), .6, contrast=.6, bump=.5, rough=1, rough_tex=False),
        "stone": marble("stone", *s["stone"]),
    }
    mat("frame", color=s.get("frame", "#23272a"), rough=.45, metal=.2)
    mat("door", "oak_veneer_01", "#b89570" if s["wood"] != "dark" else "#6d4a35", 1.4, contrast=.8, bump=.3, rough=.5, rough_tex=False)
    mat("skirt", color="#f3f0ea", rough=.6)
    mat("steel", color="#c9c6c0", rough=.24, metal=1)
    mat("ceramic", color="#f5f3ef", rough=.12)
    mat("shade", color="#f3e6cf", rough=.9, emit=.35)
    mat("black", color="#1c1d1f", rough=.42)
    mat("dark", color="#17181a", rough=.8)
    mat("white", color="#f7f6f3", rough=.5)
    mat("rattan", "poly_wool_herringbone", "#b88d5c", .12, contrast=1.6, bump=1.5, rough=.8, rough_tex=False)
    mat("screen", color="#0b0d10", rough=.08)
    mat("mirror", color="#ffffff", rough=.01, metal=1)
    mat("bulb", color="#ffe2b0", emit=4)
    out["wall"]["skirt"] = out["accent"]["skirt"] = 1
    a = s["arts"]
    out["art1"] = art("art1", "#efe8dc", [(.4, .6, .3, .26, a[0]), (.66, .36, .2, .24, a[1]), (.3, .24, .1, .1, a[2])], 4)
    out["art2"] = art("art2", "#e9e4da", [(.5, .34, .36, .2, a[1]), (.5, .72, .17, .17, a[0]), (.78, .5, .08, .2, a[2])], 9)
    out["art3"] = art("art3", a[2], [(.5, .45, .3, .36, "#efe8dc"), (.55, .5, .15, .2, a[0])], 14)
    return out


def shell(rooms, h, M, top=.3, over=(0, 0, 0, 0), roof="occ"):
    """Sols, plafonds et toiture à partir des rectangles de pièces."""
    for r in rooms:
        x0, y0, x1, y1 = r["rect"]
        slab("floor", x0, y0, x1, y1, -.1, .1, M[r.get("floor", "floor")], keep=1)
        slab("ceil", x0, y0, x1, y1, h, .05, M["ceil"], keep=-1)
    X0, Y0 = min(r["rect"][0] for r in rooms), min(r["rect"][1] for r in rooms)
    X1, Y1 = max(r["rect"][2] for r in rooms), max(r["rect"][3] for r in rooms)
    if roof == "arch":      # le dessus du toit ne se voit pas : volume occultant + sous-face et acrotères visibles
        a, b, c, d = X0 - .12 - over[0], Y0 - .12 - over[1], X1 + .12 + over[2], Y1 + .12 + over[3]
        slab("soffit", a, b, c, Y0 - .12, h + .005, .01, M["facade"], keep=-1)
        for q in ((a, b - .01, c, b), (a - .01, b, a, d), (c, b, c + .01, d)):
            slab("fascia", *q, h, top + .01, M["facade"])
        roof = "occ"
    slab("roof", X0 - .12 - over[0], Y0 - .12 - over[1], X1 + .12 + over[2], Y1 + .12 + over[3], h + .01, top, M["facade"], roof)


def balcony(w, d, M):
    slab("deck", 0, -d, w, -.12, -.1, .08, M["deck"])
    slab("soffit", -.12, -d, w + .12, -.12, 2.86, .2, M["facade"])
    railing(0, -d + .06, w, -d + .06)
    railing(.02, -d + .06, .02, -.12)
    railing(w - .02, -d + .06, w - .02, -.12)


def loft(M, s):
    """Plan A : loft une chambre, 70 m²."""
    W, T, F, h = M["wall"], M["tile"], M["facade"], 2.75
    rooms = [dict(key="living", rect=(0, 0, 6.2, 7), view=(4.9, 3.6, 2.2, 2.0)), dict(key="bedroom", rect=(6.2, 0, 10, 4.2), view=(6.9, 3.5, 9, 1.6)),
             dict(key="hall", rect=(6.2, 4.2, 7.4, 7), view=(6.8, 6.2, 4, 3.6)), dict(key="bathroom", rect=(7.4, 4.2, 10, 7), floor="bfloor", view=(7.85, 5.5, 9.4, 6.2))]
    shell(rooms, h, M)
    wall(0, 0, 10, 0, h, .24, W, F, [(.5, 5.2, 0, 2.45, "slide"), (6.95, 2.4, 0, 2.45, "win")])
    wall(10, 0, 10, 4.2, h, .24, M["accent"], F)
    wall(10, 4.2, 10, 7, h, .24, T, F, [(1.7, .7, 1.55, 2.3, "win")])
    wall(10, 7, 7.4, 7, h, .24, T, F)
    wall(7.4, 7, 0, 7, h, .24, W, F, [(.2, .9, 0, 2.15, "door")])
    wall(0, 7, 0, 0, h, .24, W, F)
    wall(6.2, 0, 6.2, 7, h, .12, W, W, [(4.5, 2.1, 0, 2.35, "open")])
    wall(10, 4.2, 7.4, 4.2, h, .12, W, T)
    wall(7.4, 4.2, 6.2, 4.2, h, .12, W, W, [(.15, .9, 0, 2.15, "open")])
    wall(7.4, 4.2, 7.4, 7, h, .12, W, T, [(.75, .85, 0, 2.15, "open")])
    kitchen(2.5, 6.88, 0, 4.7, M["front"], M["stone"], M["stone"])
    island(2.9, 4.85, 0, 2.3, M["front"], M["stone"])
    for x in (2.2, 2.9, 3.6):
        stool(x, 4.2, 180, M["wood"], M["boucle"])
    for x in (2.3, 3.5):
        pendant(x, 4.85, h, 1.0, s["lamp"])
    model("wooden_bowl_01", 3.3, 4.9, .9, 0, 1.3, False)
    model("ceramic_vase_02", 2.0, 4.95, .9, 0, .8, False)
    rug(2.35, 2.05, 3.1, 2.5, M["rug"])
    sofa(.7, 2.05, 90, 2.5, M["sofa"], M["wood"], [M["throw"], M["boucle"]])
    model(s["coffee"], 2.35, 2.05, 0, 0)
    books(2.3, 1.75, .39 if s["coffee"] == "modern_coffee_table_01" else .49)
    model("ceramic_vase_04", 2.4, 2.35, .39 if s["coffee"] == "modern_coffee_table_01" else .49, 0, .7, False)
    model("modern_wooden_cabinet", 5.85, 2.05, 0, -90)
    tv(6.12, 2.05, -90)
    model("ceramic_vase_01", 5.85, 3.0, .68, 0, .9, False)
    model(s["chair"], 3.75, 3.35, 0, -35)
    floor_lamp(.45, 3.65, 60)
    model("potted_plant_02", 5.6, .6, 0, 30, 1.25)
    painting(.12, 2.05, 1.25, 90, 1.3, .9, M["art1"])
    curtain(.16, .62, .2, 2.62, M["curtain"])
    curtain(5.62, 6.08, .2, 2.62, M["curtain"])
    bed(8.7, 2.05, -90, 1.6, M["wood"], M["sheet"], M["duvet"], M["throw"], M["boucle"])
    rug(8.2, 2.05, 2.2, 2.7, M["rug"])
    wardrobe(6.26, 1.55, 90, 2.3, M["front"], 2.5)
    painting(9.88, 2.05, 1.3, -90, 1.1, .75, M["art2"])
    curtain(9.36, 9.86, .2, 2.62, M["curtain"])
    painting(7.34, 6.45, 1.2, -90, .5, .7, M["art3"])
    shower(9.27, 6.28, 1.2, 1.2, 6.88, -1)
    vanity(8.7, 4.26, 180, 1.2, M["wood"], M["stone"])
    toilet(9.88, 5.15, -90)
    towels(8.05, 6.88, 0, M["duvet"])
    downlights([(1.4, 5.7), (3.0, 5.7), (4.6, 5.7), (5.4, 3.4), (6.8, 5.5), (8.3, 5.4), (9.3, 6.1), (7.3, 1.2), (7.3, 3.2)], h)
    balcony(10, 1.75, M)
    model("outdoor_table_chair_set_01", 4.2, -.95, -.02, 90)
    model("pachira_aquatica_01", 9.3, -.95, -.02, 0, .8, True, only=[0, 1])
    shots = [((5.75, 4.0, 1.45), (1.2, 1.4, .85), 19), ((5.2, .8, 1.4), (1.9, 6.4, 1.05), 20), ((6.75, 3.75, 1.4), (9.3, 1.2, .75), 19),
             ((7.6, 5.0, 1.5), (9.6, 6.1, 1.0), 16), ((.6, .8, 1.35), (5.9, 3.0, .95), 20)]
    return rooms, h, shots, (4.9, 3.6, 2.0, 2.0)


def residence(M, s):
    """Plan B : deux chambres, deux salles d'eau, 108 m²."""
    W, T, F, h = M["wall"], M["tile"], M["facade"], 2.8
    rooms = [dict(key="living", rect=(0, 0, 6.4, 8.2), view=(5.6, 4.6, 1.4, 1.8)), dict(key="bedroom", rect=(6.4, 0, 10, 4), view=(9.3, 3.5, 7.2, 1.5)),
             dict(key="bedroom2", rect=(10, 0, 13.2, 4), view=(10.6, 3.4, 12.6, 1.5)), dict(key="hall", rect=(6.4, 4, 8.6, 8.2), view=(7.5, 7, 7, 4.6)),
             dict(key="corridor", rect=(8.6, 4, 13.2, 5.2), view=(9, 4.6, 13, 4.6)), dict(key="bathroom", rect=(8.6, 5.2, 11.2, 8.2), floor="bfloor", view=(9.5, 5.7, 10.2, 7.6)),
             dict(key="bathroom2", rect=(11.2, 5.2, 13.2, 8.2), floor="bfloor", view=(11.9, 5.6, 12.4, 7.6))]
    shell(rooms, h, M)
    wall(0, 0, 13.2, 0, h, .24, W, F, [(.4, 5.4, 0, 2.5, "slide"), (7.1, 2.2, 0, 2.5, "win"), (10.6, 2.0, 0, 2.5, "win")])
    wall(13.2, 0, 13.2, 4, h, .24, M["accent"], F)
    wall(13.2, 4, 13.2, 5.2, h, .24, W, F, [(.2, .8, 0, 2.4, "win")])
    wall(13.2, 5.2, 13.2, 8.2, h, .24, T, F, [(1.3, .7, 1.55, 2.3, "win")])
    wall(13.2, 8.2, 8.6, 8.2, h, .24, T, F)
    wall(8.6, 8.2, 0, 8.2, h, .24, W, F, [(.65, 1.0, 0, 2.2, "door")])
    wall(0, 8.2, 0, 0, h, .24, M["accent"], F)
    wall(6.4, 0, 6.4, 4, h, .12, W, M["accent"])
    wall(6.4, 4, 6.4, 8.2, h, .12, W, W, [(.15, 1.9, 0, 2.4, "open")])
    wall(13.2, 4, 6.4, 4, h, .12, W, W, [(3.4, .9, 0, 2.15, "open"), (2.1, .9, 0, 2.15, "open")])
    wall(10, 0, 10, 4, h, .12, W, W)
    wall(8.6, 5.2, 8.6, 8.2, h, .12, W, T)
    wall(13.2, 5.2, 8.6, 5.2, h, .12, W, T, [(3.35, .85, 0, 2.15, "open"), (.85, .85, 0, 2.15, "open")])
    wall(11.2, 5.2, 11.2, 8.2, h, .12, T, T)
    kitchen(3.0, 8.08, 0, 5.3, M["front"], M["stone"], M["stone"])
    table(3.2, 5.55, 0, 2.2, .95, M["wood"], M["wood"])
    for x in (2.5, 3.2, 3.9):
        chair(x, 4.95, 180, M["wood"], M["boucle"])
        chair(x, 6.15, 0, M["wood"], M["boucle"])
    pendant(2.7, 5.55, h, 1.1, s["lamp"])
    pendant(3.7, 5.55, h, 1.1, s["lamp"])
    model("wooden_bowl_01", 3.2, 5.55, .75, 0, 1.3, False)
    model("ceramic_vase_01", 2.6, 5.5, .75, 0, .9, False)
    rug(2.5, 2.2, 3.4, 2.9, M["rug"])
    sofa(4.3, 2.2, -90, 2.9, M["sofa"], M["wood"], [M["throw"], M["boucle"], M["duvet"]], chaise=1)
    model(s["coffee"], 2.3, 2.5, 0, 0)
    z = .39 if s["coffee"] == "modern_coffee_table_01" else (.37 if s["coffee"] == "modern_coffee_table_02" else .49)
    books(2.25, 2.3, z)
    model("ceramic_vase_04", 2.35, 2.75, z, 0, .7, False)
    model("modern_wooden_cabinet", .4, 2.2, 0, 90)
    tv(.14, 2.2, 90, 1.6)
    model(s["chair"], 2.0, 4.0, 0, 28)
    floor_lamp(5.0, 3.95, -30)
    model("potted_plant_02", .6, .6, 0, 10, 1.3)
    model("pachira_aquatica_01", 5.95, .55, 0, 0, .95, True, only=[6, 7])
    painting(6.34, 2.2, 1.15, -90, 1.4, 1.0, M["art1"])
    curtain(.16, .6, .2, 2.68, M["curtain"])
    curtain(5.8, 6.3, .2, 2.68, M["curtain"])
    bed(7.66, 1.85, 90, 1.6, M["wood"], M["sheet"], M["duvet"], M["throw"], M["boucle"])
    rug(8.3, 1.85, 2.0, 2.7, M["rug"])
    wardrobe(9.94, 1.6, -90, 2.4, M["front"], 2.55)
    painting(6.46, 1.85, 1.3, 90, 1.1, .75, M["art2"])
    curtain(6.55, 7.05, .2, 2.68, M["curtain"])
    bed(11.9, 1.85, -90, 1.4, M["wood"], M["sheet"], M["throw"], M["duvet"], M["sofa"])
    model("drawer_cabinet", 10.34, 1.9, 0, 90)
    painting(13.08, 1.85, 1.3, -90, .9, .65, M["art3"])
    curtain(12.62, 13.06, .2, 2.68, M["curtain"])
    model("side_table_01", 8.3, 7.55, 0, -90)
    model("ceramic_vase_03", 8.3, 7.55, .55, 0, .9, False)
    painting(8.54, 7.1, 1.25, -90, .9, .65, M["art3"])
    vanity(8.66, 7.0, 90, 1.5, M["wood"], M["stone"])
    bathtub(10.62, 7.0, 0)
    toilet(9.72, 8.08, 0)
    towels(11.14, 5.75, -90, M["duvet"])
    shower(12.58, 7.45, .98, 1.22, 8.08, -1)
    vanity(11.26, 6.75, 90, 1.0, M["wood"], M["stone"])
    toilet(13.08, 5.9, -90)
    downlights([(1.2, 6.8), (3, 6.8), (4.8, 6.8), (5.6, 4.9), (7.5, 5), (7.5, 7), (9.6, 4.6), (11.8, 4.6), (9.6, 6.4), (10.6, 7.2), (12.2, 6.2), (12.6, 7.4), (9.0, 2.9), (10.8, 2.9)], h)
    balcony(13.2, 1.9, M)
    model("outdoor_table_chair_set_01", 4.6, -1.0, -.02, 90)
    model("potted_plant_02", 9.8, -1.0, -.02, 0, 1.3)
    shots = [((.7, .7, 1.35), (6.0, 4.6, .9), 18), ((.5, 4.75, 1.45), (5.4, 7.0, 1.0), 18), ((9.55, 3.6, 1.45), (7.0, 1.0, .7), 18),
             ((9.0, 5.6, 1.5), (10.6, 7.6, .8), 16), ((10.75, 3.7, 1.45), (12.6, .9, .75), 18)]
    return rooms, h, shots, (5.6, 4.6, 1.8, 2.0)


def villa(M, s):
    """Plan C : villa trois chambres avec terrasse et piscine, 166 m²."""
    W, T, F, h = M["wall"], M["tile"], M["facade"], 3.1
    OPEN_AIR[0] = True
    rooms = [dict(key="living", rect=(0, 0, 8.5, 10), view=(7.6, 5.9, 2.4, 2.4)), dict(key="bedroom", rect=(8.5, 0, 13, 4.6), view=(9.4, 4.1, 11.4, 1)),
             dict(key="bedroom2", rect=(13, 0, 16.6, 4.6), view=(13.6, 4, 15.8, 1.5)), dict(key="hall", rect=(8.5, 6, 10.5, 10), view=(9.5, 9, 8.6, 5)),
             dict(key="corridor", rect=(8.5, 4.6, 16.6, 6), view=(9, 5.3, 16, 5.3)), dict(key="bathroom", rect=(10.5, 6, 13.5, 10), floor="bfloor", view=(11.5, 6.5, 12.6, 9)),
             dict(key="bedroom3", rect=(13.5, 6, 16.6, 10), view=(14.2, 6.6, 15.8, 8.6))]
    shell(rooms, h, M, .34, (.3, 1.9, .3, .3), "arch")
    wall(0, 0, 16.6, 0, h, .24, W, F, [(.4, 7.6, 0, 2.8, "slide"), (9.2, 3.0, 0, 2.8, "win"), (13.7, 2.2, 0, 2.8, "win")])
    wall(16.6, 0, 16.6, 4.6, h, .24, M["accent"], F)
    wall(16.6, 4.6, 16.6, 6, h, .24, W, F, [(.2, 1.0, 0, 2.5, "win")])
    wall(16.6, 6, 16.6, 10, h, .24, W, F)
    wall(16.6, 10, 13.5, 10, h, .24, W, F, [(.7, 1.6, .8, 2.5, "win")])
    wall(13.5, 10, 10.5, 10, h, .24, T, F, [(.9, 1.0, 1.6, 2.5, "win")])
    wall(10.5, 10, 0, 10, h, .24, W, F, [(.5, 1.0, 0, 2.3, "door")])
    wall(0, 10, 0, 0, h, .24, W, F, [(6.2, 3.0, 0, 2.8, "win")])
    for x, y in ((-.06, -.06), (16.66, -.06), (-.06, 10.06), (16.66, 10.06)):
        slab("corner", x - .06, y - .06, x + .06, y + .06, -.1, h + .1, F)
    wall(8.5, 0, 8.5, 4.6, h, .12, M["accent"], W)
    wall(8.5, 4.6, 8.5, 10, h, .12, W, W, [(.1, 3.2, 0, 2.6, "open")])
    wall(16.6, 4.6, 8.5, 4.6, h, .12, W, W, [(6.9, .95, 0, 2.2, "open"), (2.5, .9, 0, 2.2, "open")])
    wall(13, 0, 13, 4.6, h, .12, W, W)
    wall(16.6, 6, 13.5, 6, h, .12, W, W, [(1.9, .9, 0, 2.2, "open")])
    wall(13.5, 6, 10.5, 6, h, .12, W, T, [(1.6, .9, 0, 2.2, "open")])
    wall(10.5, 6, 10.5, 10, h, .12, W, T)
    wall(13.5, 6, 13.5, 10, h, .12, T, M["accent"])
    kitchen(3.2, 9.88, 0, 5.8, M["front"], M["stone"], M["stone"])
    island(3.4, 7.75, 0, 2.9, M["front"], M["stone"], 1.05)
    for x in (2.4, 3.1, 3.8, 4.5):
        stool(x, 7.05, 180, M["wood"], M["boucle"])
    for x in (2.6, 3.4, 4.2):
        pendant(x, 7.75, h, 1.3, s["lamp"])
    model("wooden_bowl_01", 3.9, 7.8, .9, 0, 1.4, False)
    model("ceramic_vase_02", 2.6, 7.85, .9, 0, 1, False)
    rug(2.7, 2.75, 3.8, 3.2, M["rug"])
    sofa(2.7, 4.35, 0, 3.2, M["sofa"], M["wood"], [M["throw"], M["boucle"], M["duvet"], M["throw"]], chaise=-1)
    model(s["coffee"], 3.1, 2.7, 0, 0)
    z = .39 if s["coffee"] == "modern_coffee_table_01" else (.37 if s["coffee"] == "modern_coffee_table_02" else .49)
    books(2.95, 2.7, z)
    model("ceramic_vase_04", 3.3, 2.75, z, 0, .7, False)
    model(s["chair"], 4.3, 1.5, 0, 215)
    model("modern_wooden_cabinet", 8.15, 2.3, 0, -90)
    tv(8.43, 2.3, -90, 1.8)
    model("mid_century_lounge_chair", 5.9, 2.6, 0, 80)
    model("ceramic_vase_01", 8.15, 3.3, .68, 0, 1, False)
    table(6.7, 5.35, 0, 2.2, 1.0, M["wood"], M["wood"])
    for x in (6.0, 6.7, 7.4):
        chair(x, 4.72, 180, M["wood"], M["boucle"])
        chair(x, 5.98, 0, M["wood"], M["boucle"])
    pendant(6.7, 5.35, h, 1.35, "rattan")
    floor_lamp(.55, 4.9, 70)
    model("potted_plant_02", .65, .7, 0, 10, 1.45)
    model("pachira_aquatica_01", 7.9, .6, 0, 0, 1.1, True, only=[6, 7])
    curtain(.16, .75, .2, 2.98, M["curtain"])
    curtain(7.85, 8.4, .2, 2.98, M["curtain"])
    bed(9.76, 2.1, 90, 1.8, M["wood"], M["sheet"], M["duvet"], M["throw"], M["boucle"])
    rug(10.5, 2.1, 2.2, 3.0, M["rug"])
    wardrobe(12.94, 2.2, -90, 3.3, M["front"], 2.7)
    painting(8.56, 2.1, 1.35, 90, 1.3, .85, M["art1"])
    curtain(8.62, 9.15, .2, 2.98, M["curtain"])
    curtain(12.0, 12.3, .2, 2.98, M["curtain"])
    bed(15.28, 2.0, -90, 1.6, M["wood"], M["sheet"], M["throw"], M["duvet"], M["sofa"])
    model("drawer_cabinet", 13.36, 2.0, 0, 90)
    painting(16.48, 2.0, 1.35, -90, 1.1, .75, M["art2"])
    curtain(15.95, 16.44, .2, 2.98, M["curtain"])
    bed(15.28, 8.0, -90, 1.6, M["wood"], M["sheet"], M["duvet"], M["sofa"], M["boucle"])
    wardrobe(13.56, 8.6, 90, 2.2, M["front"], 2.7)
    painting(16.48, 8.0, 1.35, -90, 1.0, .7, M["art3"])
    vanity(10.56, 7.6, 90, 1.7, M["wood"], M["stone"], 2)
    shower(11.13, 9.26, 1.1, 1.22, 9.88, 1)
    bathtub(12.85, 8.85, 0)
    toilet(13.44, 6.9, -90)
    towels(13.44, 7.6, -90, M["duvet"])
    model("side_table_01", 8.82, 8.6, 0, 90)
    model("ceramic_vase_03", 8.82, 8.6, .55, 0, 1, False)
    painting(8.56, 9.0, 1.25, 90, .9, .65, M["art3"])
    downlights([(1.4, 8.9), (3.2, 8.9), (5, 8.9), (7.2, 8.6), (7.2, 7.2), (1.5, 6.2), (9.5, 7.2), (9.5, 9), (9.8, 5.3), (12.3, 5.3), (14.8, 5.3), (12, 7.2), (11.2, 9.1), (12.8, 8.6),
                (11.9, 3.4), (11.9, 1.2), (14, 3.6), (14.3, 7)], h)
    # terrasse, bassin et muret
    P = (2.2, -6.2, 11.2, -2.7)
    for r in ((-2, -8.2, 18.6, P[1]), (-2, P[3], 18.6, -.12), (-2, P[1], P[0], P[3]), (P[2], P[1], 18.6, P[3])):
        slab("deck", *r, -.12, .1, M["deck"], keep=1)
    pool = mat("pool", "marble_tiles", "#8fc7cf", 1.0, contrast=.4, bump=.3, rough=.3, rough_tex=False)
    slab("pool", *P, -1.5, .1, pool)
    for a, b, c, d in ((P[0], P[1], P[2], P[1]), (P[2], P[1], P[2], P[3]), (P[2], P[3], P[0], P[3]), (P[0], P[3], P[0], P[1])):
        wall(a, b, c, d, -.02, .1, pool, pool, z0=-1.45, solid=False)
    a, b = sorted((PX(P[0]), PX(P[2])))
    COLLIDERS.append([a, P[1], b, P[3]])
    water = mat("water", color="#bfe6ea", rough=.03, alpha=.35)
    nt = water.node_tree
    g = nt.nodes.new("ShaderNodeBsdfGlass")
    g.inputs["IOR"].default_value, g.inputs["Roughness"].default_value = 1.33, 0
    g.inputs["Color"].default_value = (.82, .96, .97, 1)
    n, bp = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    n.inputs["Scale"].default_value, bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 3, .25, .05
    nt.links.new(n.outputs[0], bp.inputs["Height"])
    nt.links.new(bp.outputs[0], g.inputs["Normal"])
    nt.links.new(g.outputs[0], nt.nodes["Material Output"].inputs[0])
    water["pbr"] = 1
    bm = bmesh.new()
    bm.faces.new([bm.verts.new(v) for v in ((a, P[1], -.14), (b, P[1], -.14), (b, P[3], -.14), (a, P[3], -.14))])
    obj("water", bm, water, "live")
    for r in ((-2.2, -8.4, 18.8, -8.2), (-2.2, -8.2, -2, 10.2), (18.6, -8.2, 18.8, 10.2)):
        slab("low", *r, -.12, 1.15 if r[3] < 0 else 2.0, F)
        x0, x1 = sorted((PX(r[0]), PX(r[2])))
        COLLIDERS.append([x0, r[1], x1, r[3]])
    slab("ground", -40, 10.2, 60, 60, -.4, .2, M["deck"], "occ")
    for x in (12.6, 14.2):
        place([box("bedf", (.72, 1.95, .06), (0, 0, .24), M["wood"]), soft("bedm", (.68, 1.3, .1), (0, -.3, .3), M["sheet"], .04, .01, 10)] +
              [box("bedl", (.05, .05, .24), (sx * .3, sy * .85, 0), M["wood"]) for sx in (-1, 1) for sy in (-1, 1)] + [_tilt(soft("bedm", (.68, .7, .1), (0, .35, 0), M["sheet"], .04, .01, 10))], x, -4.6, 0, 0)
    model("outdoor_table_chair_set_01", 6.2, -1.3, -.02, 90)
    model("potted_plant_02", 12.6, -1.0, -.02, 0, 1.6)
    model("pachira_aquatica_01", -1.1, -1.2, -.02, 0, 1.5, True, only=[4, 5])
    model("pachira_aquatica_01", 17.6, -3.2, -.02, 0, 1.6, True, only=[2, 3])
    LAMPS.append((PX(4), -.9, 2.95, 16))
    LAMPS.append((PX(10), -.9, 2.95, 16))
    shots = [((15.4, -7.6, 1.65), (5.6, 1.4, 1.25), 22), ((7.95, .75, 1.45), (1.6, 5.6, .95), 18), ((.7, 1.0, 1.45), (6.2, 8.6, 1.0), 17), ((9.2, 4.2, 1.5), (11.6, .6, .8), 17),
             ((11.0, 6.4, 1.55), (12.9, 9.4, .8), 16), ((13.9, 4.3, 1.5), (16, .9, .8), 17), ((14.0, 6.4, 1.5), (16, 9, .8), 17)]
    return rooms, h, shots, (7.6, 5.9, 2.4, 2.4)


def _tilt(o):
    o.matrix_world = Matrix.Translation((0, .3, .32)) @ Matrix.Rotation(math.radians(38), 4, "X")
    return o


COAST = dict(floor="pale", accent="#dcd3c5", tile="#e6ddcf", front=("#efece6",), wood="oak", sofa="#e4dccf", boucle="#f1ebe0", duvet="#d5dcdc", throw="#8fa5ab", rug="#ebe4d8",
             stone=("#f3f1ed", "#8d8f92"), arts=("#7f9aa3", "#c9b79c", "#2f4a55"), lamp="rattan", coffee="modern_coffee_table_01", chair="modern_arm_chair_01")
CLAY = dict(floor="herring", accent="#c7977a", tile="#dcc8b2", front=("oak_veneer_01", "#b58a60", 1.2), wood="oak", sofa="#cfc3b2", boucle="#efe5d6", duvet="#e6d8c6", throw="#b4694a", rug="#e6dac7",
            stone=("#efe9df", "#a98f74"), arts=("#b9643f", "#dba876", "#3f4a3e"), lamp="globe", coffee="coffee_table_round_01", chair="mid_century_lounge_chair")
NOIR = dict(floor="smoked", accent="#5b6462", tile="#8f8a83", front=("#2c3133",), wood="dark", sofa="#6f7472", boucle="#d9d0c2", duvet="#8d9390", throw="#b08a5a", rug="#cfc7ba", wall="#eceae6",
            stone=("#2b2c2e", "#d2c8b8"), arts=("#b08a5a", "#7c8783", "#23292b"), lamp="dome", coffee="modern_coffee_table_02", chair="mid_century_lounge_chair")
SAGE = dict(floor="oak", accent="#a8b3a0", tile="#dfe0d6", front=("#8b9a86",), wood="oak", sofa="#dcd8cb", boucle="#eee8db", duvet="#eae4d6", throw="#7d8d72", rug="#e9e3d4",
            stone=("#f2f1ec", "#9aa092"), arts=("#7d8d72", "#d3b98f", "#4a5a48"), lamp="globe", coffee="modern_coffee_table_01", chair="modern_arm_chair_01")

# slug: (plan, style, miroir, ciel, azimut du soleil en degrés depuis +X, hauteur du soleil)
HOMES = {
    "sika-loft": (loft, COAST, 0, "ballito_rocky_beach", 235, 34),
    "maison-baobab": (villa, CLAY, 0, "sunny_rose_garden", 232, 40),
    "atlantic-residence": (residence, NOIR, 0, "ingwe_beach_sunny", 240, 33),
    "ahoe-house": (residence, CLAY, 13.2, "sunny_rose_garden", 300, 34),
    "haie-vive-loft": (loft, NOIR, 10, "ballito_rocky_beach", 300, 32),
    "agou-garden-villa": (villa, SAGE, 16.6, "sunny_rose_garden", 305, 38),
    "volta-terrace": (residence, SAGE, 0, "ballito_rocky_beach", 238, 36),
    "seminyak-villa": (villa, COAST, 0, "ballito_rocky_beach", 235, 36),
}
