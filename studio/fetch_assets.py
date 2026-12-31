#!/usr/bin/env python3
"""Télécharge les meubles, matériaux et ciels CC0 de Poly Haven utilisés par le studio 3D.

Usage : python3 fetch_assets.py [dossier_cache]
Chaque fichier est vérifié avec le MD5 donné par l'API ; un fichier déjà valide n'est pas retéléchargé.
Licence des assets : CC0 (domaine public) — https://polyhaven.com/license
"""
import concurrent.futures as cf
import hashlib
import json
import pathlib
import sys
import urllib.request

CACHE = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "~/.cache/appart3d-studio/assets").expanduser()

# Meubles et objets (glTF 1k : suffisant pour le web).
MODELS = """sofa_02 sofa_03 Sofa_01 modern_arm_chair_01 mid_century_lounge_chair ArmChair_01 GreenChair_01 Ottoman_01
modern_coffee_table_01 modern_coffee_table_02 coffee_table_round_01 dining_chair_02 dining_table gallinera_chair gallinera_table
side_table_01 side_table_tall_01 ClassicNightstand_01 modern_wooden_cabinet drawer_cabinet round_wooden_table_01
potted_plant_01 potted_plant_02 potted_plant_04 pachira_aquatica_01 modern_ceiling_lamp_01 hanging_industrial_lamp
ceramic_vase_01 ceramic_vase_02 ceramic_vase_03 ceramic_vase_04  book_encyclopedia_set_01 throw_pillows_01
wooden_bowl_01 hanging_picture_frame_01 hanging_picture_frame_02 fancy_picture_frame_01 standing_picture_frame_01
bar_chair_round_01 wooden_stool_02 steel_frame_shelves_03 wooden_display_shelves_01 wicker_basket_02 ceiling_fan
outdoor_table_chair_set_01 jacaranda_tree shrub_03 shrub_04 fern_02 anthurium_botany_01 boulder_01""".split()
# Matériaux PBR (couleur, relief, rugosité).
TEXTURES = """oak_veneer_01 white_oak_veneer walnut_veneer american_walnut_veneer herringbone_parquet laminate_floor_02
diagonal_parquet wood_floor plank_flooring_04 marble_01 terrazzo_tiles marble_tiles large_floor_tiles_02 interior_tiles
long_white_tiles white_plaster_02 painted_plaster_wall clay_plaster concrete_wall_008 precast_concrete_wall
rough_linen wool_boucle velour_velvet curly_teddy_natural poly_wool_herringbone cotton_jersey wood_floor_deck
concrete_tile_facade blue_floor_tiles_01 terracotta_floor_tiles brown_leather""".split()
HDRIS = {"kloofendal_48d_partly_cloudy_puresky": "4k", "kloofendal_43d_clear_puresky": "2k", "ballito_rocky_beach": "4k",
         "kloofendal_overcast_puresky": "4k", "ingwe_beach_sunny": "4k", "residential_garden": "4k", "sunny_rose_garden": "4k",
         "hotel_rooftop_balcony": "4k", "belfast_sunset_puresky": "2k"}


def get(url):
    request = urllib.request.Request(url, headers={"User-Agent": "studio-asset-fetch/1.0"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def save(url, path, md5):
    if path.exists() and hashlib.md5(path.read_bytes()).hexdigest() == md5:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    data = get(url)
    if hashlib.md5(data).hexdigest() != md5:
        raise RuntimeError(f"MD5 inattendu pour {url}")
    path.write_bytes(data)


def fetch(kind, name):
    try:
        info = json.loads(get(f"https://api.polyhaven.com/files/{name}"))
        if kind == "model":
            root = info["gltf"]["1k"]["gltf"]
            save(root["url"], CACHE / "models" / name / f"{name}.gltf", root["md5"])
            for relative, item in root["include"].items():
                if ".." in relative or relative.startswith("/"):
                    raise RuntimeError(f"chemin refusé : {relative}")
                save(item["url"], CACHE / "models" / name / relative, item["md5"])
        elif kind == "texture":
            for key, short in (("Diffuse", "diff"), ("nor_gl", "nor"), ("Rough", "rough")):
                item = info[key]["1k"]["jpg"]
                save(item["url"], CACHE / "textures" / name / f"{short}.jpg", item["md5"])
        else:
            item = info["hdri"][HDRIS[name]]["hdr"]
            save(item["url"], CACHE / "hdris" / f"{name}.hdr", item["md5"])
        return f"ok   {name}"
    except Exception as error:  # on continue : un asset manquant est signalé à la fin
        return f"FAIL {name}: {error}"


if __name__ == "__main__":
    jobs = [("model", n) for n in MODELS] + [("texture", n) for n in TEXTURES] + [("hdri", n) for n in HDRIS]
    with cf.ThreadPoolExecutor(8) as pool:
        results = list(pool.map(lambda job: fetch(*job), jobs))
    failed = [line for line in results if line.startswith("FAIL")]
    print(f"{len(results) - len(failed)} assets prêts dans {CACHE}")
    print("\n".join(failed))
