"""Blender (sin interfaz): render de varias mallas con UNA sola cámara e iluminación, alambre sobre sólido.

Uso: blender -b --factory-startup --python src/blender/render_tripanel.py -- trabajo.json
trabajo.json: {"mallas": [{"entrada": obj, "salida": png}, ...], "lado": píxeles, "grosor": grosor del alambre,
               "direccion": [x, y, z] (opcional)}

Todas las mallas se importan en la misma escena; la cámara se calcula una vez con la caja que las envuelve a todas
y en cada render solo se deja visible una malla (y su alambre). Mismo sombreado Workbench (luz STUDIO) que
src/blender/render_mapa.py, para que las figuras se parezcan a las anteriores del piloto.
"""
import json
import sys

import bpy
from mathutils import Vector

job = json.load(open(sys.argv[sys.argv.index("--") + 1]))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading
sh.light = "STUDIO"
sh.color_type = "OBJECT"

pares = []
for it in job["mallas"]:
    antes = set(bpy.data.objects)
    bpy.ops.wm.obj_import(filepath=it["entrada"], forward_axis="Y", up_axis="Z")
    ob = [o for o in bpy.data.objects if o not in antes][0]
    ob.color = (0.80, 0.82, 0.86, 1)
    al = ob.copy()
    al.data = ob.data.copy()
    sc.collection.objects.link(al)
    m = al.modifiers.new("w", "WIREFRAME")
    m.thickness = job.get("grosor", 0.0011)
    m.use_even_offset = False
    al.color = (0.05, 0.05, 0.08, 1)
    pares.append((ob, al, it["salida"]))

esq = [o.matrix_world @ Vector(c) for o, _, _ in pares for c in o.bound_box]
lo = Vector([min(c[i] for c in esq) for i in range(3)])
hi = Vector([max(c[i] for c in esq) for i in range(3)])
centro = (lo + hi) / 2
radio = (hi - lo).length / 2
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
sc.camera = cam
cam.location = centro + Vector(job.get("direccion", (1.0, -1.3, 0.8))).normalized() * radio * 3.2
cam.rotation_euler = (centro - cam.location).to_track_quat("-Z", "Y").to_euler()
cam.data.lens = 60
sc.render.resolution_x = sc.render.resolution_y = job.get("lado", 1800)
sc.world = bpy.data.worlds.new("w")
sc.world.color = (1, 1, 1)

for ob, al, salida in pares:
    for o2, a2, _ in pares:
        o2.hide_render = a2.hide_render = (o2 is not ob)
    sc.render.filepath = salida
    bpy.ops.render.render(write_still=True)
print("camara", tuple(cam.location), "centro", tuple(centro), "radio", radio)
