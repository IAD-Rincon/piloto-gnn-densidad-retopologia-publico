"""Blender (sin interfaz): genera mallas quad sintéticas (grupo P2) y su versión triangulada vía GLB.

Uso: blender -b --python src/blender/generar_quads_sinteticos.py -- config.json dir_salida
Por modelo escribe <id>.obj (quads originales) y <id>.glb (ida por el exportador glTF, triangulado),
y un manifiesto.json con la receta y los conteos de caras por número de lados.
"""
import json
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
cfg = json.load(open(args[0]))
salida = args[1]
os.makedirs(salida, exist_ok=True)
rng = random.Random(cfg["semilla"])


def base(nombre):
    if nombre == "cubo":
        bpy.ops.mesh.primitive_cube_add(size=2)
    elif nombre == "cilindro":
        bpy.ops.mesh.primitive_cylinder_add(vertices=rng.choice([8, 12, 16]), depth=rng.uniform(1.5, 4), end_fill_type="TRIFAN")
    elif nombre == "toro":
        bpy.ops.mesh.primitive_torus_add(major_segments=rng.choice([12, 16, 24]), minor_segments=rng.choice([6, 8, 12]),
                                         major_radius=1.0, minor_radius=rng.uniform(0.2, 0.45))
    elif nombre == "esfera_uv":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=rng.choice([8, 12, 16]), ring_count=rng.choice([6, 8]))
    elif nombre == "cono":
        bpy.ops.mesh.primitive_cone_add(vertices=rng.choice([8, 12, 16]), radius2=rng.uniform(0.2, 0.6), depth=rng.uniform(1.5, 3),
                                        end_fill_type="TRIFAN")
    return bpy.context.active_object


def extruir(ob, n):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    for _ in range(n):
        bm.faces.ensure_lookup_table()
        f = rng.choice(bm.faces)
        normal = f.normal.copy()
        r = bmesh.ops.extrude_discrete_faces(bm, faces=[f])
        nueva = r["faces"][0]
        c = nueva.calc_center_median()
        d, s = rng.uniform(0.3, 1.2), rng.uniform(0.5, 1.1)
        for v in nueva.verts:
            v.co = c + (v.co - c) * s + normal * d
    bm.normal_update()
    bm.to_mesh(ob.data)
    bm.free()


def modificador(ob, tipo, **props):
    m = ob.modifiers.new(tipo, tipo)
    for k, v in props.items():
        setattr(m, k, v)
    bpy.ops.object.modifier_apply(modifier=m.name)


manifiesto = {}
i = 0
intentos = 0
while i < cfg["n"] and intentos < 20 * cfg["n"]:
    intentos += 1
    bpy.ops.wm.read_factory_settings(use_empty=True)
    receta = {"base": rng.choice(cfg["bases"]), "extrusiones": rng.randint(*cfg["extrusiones"]),
              "subdivision": rng.choice(cfg["niveles_subdivision"]),
              "deformaciones": [d for d in cfg["deformaciones"] if rng.random() < 0.6]}
    ob = base(receta["base"])
    bpy.context.view_layer.objects.active = ob
    extruir(ob, receta["extrusiones"])
    modificador(ob, "SUBSURF", levels=receta["subdivision"], subdivision_type="CATMULL_CLARK")
    if "escala_no_uniforme" in receta["deformaciones"]:
        ob.scale = Vector((rng.uniform(0.5, 1.8), rng.uniform(0.5, 1.8), rng.uniform(0.5, 1.8)))
        bpy.ops.object.transform_apply(scale=True)
    if "torsion" in receta["deformaciones"]:
        modificador(ob, "SIMPLE_DEFORM", deform_method="TWIST", angle=math.radians(rng.uniform(-120, 120)),
                    deform_axis=rng.choice("XYZ"))
    if "flexion" in receta["deformaciones"]:
        modificador(ob, "SIMPLE_DEFORM", deform_method="BEND", angle=math.radians(rng.uniform(-70, 70)),
                    deform_axis=rng.choice("XYZ"))
    if "ruido" in receta["deformaciones"]:
        tex = bpy.data.textures.new("ruido", "CLOUDS")
        tex.noise_scale = rng.uniform(0.6, 1.5)
        modificador(ob, "DISPLACE", texture=tex, strength=rng.uniform(0.05, 0.25))
    lados = [len(p.vertices) for p in ob.data.polygons]
    n_tri_equiv = sum(n - 2 for n in lados)
    if not (cfg["tri_objetivo"][0] <= n_tri_equiv <= cfg["tri_objetivo"][1]):
        continue  # fuera del rango de caras: se descarta la receta y se sortea otra
    mid = f"p2_{i:03d}"
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.ops.wm.obj_export(filepath=os.path.join(salida, mid + ".obj"), export_selected_objects=True,
                          export_triangulated_mesh=False, export_materials=False, export_uv=False, export_normals=False)
    bpy.ops.export_scene.gltf(filepath=os.path.join(salida, mid + ".glb"), export_format="GLB", use_selection=True)
    manifiesto[mid] = {**receta, "sintetica": True, "caras": len(lados), "quads": sum(1 for n in lados if n == 4),
                       "tris": sum(1 for n in lados if n == 3), "ngons": sum(1 for n in lados if n > 4),
                       "tri_equivalentes": n_tri_equiv, "recetas_descartadas_antes": intentos - i - 1}
    i += 1
json.dump(manifiesto, open(os.path.join(salida, "manifiesto.json"), "w"), indent=1)
