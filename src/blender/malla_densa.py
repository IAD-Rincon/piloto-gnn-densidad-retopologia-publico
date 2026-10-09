"""Blender (sin interfaz): malla densa de cada pieza.

Catmull-Clark (N niveles) → remallado por vóxeles hasta el rango de triángulos pedido → triangular → PLY.
El remallado por vóxeles borra la conectividad original (prevención de fuga de datos).

Uso: blender -b --factory-startup --python src/blender/malla_densa.py -- lista.json salida.json
lista.json: {"cfg": {...}, "mallas": {id: {"entrada": obj normalizado, "salida": ply}}}
"""
import json
import math
import os
import sys

import bmesh
import bpy

args = sys.argv[sys.argv.index("--") + 1:]
ent = json.load(open(args[0]))
cfg = ent["cfg"]
res = {}


def n_tris(me):
    return sum(len(p.vertices) - 2 for p in me.polygons)


for mid, it in ent["mallas"].items():
    try:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.wm.obj_import(filepath=it["entrada"], forward_axis="Y", up_axis="Z")
        ob = bpy.context.selected_objects[0]
        bpy.context.view_layer.objects.active = ob
        m = ob.modifiers.new("cc", "SUBSURF")
        m.levels = cfg["niveles_catmull_clark"]
        m.subdivision_type = "CATMULL_CLARK"
        bpy.ops.object.modifier_apply(modifier=m.name)
        base = ob.data.copy()
        area = sum(p.area for p in base.polygons)
        tri_subdiv = n_tris(base)
        voxel = math.sqrt(2.0 * area / cfg["tri_objetivo"])
        hist = []
        for it_v in range(1, cfg["max_iter_voxel"] + 1):
            ob.data = base.copy()
            ob.data.remesh_voxel_size = voxel
            ob.data.remesh_voxel_adaptivity = 0.0
            bpy.ops.object.voxel_remesh()
            n = n_tris(ob.data)
            hist.append([voxel, n])
            if cfg["tri_rango"][0] <= n <= cfg["tri_rango"][1] or n == 0:
                break
            voxel *= math.sqrt(n / cfg["tri_objetivo"])
        if n == 0:
            res[mid] = {"error": "el remallado por vóxeles devolvió una malla vacía", "historial": hist}
            continue
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bm.to_mesh(ob.data)
        bm.free()
        os.makedirs(os.path.dirname(it["salida"]), exist_ok=True)
        bpy.ops.wm.ply_export(filepath=it["salida"], export_selected_objects=True, export_normals=False,
                              export_uv=False, export_colors="NONE", ascii_format=False,
                              forward_axis="Y", up_axis="Z")
        res[mid] = {"tri_subdividida": tri_subdiv, "tri_densa": len(ob.data.polygons), "voxel": voxel,
                    "iteraciones_voxel": it_v, "en_rango": cfg["tri_rango"][0] <= n <= cfg["tri_rango"][1],
                    "historial": hist}
    except Exception as e:
        res[mid] = {"error": repr(e)[:300]}
    json.dump(res, open(args[1], "w"))
