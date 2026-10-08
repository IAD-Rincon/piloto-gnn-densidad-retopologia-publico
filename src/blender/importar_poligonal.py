"""Blender (sin interfaz): abre .blend/.fbx/.obj SIN triangular, une las mallas y exporta un OBJ poligonal.

Uso: blender -b --factory-startup --disable-autoexec --python src/blender/importar_poligonal.py -- lista.json salida.json
lista.json: {id: {"ruta": ..., "salida": ...}}. Los modificadores NO se aplican (se exporta la malla base).
"""
import json
import os
import sys

import bpy

args = sys.argv[sys.argv.index("--") + 1:]
lista = json.load(open(args[0]))
res = {}
for mid, it in lista.items():
    try:
        ruta, ext = it["ruta"], os.path.splitext(it["ruta"])[1].lower()
        if ext == ".blend":
            bpy.ops.wm.open_mainfile(filepath=ruta, load_ui=False, use_scripts=False)
        else:
            bpy.ops.wm.read_factory_settings(use_empty=True)
            if ext == ".fbx":
                bpy.ops.import_scene.fbx(filepath=ruta)
            elif ext == ".obj":
                bpy.ops.wm.obj_import(filepath=ruta)
            else:
                raise ValueError("extensión no soportada: " + ext)
        vl = bpy.context.view_layer
        mallas = [o for o in vl.objects if o.type == "MESH" and len(o.data.polygons) > 0]
        if not mallas:
            res[mid] = {"error": "sin mallas"}
            continue
        if bpy.context.object and bpy.context.object.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")
        for o in vl.objects:
            o.hide_set(False)
            o.hide_select = False
            o.select_set(False)
        lados = [len(p.vertices) for o in mallas for p in o.data.polygons]
        mods = sorted({m.type for o in mallas for m in o.modifiers})
        exp = dict(export_selected_objects=True, apply_modifiers=False, export_triangulated_mesh=False,
                   export_materials=False, export_uv=False, export_normals=False)
        if it.get("por_objeto"):          # un OBJ por objeto de malla (p. ej. bibliotecas de assets)
            os.makedirs(it["salida"], exist_ok=True)
            res[mid] = {"objetos": {}}
            for o in mallas:
                for x in mallas:
                    x.select_set(x is o)
                nombre = "".join(ch if ch.isalnum() else "_" for ch in o.name)
                bpy.ops.wm.obj_export(filepath=os.path.join(it["salida"], nombre + ".obj"), **exp)
                l = [len(p.vertices) for p in o.data.polygons]
                res[mid]["objetos"][nombre] = {"caras": len(l), "tris": sum(n == 3 for n in l),
                                               "quads": sum(n == 4 for n in l), "ngons": sum(n > 4 for n in l),
                                               "modificadores": sorted({m.type for m in o.modifiers})}
        else:
            for o in mallas:
                o.select_set(True)
            os.makedirs(os.path.dirname(it["salida"]), exist_ok=True)
            bpy.ops.wm.obj_export(filepath=it["salida"], **exp)
            res[mid] = {"objetos_malla": len(mallas), "caras": len(lados), "tris": sum(n == 3 for n in lados),
                        "quads": sum(n == 4 for n in lados), "ngons": sum(n > 4 for n in lados),
                        "modificadores": mods}
    except Exception as e:
        res[mid] = {"error": repr(e)[:300]}
    json.dump(res, open(args[1], "w"), indent=1)
