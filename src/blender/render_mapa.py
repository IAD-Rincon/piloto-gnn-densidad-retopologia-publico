"""Blender (sin interfaz): render de mallas con color por vértice (mapas) o con malla de alambre (resultados).

Uso: blender -b --factory-startup --python src/blender/render_mapa.py -- lista.json
lista.json: [{"entrada": ply u obj, "salida": png, "modo": "color" | "alambre" | "solido", "lado": píxeles}]
"""
import json
import sys

import bpy
from mathutils import Vector

for it in json.load(open(sys.argv[sys.argv.index("--") + 1])):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    if it["entrada"].endswith(".ply"):
        bpy.ops.wm.ply_import(filepath=it["entrada"], forward_axis="Y", up_axis="Z")
    else:
        bpy.ops.wm.obj_import(filepath=it["entrada"], forward_axis="Y", up_axis="Z")
    ob = bpy.context.selected_objects[0]
    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sh.light = "STUDIO"
    if it["modo"] == "color":
        sh.color_type = "VERTEX"
    elif it["modo"] == "solido":
        sh.color_type = "OBJECT"
        sh.show_cavity = True
        ob.color = (0.80, 0.82, 0.86, 1)
    else:
        sh.color_type = "OBJECT"
        ob.color = (0.80, 0.82, 0.86, 1)
        al = ob.copy()
        al.data = ob.data.copy()
        sc.collection.objects.link(al)
        m = al.modifiers.new("w", "WIREFRAME")
        m.thickness = it.get("grosor", 0.0022)
        m.use_even_offset = False          # con desplazamiento uniforme, los triángulos muy afilados generan picos
        al.color = (0.05, 0.05, 0.08, 1)
    esq = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    centro = sum(esq, Vector()) / 8
    radio = max((c - centro).length for c in esq)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.location = centro + Vector((1.0, -1.3, 0.8)).normalized() * radio * 3.2
    cam.rotation_euler = (centro - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 60
    sc.render.resolution_x = sc.render.resolution_y = it.get("lado", 420)
    sc.world = bpy.data.worlds.new("w")
    sc.world.color = (1, 1, 1)
    sc.render.filepath = it["salida"]
    bpy.ops.render.render(write_still=True)
