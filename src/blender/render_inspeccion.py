"""Blender (sin interfaz): render de inspección de mallas poligonales con su malla de alambre (motor Workbench).

Uso: blender -b --factory-startup --python src/blender/render_inspeccion.py -- lista.json
lista.json: {id: {"entrada": obj, "salida": png}}
"""
import json
import math
import sys

import bpy
from mathutils import Vector

lista = json.load(open(sys.argv[sys.argv.index("--") + 1]))
for mid, it in lista.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    bpy.ops.wm.obj_import(filepath=it["entrada"], forward_axis="Y", up_axis="Z")
    ob = bpy.context.selected_objects[0]
    ob.color = (0.78, 0.80, 0.84, 1)
    alambre = ob.copy()
    alambre.data = ob.data.copy()
    sc.collection.objects.link(alambre)
    m = alambre.modifiers.new("w", "WIREFRAME")
    m.thickness = 0.0025
    alambre.color = (0.05, 0.05, 0.08, 1)
    esquinas = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    centro = sum(esquinas, Vector()) / 8
    radio = max((c - centro).length for c in esquinas)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    d = Vector((1.0, -1.3, 0.8)).normalized()
    cam.location = centro + d * radio * 3.2
    cam.rotation_euler = (centro - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 60
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "STUDIO"
    sc.display.shading.color_type = "OBJECT"
    sc.display.shading.show_cavity = True
    sc.render.resolution_x = sc.render.resolution_y = 480
    sc.render.film_transparent = False
    sc.world = bpy.data.worlds.new("w")
    sc.world.color = (1, 1, 1)
    sc.render.filepath = it["salida"]
    bpy.ops.render.render(write_still=True)
