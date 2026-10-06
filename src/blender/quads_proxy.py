"""Blender (sin interfaz): importa cada GLB, une sus mallas, fusiona vértices coincidentes y
cuenta polígonos por número de lados, antes y después de `tris_convert_to_quads`.

Uso: blender -b --python src/blender/quads_proxy.py -- lista.json salida.json
lista.json: {uid: ruta_glb}. No modifica los GLB.
"""
import json
import sys

import bpy

args = sys.argv[sys.argv.index("--") + 1:]
lista = json.load(open(args[0]))
res = {}
for uid, ruta in lista.items():
    try:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=ruta)
        mallas = [o for o in bpy.context.scene.objects if o.type == "MESH"]
        if not mallas:
            res[uid] = {"error": "sin mallas"}
            continue
        bpy.ops.object.select_all(action="DESELECT")
        for o in mallas:
            o.select_set(True)
        bpy.context.view_layer.objects.active = mallas[0]
        if len(mallas) > 1:
            bpy.ops.object.join()
        ob = bpy.context.view_layer.objects.active
        lados_import = [len(p.vertices) for p in ob.data.polygons]
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.remove_doubles(threshold=1e-6)
        bpy.ops.mesh.tris_convert_to_quads()  # umbrales por defecto de Blender
        bpy.ops.object.mode_set(mode="OBJECT")
        lados = [len(p.vertices) for p in ob.data.polygons]
        res[uid] = {
            "objetos_malla": len(mallas),
            "caras_importadas": len(lados_import),
            "tri_importados": sum(1 for n in lados_import if n == 3),
            "caras_tras_tris2quads": len(lados),
            "quads_tras_tris2quads": sum(1 for n in lados if n == 4),
        }
    except Exception as e:
        res[uid] = {"error": repr(e)[:300]}
json.dump(res, open(args[1], "w"), indent=1)
