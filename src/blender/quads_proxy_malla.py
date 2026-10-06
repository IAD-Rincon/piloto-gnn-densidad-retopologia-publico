"""Blender (sin interfaz): proxy de quads sobre mallas triangulares ya limpias (PLY).

Para cada malla y cada configuración angular aplica `tris_convert_to_quads` y cuenta
las caras resultantes por número de lados. No fusiona vértices ni modifica los archivos.

Uso: blender -b --python src/blender/quads_proxy_malla.py -- entrada.json salida.json
entrada.json: {"mallas": {id: ruta_ply}, "configs": {nombre: {"face_threshold_deg": .., "shape_threshold_deg": ..,
               "topology_influence": ..}}}
"""
import json
import math
import sys

import bpy

args = sys.argv[sys.argv.index("--") + 1:]
ent = json.load(open(args[0]))
res = {}
for mid, ruta in ent["mallas"].items():
    res[mid] = {}
    for nombre, c in ent["configs"].items():
        try:
            bpy.ops.wm.read_factory_settings(use_empty=True)
            bpy.ops.wm.ply_import(filepath=ruta)
            ob = bpy.context.selected_objects[0]
            bpy.context.view_layer.objects.active = ob
            n_tri = len(ob.data.polygons)
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action="SELECT")
            bpy.ops.mesh.tris_convert_to_quads(face_threshold=math.radians(c["face_threshold_deg"]),
                                               shape_threshold=math.radians(c["shape_threshold_deg"]),
                                               topology_influence=c.get("topology_influence", 0.0))
            bpy.ops.object.mode_set(mode="OBJECT")
            lados = [len(p.vertices) for p in ob.data.polygons]
            res[mid][nombre] = {"tri_entrada": n_tri, "caras": len(lados),
                                "quads": sum(1 for n in lados if n == 4),
                                "tris": sum(1 for n in lados if n == 3)}
        except Exception as e:
            res[mid][nombre] = {"error": repr(e)[:300]}
json.dump(res, open(args[1], "w"), indent=1)
